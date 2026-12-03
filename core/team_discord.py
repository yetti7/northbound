"""Team-scoped preferences and connectivity tests. No report dispatch in H3A."""
import hashlib,json,uuid
from datetime import timedelta
from django import forms
from django.contrib.auth import get_user_model
from django.core import signing
from django.core.exceptions import PermissionDenied,ValidationError
from django.db import transaction,IntegrityError
from django.utils import timezone
from django.views.decorators.debug import sensitive_variables
from .models import Team,TeamDiscordNotification,TeamDiscordDelivery,ReadingGroup,AuditEvent
from .permissions import can_view_challenge,membership_for,challenge_review_scope
from .discord_notifications import DiscordNotificationForm,validate_webhook,send_webhook
from .discord_scheduling import ReportScheduleForm,WEEKDAYS,next_run
from .discord_policy import delivery_policy
from .integrations.secrets import encrypt_token,decrypt_token,TokenDecryptionError
from .reader_rumble import LIMITS

SALT='northbound.team-discord.v1'
FIELDS=('enabled','frequency','slots','include_base','include_bonus','include_zero','delete_previous')


def can_configure_team_discord(actor,team):
    if not actor.is_authenticated or not actor.is_active:return False
    if actor.is_superuser:return True
    if not team.month.group.is_active or not can_view_challenge(actor,team.month):return False
    member=membership_for(actor,team.month.group)
    if member is None:return False
    scope=challenge_review_scope(actor,team.month)
    return bool(scope and (scope[0]=='challenge' or team.pk in scope[1]))


def load(team_id,actor,*,lock=False):
    team=Team.objects.select_related('month__group').get(pk=team_id)
    if lock:team=Team.objects.select_for_update().select_related('month__group').get(pk=team_id)
    actor=get_user_model().objects.get(pk=actor.pk)
    if not can_configure_team_discord(actor,team):raise PermissionDenied('Team notification configuration is outside your scope.')
    return team,actor


def config_state(team):
    return hashlib.sha256(json.dumps({'settings':list(TeamDiscordNotification.objects.filter(team=team).values()),
        'team':team.pk,'month':team.month_id,'timezone':ReadingGroup.objects.values_list('timezone',flat=True).get(pk=team.month.group_id)},sort_keys=True,default=str).encode()).hexdigest()


def version(team,actor):return signing.dumps({'team':team.pk,'actor':actor.pk,'state':config_state(team)},salt=SALT)


def check_version(value,team,actor):
    try:expected=signing.loads(value,salt=SALT,max_age=1800)
    except (signing.BadSignature,TypeError):raise ValidationError('Reload Team notification settings before saving.') from None
    if expected!={'team':team.pk,'actor':actor.pk,'state':config_state(team)}:raise ValidationError('Team notification settings changed. Reload before saving.')


class TeamNotificationForm(DiscordNotificationForm):
    version=forms.CharField(widget=forms.HiddenInput)
    frequency=forms.ChoiceField(choices=TeamDiscordNotification._meta.get_field('frequency').choices,label='Posting schedule')
    times=forms.CharField(required=False,max_length=1024,label='Local posting times',help_text='24-hour HH:MM, separated by commas. Daily/Weekly use one time.')
    weekdays=forms.MultipleChoiceField(required=False,choices=WEEKDAYS,widget=forms.CheckboxSelectMultiple,label='Posting days')
    slots=forms.TypedChoiceField(choices=[(n,str(n)) for n in LIMITS],coerce=int,label='Reader Rumble slots')
    include_base=forms.BooleanField(required=False,label='Include Base scoring')
    include_bonus=forms.BooleanField(required=False,label='Include Bonus scoring')
    include_zero=forms.BooleanField(required=False,label='Include zero-score Readers')
    delete_previous=forms.BooleanField(required=False,label='Delete previous Team report after replacement succeeds')

    def __init__(self,*args,team,config=None,actor=None,**kwargs):
        self.team=team
        config=config or TeamDiscordNotification(team=team)
        initial={key:getattr(config,key) for key in FIELDS}
        initial.update(times=', '.join(config.times),weekdays=[str(x) for x in config.weekdays])
        if actor:initial['version']=version(team,actor)
        kwargs['initial']=initial
        super().__init__(*args,**kwargs)
        self.fields.pop('cleanup_mode')
        self.fields['enabled'].label='Enable Team notifications'
        self.order_fields(['version','enabled','webhook_url','remove_webhook','frequency','times','weekdays','slots','include_base','include_bonus','include_zero','delete_previous'])

    @sensitive_variables()
    def clean(self):
        data=super().clean()
        if not data.get('include_base') and not data.get('include_bonus'):raise ValidationError('Include Base scoring, Bonus scoring, or both.')
        schedule=ReportScheduleForm({'scheduled_enabled':data.get('frequency')!='disabled',
            'frequency':data.get('frequency'),'times':data.get('times',''),'weekdays':data.get('weekdays',[])},
            group=self.team.month.group,destination='community')
        if not schedule.is_valid():
            for field,errors in schedule.errors.items():
                for error in errors:self.add_error(field if field in self.fields else None,error)
        else:
            data['times']=schedule.cleaned_data['times'];data['weekdays']=schedule.cleaned_data['weekdays']
            data['frequency']=schedule.cleaned_data['frequency']
        return data


