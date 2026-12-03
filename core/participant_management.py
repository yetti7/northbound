"""Atomic, signed ordinary roster edits through existing assignment services."""
import hashlib
import json
from django.contrib.auth import get_user_model
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from .models import (ChallengeMonth, Membership, MonthEnrollment, Team, TeamAssignment,
    ChallengeStaffAssignment, BookSubmission, ModifierProvenance, TeamGameCredit, GameRewardApplication)
from .permissions import can_manage_team_assignments
from .participation import assign_participant_to_team, end_team_assignment
from .score_aggregation import challenge_score_totals, challenge_team_totals, challenge_team_attribution

SALT='northbound.participant-management.v1'


def _rows(query):
    return list(query.order_by('pk').values())


def _state(month):
    members=Membership.objects.filter(group_id=month.group_id)
    data={'month':_rows(ChallengeMonth.objects.filter(pk=month.pk)),
        'members':_rows(members),
        'users':list(get_user_model().objects.filter(pk__in=members.values('user_id')).order_by('pk').values('pk','is_active','is_superuser')),
        'teams':_rows(Team.objects.filter(month=month)),
        'enrollments':_rows(MonthEnrollment.objects.filter(month=month)),
        'assignments':_rows(TeamAssignment.objects.filter(month=month)),
        'staff':_rows(ChallengeStaffAssignment.objects.filter(month=month)),
        'books':list(BookSubmission.objects.filter(month=month).order_by('pk').values('pk','participant_id','status','approved_pages','is_removed')),
        'credit':_rows(ModifierProvenance.objects.filter(month=month)),
        'team_credit':_rows(TeamGameCredit.objects.filter(team__month=month)),
        'game_applications':_rows(GameRewardApplication.objects.filter(game__month=month))}
    return hashlib.sha256(json.dumps(data,sort_keys=True,default=str).encode()).hexdigest()


def snapshot(month,actor):
    return signing.dumps({'month':month.pk,'actor':actor.pk,'state':_state(month)},salt=SALT)


def _check_snapshot(token,month,actor):
    try:value=signing.loads(token,salt=SALT,max_age=7200)
    except (signing.BadSignature,TypeError):raise ValidationError('This roster has expired. Reload before saving.') from None
    if value!={'month':month.pk,'actor':actor.pk,'state':_state(month)}:
        raise ValidationError('The roster or scoring changed. Reload before saving; your changes have not been applied.')


def _prepare(month,actor,changes):
    if not isinstance(changes,list) or not changes:raise ValidationError('Choose at least one Team change.')
    if len(changes)>MonthEnrollment.objects.filter(month=month).count():raise ValidationError('Invalid participant changes.')
    seen=set();result=[]
    for change in changes:
        if not isinstance(change,dict) or set(change)!={'enrollment','team'}:raise ValidationError('Invalid participant change.')
        enrollment_id=change['enrollment'];team_id=change['team']
        if type(enrollment_id) is not int or enrollment_id in seen or (team_id is not None and type(team_id) is not int):
            raise ValidationError('Each Reader must have one valid Team selection.')
        seen.add(enrollment_id)
        enrollment=MonthEnrollment.objects.select_for_update().select_related('participant__user').filter(pk=enrollment_id,month=month,is_active=True).first()
        if not enrollment:raise ValidationError('A Reader is no longer active in this Challenge.')
        if not can_manage_team_assignments(actor,month,enrollment.participant):raise PermissionDenied('This Team change is outside your authority.')
        if team_id is not None and (not enrollment.participant.is_active or enrollment.participant.user.is_superuser or month.staff_assignments.filter(membership=enrollment.participant,role='floater',ended_at__isnull=True).exists()):
            raise ValidationError('This Reader is not eligible for Team assignment.')
        team=Team.objects.select_for_update().filter(pk=team_id,month=month,is_archived=False).first() if team_id is not None else None
        if team_id is not None and team is None:raise ValidationError('Choose an available Team in this Challenge.')
        current=TeamAssignment.objects.select_for_update().filter(month=month,participant=enrollment.participant,ended_at__isnull=True).first()
        if (current.team_id if current else None)==team_id:raise ValidationError('A selected Team is already current. Reload before saving.')
        result.append((enrollment,team,current))
    return sorted(result,key=lambda row:row[0].pk)


