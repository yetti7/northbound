"""Challenge policy for new qualifications; existing earning evidence is retained."""
import json
from .models import ChallengeMonth,PersonalTBRMatch,ModifierProvenance,AuditEvent,PromptClaim,MonthEnrollment

EVIDENCE='qualification.tbr_evidence'


def exclusive(submission):
    return ChallengeMonth.objects.values_list('bingo_tbr_exclusive',flat=True).get(pk=submission.month_id)


def tbr_evidence(match):
    if not match.pk:return None
    identity={'submission':match.submission_id,'month':match.month_id,
        'participant':match.participant_id,'entry':match.personal_tbr_book_id}
    for event in AuditEvent.objects.filter(action=EVIDENCE,object_type='PersonalTBRMatch',object_id=str(match.pk)).order_by('pk'):
        try:data=json.loads(event.summary)
        except (ValueError,TypeError):continue
        if data.get('identity')==identity:return data
    return None


def record_tbr_evidence(match,*,previous=None):
    # Record only an actual qualifying state. No configuration-save backfills.
    qualifying=match if match.status=='confirmed' and match.is_qualifying else previous
    if not qualifying or qualifying.status!='confirmed' or not qualifying.is_qualifying:return
    if tbr_evidence(qualifying):return
    source=ModifierProvenance.objects.filter(submission_id=qualifying.submission_id,
        month_id=qualifying.month_id,participant_id=qualifying.participant_id,
        source_type='tbr_book',source_reference=f'personal_tbr_match:{qualifying.pk}').first()
    # Late approval captures its historical rate after creating the match. Wait
    # for that receipt rather than freezing today's rate for a departed Reader.
    if (source is None and 'late_approval_bonus_pages' not in qualifying.decision_evidence
        and not MonthEnrollment.objects.filter(month_id=qualifying.month_id,
            participant_id=qualifying.participant_id,is_active=True).exists()):return
    # A newly earned relationship has a known configured rate; old records with
    # missing source evidence must never be assigned an invented historical amount.
    amount=(source.amount if source else qualifying.decision_evidence.get('late_approval_bonus_pages',
        qualifying.month.tbr_book_bonus_pages) if 'late_approval_bonus_pages' in qualifying.decision_evidence or previous is None or not previous.is_qualifying else None)
    AuditEvent.objects.create(actor=match.reviewer,group=qualifying.month.group,action=EVIDENCE,
        object_type='PersonalTBRMatch',object_id=str(qualifying.pk),summary=json.dumps({
            'identity':{'submission':qualifying.submission_id,'month':qualifying.month_id,
                'participant':qualifying.participant_id,'entry':qualifying.personal_tbr_book_id},
            'amount':amount,'decided_at':str(qualifying.decided_at)},sort_keys=True))


def earned_tbr_ids(submission):
    ids=set()
    for match in PersonalTBRMatch.objects.filter(submission_id=submission.pk,month_id=submission.month_id,
            participant_id=submission.participant_id):
        source=ModifierProvenance.objects.filter(submission_id=submission.pk,month_id=submission.month_id,
            participant_id=submission.participant_id,source_type='tbr_book',
            source_reference=f'personal_tbr_match:{match.pk}',voided_at__isnull=True).exists()
        if (match.status=='confirmed' and match.is_qualifying) or source or tbr_evidence(match):ids.add(match.personal_tbr_book_id)
    return ids


def tbr_allowed(submission,entry_id=None,match=None):
    if not exclusive(submission):return True
    if not submission.pk or not PromptClaim.objects.filter(submission_id=submission.pk,is_current=True,category__kind='bingo').exists():return True
    if match is not None:
        # A retargeted record is a different relationship, even if its row ID is unchanged.
        saved=PersonalTBRMatch.objects.filter(pk=match.pk,submission_id=submission.pk,
            personal_tbr_book_id=match.personal_tbr_book_id).first() if match.pk else None
        return bool(saved and saved.personal_tbr_book_id in earned_tbr_ids(submission))
    ids=earned_tbr_ids(submission)
    return entry_id in ids if entry_id is not None else bool(ids)


def bingo_allowed(submission,claim=None,prompt_id=None):
    if not exclusive(submission):return True
    if not submission.pk:return not bool(submission.selected_tbr_book_id)
    tbr_active=(PersonalTBRMatch.objects.filter(submission_id=submission.pk,status='confirmed',is_qualifying=True).exists()
        or ModifierProvenance.objects.filter(submission_id=submission.pk,source_type='tbr_book',is_active=True).exists())
    if not tbr_active:return True
    if claim is not None:
        if not claim.pk:return False
        return PromptClaim.objects.filter(pk=claim.pk,submission_id=submission.pk,
            prompt_id=claim.prompt_id,category__kind='bingo').exclude(earning_evidence={}).exists()
    query=PromptClaim.objects.filter(submission_id=submission.pk,category__kind='bingo',is_current=True).exclude(earning_evidence={})
    if prompt_id is not None:query=query.filter(prompt_id=prompt_id)
    return query.exists()
