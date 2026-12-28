"""Targeted contention checks; also runnable against a private file-backed test DB."""
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Barrier, Event, Thread
from time import monotonic
from unittest import skipUnless
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import OperationalError, close_old_connections, connection, connections, transaction
from django.test import SimpleTestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from . import checkpoint_acknowledgements as service
from . import test_checkpoint_acknowledgements as fixtures
from .models import (AuditEvent, ChallengeMonth, ChallengeStaffAssignment, MonthEnrollment,
                     ProgressCheckpointAcknowledgement, ProgressCheckpointResult, TeamAssignment, UserProfile)
from .progress_checkpoints import process_due_progress_checkpoints


def sqlite_error(code=sqlite3.SQLITE_LOCKED_SHAREDCACHE):
    cause = sqlite3.OperationalError('diagnostic contention')
    cause.sqlite_errorcode = code
    error = OperationalError('diagnostic contention')
    error.__cause__ = cause
    return error


class SQLiteLockClassificationTests(SimpleTestCase):
    def test_only_sqlite_busy_and_locked_codes_are_retryable(self):
        with patch.object(connections['default'], 'vendor', 'sqlite'):
            self.check_sqlite_codes()

    def check_sqlite_codes(self):
        for code in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED,
                     sqlite3.SQLITE_LOCKED_SHAREDCACHE, sqlite3.SQLITE_BUSY_SNAPSHOT):
            with self.subTest(code=code):
                self.assertTrue(service._retryable_sqlite_lock(sqlite_error(code)))
        self.assertFalse(service._retryable_sqlite_lock(sqlite_error(sqlite3.SQLITE_IOERR)))
        self.assertFalse(service._retryable_sqlite_lock(OperationalError('database is locked')))
        with patch.object(connections['default'], 'vendor', 'postgresql'):
            self.assertFalse(service._retryable_sqlite_lock(sqlite_error()))


