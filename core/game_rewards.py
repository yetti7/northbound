from django.contrib.auth import get_user_model
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError
from django.db import IntegrityError, models, transaction
from django.utils import timezone

from .models import (
    AuditEvent,
    ChallengeMonth,
    ChallengeStaffAssignment,
    Game,
    GameRewardApplication,
    GameRewardRecipient,
    Membership,
    ModifierProvenance,
    MonthEnrollment,
    TeamAssignment,
    TeamGameCredit,
    Team,
)
from .permissions import can_operate_challenge, challenge_history_locked, restricted_host_team_ids, host_scope_allows_reader


APPLY_LIFECYCLE_STATES = {
    ChallengeMonth.Status.ACTIVE,
    ChallengeMonth.Status.FINALIZING,
}


def _validate_operator(actor, month):
    if not actor.is_active or not can_operate_challenge(actor, month):
        raise ValidationError("Only a current Host or Platform Owner may operate Challenge Games.")


def game_reward_application_unavailable_reason(game):
    if game.month.status not in APPLY_LIFECYCLE_STATES:
        return "Game rewards may be applied only while the Challenge is Active or Finalizing."
    if not game.month.games_enabled:
        return "Games are not enabled for this Challenge."
    if not game.is_active:
        return "Rewards cannot be applied from a retired Game."
    return ""


def _validate_apply_state(game):
    reason = game_reward_application_unavailable_reason(game)
    if reason:
        raise ValidationError(reason)


def eligible_game_readers(month, *, lock=False):
    """Current scoring participants, excluding only this Challenge's active Floaters."""
    enrollments = MonthEnrollment.objects.filter(
        month=month, is_active=True, awaiting_scoring_team=False,
        participant__is_active=True, participant__user__is_superuser=False,
    )
    if lock:
        enrollments = enrollments.select_for_update()
    participant_ids = list(enrollments.values_list("participant_id", flat=True))
    floaters = ChallengeStaffAssignment.objects.filter(
        month=month, role=ChallengeStaffAssignment.Role.FLOATER, ended_at__isnull=True,
    ).values("membership_id")
    participants = Membership.objects.filter(
        pk__in=participant_ids, group=month.group, is_active=True, user__is_superuser=False,
    ).exclude(pk__in=floaters)
    return participants.select_for_update() if lock else participants


def _eligible_readers(month):
    return eligible_game_readers(month, lock=True)


def _validate_target_scope(actor, month, target_type, target_participant, target_team):
    teams = restricted_host_team_ids(actor, month)
    if teams is None:
        return
    if target_type in {GameRewardApplication.TargetType.TEAM,GameRewardApplication.TargetType.TEAM_DIRECT} and target_team and target_team.pk in teams:
        return
    if (target_type == GameRewardApplication.TargetType.READER and target_participant
            and host_scope_allows_reader(actor, month, target_participant.pk)):
        return
    raise ValidationError("Game reward target is outside your Host team authority.")


def visible_game_reward_applications(actor, game):
    applications = game.reward_applications.all()
    teams = restricted_host_team_ids(actor, game.month)
    if teams is None:
        return applications
    in_scope = TeamAssignment.objects.filter(
        month=game.month, team_id__in=teams, ended_at__isnull=True,
        participant__month_enrollments__month=game.month,
        participant__month_enrollments__is_active=True,
    ).values("participant_id")
    outside = GameRewardRecipient.objects.filter(application__game=game).exclude(participant_id__in=in_scope)
    return applications.exclude(
        pk__in=outside.values("application_id"),
    ).exclude(target_type=GameRewardApplication.TargetType.CHALLENGE).filter(
        models.Q(target_type=GameRewardApplication.TargetType.READER, target_participant_id__in=in_scope)
        | models.Q(target_type__in=[GameRewardApplication.TargetType.TEAM,GameRewardApplication.TargetType.TEAM_DIRECT], target_team_id__in=teams)
    )


