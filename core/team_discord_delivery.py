"""Durable, Team-isolated PNG publication using the existing Discord worker/transport."""
import uuid
from datetime import timedelta
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import signing
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import transaction, IntegrityError
from django.utils import timezone
from django.views.decorators.debug import sensitive_variables

from . import discord_notifications as discord
from .discord_scheduling import next_run, slot_key, GRACE_SECONDS
from .discord_policy import delivery_policy
from .integrations.secrets import decrypt_token, TokenDecryptionError
from .models import TeamDiscordNotification, TeamDiscordDelivery, TeamDiscordGeneration, Team
from .reader_rumble import can_generate_reader_rumble
from .team_discord import load, fingerprint, can_configure_team_discord
from .team_discord_rumble import render_team_rumble

SALT = 'northbound.team-rumble.send.v1'


def text_payloads(payload):
    """Same authorized rows, escaped and packed with existing UTF-16 Discord budgets."""
    from .discord_embeds import name, clip, field_chunks, paginate, pack
    base = {'title':clip('Reader Rumble · '+name(payload['team'],markdown=True),256),
        'description':clip(name(payload['challenge'],markdown=True),512)+'\n'+
            clip(name(payload['metric'],markdown=True),128)+' · Top '+str(payload['top']),
        'footer':{'text':clip(str(payload.get('timestamp',''))+' · '+payload['timezone'],256)},
        'color':0xe8cc90}
    lines = [str(row['rank'])+'. '+name(row['display_name'],markdown=True)+' — '+str(row['value'])
        for row in payload['rows']]
    return pack(paginate(base,field_chunks('Rankings',lines)))


def send_token(team, actor):
    config = TeamDiscordNotification.objects.filter(team=team).first()
    return signing.dumps({'team':team.pk,'actor':actor.pk,'revision':config.revision if config else None,
        'fingerprint':fingerprint(config),'request':str(uuid.uuid4())}, salt=SALT)


def publication_block(team_id, actor_id, revision, identity, *, scheduled=False):
    try:
        actor = get_user_model().objects.get(pk=actor_id)
        team = Team.objects.select_related('month__group').get(pk=team_id)
        config = TeamDiscordNotification.objects.filter(team=team).first()
        if not can_configure_team_discord(actor, team) or not can_generate_reader_rumble(actor, team):
            return 'permission_revoked'
        if not config or config.revision != revision or fingerprint(config) != identity:
            return 'destination_changed'
        if not team.month.group.is_active:return 'group_inactive'
        if not config.enabled:return 'destination_disabled'
        if not config.encrypted_webhook:return 'missing_webhook'
        allowed = {'active','finalizing'} if scheduled else {'active','finalizing','completed'}
        if team.month.status not in allowed:return 'challenge_ineligible'
        if scheduled and (not settings.NORTHBOUND_DISCORD_SCHEDULER_ENABLED or
                config.frequency == 'disabled' or config.configured_by_id != actor.pk):
            return 'destination_changed'
        if config.timezone_name != team.month.group.timezone:return 'destination_changed'
        policy = delivery_policy()
        if not policy.allowed:return policy.blocking_reason
        if config.deliveries.filter(retry_at__gt=timezone.now()).exists():return 'rate_limited'
        return ''
    except (Team.DoesNotExist,get_user_model().DoesNotExist):return 'permission_revoked'


def _claim(config, actor, key, action):
    # This must commit before network I/O. Claimed/uncertain requests are never retried.
    with transaction.atomic(durable=True):
        locked = TeamDiscordNotification.objects.select_for_update().get(pk=config.pk)
        if locked.revision != config.revision or fingerprint(locked) != fingerprint(config):
            raise ValidationError('Team settings changed. Reload before sending.')
        existing = TeamDiscordDelivery.objects.filter(request_id=key).first()
        if existing:
            if existing.configuration_id != config.pk or existing.action != action:
                raise ValidationError('This request belongs to another Team or action.')
            return existing, False
        try:
            with transaction.atomic():
                receipt = TeamDiscordDelivery.objects.create(configuration=locked,request_id=key,
                    action=action,actor=actor,configuration_revision=config.revision,webhook_fingerprint=fingerprint(config))
        except IntegrityError:
            receipt = TeamDiscordDelivery.objects.get(request_id=key)
            if receipt.configuration_id != config.pk or receipt.action != action:
                raise ValidationError('This request belongs to another Team or action.')
            return receipt, False
        return receipt, True


