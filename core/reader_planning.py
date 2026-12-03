from dataclasses import dataclass

from django.db.models import Sum

from .models import BookSubmission, ChallengeMonth, MonthEnrollment


@dataclass(frozen=True)
class ReaderPlanningData:
    completed_challenges: int
    average_pages: float | None
    last_challenge_pages: int | None

    @property
    def average_pages_display(self):
        if self.average_pages is None:
            return "N/A"
        return f"{self.average_pages:.1f}".removesuffix(".0")

    @property
    def last_challenge_pages_display(self):
        return "N/A" if self.last_challenge_pages is None else str(self.last_challenge_pages)


def historical_participation_rows(*, participant_ids, month=None, group=None):
    """Cumulative Group history, excluding only the selected Challenge, not later dates."""
    if (month is None) == (group is None):
        raise ValueError("Provide exactly one of month or group.")
    participant_ids = tuple(participant_ids)
    if not participant_ids:
        return []

    group_id = month.group_id if month is not None else group.pk
    participation = (
        MonthEnrollment.objects.filter(
            participant_id__in=participant_ids,
            month__group_id=group_id,
            month__status__in=(ChallengeMonth.Status.COMPLETED, ChallengeMonth.Status.ARCHIVED),
        )
        .exclude(is_active=False, inactive_reason=MonthEnrollment.InactiveReason.WITHDRAWN)
    )
    if month is not None and month.pk:
        participation = participation.exclude(month_id=month.pk)
    return list(
        participation
        .values("participant_id", "month_id", "month__starts_on")
        .order_by("participant_id", "month__starts_on", "month_id")
    )


def historical_reader_planning_data(*, participant_ids, month=None, group=None):
    """Existing base-only consumers retain their values and result shape."""
    participant_ids=tuple(participant_ids)
    participation_rows=historical_participation_rows(participant_ids=participant_ids,month=month,group=group)
    if not participant_ids:return {}
    qualifying_month_ids = {row["month_id"] for row in participation_rows}
    page_totals = {
        (row["participant_id"], row["month_id"]): row["pages"] or 0
        for row in BookSubmission.objects.filter(
            participant_id__in=participant_ids,
            month_id__in=qualifying_month_ids,
            status=BookSubmission.Status.APPROVED,
            is_removed=False,
        )
        .values("participant_id", "month_id")
        .annotate(pages=Sum("approved_pages"))
    }

    rows_by_participant = {participant_id: [] for participant_id in participant_ids}
    for row in participation_rows:
        rows_by_participant[row["participant_id"]].append(row)

    result = {}
    for participant_id, rows in rows_by_participant.items():
        if not rows:
            result[participant_id] = ReaderPlanningData(0, None, None)
            continue
        challenge_pages = [
            page_totals.get((participant_id, row["month_id"]), 0)
            for row in rows
        ]
        result[participant_id] = ReaderPlanningData(
            completed_challenges=len(rows),
            average_pages=sum(challenge_pages) / len(challenge_pages),
            last_challenge_pages=challenge_pages[-1],
        )
    return result


@dataclass(frozen=True)
class HistoricalScoreStatistics:
    last_base: int | None = None
    last_with_bonuses: int | None = None
    total_base: int = 0
    total_with_bonuses: int = 0
    average_base: float | None = None
    average_with_bonuses: float | None = None
    completed_challenges: int = 0


def historical_reader_score_statistics(*, participant_ids, month):
    """Read saved individual scores, never regenerate awards or current-rate bonuses."""
    from .score_aggregation import challenge_score_totals
    participant_ids=tuple(participant_ids)
    rows=historical_participation_rows(participant_ids=participant_ids,month=month)
    members_by_month={}
    for row in rows:members_by_month.setdefault(row['month_id'],set()).add(row['participant_id'])
    scores={}
    for historical in ChallengeMonth.objects.filter(pk__in=members_by_month).order_by('pk'):
        totals=challenge_score_totals(month=historical,participant_ids=members_by_month[historical.pk])
        for participant_id,score in totals.items():scores[participant_id,historical.pk]=score
    by_reader={pk:[] for pk in participant_ids}
    for row in rows:by_reader[row['participant_id']].append(scores[row['participant_id'],row['month_id']])
    result={}
    for participant_id,history in by_reader.items():
        if not history:result[participant_id]=HistoricalScoreStatistics();continue
        base=sum(score['base_pages'] for score in history)
        total=sum(score['total_pages'] for score in history)
        result[participant_id]=HistoricalScoreStatistics(history[-1]['base_pages'],history[-1]['total_pages'],
            base,total,base/len(history),total/len(history),len(history))
    return result
