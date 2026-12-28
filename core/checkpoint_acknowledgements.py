"""Shared administrative attention state; never changes checkpoint outcomes."""
import json

from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction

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


def acknowledge_checkpoints(user, month, *, result_ids):
    """Recheck current authorization; unique result links make repeats idempotent.

    Candidate IDs are fixed by the rendered confirmation page for bulk actions.
    Audit and acknowledgement are committed together, once per result.
    """
    if not can_acknowledge_checkpoints(user, month):
        raise PermissionDenied
    results = list(visible_checkpoint_results(user, month).filter(pk__in=result_ids)
                   .select_related('checkpoint'))
    if {result.pk for result in results} != set(result_ids):
        raise PermissionDenied
    created_count = 0
    for result in results:
        try:
            # Insert first: SQLite serializes writers without a read-to-write
            # upgrade race; the one-to-one constraint arbitrates concurrent posts.
            with transaction.atomic():
                acknowledgement = ProgressCheckpointAcknowledgement.objects.create(
                    result=result, actor=user,
                )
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
        except IntegrityError:
            if not ProgressCheckpointAcknowledgement.objects.filter(result=result).exists():
                raise
    return created_count
