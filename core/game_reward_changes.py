"""Ordinary, scoped award corrections over frozen earning receipts."""
import hashlib,json
from uuid import uuid4
from django import forms
from django.core import signing
from django.core.exceptions import ValidationError
from django.db import transaction
from django.contrib.auth import get_user_model
from django.utils import timezone
from .models import (ChallengeMonth,Game,GameRewardApplication,GameRewardRecipient,TeamGameCredit,ModifierProvenance,AuditEvent)
from .permissions import staff_correction_window

SALT='northbound.game-award-change.v1'


def load(application):
    game_id=GameRewardApplication.objects.values_list('game_id',flat=True).get(pk=application.pk)
    month_id=Game.objects.values_list('month_id',flat=True).get(pk=game_id)
    ChallengeMonth.objects.select_for_update().get(pk=month_id)
    Game.objects.select_for_update().get(pk=game_id)
    return GameRewardApplication.objects.select_for_update().select_related('game__month__group','target_team','target_participant').get(pk=application.pk)


def authorize(app,actor):
    from .game_rewards import _validate_operator,visible_game_reward_applications
    _validate_operator(actor,app.game.month)
    if not staff_correction_window(actor,app.game.month):raise ValidationError('This Challenge is outside your correction authority.')
    if not visible_game_reward_applications(actor,app.game).filter(pk=app.pk).exists():raise ValidationError('This award is outside your Host Team scope.')


def receipt(app):
    recipients=list(GameRewardRecipient.objects.select_for_update().filter(application=app).select_related('participant','provenance'))
    if app.target_type=='team_direct':
        credit=TeamGameCredit.objects.select_for_update().filter(application=app).first()
        if credit is None or recipients:raise ValidationError('The Team credit receipt is missing or inconsistent; repair is required.')
        credit.full_clean()
        return [],{'team':credit.effective_date}
    if TeamGameCredit.objects.filter(application=app).exists() or not recipients:raise ValidationError('The award earning receipts are inconsistent; repair is required.')
    dates={}
    for row in recipients:
        if not row.provenance_id:raise ValidationError('An original Reader receipt is missing; repair is required.')
        row.full_clean();source=row.provenance
        if source.is_active==app.is_voided or bool(source.voided_at)!=app.is_voided:
            raise ValidationError('The award and its Reader credit disagree; repair is required.')
        dates[row.participant_id]=source.effective_date
    return recipients,dates


def assert_restore(app):
    cursor=app
    while cursor.replaces_id:
        cursor=GameRewardApplication.objects.get(pk=cursor.replaces_id)
        if not cursor.is_voided:raise ValidationError('An earlier version of this award is active. Remove it before restoring this correction.')
    cursor=app
    while True:
        child=GameRewardApplication.objects.filter(replaces=cursor).first()
        if child is None:break
        if not child.is_voided:raise ValidationError('A correction of this award is active. Remove it before restoring this version.')
        cursor=child


def transition_locked(app,actor,operation,note=''):
    if not isinstance(note,str) or len(note)>2000:raise ValidationError('Enter a note of up to 2000 characters.')
    if operation not in {'void','restore'}:raise ValidationError('Choose Remove or Restore.')
    rows,_=receipt(app)
    if operation=='void' and app.is_voided:raise ValidationError('This award is already removed.')
    if operation=='restore' and not app.is_voided:raise ValidationError('This award is already active.')
    if operation=='restore':assert_restore(app)
    before={'is_voided':app.is_voided,'void_reason':app.void_reason,'voided_at':str(app.voided_at),'voided_by_id':app.voided_by_id}
    now=timezone.now();removed=operation=='void';reason=note.strip() or 'Removed through Game management.'
    app.is_voided=removed;app.voided_by=actor if removed else None;app.voided_at=now if removed else None;app.void_reason=reason if removed else ''
    app.full_clean();app.save(update_fields=['is_voided','voided_by','voided_at','void_reason'])
    ModifierProvenance.objects.filter(pk__in=[row.provenance_id for row in rows]).update(
        is_active=not removed,voided_by=actor if removed else None,voided_at=now if removed else None,void_reason=reason if removed else '')
    AuditEvent.objects.create(actor=actor,group=app.game.month.group,action='game.reward_voided' if removed else 'game.reward_restored',
        object_type='GameRewardApplication',object_id=str(app.pk),summary=json.dumps({'before':before,'operation':operation,'note':note,
            'amount':app.amount,'target_type':app.target_type,'target':app.target_label},sort_keys=True))
    return app


@transaction.atomic
def transition_award(*,application,actor,operation,note=''):
    app=load(application);actor=get_user_model().objects.get(pk=actor.pk);authorize(app,actor)
    return transition_locked(app,actor,operation,note)


