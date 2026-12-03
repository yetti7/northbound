"""Private Group digest configuration, queue counts, and bounded hourly delivery."""
import json
import logging
import uuid
import re
from datetime import timedelta, timezone as datetime_timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener

from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.debug import sensitive_variables

from .integrations.secrets import encrypt_token, decrypt_token, TokenDecryptionError
from .models import (AuditEvent, BookSubmission, ChallengeMonth, DiscordDigestDelivery,
                     GroupDiscordNotification, ReadingGroup, ThemeClaim)
from .discord_policy import delivery_policy
from .permissions import can_configure_discord_notifications

logger = logging.getLogger(__name__)


@sensitive_variables()
def validate_webhook(value):
    # Exact HTTPS origins and path only: no credentials, arbitrary hosts, ports,
    # queries, fragments, alternate encodings, or redirects to other destinations.
    if not re.fullmatch(r'https://(?:discord\.com|discordapp\.com)/api(?:/v[0-9]+)?/webhooks/[0-9]{17,20}/[A-Za-z0-9._-]{20,200}', value):
        raise ValidationError('Enter a Discord webhook URL copied from Discord channel integrations.')
    return value


class DiscordNotificationForm(forms.Form):
    cleanup_mode = forms.ChoiceField(required=False, choices=GroupDiscordNotification.CLEANUP_CHOICES,
        label='Replace previous recurring notifications', help_text='Scheduled Reports posts the replacement before deleting its previous tracked message set. Manual messages, immediate events and legacy digests are unchanged.')
    enabled = forms.BooleanField(required=False, label='Enable destination')
    webhook_url = forms.CharField(required=False, max_length=2048, strip=True,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
        label='New Discord webhook URL', help_text='Leave blank to keep the saved webhook. It is never displayed.')
    remove_webhook = forms.BooleanField(required=False, label='Remove saved webhook and disable notifications')

    @sensitive_variables()
    def clean_webhook_url(self):
        value = self.cleaned_data['webhook_url']
        return validate_webhook(value) if value else ''

    @sensitive_variables()
    def clean(self):
        data = super().clean()
        if data.get('remove_webhook') and data.get('webhook_url'):
            raise forms.ValidationError('Choose either replacement or removal.')
        return data


@sensitive_variables()
@transaction.atomic
def configure_notifications(*, group, actor, enabled, webhook_url='', remove=False, destination=None, cleanup_mode=None):
    group = ReadingGroup.objects.select_for_update().get(pk=group.pk, is_active=True)
    actor = get_user_model().objects.get(pk=actor.pk)
    if not can_configure_discord_notifications(actor, group):
        raise PermissionDenied('Group Owner or Platform Administrator authorization is required.')
    if remove and webhook_url:
        raise ValidationError('Choose either replacement or removal.')
    if webhook_url:
        validate_webhook(webhook_url)
    config, _ = GroupDiscordNotification.objects.get_or_create(group=group)
    if destination is None:
        enabled_field, webhook_field = 'enabled', 'encrypted_webhook'
    else:
        enabled_field, webhook_field = destination_fields(destination)
    cleanup_field = destination + '_cleanup' if destination in {'community','moderator'} else None
    if cleanup_mode is not None and (cleanup_field is None or cleanup_mode not in dict(config.CLEANUP_CHOICES)):
        raise ValidationError('Choose a supported recurring cleanup setting.')
    old_cleanup = getattr(config, cleanup_field) if cleanup_field else None
    before = (getattr(config, enabled_field), getattr(config, webhook_field))
    if cleanup_field and cleanup_mode is None and not before[1] and webhook_url:
        cleanup_mode = 'scheduled' if destination == 'moderator' else 'none'
    if remove:
        setattr(config, webhook_field, '')
        enabled = False
    elif webhook_url:
        setattr(config, webhook_field, encrypt_token(webhook_url))
    if enabled and not getattr(config, webhook_field):
        raise ValidationError('Save a webhook before enabling notifications.')
    setattr(config, enabled_field, enabled)
    if cleanup_field and cleanup_mode is not None:
        setattr(config, cleanup_field, cleanup_mode)
    if before != (enabled, getattr(config, webhook_field)) or (cleanup_field and getattr(config,cleanup_field) != old_cleanup):
        config.save(update_fields=[enabled_field, webhook_field] + ([cleanup_field] if cleanup_field else []))
        AuditEvent.objects.create(actor=actor, group=group, action='group.discord_notifications_updated',
            object_type='ReadingGroup', object_id=str(group.pk),
            summary=json.dumps({'destination': destination or 'legacy_moderator_digest',
                                'enabled': enabled, 'cleanup': getattr(config, cleanup_field) if cleanup_field else 'none', 'webhook_changed': bool(webhook_url or remove),
                                'webhook_configured': bool(getattr(config, webhook_field))}))
    return config


