"""Shared administrative attention state; never changes checkpoint outcomes."""
import json
import sqlite3
from contextlib import contextmanager
from time import monotonic, sleep

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import OperationalError, connection, transaction

from .models import AuditEvent, ChallengeMonth, ChallengeStaffAssignment, ProgressCheckpointAcknowledgement, ProgressCheckpointResult
from .permissions import is_challenge_host, restricted_host_team_ids


def can_acknowledge_checkpoints(user, month):
    if not (user.is_authenticated and user.is_active
            and (user.is_superuser or is_challenge_host(user, month))):
        return False
    # Preserve the existing historical Host-assignment-notice exception in
    # Needs Attention. Administrators do not receive personal Host notices.
    return month.status in (ChallengeMonth.Status.ACTIVE, ChallengeMonth.Status.FINALIZING) or (
        not user.is_superuser and ChallengeStaffAssignment.objects.filter(
            month=month, membership__user=user, membership__is_active=True,
            role=ChallengeStaffAssignment.Role.HOST, ended_at__isnull=True,
            host_assignment_notice_seen_at__isnull=True,
        ).exists()
    )



def visible_checkpoint_results(user, month):
    results = ProgressCheckpointResult.objects.filter(
        checkpoint__month=month, outcome=ProgressCheckpointResult.Outcome.BELOW,
    )
    if not can_acknowledge_checkpoints(user, month):
        return results.none()
    teams = restricted_host_team_ids(user, month)
    if teams is not None:
        results = results.filter(
            participant__team_assignments__month=month,
            participant__team_assignments__ended_at__isnull=True,
            participant__team_assignments__team_id__in=teams,
            participant__month_enrollments__month=month,
            participant__month_enrollments__is_active=True,
        )
    return results.distinct()


# Local to acknowledgement actions; do not change the installation's DB timeout.
CONTENTION_SECONDS = 2.0
CONTENTION_ATTEMPTS = 8
SQLITE_WAIT_SECONDS = 0.25
RETRY_AFTER_SECONDS = 1


class AcknowledgementBusy(Exception):
    """The entire acknowledgement request rolled back; the caller may retry."""


def _retryable_sqlite_lock(error):
    cause = error.__cause__
    code = getattr(cause, 'sqlite_errorcode', None)
    return (connection.vendor == 'sqlite'
            and isinstance(cause, sqlite3.OperationalError)
            and isinstance(code, int)
            and code & 0xff in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED))


@contextmanager
def _sqlite_wait_limit(seconds, *, deadline):
    if connection.vendor != 'sqlite':
        yield
        return
    connection.ensure_connection()
    raw = connection.connection
    original = raw.execute('PRAGMA busy_timeout').fetchone()[0]

    def execute_with_budget(execute, sql, params, many, context):
        # Re-clamp before each statement so later queries cannot restart the
        # wait budget. Django commits through the driver separately below.
        milliseconds = max(0, int(min(seconds, deadline - monotonic()) * 1000))
        raw.execute(f'PRAGMA busy_timeout = {milliseconds}')
        return execute(sql, params, many, context)

    try:
        with connection.execute_wrapper(execute_with_budget):
            yield
    finally:
        # No DB-backed rendering or later request work inherits this local cap.
        raw.execute(f'PRAGMA busy_timeout = {original}')


def _acknowledge_once(user_id, month_id, result_ids, *, deadline):
    # A whole bulk request commits or rolls back together. Authorization is read
    # afresh inside every attempt, after BEGIN IMMEDIATE acquires SQLite's writer.
    with transaction.atomic(durable=True):
        user = get_user_model().objects.filter(pk=user_id, is_active=True).first()
        month = ChallengeMonth.objects.select_related('group').filter(pk=month_id).first()
        if user is None or month is None or not can_acknowledge_checkpoints(user, month):
            raise PermissionDenied
        results = list(visible_checkpoint_results(user, month).filter(pk__in=result_ids)
                       .select_related('checkpoint').order_by('pk'))
        if {result.pk for result in results} != result_ids:
            raise PermissionDenied
        created_count = 0
        for result in results:
            acknowledgement, created = ProgressCheckpointAcknowledgement.objects.get_or_create(
                result=result, defaults={'actor': user},
            )
            if created:
                AuditEvent.objects.create(
                    actor=user, group=month.group,
                    action='checkpoint.acknowledge', object_type='ProgressCheckpointResult',
                    object_id=str(result.pk), summary=json.dumps({
                        'result_id': result.pk, 'checkpoint_id': result.checkpoint_id,
                        'participant_id': result.participant_id, 'month_id': month.pk,
                        'evaluated_at': result.evaluated_at.isoformat(),
                        'acknowledged_at': acknowledgement.acknowledged_at.isoformat(),
                    }),
                )
                created_count += 1
        if connection.vendor == 'sqlite':
            # Driver-level COMMIT does not pass through execute_wrapper().
            milliseconds = max(0, int(min(SQLITE_WAIT_SECONDS, deadline - monotonic()) * 1000))
            connection.connection.execute(f'PRAGMA busy_timeout = {milliseconds}')
    # Do not publish a successful count until the atomic block has exited.
    return created_count


def acknowledge_checkpoints(user, month, *, result_ids):
    """Shared idempotent acknowledgements, with a bounded SQLite contention wait.

    `month` may be a ChallengeMonth or its ID so POST views need no preliminary DB
    reads outside this budget. No unrelated database error is converted to busy.
    """
    deadline = monotonic() + CONTENTION_SECONDS
    month_id = getattr(month, 'pk', month)
    result_ids = set(result_ids)
    for attempt in range(CONTENTION_ATTEMPTS):
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise AcknowledgementBusy
        try:
            with _sqlite_wait_limit(min(SQLITE_WAIT_SECONDS, remaining), deadline=deadline):
                return _acknowledge_once(user.pk, month_id, result_ids, deadline=deadline)
        except OperationalError as error:
            if not _retryable_sqlite_lock(error):
                raise
            # Never retry inside a caller's still-open transaction or savepoint.
            if connection.in_atomic_block:
                raise AcknowledgementBusy from error
            remaining = deadline - monotonic()
            if attempt + 1 == CONTENTION_ATTEMPTS or remaining <= 0:
                raise AcknowledgementBusy from error
            sleep(min(0.02 * (attempt + 1), 0.1, remaining))
    raise AcknowledgementBusy