def _resolve_recipients(*, month, target_type, target_participant, target_team):
    if target_type==GameRewardApplication.TargetType.TEAM_DIRECT:
        if target_team is None or target_participant is not None:
            raise ValidationError('Select only a Team for a direct Team award.')
        team=Team.objects.select_for_update().filter(pk=target_team.pk,month=month,is_archived=False).first()
        if not team:raise ValidationError('Select a non-Archived Team in this Challenge.')
        return [],team.name
    if target_type==GameRewardApplication.TargetType.TEAM and (not target_team or not Team.objects.select_for_update().filter(pk=target_team.pk,month=month,is_archived=False).first()):
        raise ValidationError('Select a non-Archived Team in this Challenge.')
    eligible = _eligible_readers(month)
    if target_type == GameRewardApplication.TargetType.READER:
        if target_participant is None or target_team is not None:
            raise ValidationError("Reader rewards require exactly one Reader target.")
        if target_participant.group_id != month.group_id:
            raise ValidationError("The target Reader does not belong to the Game's Group.")
        recipients = list(eligible.filter(pk=target_participant.pk).order_by("pk"))
        target_label = target_participant.user.username
    elif target_type == GameRewardApplication.TargetType.TEAM:
        if target_team is None or target_participant is not None:
            raise ValidationError("Team rewards require exactly one Team target.")
        if target_team.month_id != month.pk:
            raise ValidationError("The target Team does not belong to the Game's Challenge.")
        assignment_participant_ids = list(
            TeamAssignment.objects.select_for_update().filter(
                month=month,
                team=target_team,
                ended_at__isnull=True,
            ).values_list("participant_id", flat=True)
        )
        recipients = list(eligible.filter(pk__in=assignment_participant_ids).distinct().order_by("pk"))
        target_label = target_team.name
    elif target_type == GameRewardApplication.TargetType.CHALLENGE:
        if target_participant is not None or target_team is not None:
            raise ValidationError("Challenge-wide rewards cannot store a Reader or Team target.")
        recipients = list(eligible.distinct().order_by("pk"))
        target_label = month.name
    else:
        raise ValidationError("Select a valid Game reward target type.")
    if not recipients:
        raise ValidationError("The selected target has no eligible Readers.")
    return recipients, target_label


@transaction.atomic
def preview_game_reward(*, game, actor, target_type, target_participant=None, target_team=None):
    """Resolve a read-only recipient preview through the application rules."""
    actor=get_user_model().objects.get(pk=actor.pk)
    game = Game.objects.select_for_update().select_related("month__group").get(pk=game.pk)
    _validate_operator(actor, game.month)
    _validate_apply_state(game)
    _validate_target_scope(actor, game.month, target_type, target_participant, target_team)
    return _resolve_recipients(
        month=game.month,
        target_type=target_type,
        target_participant=target_participant,
        target_team=target_team,
    )


def _payload_matches(application, *, game, target_type, target_participant, target_team, amount, reason, replaces=None):
    return (
        application.replaces_id == (replaces.pk if replaces else None)
        and application.game_id == game.pk
        and application.target_type == target_type
        and application.target_participant_id == (target_participant.pk if target_participant else None)
        and application.target_team_id == (target_team.pk if target_team else None)
        and application.amount == amount
        and application.reason == reason
    )


def _reuse_or_reject(application, **payload):
    if not _payload_matches(application, **payload):
        raise ValidationError("This idempotency key is already associated with a different Game reward payload.")
    return application, False