REVIEW_LABELS = (
    ('books', '📚 Book submissions'),
    ('bingo', '🎯 Bingo prompts'),
    ('scavenger', '🔎 Scavenger Hunt Book prompts'),
    ('photos', '📷 Scavenger Hunt photos'),
    ('themes', 'Theme reviews'),
    ('immersive', 'Immersive Reading requests'),
)


def _review_team_attribution(month):
    """Current Team after transfers; retained credited Team for departed Readers.

    No inferred historical assignment: missing/contradictory evidence stays in
    Unassigned / Group Reviews. This does not write assignment or scoring data.
    """
    current = {}
    for participant, team in month.team_assignments.filter(
            ended_at__isnull=True, team__month=month).values_list('participant_id', 'team_id'):
        current.setdefault(participant, set()).add(team)
    teams = dict(month.teams.values_list('pk', 'name'))
    attribution = {}
    for enrollment in month.enrollments.filter(participant__group=month.group):
        candidates = current.get(enrollment.participant_id, set())
        team = None
        if enrollment.is_active and len(candidates) == 1:
            team = next(iter(candidates))
        elif not candidates and (not enrollment.is_active or enrollment.awaiting_scoring_team):
            team = enrollment.credited_team_id
        if team in teams:
            attribution[enrollment.participant_id] = team
    return attribution, teams


def group_pending_review_counts(group, *, include_empty=False):
    """Group-wide private task counts, using the existing review queue candidates.

    Book, Theme and prompt decisions are independent tasks. Resolved claims are
    never counted. Pending Theme decisions on rejected books remain actionable,
    exactly as in the unified queue. No Reader or submission details are returned.
    """
    from .immersive import pending_review_requests
    from .models import PromptClaim
    from .photo_review import pending_photo_review_candidates
    from .prompt_scoring import pending_submission_ids
    rows = []
    for month in ChallengeMonth.objects.filter(group=group,
            status__in=['active', 'finalizing', 'completed'], discord_moderator_opt_in=True).order_by('pk'):
        from .discord_eligibility import challenge_eligible
        if not challenge_eligible(month,'moderator'):continue
        attribution, team_names = _review_team_attribution(month)
        buckets = {}

        def add(category, participants):
            for participant in participants:
                team = attribution.get(participant)
                bucket = buckets.setdefault(team, {
                    'team_name': team_names.get(team, 'Unassigned / Group Reviews'),
                    **dict.fromkeys((key for key, _ in REVIEW_LABELS), 0), 'total': 0})
                bucket[category] += 1
                bucket['total'] += 1

        if month.status in {'active', 'finalizing'}:
            submissions = month.submissions.filter(is_removed=False)
            add('books', submissions.filter(status='pending').values_list('participant_id', flat=True))
            add('themes', ThemeClaim.objects.filter(submission__in=submissions, status='pending')
                .values_list('submission__participant_id', flat=True))
            claims = PromptClaim.objects.filter(submission_id__in=pending_submission_ids(month),
                is_current=True, state='reserved', category__enabled=True)
            for kind in ('bingo', 'scavenger'):
                add(kind, claims.filter(category__kind=kind).values_list('participant_id', flat=True))
            add('photos', pending_photo_review_candidates(month).values_list('participant_id', flat=True))
        add('immersive', (participant for _, participant in pending_review_requests(month=month)
            .values_list('pk', 'submission__participant_id')))
        total = sum(bucket['total'] for bucket in buckets.values())
        if total or include_empty:
            grouped = sorted(buckets.values(), key=lambda row: (row['team_name'] == 'Unassigned / Group Reviews', row['team_name']))
            rows.append({'challenge_id': month.pk, 'challenge_name': month.name,
                         **{key: sum(row[key] for row in grouped) for key, _ in REVIEW_LABELS},
                         'teams': grouped, 'total': total,
                         'review_path': reverse('review-queue', args=[group.slug, month.pk])})
    return {'group_id': group.pk, 'total': sum(row['total'] for row in rows), 'challenges': rows}


