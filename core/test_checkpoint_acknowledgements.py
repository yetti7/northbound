from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import close_old_connections, connections
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from .checkpoint_acknowledgements import acknowledge_checkpoints, visible_checkpoint_results
from .models import (AuditEvent, BookSubmission, ChallengeMonth, ChallengeStaffAssignment,
                     MonthEnrollment, ProgressCheckpointAcknowledgement, ProgressCheckpointResult,
                     Team, TeamAssignment)
from .progress_checkpoints import process_due_progress_checkpoints
from .review_attention import needs_attention_summary
from . import test_progress_checkpoints as fixture_module


class AcknowledgementFixture:
    member = fixture_module.ProgressCheckpointTests.member
    challenge = fixture_module.ProgressCheckpointTests.challenge
    book = fixture_module.ProgressCheckpointTests.book
    checkpoint = fixture_module.ProgressCheckpointTests.checkpoint

    def setUp(self):
        fixture_module.ProgressCheckpointTests.setUp(self)
        self.checkpoint()
        process_due_progress_checkpoints(now=self.now)
        self.result = ProgressCheckpointResult.objects.get(participant=self.reader, checkpoint__month=self.month)
        self.url = reverse('checkpoint-acknowledge', args=[self.month.pk, self.result.pk])
        self.bulk_url = reverse('checkpoints-acknowledge-all', args=[self.month.pk])