def _operate(month,actor,prepared):
    teams=list(month.teams.order_by('pk'));ids=[team.pk for team in teams];names={team.pk:team.name for team in teams}
    before=challenge_team_totals(month=month,team_ids=ids)
    attribution=challenge_team_attribution(month=month,team_ids=ids)
    scores=challenge_score_totals(month=month,participant_ids=[e.participant_id for e,_,_ in prepared])
    leaders=set(month.staff_assignments.filter(role='team_leader',ended_at__isnull=True).values_list('pk',flat=True))
    for enrollment,team,current in prepared:
        if team:assign_participant_to_team(month=month,participant=enrollment.participant,team=team,actor=actor)
        elif current:end_team_assignment(assignment=current,actor=actor,reason='staff left the Reader unassigned',ordinary_staff_change=True)
    after=challenge_team_totals(month=month,team_ids=ids)
    new_attribution=challenge_team_attribution(month=month,team_ids=ids)
    ended=leaders-set(month.staff_assignments.filter(role='team_leader',ended_at__isnull=True).values_list('pk',flat=True))
    ended_readers=set(month.staff_assignments.filter(pk__in=ended).values_list('membership_id',flat=True))
    changed=[];affected=set()
    for enrollment,team,current in prepared:
        old_team=attribution.get(enrollment.participant_id);new_team=new_attribution.get(enrollment.participant_id)
        points=scores[enrollment.participant_id]['total_pages']
        moves_credit=bool(points and old_team!=new_team)
        if old_team is not None:affected.add(old_team)
        if new_team is not None:affected.add(new_team)
        changed.append({'enrollment':enrollment.pk,'reader':enrollment.participant.user.public_name,
            'from':names.get(current.team_id) if current else 'Unassigned','to':team.name if team else 'Unassigned',
            'credit_moves':moves_credit,'points':points if moves_credit else 0,
            'ends_leadership':enrollment.participant_id in ended_readers})
    return {'changes':changed,'teams':[{'id':pk,'name':names[pk],'before':before[pk],'after':after[pk]} for pk in sorted(affected)],
        'ended_leaders':sorted(ended),'requires_confirmation':any(row['credit_moves'] for row in changed) or before!=after or bool(ended)}


@transaction.atomic
def save_changes(*,month_id,actor,token,changes,confirmation=None):
    month=ChallengeMonth.objects.select_for_update().get(pk=month_id)
    actor=get_user_model().objects.get(pk=actor.pk)
    if not can_manage_team_assignments(actor,month):raise PermissionDenied('Team assignments are not available for your role or this Challenge stage.')
    _check_snapshot(token,month,actor)
    prepared=_prepare(month,actor,changes)
    # Use the real operation inside a rollback savepoint to calculate attribution.
    with transaction.atomic():
        impact=_operate(month,actor,prepared)
        transaction.set_rollback(True)
    if confirmation:
        try:expected=signing.loads(confirmation,salt=SALT+'.impact',max_age=600)
        except (signing.BadSignature,TypeError):raise ValidationError('This confirmation has expired. Save changes again.') from None
        if expected!={'actor':actor.pk,'month':month.pk,'snapshot':token,'changes':changes,'impact':impact}:
            raise ValidationError('The changes or scoring impact changed. Save changes again.')
    elif impact['requires_confirmation']:
        return {'saved':False,'impact':impact,'confirmation':signing.dumps({'actor':actor.pk,'month':month.pk,'snapshot':token,'changes':changes,'impact':impact},salt=SALT+'.impact')}
    # The rollback simulation changed Python model instances; reload locked inputs.
    applied=_operate(month,actor,_prepare(month,actor,changes))
    if applied!=impact:raise ValidationError('The scoring impact changed. No changes were saved.')
    return {'saved':True,'impact':applied}
