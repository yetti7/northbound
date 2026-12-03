"""Game display windows only; never participation or scoring eligibility."""
from django.db.models import Q
from django.utils import timezone
from .models import Game
from .permissions import can_operate_challenge


def visible_games(*, month, actor, queryset=None, now=None):
    query=(Game.objects.all() if queryset is None else queryset).filter(month_id=month.pk)
    if can_operate_challenge(actor,month):
        return query
    now=timezone.now() if now is None else now
    # Aware timestamps compare instants; Game forms use the Group timezone.
    return query.filter(Q(hide_until_opening=False)|Q(starts_at__lte=now)).filter(
        Q(hide_after_closing=False)|Q(ends_at__gt=now))