class CheckpointAcknowledgementTests(AcknowledgementFixture, TestCase):
    def test_individual_shared_idempotent_audited_and_persistent(self):
        self.client.force_login(self.host_user)
        before = needs_attention_summary(self.root)['total']
        self.assertEqual(self.client.post(self.url).status_code, 302)
        self.assertEqual(needs_attention_summary(self.root)['total'], before - 1)
        self.assertEqual(needs_attention_summary(self.host_user)['total'], before - 1)
        self.assertEqual(self.client.post(self.url).status_code, 302)
        ack = ProgressCheckpointAcknowledgement.objects.get(result=self.result)
        self.assertEqual(ack.actor, self.host_user)
        self.assertIsNotNone(ack.acknowledged_at)
        self.assertEqual(AuditEvent.objects.filter(action='checkpoint.acknowledge').count(), 1)
        self.client.logout()
        self.client.force_login(self.root)
        self.assertNotContains(self.client.get(reverse('needs-attention')), 'Below 25% checkpoint')
        self.result.refresh_from_db()
        self.assertEqual(self.result.outcome, 'below')

    def test_bulk_confirmation_and_no_implicit_future_selection(self):
        self.client.force_login(self.host_user)
        page = self.client.get(self.bulk_url)
        self.assertContains(page, 'Confirm Acknowledge All')
        self.assertFalse(ProgressCheckpointAcknowledgement.objects.exists())
        self.assertEqual(self.client.post(self.bulk_url, {'result_ids': [self.result.pk]}).status_code, 400)
        self.checkpoint(threshold_percentage=50)
        process_due_progress_checkpoints(now=self.now)
        later = ProgressCheckpointResult.objects.get(participant=self.reader, checkpoint__position=2)
        self.assertEqual(self.client.post(self.bulk_url, {'confirm': 'yes', 'result_ids': [self.result.pk]}).status_code, 302)
        self.assertFalse(ProgressCheckpointAcknowledgement.objects.filter(result=later).exists())
        self.assertEqual(needs_attention_summary(self.host_user)['challenges'][0]['checkpoint_count'], 1)

    def test_bulk_scoped_and_does_not_touch_pending_reviews(self):
        pending = self.book(self.month, self.reader, 20)
        BookSubmission.objects.filter(pk=pending.pk).update(status='pending')
        self.checkpoint(threshold_percentage=50)
        process_due_progress_checkpoints(now=self.now)
        self.client.force_login(self.root)
        ids = list(visible_checkpoint_results(self.root, self.month).values_list('pk', flat=True))
        review_count = needs_attention_summary(self.root)['challenges'][0]['review_count']
        self.assertGreater(review_count, 0)
        self.client.post(self.bulk_url, {'confirm': 'yes', 'result_ids': ids})
        card = needs_attention_summary(self.root)['challenges'][0]
        self.assertEqual(card['review_count'], review_count)
        self.assertEqual(card['count'], review_count)
        self.assertEqual(card['checkpoint_count'], 0)
        self.assertNotContains(self.client.get(reverse('needs-attention')), 'Acknowledge All')
        pending.refresh_from_db()
        self.assertEqual(pending.status, 'pending')

    def test_permissions_for_direct_requests(self):
        for user in (self.reader_user, self.owner_user, self.floater_user, self.ordinary_user):
            self.client.force_login(user)
            self.assertEqual(self.client.post(self.url).status_code, 404)
            self.assertEqual(self.client.get(self.bulk_url).status_code, 404)
            self.assertEqual(self.client.post(self.bulk_url, {'confirm': 'yes', 'result_ids': [self.result.pk]}).status_code, 404)
        self.assertFalse(ProgressCheckpointAcknowledgement.objects.exists())
        self.client.logout()
        self.assertEqual(self.client.post(self.url).status_code, 302)
        self.client.force_login(self.host_user)
        self.assertEqual(self.client.get(self.url).status_code, 405)
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.host_user)
        self.assertEqual(csrf_client.post(self.url).status_code, 403)
        self.assertEqual(csrf_client.post(self.bulk_url, {'confirm': 'yes'}).status_code, 403)

    def test_restricted_host_and_changed_assignment(self):
        self.month.host_review_access = 'restricted'
        self.month.save()
        MonthEnrollment.objects.create(month=self.month, participant=self.host)
        other_team = Team.objects.create(month=self.month, name='Other')
        host_assignment = TeamAssignment.objects.create(month=self.month, participant=self.host, team=other_team)
        self.client.force_login(self.host_user)
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.bulk_url, {'confirm': 'yes', 'result_ids': [self.result.pk]}).status_code, 404)
        TeamAssignment.objects.filter(pk=host_assignment.pk).update(ended_at=timezone.now())
        TeamAssignment.objects.create(month=self.month, participant=self.host, team=self.team)
        self.assertEqual(self.client.post(self.url).status_code, 302)
        # Shared acknowledgement follows the participant after a team reassignment.
        TeamAssignment.objects.filter(pk=self.assignment.pk).update(ended_at=timezone.now())
        TeamAssignment.objects.create(month=self.month, participant=self.reader, team=other_team)
        self.assertEqual(needs_attention_summary(self.root)['total'], 0)

    def test_isolation_new_checkpoint_and_month(self):
        acknowledge_checkpoints(self.host_user, self.month, result_ids=[self.result.pk])
        self.checkpoint(threshold_percentage=50)
        other = self.challenge('Other month', date(2026, 9, 1), ChallengeMonth.Status.ACTIVE)
        MonthEnrollment.objects.create(month=other, participant=self.reader)
        self.checkpoint(month=other, position=1, target_basis='fixed', fixed_target_pages=100)
        process_due_progress_checkpoints(now=self.now)
        summary = needs_attention_summary(self.root)
        self.assertEqual(summary['total'], 2)
        self.assertEqual(len(summary['challenges']), 2)
        other_result = ProgressCheckpointResult.objects.get(checkpoint__month=other)
        with self.assertRaises(PermissionDenied):
            acknowledge_checkpoints(self.host_user, self.month, result_ids=[other_result.pk])
        self.assertEqual(ProgressCheckpointAcknowledgement.objects.count(), 1)

    def test_achievement_and_every_existing_domain_row_unchanged(self):
        from django.apps import apps
        excluded = {'ProgressCheckpointAcknowledgement', 'AuditEvent'}
        models = [model for model in apps.get_app_config('core').get_models() if model.__name__ not in excluded]
        from .game_rewards import eligible_game_readers
        eligible = set(eligible_game_readers(self.month).values_list('pk', flat=True))
        before = {model: list(model.objects.order_by('pk').values()) for model in models}
        acknowledge_checkpoints(self.host_user, self.month, result_ids=[self.result.pk])
        for model in models:
            self.assertEqual(before[model], list(model.objects.order_by('pk').values()), model.__name__)
        self.result.refresh_from_db()
        self.assertEqual(self.result.outcome, 'below')
        self.assertEqual(self.result.progress_pages, 50)
        self.assertEqual(set(eligible_game_readers(self.month).values_list('pk', flat=True)), eligible)

    def test_zero_count_navigation_preserves_administrator_exception(self):
        acknowledge_checkpoints(self.host_user, self.month, result_ids=[self.result.pk])
        self.client.force_login(self.host_user)
        self.assertNotContains(self.client.get(reverse('needs-attention')), 'class="needs-attention-link"')
        self.client.force_login(self.root)
        self.assertContains(self.client.get(reverse('needs-attention')), 'class="needs-attention-link"')

    def test_inactive_and_historical_challenge_cannot_acknowledge(self):
        self.host_user.is_active = False
        self.host_user.save()
        with self.assertRaises(PermissionDenied):
            acknowledge_checkpoints(self.host_user, self.month, result_ids=[self.result.pk])
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed')
        self.month.refresh_from_db()
        with self.assertRaises(PermissionDenied):
            acknowledge_checkpoints(self.root, self.month, result_ids=[self.result.pk])

    def test_reset_and_reevaluation_creates_new_occurrence(self):
        from .models import ProgressCheckpoint
        acknowledge_checkpoints(self.host_user, self.month, result_ids=[self.result.pk])
        checkpoint = self.result.checkpoint
        old_pk = self.result.pk
        # The existing Tier 3 reset deletes the full evaluation via a queryset.
        checkpoint.results.all().delete()
        self.assertFalse(ProgressCheckpointAcknowledgement.objects.exists())
        self.assertEqual(AuditEvent.objects.filter(action='checkpoint.acknowledge').count(), 1)
        ProgressCheckpoint.objects.filter(pk=checkpoint.pk).update(
            evaluation_state='pending', evaluated_at=None, recovery_hold=False,
        )
        process_due_progress_checkpoints(now=self.now)
        new_result = ProgressCheckpointResult.objects.get(checkpoint=checkpoint, participant=self.reader)
        self.assertNotEqual(new_result.pk, old_pk)
        self.assertEqual(needs_attention_summary(self.host_user)['total'], 1)

    def test_existing_historical_host_notice_exception_is_preserved(self):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed')
        self.month.refresh_from_db()
        ChallengeStaffAssignment.objects.filter(month=self.month, membership=self.host).update(
            host_assignment_notice_seen_at=None,
        )
        self.assertEqual(needs_attention_summary(self.host_user)['challenges'][0]['checkpoint_count'], 1)
        self.client.force_login(self.host_user)
        self.assertEqual(self.client.post(self.url).status_code, 302)
        self.assertEqual(needs_attention_summary(self.host_user)['challenges'][0]['checkpoint_count'], 0)

    def test_met_result_cannot_be_acknowledged(self):
        result = ProgressCheckpointResult.objects.exclude(outcome='below').first()
        self.assertIsNotNone(result)
        with self.assertRaises(PermissionDenied):
            acknowledge_checkpoints(self.root, self.month, result_ids=[result.pk])

    def test_discord_review_counts_unchanged(self):
        from .discord_notifications import group_pending_review_counts
        before = group_pending_review_counts(self.group, include_empty=True)
        acknowledge_checkpoints(self.host_user, self.month, result_ids=[self.result.pk])
        self.assertEqual(group_pending_review_counts(self.group, include_empty=True), before)


class ConcurrentCheckpointAcknowledgementTests(AcknowledgementFixture, TransactionTestCase):
    def test_concurrent_posts_create_one_acknowledgement_and_audit(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        barrier = Barrier(2)

        def post(user_id):
            close_old_connections()
            try:
                user = get_user_model().objects.get(pk=user_id)
                month = ChallengeMonth.objects.get(pk=self.month.pk)
                barrier.wait(timeout=10)
                return acknowledge_checkpoints(user, month, result_ids=[self.result.pk])
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(post, [self.host_user.pk, self.root.pk]))
        self.assertEqual(sum(results), 1)
        self.assertEqual(ProgressCheckpointAcknowledgement.objects.count(), 1)
        self.assertEqual(AuditEvent.objects.filter(action='checkpoint.acknowledge').count(), 1)
        connections.close_all()
        self.assertEqual(ProgressCheckpointAcknowledgement.objects.get().result_id, self.result.pk)