@sensitive_variables()
def _deliver(config, actor, key, *, scheduled=False):
    action = 'scheduled_rumble' if scheduled else 'manual_rumble'
    receipt, fresh = _claim(config, actor, key, action)
    if not fresh:return receipt
    guard = lambda: publication_block(config.team_id, actor.pk, config.revision,
        receipt.webhook_fingerprint, scheduled=scheduled)
    reason = guard(); outcome = 'blocked' if reason else ''; cooldown = 0
    try:
        if not reason:
            graphic = render_team_rumble(actor=actor,team=config.team)
            if not graphic.payload['rows']:
                outcome = 'empty'
            else:
                fallback = not bool(graphic.rendering.png)
                payloads = text_payloads(graphic.payload) if fallback else [{
                    'allowed_mentions':{'parse':[]},'attachments':[{'id':0,'filename':'reader-rumble.png'}]}]
                reason = guard()
                if not reason:
                    url = decrypt_token(config.encrypted_webhook)
                    discord.validate_webhook(url)
                    generation = TeamDiscordGeneration.objects.create(configuration=config,delivery=receipt,
                        webhook_fingerprint=receipt.webhook_fingerprint,output_format='text' if fallback else 'png')
                    for payload in payloads:
                        status,cooldown,message_id = discord.send_webhook(url,payload,
                            detailed=True,capture_message=True,delivery_guard=guard,
                            **({} if fallback else {'attachment':graphic.rendering.png}))
                        if status != 'sent' or not message_id:
                            reason = status if status != 'sent' else 'uncertain'
                            break
                        generation.message_ids = [*generation.message_ids,message_id]
                        generation.save(update_fields=['message_ids'])
                    if not reason:
                        outcome = 'sent'

    except PermissionDenied:reason = 'permission_revoked'
    except TokenDecryptionError:reason = 'unreadable_webhook'
    except ValidationError:reason = 'invalid_webhook'
    except Exception:reason = 'uncertain'  # Never expose webhook/render exception details.
    known = {'permission_revoked','destination_changed','group_inactive','destination_disabled',
        'missing_webhook','challenge_ineligible','global_disabled','global_disabled_gui',
        'policy_unavailable','development_blocked','rate_limited','render_failed','unreadable_webhook',
        'invalid_webhook','timeout','network_error','uncertain','rejected','server_error'}
    if reason:
        reason = reason if reason in known else 'delivery_failed'
        outcome = 'uncertain' if reason in {'timeout','network_error','uncertain'} else ('blocked' if outcome=='blocked' else 'failed')
    receipt.outcome = outcome;receipt.failure_category = reason
    if cooldown:receipt.retry_at = timezone.now()+timedelta(seconds=min(86400,max(1,float(cooldown))))
    with transaction.atomic():
        TeamDiscordNotification.objects.select_for_update().get(pk=config.pk)
        receipt.save(update_fields=['outcome','failure_category','retry_at'])
        if outcome == 'sent':
            generation.complete=True;generation.save(update_fields=['complete'])
            from .team_discord_cleanup import finish_generation
            finish_generation(generation,timezone.now())
    if outcome == 'sent':
        from .team_discord_cleanup import retry_team_cleanup
        retry_team_cleanup(configuration_id=config.pk)
    return receipt


def send_now(*, team_id, actor, token):
    team, actor = load(team_id, actor)
    config = TeamDiscordNotification.objects.filter(team=team).first()
    try:
        value = signing.loads(token,salt=SALT,max_age=600)
        if not config or any(value.get(k)!=v for k,v in {'team':team.pk,'actor':actor.pk,
                'revision':config.revision,'fingerprint':fingerprint(config)}.items()):raise ValueError()
        key = uuid.UUID(value['request'])
    except (signing.BadSignature,TypeError,ValueError,KeyError,AttributeError):
        raise ValidationError('Reload Team notification settings before sending.') from None
    if not can_generate_reader_rumble(actor,team):raise PermissionDenied('Reader score access is required.')
    return _deliver(config,actor,key)


def deliver_team_schedule(config_id, *, now=None):
    if not settings.NORTHBOUND_DISCORD_SCHEDULER_ENABLED or not discord.delivery_enabled():return 'environment_disabled'
    now = now or timezone.now()
    config = TeamDiscordNotification.objects.select_related('team__month__group','configured_by').get(pk=config_id)
    if not config.enabled or config.frequency=='disabled':return 'disabled'
    if config.team.month.status not in {'active','finalizing'}:return 'challenge_ineligible'
    if config.timezone_name != config.team.month.group.timezone:
        # As for existing schedules, a timezone change starts a fresh future schedule.
        with transaction.atomic():
            locked = TeamDiscordNotification.objects.select_for_update().get(pk=config.pk)
            locked.timezone_name = config.team.month.group.timezone;locked.revision += 1
            locked.save(update_fields=['timezone_name','revision','updated_at'])
        return 'rescheduled'
    due = next_run(config,now-timedelta(seconds=GRACE_SECONDS,microseconds=1),zone_name=config.timezone_name)
    if due is None or due>now or due<=config.updated_at:return 'not_due'
    if config.configured_by is None:return 'permission_revoked'
    # Same durable slot across configuration edits; missed slots never backfill.
    key = uuid.uuid5(uuid.NAMESPACE_URL,'northbound:team-rumble:'+str(config.pk)+':'+slot_key(config,due))
    return _deliver(config,config.configured_by,key,scheduled=True).outcome


def process_due_team_reports(*, now=None):
    if not settings.NORTHBOUND_DISCORD_SCHEDULER_ENABLED or not discord.delivery_enabled():return []
    result=[]
    for pk in TeamDiscordNotification.objects.filter(enabled=True).exclude(frequency='disabled').values_list('pk',flat=True):
        try:result.append(('team-'+str(pk),deliver_team_schedule(pk,now=now)))
        except Exception:result.append(('team-'+str(pk),'configuration_error'))
    return result