def digest_payloads(summary):
    """One hourly digest, split into bounded messages without dropping sections."""
    base = settings.NORTHBOUND_URL.rstrip('/')
    parsed = urlsplit(base)
    if (parsed.scheme not in {'http', 'https'} or not parsed.hostname or parsed.username or parsed.password
            or parsed.path not in {'', '/'} or parsed.query or parsed.fragment):
        raise ValidationError('Set the Northbound public URL before sending digests.')

    def name(value):
        return re.sub(r'([\\`*_~|<>\[\]()])', r'\\\1', ' '.join(value.split()))

    from .discord_eligibility import ChallengeMessage
    payloads=[]
    units = lambda value: len(value.encode('utf-16-le')) // 2
    for row in summary['challenges']:
        header=f"**{name(row['challenge_name'])} — Pending Reviews**"
        blocks=[f"Outstanding review tasks: {row['total']}"]
        link=f"{base}{row['review_path']}"
        for team in row['teams']:
            counts='\n'.join(f"{label}: {team[key]}" for key,label in REVIEW_LABELS if team[key])
            blocks.append(f"**{name(team['team_name'])}**\n{counts}\n{link}")
        blocks.append('Open Northbound to review pending submissions.')
        def message(content):
            return ChallengeMessage({'content':content,'allowed_mentions':{'parse':[],'users':[],'roles':[],'replied_user':False}},challenge_id=row['challenge_id'],group_id=summary['group_id'],destination='moderator')
        content=header
        for block in blocks:
            if units(header+'\n\n'+block)>1900:raise ValidationError('A digest section exceeds Discord limits. Shorten the public URL or display names.')
            combined=content+'\n\n'+block
            if units(combined)>1900:
                payloads.append(message(content))
                content=header+'\n\n'+block
            else:content=combined
        payloads.append(message(content))
    return payloads


def digest_payload(summary):
    """Compatibility for callers expecting one message; never silently truncate."""
    payloads = digest_payloads(summary)
    if len(payloads) != 1:
        raise ValidationError('This digest requires multiple messages; use digest_payloads.')
    return payloads[0]


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


@sensitive_variables()
def send_webhook(url, payload, *, detailed=False, retryable=False, capture_message=False, delivery_guard=None, attachment=None):
    """Return safe status/cooldown and optionally a validated scheduled-message ID."""
    def result(status, cooldown=0, message_id=None):
        return (status, cooldown, message_id) if capture_message else (status, cooldown)
    try:
        validate_webhook(url)
        body = json.dumps(payload).encode()
        content_type = 'application/json'
        if attachment is not None:
            if not isinstance(attachment, bytes) or len(attachment) > 8388608 or not attachment.startswith(bytes.fromhex('89504e470d0a1a0a')):
                return result('invalid_attachment')
            boundary = 'northbound-' + uuid.uuid4().hex
            body = (('--' + boundary + '\r\nContent-Disposition: form-data; name="payload_json"\r\nContent-Type: application/json\r\n\r\n').encode() + body +
                ('\r\n--' + boundary + '\r\nContent-Disposition: form-data; name="files[0]"; filename="reader-rumble.png"\r\nContent-Type: image/png\r\n\r\n').encode() + attachment +
                ('\r\n--' + boundary + '--\r\n').encode())
            content_type = 'multipart/form-data; boundary=' + boundary
        request = Request(url + ('?wait=true' if capture_message else ''), data=body,
            headers={'Content-Type': content_type, 'User-Agent': 'Northbound review digest'}, method='POST')
        # Re-read for every POST, including generic tests and multipart pages.
        policy = delivery_policy()
        if not policy.allowed:
            return result(policy.blocking_reason if detailed else 'disabled')
        if delivery_guard is not None:
            reason=delivery_guard()
            if reason:return result(reason if detailed else 'disabled')
        with build_opener(NoRedirect()).open(request, timeout=10) as response:
            if not 200 <= response.status < 300:
                return result('rejected' if detailed else 'failed')
            if capture_message:
                try:
                    raw = response.read(65537)
                    if len(raw) > 65536: return result('uncertain')
                    message_id = json.loads(raw).get('id')
                    if not isinstance(message_id,str) or not re.fullmatch(r'[0-9]{17,20}',message_id): return result('uncertain')
                except (ValueError, TypeError, AttributeError):
                    return result('uncertain')
                return result('sent', message_id=message_id)
            return result('sent')
    except HTTPError as exc:
        if exc.code == 429:
            try:
                body = json.loads(exc.read(4096))
                delay = float(body.get('retry_after', exc.headers.get('Retry-After', 3600)))
                delay = min(86400, max(1 if retryable else 3600, delay))
            except (ValueError, TypeError, AttributeError):
                delay = 3600
            return result('rate_limited', delay)
        if retryable and 500 <= exc.code < 600:
            return result('server_error')
        return result('rejected' if detailed else 'failed')
    except TimeoutError:
        return result('timeout' if detailed else 'failed')
    except URLError as exc:
        status = 'timeout' if isinstance(exc.reason, TimeoutError) else 'network_error'
        return result(status if detailed else 'failed')
    except (OSError, ValidationError, ValueError):
        return result('network_error' if detailed else 'failed')