def state(app):
    scope={'application__game_id':app.game_id}
    return hashlib.sha256(json.dumps({'applications':list(GameRewardApplication.objects.filter(game_id=app.game_id).order_by('pk').values()),
        'team_credits':list(TeamGameCredit.objects.filter(**scope).order_by('pk').values()),
        'recipients':list(GameRewardRecipient.objects.filter(**scope).order_by('pk').values()),
        'provenance':list(ModifierProvenance.objects.filter(game_reward_recipient__application__game_id=app.game_id).order_by('pk').values()),
        'lifecycle':ChallengeMonth.objects.values_list('status',flat=True).get(pk=app.game.month_id),'game':list(Game.objects.filter(pk=app.game_id).values())},sort_keys=True,default=str).encode()).hexdigest()


def version(app,actor):return signing.dumps({'app':app.pk,'actor':actor.pk,'state':state(app)},salt=SALT)


def validate_version(token,app,actor):
    try:expected=signing.loads(token,salt=SALT,max_age=1800)
    except (signing.BadSignature,TypeError):raise ValidationError('Reload this award before changing it.') from None
    if expected!={'app':app.pk,'actor':actor.pk,'state':state(app)}:raise ValidationError('This award changed. Reload before confirming.')


def correct_locked(app,actor,amount,note,key,*,from_voided=False):
    from .game_rewards import _create_award
    if not isinstance(note,str) or len(note)>2000:raise ValidationError('Enter a note of up to 2000 characters.')
    if app.is_voided!=from_voided:raise ValidationError('Correct an active award, or use its existing replacement.')
    if GameRewardApplication.objects.filter(replaces=app).exists():raise ValidationError('This award already has a correction. Open that correction instead.')
    if type(amount) is not int or amount<1 or amount>app.advertised_bonus_pages_snapshot:
        raise ValidationError('Use a positive amount within the original Game maximum.')
    if not from_voided and amount==app.amount:raise ValidationError('Choose a different amount.')
    rows,dates=receipt(app)
    if not from_voided:transition_locked(app,actor,'void',note)
    replacement,created=_create_award(game=app.game,actor=actor,target_type=app.target_type,
        target_participant=app.target_participant,target_team=app.target_team,amount=amount,
        reason=note.strip() or 'Correction to Game reward '+str(app.pk)+'.',idempotency_key=key,
        recipients=[row.participant for row in rows],target_label=app.target_label,original=app,effective_dates=dates)
    if not created:raise ValidationError('This correction request is already in use.')
    AuditEvent.objects.create(actor=actor,group=app.game.month.group,action='game.reward_corrected',
        object_type='GameRewardApplication',object_id=str(app.pk),summary=json.dumps({'replacement':replacement.pk,'old_amount':app.amount,'new_amount':amount,'note':note}))
    return replacement


def impact(app,operation,amount):
    count=1 if app.target_type=='team_direct' else app.recipients.count()
    before=0 if app.is_voided else app.amount*count
    after=0 if operation=='void' else (amount if operation=='correct' else app.amount)*count
    return {'before':before,'after':after,'change':after-before,'unit':'Team points' if app.target_type=='team_direct' else 'Reader points','count':count}


@transaction.atomic
def preview_change(*,application,actor,operation,amount=None,note='',key=None,identity=None):
    app=load(application);actor=get_user_model().objects.get(pk=actor.pk);authorize(app,actor)
    validate_version(identity,app,actor)
    if operation not in {'correct','void','restore'}:raise ValidationError('Choose a supported award change.')
    before=state(app);result=impact(app,operation,amount)
    with transaction.atomic():
        if operation=='correct':correct_locked(app,actor,amount,note,key)
        else:transition_locked(app,actor,operation,note)
        transaction.set_rollback(True)
    token=signing.dumps({'app':app.pk,'actor':actor.pk,'state':before,'operation':operation,'amount':amount,'note':note if operation=='correct' else None,'key':str(key),'impact':result},salt=SALT+'.preview')
    return result,token


@transaction.atomic
def apply_change(*,application,actor,operation,amount=None,note='',key=None,identity=None,token=None):
    app=load(application);actor=get_user_model().objects.get(pk=actor.pk);authorize(app,actor);validate_version(identity,app,actor)
    try:expected=signing.loads(token,salt=SALT+'.preview',max_age=600)
    except (signing.BadSignature,TypeError):raise ValidationError('Preview the impact before confirming.') from None
    if expected!={'app':app.pk,'actor':actor.pk,'state':state(app),'operation':operation,'amount':amount,'note':note if operation=='correct' else None,'key':str(key),'impact':impact(app,operation,amount)}:
        raise ValidationError('The correction or its impact changed. Preview again.')
    return correct_locked(app,actor,amount,note,key) if operation=='correct' else transition_locked(app,actor,operation,note)


class AwardChangeForm(forms.Form):
    identity=forms.CharField(widget=forms.HiddenInput)
    key=forms.UUIDField(widget=forms.HiddenInput)
    amount=forms.IntegerField(min_value=1,required=False,label='Corrected points')
    note=forms.CharField(required=False,max_length=2000,label='Note (optional)',widget=forms.Textarea(attrs={'rows':2}))
    token=forms.CharField(required=False,widget=forms.HiddenInput)
    def __init__(self,*args,operation,**kwargs):
        super().__init__(*args,**kwargs)
        if operation!='correct':self.fields.pop('amount')
        else:self.fields['amount'].required=True
