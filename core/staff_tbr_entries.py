"""Ordinary scoped TBR entry corrections with one signed credit confirmation."""
import hashlib
import json
from django.core import signing
from django.core.exceptions import ValidationError
from django.db import transaction
from .models import (PersonalTBRBook, PersonalTBRMatch, BookSubmission, PersonalTBR,
    ModifierProvenance, ReaderCorrectionRequest, AuditEvent, ChallengeMonth)
from .completion_reconciliation import totals

SALT='northbound.staff-tbr-entry-impact.v1'


def reconcile_entry(enrollment,entry_id,actor):
    from .personal_tbr_rewards import synchronize_personal_tbr_book_rewards_for_submission
    from .personal_tbr_completion import synchronize_personal_tbr_completion_for_reader
    # References and original decisions remain; availability governs qualification.
    matches=list(PersonalTBRMatch.objects.select_for_update().filter(personal_tbr_book_id=entry_id))
    for match in matches:
        if match.is_qualifying:
            match.is_qualifying=False
            match.save(update_fields=['is_qualifying','updated_at'])
    for pk in sorted({match.submission_id for match in matches}):
        book=BookSubmission.objects.select_for_update().get(pk=pk)
        synchronize_personal_tbr_book_rewards_for_submission(book)
    synchronize_personal_tbr_completion_for_reader(month=enrollment.month,participant=enrollment.participant)


def _operation(operation,book_id,values,note):
    return {'operation':operation,'book_id':book_id,'values':{
        key: getattr(value,'pk',value) for key,value in (values or {}).items()},'note':note}


def _state(enrollment):
    scope={'month_id':enrollment.month_id,'participant_id':enrollment.participant_id}
    data={'enrollment':list(type(enrollment).objects.filter(pk=enrollment.pk).values()),
        'month':list(ChallengeMonth.objects.filter(pk=enrollment.month_id).values()),
        'entries':list(PersonalTBRBook.all_objects.filter(personal_tbr__enrollment=enrollment).order_by('pk').values()),
        'list':list(PersonalTBR.objects.filter(enrollment=enrollment).values()),
        'books':list(BookSubmission.objects.filter(**scope).order_by('pk').values()),
        'matches':list(PersonalTBRMatch.objects.filter(**scope).order_by('pk').values()),
        'sources':list(ModifierProvenance.objects.filter(**scope).order_by('pk').values()),
        'requests':list(ReaderCorrectionRequest.objects.filter(submission__month_id=enrollment.month_id,
            submission__participant_id=enrollment.participant_id).order_by('pk').values())}
    return hashlib.sha256(json.dumps(data,sort_keys=True,default=str).encode()).hexdigest()


def _impact(enrollment):
    return totals(enrollment)


@transaction.atomic
def _run(*,enrollment,actor,operation,version,book_id=None,values=None,note='',preview=False,impact_token=''):
    from .personal_tbr import _change_staff_tbr_entry
    if not isinstance(note,str) or len(note)>2000:raise ValidationError('Use a note of up to 2000 characters.')
    # Lock the same parent as the existing D2/D3 service before state/impact reads.
    enrollment.month=ChallengeMonth.objects.select_for_update().select_related('group').get(pk=enrollment.month_id)
    state=_state(enrollment);op=_operation(operation,book_id,values,note)
    before=_impact(enrollment)
    with transaction.atomic():
        changed=_change_staff_tbr_entry(enrollment=enrollment,actor=actor,operation=operation,
            version=version,book_id=book_id,values=values)
        impact={'before':before,'after':_impact(enrollment)}
        consequential=(before['reader_total_pages']!=impact['after']['reader_total_pages']
            or before['completion_bonus_total']!=impact['after']['completion_bonus_total'])
        if preview:
            token=signing.dumps({'actor':actor.pk,'enrollment':enrollment.pk,'state':state,'operation':op,'impact':impact},salt=SALT,compress=True)
            transaction.set_rollback(True)
            return impact,token,consequential
        if consequential or impact_token:
            try:expected=signing.loads(impact_token,salt=SALT,max_age=1800)
            except (signing.BadSignature,TypeError):raise ValidationError('Review and confirm the credit change.') from None
            if expected!={'actor':actor.pk,'enrollment':enrollment.pk,'state':state,'operation':op,'impact':impact}:
                raise ValidationError('The entry or scoring impact changed. Review again.')
        receipt=AuditEvent.objects.filter(actor=actor,action='challenge_tbr.staff_updated',
            object_type='PersonalTBR',object_id=str(PersonalTBR.objects.get(enrollment=enrollment).pk)).latest('pk')
        details=json.loads(receipt.summary)
        details.update(note=note,impact=impact,requested_change=op)
        receipt.summary=json.dumps(details,default=str,sort_keys=True)
        receipt.save(update_fields=['summary'])
        return changed


def preview(**kwargs):return _run(**kwargs,preview=True)
def change(**kwargs):return _run(**kwargs)