def delivery_enabled():
    return delivery_policy().allowed


@sensitive_variables()
def deliver_group_digest(group_id, *, now=None):
    if not delivery_enabled():
        return 'disabled'
    now = now or timezone.now()
    hour = now.astimezone(datetime_timezone.utc).replace(minute=0, second=0, microsecond=0)
    try:
        with transaction.atomic(durable=True):
            config = GroupDiscordNotification.objects.select_for_update().select_related('group').get(group_id=group_id)
            if not config.enabled or not config.encrypted_webhook or not config.group.is_active:
                return 'disabled'
            if config.next_attempt_at and config.next_attempt_at > now:
                return 'not_due'
            if DiscordDigestDelivery.objects.filter(group_id=group_id, hour=hour).exists():
                return 'duplicate'
            summary = group_pending_review_counts(config.group)
            if not summary['total']:
                config.last_status = 'empty'
                config.save(update_fields=['last_status'])
                return 'empty'
            summary['group_slug'] = config.group.slug
            try:
                payloads = digest_payloads(summary)
                url = decrypt_token(config.encrypted_webhook)
                validate_webhook(url)
            except (ValidationError, TokenDecryptionError):
                config.last_status = 'configuration_error'
                config.save(update_fields=['last_status'])
                return 'configuration_error'
            delivery = DiscordDigestDelivery.objects.create(group_id=group_id, hour=hour, attempted_at=now)
            config.last_attempt_at = now
            config.next_attempt_at = now + timedelta(hours=1)
            config.last_status = 'claimed'
            config.save(update_fields=['last_attempt_at', 'next_attempt_at', 'last_status'])
    except IntegrityError:
        return 'duplicate'
    # Persist reservation before external I/O; uncertain failures are never retried
    # inside this hour. A crash here leaves a visible, intentionally uncertain claim.
    try:
        excluded=False
        for payload in payloads:
            from .discord_eligibility import payload_eligible
            if not payload_eligible(payload,legacy=True):
                excluded=True
                status,cooldown='failed',0
                continue
            status, cooldown = send_webhook(url, payload)
            if status != 'sent':
                break
        if excluded:status='failed'
    except Exception:
        status, cooldown = 'failed', 0
    with transaction.atomic():
        DiscordDigestDelivery.objects.filter(pk=delivery.pk).update(status=status)
        config = GroupDiscordNotification.objects.select_for_update().get(pk=config.pk)
        config.last_status = status
        fields = ['last_status']
        if status == 'sent':
            config.last_sent_at = now
            fields.append('last_sent_at')
        if cooldown:
            config.next_attempt_at = max(config.next_attempt_at, now + timedelta(seconds=cooldown))
            fields.append('next_attempt_at')
        config.save(update_fields=fields)
    if status != 'sent':
        logger.warning('Discord digest delivery %s for Group %s', status, group_id)
    return status


def process_due_discord_digests(*, now=None):
    if not delivery_enabled():
        return []
    results = []
    for group_id in GroupDiscordNotification.objects.filter(enabled=True, group__is_active=True).values_list('group_id', flat=True):
        try:
            results.append((group_id, deliver_group_digest(group_id, now=now)))
        except Exception:
            # A failing Group never interrupts other Groups or Challenge scheduling.
            logger.warning('Discord digest processing failed for Group %s', group_id)
            results.append((group_id, 'failed'))
    return results


def destination_fields(destination):
    if destination == 'moderator':
        return 'moderator_enabled', 'encrypted_webhook'
    if destination == 'community':
        return 'community_enabled', 'encrypted_community_webhook'
    raise ValidationError('Choose a valid Discord destination.')