@transaction.atomic
def apply_game_reward(
    *,
    game,
    actor,
    target_type,
    amount,
    reason,
    idempotency_key,
    target_participant=None,
    target_team=None,
):
    """Apply and freeze one manual Game reward without updating score aggregates."""
    actor=get_user_model().objects.get(pk=actor.pk)
    reason = (reason or "").strip()
    month_id=Game.objects.values_list('month_id',flat=True).get(pk=game.pk)
    ChallengeMonth.objects.select_for_update().get(pk=month_id)
    game = Game.objects.select_for_update().select_related("month__group").get(pk=game.pk)
    _validate_operator(actor, game.month)
    _validate_apply_state(game)
    _validate_target_scope(actor, game.month, target_type, target_participant, target_team)

    payload = {
        "game": game,
        "target_type": target_type,
        "target_participant": target_participant,
        "target_team": target_team,
        "amount": amount,
        "reason": reason,
    }
    existing = GameRewardApplication.objects.select_for_update().filter(
        idempotency_key=idempotency_key
    ).first()
    if existing:
        if not visible_game_reward_applications(actor, game).filter(pk=existing.pk).exists():
            raise ValidationError("Game reward is outside your Host team authority.")
        return _reuse_or_reject(existing, **payload)

    recipients, target_label = _resolve_recipients(
        month=game.month,
        target_type=target_type,
        target_participant=target_participant,
        target_team=target_team,
    )
    return _create_award(game=game,actor=actor,target_type=target_type,target_participant=target_participant,
        target_team=target_team,amount=amount,reason=reason,idempotency_key=idempotency_key,
        recipients=recipients,target_label=target_label)


def _create_award(*,game,actor,target_type,target_participant,target_team,amount,reason,idempotency_key,
        recipients,target_label,original=None,effective_dates=None):
    applied_at = timezone.now()
    application = GameRewardApplication(
        game=game,
        amount=amount,
        target_type=target_type,
        target_participant=target_participant,
        target_team=target_team,
        target_label=target_label,
        game_name_snapshot=original.game_name_snapshot if original else game.name,
        replaces=original,
        advertised_bonus_pages_snapshot=original.advertised_bonus_pages_snapshot if original else game.advertised_bonus_pages,
        reason=reason,
        applied_by=actor,
        applied_at=applied_at,
        idempotency_key=idempotency_key,
    )
    application.full_clean(validate_unique=False)
    try:
        with transaction.atomic():
            application.save(force_insert=True)
    except IntegrityError:
        concurrent = GameRewardApplication.objects.select_for_update().filter(idempotency_key=idempotency_key).first()
        if concurrent is None:raise ValidationError("Another correction already claimed this award. Reload before continuing.")
        return _reuse_or_reject(concurrent, game=game,target_type=target_type,target_participant=target_participant,
            target_team=target_team,amount=amount,reason=reason,replaces=original)

    effective_date = timezone.localtime(applied_at, ZoneInfo(game.month.group.timezone)).date()
    if target_type==GameRewardApplication.TargetType.TEAM_DIRECT:
        TeamGameCredit.objects.create(application=application,team=target_team,amount=amount,
            effective_date=effective_dates['team'] if effective_dates else effective_date)
    for participant in recipients:
        recipient = GameRewardRecipient.objects.create(application=application, participant=participant)
        provenance = ModifierProvenance.objects.create(
            month=game.month,
            participant=participant,
            submission=None,
            source_type=ModifierProvenance.SourceType.GAME_REWARD,
            source_reference=f"game_reward_recipient:{recipient.pk}",
            source_label=application.game_name_snapshot,
            source_context=f"{application.target_label}: {application.reason}",
            amount=application.amount,
            effective_date=effective_dates[participant.pk] if effective_dates else effective_date,
            applied_by=application.applied_by,
            applied_at=application.applied_at,
            is_active=True,
        )
        recipient.provenance = provenance
        recipient.full_clean()
        recipient.save(update_fields=["provenance"])

    AuditEvent.objects.create(
        actor=actor,
        group=game.month.group,
        action="game.reward_applied",
        object_type="GameRewardApplication",
        object_id=str(application.pk),
        summary=(
            f"Applied {application.amount} pages from {application.game_name_snapshot} "
            f"to {application.target_label} ({len(recipients)} recipient(s))."
        ),
    )
    return application, True


@transaction.atomic
def void_game_reward(*,application,actor,reason):
    from .game_reward_changes import transition_award
    return transition_award(application=application,actor=actor,operation='void',note=reason)
