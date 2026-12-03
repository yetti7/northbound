"""Authorized Team report data and rendering only; no Discord transport."""
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

from PIL import Image, ImageOps
from django.contrib.staticfiles import finders
from django.core.exceptions import PermissionDenied
from django.utils import timezone

from .reader_rumble import build_reader_rumble
from .reader_rumble_rendering import RenderResult, render_reader_rumble, failure
from .team_discord import load
from .models import TeamDiscordNotification


def build_team_rumble(*, actor, team):
    # Reload authorization and configuration. Configuration alone grants no score access.
    team, actor = load(team.pk, actor)
    config = TeamDiscordNotification.objects.filter(team=team).first()
    if not config or not config.enabled:
        raise PermissionDenied('Team notifications are disabled.')
    return build_reader_rumble(actor=actor, team=team, top=config.slots,
        bonuses=config.include_bonus, include_base=config.include_base,
        include_zero=config.include_zero)


@dataclass(frozen=True)
class TeamRumbleGraphic:
    # The same authorized rows are available for the eventual text fallback.
    payload: dict
    rendering: RenderResult


def render_team_rumble(*, actor, team):
    payload = build_team_rumble(actor=actor, team=team)
    try:return _render_team_rumble(payload,team)
    except Exception:
        # Ranking/authorization failures are outside this boundary. Only artwork/PNG
        # failures fall back, retaining the exact authorized rows already obtained.
        return TeamRumbleGraphic(payload,failure('render_failed'))


def _render_team_rumble(payload,team):
    team.refresh_from_db()
    assets = {}
    with TemporaryDirectory(prefix='northbound-rumble-') as directory:
        def prepare(key, source):
            try:
                with source.open('rb') as stream:
                    raw = stream.read(5242881)
                if len(raw) > 5242880:
                    return
                with Image.open(BytesIO(raw)) as image:
                    if max(image.size) > 6000 or image.width * image.height > 16000000:
                        return
                    image = ImageOps.exif_transpose(image).convert('RGBA')
                    target = Path(directory) / (key + '.png')
                    image.save(target, format='PNG')
                    if target.stat().st_size <= 5242880:
                        assets[key] = target.name
            except (OSError, ValueError, Image.DecompressionBombError):
                pass  # Missing/invalid artwork must not prevent an authorized report.

        # Resolve only inherited model files, never arbitrary URLs from the payload.
        for key in ('logo', 'banner'):
            for owner in (team, team.month, team.month.group):
                field = getattr(owner, key)
                if field and field.url == payload[key]:
                    prepare(key, field)
                    break
        fallback = finders.find('branding/northbound-header-dark.png')
        if fallback:
            prepare('northbound', Path(fallback))
        payload['timestamp'] = timezone.now().astimezone(ZoneInfo(payload['timezone'])).strftime('%b %d, %Y, %H:%M:%S %Z')
        # Local filenames are renderer-only; the public payload remains suitable for text.
        rendering = render_reader_rumble({**payload, 'assets': assets}, asset_directory=directory)
    return TeamRumbleGraphic(payload, rendering)