@skipUnless(connection.vendor == 'sqlite', 'SQLite-specific contention behavior')
class CheckpointContentionTests(fixtures.AcknowledgementFixture, TransactionTestCase):
    def acknowledge(self, ids=None, user=None):
        return service.acknowledge_checkpoints(user or self.host_user, self.month,
                                             result_ids=ids or [self.result.pk])

    def busy_timeout(self):
        with connection.cursor() as cursor:
            return cursor.execute('PRAGMA busy_timeout').fetchone()[0]

    def assert_records(self, count):
        self.assertEqual(ProgressCheckpointAcknowledgement.objects.count(), count)
        self.assertEqual(AuditEvent.objects.filter(action='checkpoint.acknowledge').count(), count)

    def second_result(self):
        self.checkpoint(threshold_percentage=50)
        process_due_progress_checkpoints(now=self.now)
        return ProgressCheckpointResult.objects.get(participant=self.reader, checkpoint__position=2)

    @contextmanager
    def writer_lock(self, release_after=None):
        ready, release = Event(), Event()
        database = str(connection.settings_dict['NAME'])
        errors = []

        def hold():
            db = sqlite3.connect(database, uri=database.startswith('file:'), timeout=20)
            try:
                db.execute('BEGIN IMMEDIATE')
                ready.set()
                release.wait(timeout=release_after if release_after is not None else 10)
                db.rollback()
            except BaseException as error:
                errors.append(error)
                ready.set()
            finally:
                db.close()

        thread = Thread(target=hold)
        thread.start()
        try:
            self.assertTrue(ready.wait(timeout=5))
            self.assertFalse(errors)
            yield
        finally:
            release.set()
            thread.join(timeout=5)
            self.assertFalse(thread.is_alive())
            self.assertFalse(errors)

    def test_brief_real_writer_lock_retries_and_restores_original_timeout(self):
        original = self.busy_timeout()
        started = monotonic()
        with self.writer_lock(release_after=0.12):
            self.assertEqual(self.acknowledge(), 1)
        self.assertLess(monotonic() - started, service.CONTENTION_SECONDS + 0.5)
        self.assertEqual(self.busy_timeout(), original)
        self.assert_records(1)

    def test_exhausted_real_lock_returns_503_for_individual_and_bulk_posts(self):
        # Established moderator account: profile provisioning is unrelated
        # middleware work and must complete before the contention experiment.
        UserProfile.objects.get_or_create(user=self.host_user)
        self.client.force_login(self.host_user)
        original = self.busy_timeout()
        for url, data in ((self.url, {}), (self.bulk_url, {'confirm': 'yes', 'result_ids': [self.result.pk]})):
            with self.subTest(url=url):
                started = monotonic()
                with self.writer_lock():
                    response = self.client.post(url, data)
                    self.assertEqual(response.status_code, 503)
                    self.assertEqual(response['Retry-After'], '1')
                    self.assertEqual(response['Cache-Control'], 'no-store')
                    self.assertContains(response, 'This request did not acknowledge any checkpoints.', status_code=503)
                    self.assertContains(response, reverse('needs-attention'), status_code=503)
                    self.assertNotContains(response, 'Acknowledged 1', status_code=503)
                self.assertLess(monotonic() - started, service.CONTENTION_SECONDS + 0.75)
                self.assertEqual(self.busy_timeout(), original)
                self.assert_records(0)

    def test_attempt_count_is_bounded_and_sleep_is_outside_transaction(self):
        original = self.busy_timeout()
        waits = []
        def backoff(seconds):
            self.assertFalse(connection.in_atomic_block)
            waits.append(seconds)
        with patch.object(service, '_acknowledge_once', side_effect=sqlite_error()) as attempt, \
                patch.object(service, 'sleep', side_effect=backoff):
            with self.assertRaises(service.AcknowledgementBusy):
                self.acknowledge()
        self.assertEqual(attempt.call_count, service.CONTENTION_ATTEMPTS)
        self.assertEqual(len(waits), service.CONTENTION_ATTEMPTS - 1)
        self.assertEqual(self.busy_timeout(), original)
        self.assert_records(0)

    def test_post_is_not_wrapped_by_atomic_requests(self):
        UserProfile.objects.get_or_create(user=self.host_user)
        self.client.force_login(self.host_user)
        attempt = service._acknowledge_once
        caller_transactions = []
        def inspect_attempt(*args, **kwargs):
            caller_transactions.append(connection.in_atomic_block)
            return attempt(*args, **kwargs)
        with patch.dict(connection.settings_dict, {'ATOMIC_REQUESTS': True}), \
                patch.object(service, '_acknowledge_once', side_effect=inspect_attempt):
            self.assertEqual(self.client.post(self.url).status_code, 302)
        self.assertEqual(caller_transactions, [False])
        self.assert_records(1)

    def test_explicit_caller_transaction_cannot_receive_uncommitted_success(self):
        with transaction.atomic():
            with self.assertRaisesMessage(RuntimeError, 'durable atomic block'):
                self.acknowledge()
        self.assert_records(0)

    def test_never_retries_inside_an_explicit_callers_transaction(self):
        with transaction.atomic(), \
                patch.object(service, '_acknowledge_once', side_effect=sqlite_error()) as attempt, \
                patch.object(service, 'sleep') as wait:
            with self.assertRaises(service.AcknowledgementBusy):
                self.acknowledge()
            self.assertEqual(attempt.call_count, 1)
            wait.assert_not_called()
        self.assert_records(0)

    def test_total_deadline_caps_remaining_wait_instead_of_restarting_timeout(self):
        limits = []
        original_limit = service._sqlite_wait_limit
        def inspect_limit(seconds, **kwargs):
            limits.append(seconds)
            return original_limit(seconds, **kwargs)
        # First failure consumes 1.95s of a single 2s deadline; the next gets
        # only 50ms, not another 20s or a fresh full application budget.
        with patch.object(service, 'monotonic', side_effect=[0, 0, 1.95, 1.95, 2.01]), \
                patch.object(service, '_acknowledge_once', side_effect=sqlite_error()) as attempt, \
                patch.object(service, '_sqlite_wait_limit', side_effect=inspect_limit), \
                patch.object(service, 'sleep'):
            with self.assertRaises(service.AcknowledgementBusy):
                self.acknowledge()
        self.assertEqual(attempt.call_count, 2)
        self.assertAlmostEqual(limits[0], 0.25)
        self.assertAlmostEqual(limits[1], 0.05)
        self.assert_records(0)

    def test_commit_uses_remaining_budget_and_timeout_is_restored(self):
        original_timeout = self.busy_timeout()
        create = AuditEvent.objects.create
        commit = connection._commit
        commit_limits = []
        with patch.object(service, 'monotonic', return_value=0) as clock:
            def audit(**kwargs):
                clock.return_value = 1.95
                event = create(**kwargs)
                self.assertLessEqual(self.busy_timeout(), 50)
                clock.return_value = 1.99
                return event
            def measured_commit():
                commit_limits.append(connection.connection.execute('PRAGMA busy_timeout').fetchone()[0])
                return commit()
            with patch.object(AuditEvent.objects, 'create', side_effect=audit), \
                    patch.object(connection, '_commit', side_effect=measured_commit):
                self.assertEqual(self.acknowledge(), 1)
        self.assertEqual(len(commit_limits), 1)
        self.assertLessEqual(commit_limits[0], 10)
        self.assertEqual(self.busy_timeout(), original_timeout)
        self.assert_records(1)

    def test_unrelated_database_error_is_not_retried_or_hidden(self):
        original = self.busy_timeout()
        with patch.object(service, '_acknowledge_once', side_effect=sqlite_error(sqlite3.SQLITE_IOERR)) as attempt:
            with self.assertRaises(OperationalError):
                self.acknowledge()
        self.assertEqual(attempt.call_count, 1)
        self.assertEqual(self.busy_timeout(), original)
        self.assert_records(0)

    def test_failed_audit_rolls_back_before_retry_and_commits_one_pair(self):
        create = AuditEvent.objects.create
        calls = []
        def audit(**kwargs):
            calls.append(kwargs)
            self.assertTrue(connection.in_atomic_block)
            if len(calls) == 1:
                raise sqlite_error()
            return create(**kwargs)
        def backoff(seconds):
            self.assertFalse(connection.in_atomic_block)
            self.assert_records(0)
        with patch.object(AuditEvent.objects, 'create', side_effect=audit), \
                patch.object(service, 'sleep', side_effect=backoff):
            self.assertEqual(self.acknowledge(), 1)
        self.assertEqual(len(calls), 2)
        self.assert_records(1)

    def test_commit_lock_rolls_back_before_retry_and_never_reports_early_success(self):
        commit = connection._commit
        calls = []
        def commit_with_contention():
            calls.append(True)
            if len(calls) == 1:
                raise sqlite_error(sqlite3.SQLITE_BUSY)
            return commit()
        def backoff(seconds):
            self.assertFalse(connection.in_atomic_block)
            self.assert_records(0)
        with patch.object(connection, '_commit', side_effect=commit_with_contention), \
                patch.object(service, 'sleep', side_effect=backoff):
            self.assertEqual(self.acknowledge(), 1)
        self.assertEqual(len(calls), 2)
        self.assert_records(1)

    def test_bulk_rolls_back_all_pairs_on_nonretryable_second_audit_error(self):
        second = self.second_result()
        create = AuditEvent.objects.create
        calls = []
        def audit(**kwargs):
            calls.append(kwargs)
            if len(calls) == 2:
                raise sqlite_error(sqlite3.SQLITE_IOERR)
            return create(**kwargs)
        with patch.object(AuditEvent.objects, 'create', side_effect=audit):
            with self.assertRaises(OperationalError):
                self.acknowledge([self.result.pk, second.pk])
        self.assertEqual(len(calls), 2)
        self.assert_records(0)

    def test_exhausted_bulk_retry_never_retains_earlier_pairs(self):
        second = self.second_result()
        create = AuditEvent.objects.create
        def audit(**kwargs):
            if kwargs['object_id'] == str(second.pk):
                raise sqlite_error()
            return create(**kwargs)
        with patch.object(AuditEvent.objects, 'create', side_effect=audit), patch.object(service, 'sleep'):
            with self.assertRaises(service.AcknowledgementBusy):
                self.acknowledge([self.result.pk, second.pk])
        self.assert_records(0)

    def retry_after_revocation(self, revoke):
        with patch.object(AuditEvent.objects, 'create', side_effect=sqlite_error()), \
                patch.object(service, 'sleep', side_effect=lambda seconds: revoke()):
            with self.assertRaises(PermissionDenied):
                self.acknowledge()
        self.assert_records(0)

    def test_host_authorization_is_rechecked_after_rollback(self):
        self.retry_after_revocation(lambda: ChallengeStaffAssignment.objects.filter(
            month=self.month, membership=self.host).update(ended_at=timezone.now()))

    def test_account_activation_is_rechecked_after_rollback(self):
        self.retry_after_revocation(lambda: get_user_model().objects.filter(
            pk=self.host_user.pk).update(is_active=False))

    def test_challenge_status_is_rechecked_after_rollback(self):
        self.retry_after_revocation(lambda: ChallengeMonth.objects.filter(
            pk=self.month.pk).update(status='completed'))

    def test_restricted_team_scope_is_rechecked_after_rollback(self):
        self.month.host_review_access = 'restricted'
        self.month.save()
        MonthEnrollment.objects.create(month=self.month, participant=self.host)
        assignment = TeamAssignment.objects.create(month=self.month, participant=self.host, team=self.team)
        self.retry_after_revocation(lambda: TeamAssignment.objects.filter(
            pk=assignment.pk).update(ended_at=timezone.now()))

    def test_overlapping_bulk_requests_and_repeats_commit_each_pair_once(self):
        second = self.second_result()
        barrier = Barrier(2)
        selections = ([self.result.pk, second.pk], [second.pk])
        def post(index):
            close_old_connections()
            try:
                user = get_user_model().objects.get(pk=(self.host_user.pk, self.root.pk)[index])
                barrier.wait(timeout=5)
                return service.acknowledge_checkpoints(user, self.month.pk, result_ids=selections[index])
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=2) as pool:
            counts = list(pool.map(post, (0, 1)))
        self.assertEqual(sum(counts), 2)
        self.assert_records(2)
        before = list(ProgressCheckpointAcknowledgement.objects.order_by('pk').values())
        self.assertEqual(self.acknowledge(selections[0]), 0)
        self.assertEqual(self.acknowledge(selections[1], self.root), 0)
        self.assertEqual(list(ProgressCheckpointAcknowledgement.objects.order_by('pk').values()), before)
        self.assert_records(2)
