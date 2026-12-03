"""Team-only message replacement adapter for the shared Discord cleanup engine."""
from django.db import transaction
from django.utils import timezone
from .discord_cleanup import cleanup_generation, MAX_CLEANUP_ATTEMPTS
from .discord_policy import delivery_policy
from .integrations.secrets import decrypt_token, TokenDecryptionError
from .models import TeamDiscordGeneration, TeamDiscordNotification
from .team_discord import fingerprint


def finish_generation(generation, now):
    # Caller holds the configuration lock and has confirmed the entire POST set.
    config = TeamDiscordNotification.objects.get(pk=generation.configuration_id)
    if not config.delete_previous or fingerprint(config)!=generation.webhook_fingerprint:return
    latest = TeamDiscordGeneration.objects.filter(configuration_id=generation.configuration_id,
        webhook_fingerprint=generation.webhook_fingerprint,complete=True,delivery__outcome='sent').order_by('-pk').first()
    if not latest:return
    TeamDiscordGeneration.objects.filter(configuration_id=generation.configuration_id,
        webhook_fingerprint=generation.webhook_fingerprint,complete=True,delivery__outcome='sent',
        superseded=False,pk__lt=latest.pk).update(superseded=True,cleanup_state='pending',cleanup_after=now)


def clean_team_generation(pk, *, now=None):
    from .team_discord_delivery import publication_block
    now = now or timezone.now()
    generation = TeamDiscordGeneration.objects.select_related('configuration').get(pk=pk)
    def guard():
        config = TeamDiscordNotification.objects.select_related('team__month__group').get(pk=generation.configuration_id)
        if not config.delete_previous or fingerprint(config)!=generation.webhook_fingerprint:return 'paused'
        replacement = TeamDiscordGeneration.objects.filter(configuration=config,
            webhook_fingerprint=generation.webhook_fingerprint,complete=True,delivery__outcome='sent',pk__gt=generation.pk).select_related('delivery').order_by('-pk').first()
        if not replacement or not replacement.delivery.actor_id:return 'paused'
        return 'paused' if publication_block(config.team_id,replacement.delivery.actor_id,
            config.revision,generation.webhook_fingerprint) else ''
    def webhook():
        config = TeamDiscordNotification.objects.get(pk=generation.configuration_id)
        if fingerprint(config)!=generation.webhook_fingerprint:return '', 'paused'
        try:return decrypt_token(config.encrypted_webhook), ''
        except TokenDecryptionError:return '', 'unreadable_webhook'
    def rate_limit(seconds):
        # Existing delivery cooldown is scoped to this Team; no unrelated destination pauses.
        from datetime import timedelta
        from .models import TeamDiscordDelivery
        TeamDiscordDelivery.objects.filter(pk=generation.delivery_id).update(
            retry_at=now+timedelta(seconds=seconds))
    return cleanup_generation(generation,guard=guard,webhook=webhook,rate_limit=rate_limit,
        now=now,require_scheduler=False)


def retry_team_cleanup(*, now=None, configuration_id=None):
    if not delivery_policy().allowed:return []
    now = now or timezone.now()
    candidates = TeamDiscordGeneration.objects.filter(cleanup_state__in=['pending','cleaning'],
        cleanup_after__lte=now,cleanup_attempts__lt=MAX_CLEANUP_ATTEMPTS)
    if configuration_id is not None:candidates=candidates.filter(configuration_id=configuration_id)
    result=[]
    for pk in candidates.order_by('cleanup_after','pk').values_list('pk',flat=True)[:50]:
        try:result.append(('team-'+str(pk),clean_team_generation(pk,now=now)))
        except Exception:result.append(('team-'+str(pk),'cleanup_error'))
    return result