@sensitive_variables()
@transaction.atomic
def save_configuration(*,team_id,actor,data):
    team,actor=load(team_id,actor,lock=True)
    if set(data)-set(TeamNotificationForm.base_fields)-{'csrfmiddlewaretoken','action'}:raise ValidationError('Use only Team notification form fields.')
    check_version(data.get('version'),team,actor)
    config=TeamDiscordNotification.objects.select_for_update().filter(team=team).first()
    form=TeamNotificationForm(data,team=team,config=config,actor=actor)
    if not form.is_valid():raise ValidationError([str(error) for errors in form.errors.values() for error in errors])
    values=form.cleaned_data;config=config or TeamDiscordNotification(team=team)
    changed_webhook=bool(values['webhook_url'] or values['remove_webhook'])
    if values['remove_webhook']:config.encrypted_webhook='';values['enabled']=False
    elif values['webhook_url']:config.encrypted_webhook=encrypt_token(values['webhook_url'])
    if values['enabled'] and not config.encrypted_webhook:raise ValidationError('Save a webhook before enabling Team notifications.')
    for key in FIELDS+('times','weekdays'):setattr(config,key,values[key])
    config.timezone_name=team.month.group.timezone
    # Validate a supported future slot only; do not enqueue or activate a worker.
    next_run(config,timezone.now(),zone_name=config.timezone_name)
    config.revision+=1;config.configured_by=actor;config.full_clean();config.save()
    AuditEvent.objects.create(actor=actor,group=team.month.group,action='team.discord_configured',object_type='Team',object_id=str(team.pk),
        summary=json.dumps({**{key:getattr(config,key) for key in FIELDS},'times':config.times,'weekdays':config.weekdays,
            'webhook_changed':changed_webhook,'webhook_configured':bool(config.encrypted_webhook),'revision':config.revision},sort_keys=True))
    return config


def fingerprint(config):return hashlib.sha256((config.encrypted_webhook if config else '').encode()).hexdigest()


def test_token(team,actor):
    config=TeamDiscordNotification.objects.filter(team=team).first()
    return signing.dumps({'team':team.pk,'actor':actor.pk,'revision':config.revision if config else None,
        'fingerprint':fingerprint(config),'request':str(uuid.uuid4())},salt=SALT+'.test')


def test_block(team_id,actor_id,revision,identity=None):
    try:
        actor=get_user_model().objects.get(pk=actor_id);team=Team.objects.select_related('month__group').get(pk=team_id)
        if not can_configure_team_discord(actor,team):return 'permission_revoked'
        config=TeamDiscordNotification.objects.filter(team=team).first()
        if not config or config.revision!=revision or (identity is not None and fingerprint(config)!=identity):return 'destination_changed'
        if not team.month.group.is_active:return 'group_inactive'
        if not config.enabled:return 'destination_disabled'
        if not config.encrypted_webhook:return 'missing_webhook'
        policy=delivery_policy()
        if not policy.allowed:return policy.blocking_reason
        if config.deliveries.filter(retry_at__gt=timezone.now()).exists():return 'rate_limited'
        return ''
    except (Team.DoesNotExist,get_user_model().DoesNotExist):return 'permission_revoked'


@sensitive_variables()
def test_webhook(*,team_id,actor,token):
    # Commit the Team-specific claim before transport. Never resend the same request.
    with transaction.atomic(durable=True):
        team,actor=load(team_id,actor,lock=True)
        try:request=signing.loads(token,salt=SALT+'.test',max_age=600)
        except (signing.BadSignature,TypeError):raise ValidationError('Reload before testing this webhook.') from None
        if request.get('team')!=team.pk or request.get('actor')!=actor.pk:raise ValidationError('This test request belongs to another Team or actor.')
        key=uuid.UUID(request['request'])
        config=TeamDiscordNotification.objects.select_for_update().filter(team=team).first()
        if config is None:raise ValidationError('Save Team notification settings before testing.')
        existing=TeamDiscordDelivery.objects.filter(request_id=key).first()
        if existing:
            if existing.configuration_id!=config.pk or existing.actor_id!=actor.pk:raise ValidationError('This test request is invalid.')
            return existing
        if config.revision!=request.get('revision') or fingerprint(config)!=request.get('fingerprint'):raise ValidationError('The destination changed. Reload before testing.')
        try:
            with transaction.atomic():
                attempt=TeamDiscordDelivery.objects.create(configuration=config,request_id=key,configuration_revision=config.revision,webhook_fingerprint=fingerprint(config),actor=actor)
        except IntegrityError:
            existing=TeamDiscordDelivery.objects.filter(request_id=key).first()
            if existing and existing.configuration_id==config.pk and existing.actor_id==actor.pk:return existing
            raise ValidationError('This webhook test request is already in use.') from None
    reason=test_block(team.pk,actor.pk,config.revision,attempt.webhook_fingerprint);cooldown=0
    if not reason:
        try:
            url=decrypt_token(config.encrypted_webhook);validate_webhook(url)
            result,cooldown=send_webhook(url,{'content':'Northbound Team notification test.'},detailed=True,
                delivery_guard=lambda:test_block(team.pk,actor.pk,config.revision,attempt.webhook_fingerprint))
            reason='' if result=='sent' else result
        except TokenDecryptionError:reason='unreadable_webhook'
        except ValidationError:reason='invalid_webhook'
        except Exception:reason='uncertain'
    allowed={'destination_changed','permission_revoked','group_inactive','destination_disabled','missing_webhook',
        'global_disabled','global_disabled_gui','policy_unavailable','development_blocked','rate_limited',
        'timeout','network_error','unreadable_webhook','invalid_webhook','uncertain','rejected','server_error'}
    reason=reason if reason in allowed else ('delivery_failed' if reason else '')
    attempt.outcome='uncertain' if reason in {'uncertain','timeout','network_error'} else 'failed' if reason else 'sent'
    attempt.failure_category=reason
    if reason=='rate_limited' and cooldown:attempt.retry_at=timezone.now()+timedelta(seconds=min(86400,max(1,float(cooldown))))
    attempt.save(update_fields=['outcome','failure_category','retry_at'])
    return attempt
