"""Previewed staff corrections, composed from the existing Immersive services."""
import hashlib
import json
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.contrib.auth import get_user_model
from django.db import transaction
from .models import BookSubmission, ChallengeMonth, ImmersiveRequest, AuditEvent, ModifierProvenance
from .immersive import _staff, _book_eligible, review_immersive
from .permissions import is_active_floater
from .submission_corrections import _fingerprint, _reader_state
from .discord_events import observe_book_changes

SALT = 'northbound.immersive-correction.v1'


def _load(submission, actor):
    actor = get_user_model().objects.get(pk=actor.pk)
    ChallengeMonth.objects.select_for_update().get(pk=submission.month_id)
    book = BookSubmission.objects.select_for_update().select_related('month__group', 'participant__user').get(pk=submission.pk)
    if not actor.is_active:
        raise PermissionDenied('An active reviewer is required.')
    _staff(actor, book)
    return book, actor


def _state(book):
    return hashlib.sha256(json.dumps({
        'book': _fingerprint(book),
        'month': list(ChallengeMonth.objects.filter(pk=book.month_id).values()),
    }, sort_keys=True, default=str).encode()).hexdigest()


def _summary(book):
    book.refresh_from_db()
    return {'approved_pages': book.approved_pages, 'bonus_pages': book.bonus_pages,
            'scored_pages': book.final_scored_pages}


def _operate(book, actor, *, operation, reason, request_id=None):
    if not isinstance(reason, str) or len(reason) > 4000:
        raise ValidationError('Enter a note of up to 4000 characters.')
    before = _summary(book)
    request_history = list(book.immersive_requests.order_by('pk').values())
    source_history = list(ModifierProvenance.objects.filter(submission=book, source_type='immersive').order_by('pk').values())
    protected = _reader_state(book)
    protected.pop('ImmersiveRequest')
    # This domain may change only its own sources and the derived book total.
    for row in protected['reader_submissions']:
        if row['id'] == book.pk:
            row.pop('bonus_pages'); row.pop('final_scored_pages')
    protected['submission'].pop('bonus_pages'); protected['submission'].pop('final_scored_pages')
    protected.pop('ModifierProvenance')
    other_sources = list(ModifierProvenance.objects.filter(month=book.month, participant=book.participant)
        .exclude(submission=book, source_type='immersive').order_by('pk').values())
    with observe_book_changes(book):
        if operation == 'add':
            from .permissions import staff_correction_window
            if not staff_correction_window(actor,book.month) or not book.month.immersive_enabled:
                raise ValidationError('Immersive Reading is disabled or this Challenge is outside your correction authority.')
            if not _book_eligible(book) or is_active_floater(book.month, book.participant_id) or book.late_approval_evidence:
                raise ValidationError('An approved book and current eligible Reader are required.')
            if book.immersive_requests.filter(status__in=['pending', 'approved']).exists():
                raise ValidationError('A pending or approved Immersive request already exists.')
            request = ImmersiveRequest.objects.create(submission=book, requester=actor,
                captured_percent=book.month.immersive_bonus_percent)
            AuditEvent.objects.create(actor=actor, group=book.month.group, action='immersive.staff_created',
                object_type='ImmersiveRequest', object_id=str(request.pk),
                summary=json.dumps({'submission_id': book.pk, 'reader_id': book.participant_id,
                    'staff_actor_id': actor.pk, 'reason': reason.strip(), 'captured_percent': request.captured_percent}))
            review_immersive(request=request, actor=actor, decision='approved', reason=reason)
        elif operation == 'revoke':
            request = book.immersive_requests.select_for_update().filter(pk=request_id, status='approved').first()
            if request is None:
                raise ValidationError('Choose an existing approved Immersive award on this book.')
            review_immersive(request=request, actor=actor, decision='revoked', reason=reason)
        else:
            raise ValidationError('Choose Add missed qualification or Revoke existing credit.')
    current = _reader_state(book)
    current.pop('ImmersiveRequest')
    for row in current['reader_submissions']:
        if row['id'] == book.pk:
            row.pop('bonus_pages'); row.pop('final_scored_pages')
    current['submission'].pop('bonus_pages'); current['submission'].pop('final_scored_pages')
    current.pop('ModifierProvenance')
    if current != protected or other_sources != list(ModifierProvenance.objects.filter(month=book.month, participant=book.participant)
            .exclude(submission=book, source_type='immersive').order_by('pk').values()):
        raise ValidationError('This correction would change unrelated evidence. Historical review is required.')
    retained_requests = [row for row in request_history if row['id'] != request.pk]
    if retained_requests != list(book.immersive_requests.exclude(pk=request.pk).order_by('pk').values()):
        raise ValidationError('Unrelated Immersive history would change.')
    retained_sources = [row for row in source_history if row['source_reference'] != f'immersive_request:{request.pk}']
    if retained_sources != list(ModifierProvenance.objects.filter(submission=book, source_type='immersive')
            .exclude(source_reference=f'immersive_request:{request.pk}').order_by('pk').values()):
        raise ValidationError('Unrelated Immersive credit would change.')
    request.refresh_from_db()
    return {'before': before, 'after': _summary(book), 'captured_percent': request.captured_percent,
            'operation': operation}


@transaction.atomic
def preview_immersive_correction(*, submission, actor, **operation):
    book, actor = _load(submission, actor)
    state = _state(book)
    with transaction.atomic():
        impact = _operate(book, actor, **operation)
        transaction.set_rollback(True)
    token = signing.dumps({'book': book.pk, 'actor': actor.pk, 'state': state,
                          'operation': operation, 'impact': impact}, salt=SALT)
    return impact, token


@transaction.atomic
def apply_immersive_correction(*, submission, actor, token, **operation):
    book, actor = _load(submission, actor)
    try:
        expected = signing.loads(token, salt=SALT, max_age=600)
    except signing.BadSignature:
        raise ValidationError('Preview expired. Generate a fresh preview.') from None
    if (expected.get('book'), expected.get('actor'), expected.get('state'), expected.get('operation')) != (
            book.pk, actor.pk, _state(book), operation):
        raise ValidationError('The book, rate or correction changed. Preview again.')
    impact = _operate(book, actor, **operation)
    if impact != expected['impact']:
        raise ValidationError('The scoring impact changed. Nothing was saved.')
    return impact
