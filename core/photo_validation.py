"""Discord references only: never fetch, embed or store photo content."""
import re
from urllib.parse import urlsplit
from django.core.exceptions import ValidationError

DISCORD_MESSAGE_HOSTS = frozenset({'discord.com', 'www.discord.com', 'canary.discord.com', 'ptb.discord.com', 'discordapp.com', 'www.discordapp.com'})


def validate_discord_message_url(value):
    if not value:
        return
    attachment = False
    try:
        url = urlsplit(value)
        attachment = (url.hostname in DISCORD_MESSAGE_HOSTS | {'cdn.discordapp.com', 'media.discordapp.net'}
                      and url.path.startswith('/attachments/'))
        valid = (value == value.strip() and not any(c.isspace() for c in value)
                 and url.scheme == 'https' and url.hostname in DISCORD_MESSAGE_HOSTS
                 and not url.username and not url.password and url.port is None
                 and not url.query and not url.fragment
                 and re.fullmatch(r'/channels/[0-9]+/[0-9]+/[0-9]+', url.path))
    except (ValueError, TypeError):
        valid = False
    if not valid:
        message = (
            'This links to the image attachment rather than the Discord message. '
            'Copy the message link containing your photo instead.'
        ) if attachment else 'Enter an HTTPS Discord message link.'
        raise ValidationError({'discord_message_url': message})


def validate_photo_evidence(month, value):
    """Apply current Challenge policy at submission/review/correction boundaries."""
    validate_discord_message_url(value)
    if month.scavenger_photo_evidence_required and not value:
        raise ValidationError({'discord_message_url':'Add a Discord message link for this Challenge.'})
