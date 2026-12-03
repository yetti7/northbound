import json

from django.core import signing
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import AuditEvent, ChallengeMonth, MonthEnrollment, PersonalTBR, PersonalTBRBook, normalize_book_identity


def _book_values(book):
    return {
        "position": book["position"],
        "catalog_book": book.get("catalog_book"),
        "catalog_edition": book.get("catalog_edition"),
        "title_snapshot": book["title_snapshot"],
        "author_snapshot": book["author_snapshot"],
        "page_count_snapshot": book.get("page_count_snapshot"),
        "cover_url_snapshot": book.get("cover_url_snapshot", ""),
        "source_url_snapshot": book.get("source_url_snapshot", ""),
    }


def reader_tbr_window_open(month, *, now=None):
    """Authoritative lifecycle plus hard configured timestamp, independent of registration."""
    return bool(month.status == ChallengeMonth.Status.UPCOMING
                and (month.starts_at is None or (now or timezone.now()) < month.starts_at))


def can_edit_reader_tbr(actor, enrollment, *, now=None):
    from .permissions import can_view_challenge, is_active_floater
    participant=enrollment.participant
    return bool(actor.is_authenticated and actor.is_active and not actor.is_superuser
        and participant.user_id==actor.pk and participant.is_active and participant.user.is_active
        and participant.group_id==enrollment.month.group_id and enrollment.month.group.is_active
        and enrollment.is_active and enrollment.month.tbr_enabled
        and reader_tbr_window_open(enrollment.month,now=now)
        and not is_active_floater(enrollment.month,participant.pk)
        and can_view_challenge(actor,enrollment.month))


@transaction.atomic
def replace_draft_personal_tbr(*, enrollment, books):
    """Initial registration selections obey the same hard start boundary."""
    month=ChallengeMonth.objects.select_for_update().get(pk=enrollment.month_id)
    if not reader_tbr_window_open(month):
        raise ValidationError("Reader TBR selections are locked because the Challenge has started.")
    return _replace_selection(enrollment=enrollment,books=books)


def _replace_selection(*, enrollment, books, allow_confirmed=False, stable_positions=False):
    if len(books) > 9:
        raise ValidationError("A Personal TBR may contain at most nine books.")
    personal_tbr, _ = PersonalTBR.objects.select_for_update().get_or_create(enrollment=enrollment)
    if personal_tbr.confirmed_at and not allow_confirmed:
        raise ValidationError("A confirmed Personal TBR cannot be changed.")
    confirmed_at=personal_tbr.confirmed_at
    if allow_confirmed:
        # Same controlled validation technique as the existing staff service.
        # Persisted confirmation is never cleared.
        personal_tbr.confirmed_at=None

    candidates = [PersonalTBRBook(personal_tbr=personal_tbr, **_book_values(book)) for book in books]
    positions = [candidate.position for candidate in candidates]
    if len(positions) != len(set(positions)):
        raise ValidationError("Personal TBR book positions must be unique.")
    def signature(book):
        return tuple(getattr(book, name) for name in (
            "position", "catalog_book_id", "catalog_edition_id", "title_snapshot",
            "author_snapshot", "page_count_snapshot", "cover_url_snapshot", "source_url_snapshot",
        ))
    old=list(personal_tbr.books.select_for_update())
    if stable_positions:
        by_identity={signature(book)[1:]:book for book in old}
        retained_positions={by_identity[signature(book)[1:]].position for book in candidates if signature(book)[1:] in by_identity}
        free=iter(position for position in range(1,10) if position not in retained_positions)
        for candidate in candidates:
            prior=by_identity.get(signature(candidate)[1:])
            candidate.position=prior.position if prior else next(free)
    existing = {signature(book): book for book in old}
    proposed={signature(book) for book in candidates}
    if allow_confirmed:
        from .models import PersonalTBRCompletionAward
        if proposed != set(existing) and PersonalTBRCompletionAward.objects.filter(personal_tbr=personal_tbr).exists():
            raise ValidationError("This list has frozen completion history; a protected staff correction is required.")
        for book in old:
            if signature(book) not in proposed and staff_tbr_book_lock_reason(book):
                raise ValidationError("This entry has preserved history; ask authorized staff for a protected correction.")
    retained_ids = [existing[signature(book)].pk for book in candidates if signature(book) in existing]
    personal_tbr.books.exclude(pk__in=retained_ids).delete()
    identities = set()
    catalog_ids = set()
    for candidate in candidates:
        retained = existing.get(signature(candidate))
        if retained is not None:
            candidate = retained
            candidate.personal_tbr=personal_tbr
        candidate.full_clean(validate_constraints=False)
        identity = (candidate.normalized_title, candidate.normalized_author)
        if identity in identities:
            raise ValidationError("The same title and author cannot appear twice on a Personal TBR.")
        identities.add(identity)
        if candidate.catalog_book_id:
            if candidate.catalog_book_id in catalog_ids:
                raise ValidationError("The same catalog book cannot appear twice on a Personal TBR.")
            catalog_ids.add(candidate.catalog_book_id)

    for candidate in candidates:
        if signature(candidate) not in existing:
            candidate.save()
    personal_tbr.confirmed_at=confirmed_at
    personal_tbr.save(update_fields=["updated_at"])
    _record_tbr_change(personal_tbr, enrollment.participant.user, staff=False)
    return personal_tbr


def _reader_tbr_state(tbr):
    if tbr is None:
        return None
    import hashlib
    state={'parent':PersonalTBR.objects.filter(pk=tbr.pk).values('updated_at','confirmed_at').get(),
           'books':list(tbr.books.order_by('pk').values())}
    return {'id':tbr.pk,'state':hashlib.sha256(json.dumps(state,sort_keys=True,default=str).encode()).hexdigest()}


def reader_tbr_version(tbr):
    return signing.dumps(_reader_tbr_state(tbr),salt='reader-tbr-version')


def _locked_reader_tbr(*, enrollment, actor, version):
    from django.contrib.auth import get_user_model
    month=ChallengeMonth.objects.select_for_update().select_related('group').get(pk=enrollment.month_id)
    enrollment=MonthEnrollment.objects.select_for_update().select_related('participant__user').get(pk=enrollment.pk,month=month)
    enrollment.month=month
    actor=get_user_model().objects.get(pk=actor.pk)
    if not can_edit_reader_tbr(actor,enrollment):
        raise ValidationError("Reader TBR editing is unavailable: the Challenge has started or participation is ineligible.")
    tbr=PersonalTBR.objects.select_for_update().filter(enrollment=enrollment).first()
    if tbr is not None:
        list(tbr.books.select_for_update())
    try:
        supplied=signing.loads(version,salt='reader-tbr-version')
    except (signing.BadSignature,TypeError):
        raise ValidationError("This TBR changed. Reload before saving.") from None
    if supplied!=_reader_tbr_state(tbr):
        raise ValidationError("This TBR changed. Reload before saving.")
    return enrollment,actor,tbr


@transaction.atomic
def save_reader_challenge_tbr(*, enrollment, actor, books, version=""):
    enrollment,actor,tbr=_locked_reader_tbr(enrollment=enrollment,actor=actor,version=version)
    result=_replace_selection(enrollment=enrollment,books=books,allow_confirmed=True,stable_positions=True)
    # First saved list for an already registered Reader uses the existing
    # confirmation service; existing confirmed timestamps remain unchanged.
    if result.confirmed_at is None:
        result,_=confirm_personal_tbr(enrollment=enrollment)
    if not can_edit_reader_tbr(actor,enrollment):
        raise ValidationError("The Challenge started before this TBR could be saved.")
    return result


def reader_tbr_entry_block_reason(tbr, book=None):
    from .models import PersonalTBRCompletionAward
    if tbr and PersonalTBRCompletionAward.objects.filter(personal_tbr=tbr).exists():
        return "This list has frozen completion history; a protected staff correction is required."
    if book:
        from .models import ReaderCorrectionRequest
        if ReaderCorrectionRequest.objects.filter(domain='tbr',status='pending',proposed__target_id=book.pk,submission__month_id=tbr.enrollment.month_id,submission__participant_id=tbr.enrollment.participant_id).exists():
            return 'A pending correction request uses this entry. Resolve or withdraw that request before changing the entry.'
    return staff_tbr_book_lock_reason(book) if book else ""


def _change_tbr_entry(*, enrollment, actor, tbr, operation, book_id, values, staff=False):
    """D2 mutation engine, shared after operation-specific authorization."""
    if operation not in {'add','edit','replace','remove'}:
        raise ValidationError("Choose Add, Edit, Replace or Remove.")
    if (operation=='add' and book_id is not None) or (operation!='add' and type(book_id) is not int):
        raise ValidationError("Choose the entry to change.")
    book=None
    if operation!='add':
        book=tbr.books.select_for_update().filter(pk=book_id).first() if tbr else None
        if book is None:
            raise ValidationError("This entry does not belong to your current list.")
    if not staff and (reason:=reader_tbr_entry_block_reason(tbr,book)):
        raise ValidationError(reason)
    if tbr is None:
        tbr=PersonalTBR.objects.create(enrollment=enrollment)
    old_confirmation=tbr.confirmed_at
    # Persisted confirmation never changes. Model guards remain strict outside
    # this authorized, locked operation, as in existing D1/staff corrections.
    tbr.confirmed_at=None
    fields=('id','position','catalog_book_id','catalog_edition_id','title_snapshot','author_snapshot',
            'page_count_snapshot','cover_url_snapshot','source_url_snapshot')
    before={key:getattr(book,key) for key in fields} if book else None
    from .models import ReaderCorrectionRequest
    historical=bool(book and (book.supersedes_id or book.matches.exists() or book.completion_award_snapshots.exists()
        or book.reader_selected_submissions.exists() or ReaderCorrectionRequest.objects.filter(
            domain='tbr',proposed__target_id=book.pk,submission__month_id=enrollment.month_id,
            submission__participant_id=enrollment.participant_id).exists()))
    if staff and historical and operation=='edit':
        data=_book_values({**values,'position':book.position})
        # Descriptive corrections never rewrite the identity used by earned credit.
        PersonalTBRBook.all_objects.filter(pk=book.pk).update(display_title=data['title_snapshot'],
            display_author=data['author_snapshot'],display_page_count=data['page_count_snapshot'],
            display_cover_url=data['cover_url_snapshot'])
        tbr.confirmed_at=old_confirmation
        tbr.save(update_fields=['updated_at'])
        _record_tbr_change(tbr,actor,staff=True,details={'operation':'edit','entry_id':book.pk,
            'before_display':{'title':book.effective_display_title,'author':book.effective_display_author,
                'pages':book.effective_display_page_count,'cover':book.effective_display_cover_url},
            'after_display':{'title':data['title_snapshot'],'author':data['author_snapshot'],
                'pages':data['page_count_snapshot'],'cover':data['cover_url_snapshot']}})
        book.refresh_from_db();return book
    if staff and historical and operation in {'remove','replace'}:
        PersonalTBRBook.all_objects.filter(pk=book.pk).update(is_retired=True,retired_at=timezone.now(),retired_by=actor)
        book.is_retired=True
    if operation=='remove':
        if not (staff and historical):
            book.personal_tbr=tbr
            book.delete()
        changed=None
    else:
        if not isinstance(values,dict):
            raise ValidationError("Enter a valid book selection.")
        if operation=='add':
            used=set(tbr.books.values_list('position',flat=True))
            if len(used)>=9:
                raise ValidationError("A Personal TBR may contain at most nine books.")
            position=next((n for n in range(1,10) if n not in used),None)
            if position is None:
                raise ValidationError("No available TBR position remains.")
        else:
            position=book.position
        data=_book_values({**values,'position':position})
        if staff and operation=='edit' and book.catalog_book_id:
            # Retain the existing staff title/author-versus-provider safeguard.
            for name in ('title','author'):
                if (data[name+'_snapshot'] != getattr(book,name+'_snapshot')
                        and normalize_book_identity(data[name+'_snapshot']) != normalize_book_identity(getattr(book.catalog_book,name))):
                    raise ValidationError("This identity conflicts with the linked catalog book. Use Replace for a different unused selection.")
            if data['catalog_book'] is not None and (data['catalog_book'].pk!=book.catalog_book_id
                    or getattr(data['catalog_edition'],'pk',None)!=book.catalog_edition_id):
                raise ValidationError("Use Replace to select a different catalog identity.")
            data['catalog_book']=book.catalog_book
            data['catalog_edition']=book.catalog_edition
            data['source_url_snapshot']=book.source_url_snapshot
        if operation=='edit':
            changed=book
            changed.personal_tbr=tbr
            for key,value in data.items():setattr(changed,key,value)
            # Display fields are independent snapshots; deliberate unused-entry
            # edits refresh only this entry's display, preserving custom artwork.
            changed.display_title=changed.title_snapshot
            changed.display_author=changed.author_snapshot
            changed.display_page_count=changed.page_count_snapshot
            changed.display_cover_url=changed.cover_url_snapshot
        else:
            if operation=='replace' and not (staff and historical):
                book.personal_tbr=tbr
                book.delete()
            changed=PersonalTBRBook(personal_tbr=tbr,**data)
            if operation=='replace' and staff and historical:changed.supersedes=book
        changed.save()
    tbr.confirmed_at=old_confirmation
    tbr.save(update_fields=['updated_at'])
    if old_confirmation is None and not staff:
        tbr,_=confirm_personal_tbr(enrollment=enrollment)
    after={key:getattr(changed,key) for key in fields} if changed else None
    _record_tbr_change(tbr,actor,staff=staff,details={'operation':operation,'before':before,'after':after})
    return changed


@transaction.atomic
def change_reader_tbr_entry(*, enrollment, actor, operation, version, book_id=None, values=None):
    enrollment,actor,tbr=_locked_reader_tbr(enrollment=enrollment,actor=actor,version=version)
    changed=_change_tbr_entry(enrollment=enrollment,actor=actor,tbr=tbr,operation=operation,book_id=book_id,values=values)
    if not can_edit_reader_tbr(actor,enrollment):
        raise ValidationError("The Challenge started before this entry could be saved.")
    return changed


def staff_tbr_entry_version(enrollment, tbr, actor):
    from .staff_tbr_entries import _state
    return signing.dumps({'enrollment':enrollment.pk,'actor':actor.pk,'state':_reader_tbr_state(tbr),'references':_state(enrollment)},
                         salt='staff-tbr-entry')


def can_change_staff_tbr_entry(actor,enrollment):
    from .permissions import can_manage_challenge_tbr,staff_correction_window
    return bool(actor.is_authenticated and actor.is_active and enrollment.month.tbr_enabled
                and staff_correction_window(actor,enrollment.month,planning=True) and can_manage_challenge_tbr(actor,enrollment))


@transaction.atomic
def _change_staff_tbr_entry(*, enrollment, actor, operation, version, book_id=None, values=None):
    from django.contrib.auth import get_user_model
    from django.core.exceptions import PermissionDenied
    month=ChallengeMonth.objects.select_for_update().select_related('group').get(pk=enrollment.month_id)
    enrollment=MonthEnrollment.objects.select_for_update().get(pk=enrollment.pk,month=month)
    enrollment.month=month
    actor=get_user_model().objects.get(pk=actor.pk)
    if not can_change_staff_tbr_entry(actor,enrollment):
        raise PermissionDenied("Current scoped Challenge TBR staff authority is required.")
    tbr=PersonalTBR.objects.select_for_update().filter(enrollment=enrollment).first()
    if tbr:list(tbr.books.select_for_update())
    try:
        state=signing.loads(version,salt='staff-tbr-entry')
    except (signing.BadSignature,TypeError):
        raise ValidationError("This entry form changed or expired. Reload before saving.") from None
    from .staff_tbr_entries import _state
    if state!={'enrollment':enrollment.pk,'actor':actor.pk,'state':_reader_tbr_state(tbr),'references':_state(enrollment)}:
        raise ValidationError("This list, entry or actor changed. Reload before saving.")
    from .staff_tbr_entries import reconcile_entry
    from .completion_reconciliation import correction_scope
    with correction_scope(enrollment,actor,{'tbr'}):
        changed=_change_tbr_entry(enrollment=enrollment,actor=actor,tbr=tbr,operation=operation,
                                 book_id=book_id,values=values,staff=True)
        if operation in {'remove','replace'}:
            reconcile_entry(enrollment,book_id,actor)
    if not can_change_staff_tbr_entry(actor,enrollment):
        raise PermissionDenied("Staff authority changed. Nothing was saved.")
    return changed


def protected_tbr_entry_books(actor, book):
    """Links to existing protected book corrections, never new correction authority."""
    from .models import BookSubmission
    from .submission_workspace import can_enter
    ids=set(book.matches.values_list('submission_id',flat=True))
    ids.update(book.reader_selected_submissions.values_list('pk',flat=True))
    return [submission for submission in BookSubmission.objects.filter(pk__in=ids,
        month=book.personal_tbr.enrollment.month,participant=book.personal_tbr.enrollment.participant)
        .select_related('month__group','participant__user')
        if not submission.is_removed and submission.month.status in {'active','finalizing'} and can_enter(actor,submission)]


@transaction.atomic
def confirm_personal_tbr(*, enrollment):
    """Record the registration selection; Reader editability follows Challenge start."""
    personal_tbr, _ = PersonalTBR.objects.select_for_update().get_or_create(enrollment=enrollment)
    if personal_tbr.confirmed_at:
        return personal_tbr, False
    books = list(personal_tbr.books.select_for_update())
    if len(books) > 9:
        raise ValidationError("A Personal TBR may contain at most nine books.")
    for book in books:
        book.full_clean()
    personal_tbr.confirmed_at = timezone.now()
    personal_tbr.save(update_fields=["confirmed_at", "updated_at"])
    _record_tbr_change(personal_tbr, enrollment.participant.user, staff=False)
    return personal_tbr, True


def _record_tbr_change(tbr, actor, *, staff, details=None):
    AuditEvent.objects.create(
        actor=actor, group=tbr.enrollment.month.group,
        action="challenge_tbr.staff_updated" if staff else "challenge_tbr.reader_updated",
        object_type="PersonalTBR", object_id=str(tbr.pk),
        summary=json.dumps(details,sort_keys=True,default=str) if details is not None else ("Staff-assisted Challenge TBR change." if staff else "Reader-managed Challenge TBR change."),
    )


def staff_tbr_version(tbr):
    from django.core import signing
    return signing.dumps({"id": tbr.pk, "updated": tbr.updated_at.isoformat()}, salt="staff-tbr-version") if tbr else ""


@transaction.atomic
def save_staff_challenge_tbr(*, enrollment, actor, books, complete=False, version=""):
    """Explicit, permission-checked exception; no registration, score or sync writes."""
    from django.core import signing
    from .permissions import can_manage_challenge_tbr, challenge_history_locked
    enrollment = MonthEnrollment.objects.select_for_update().select_related(
        "month__group", "participant__user"
    ).get(pk=enrollment.pk)
    if not can_manage_challenge_tbr(actor, enrollment):
        raise ValidationError("You may not manage this Reader's Challenge TBR.")
    month = enrollment.month
    from .permissions import staff_correction_window
    if not staff_correction_window(actor,month,planning=True):
        raise ValidationError("Completed and Archived Challenges are read-only.")
    if not month.tbr_enabled:
        raise ValidationError("Challenge TBR is disabled for this Challenge.")
    tbr = PersonalTBR.objects.select_for_update().filter(enrollment=enrollment).first()
    try:
        current = signing.loads(version, salt="staff-tbr-version") if version else None
    except signing.BadSignature:
        raise ValidationError("This TBR has changed. Reload before saving.")
    expected = {"id": tbr.pk, "updated": tbr.updated_at.isoformat()} if tbr else None
    if current != expected:
        raise ValidationError("This TBR has changed. Reload before saving.")
    if len(books) > 9 or [b["position"] for b in books] != list(range(1, len(books) + 1)):
        raise ValidationError("Select at most nine books in consecutive positions.")
    # Registration permits optional 0-9 lists. Staff completion requires all nine.
    if complete and tbr and tbr.confirmed_at:
        raise ValidationError("This Challenge TBR is already complete.")
    if complete and len(books) != 9:
        raise ValidationError("Save & Complete TBR requires nine valid book selections.")
    if tbr is None:
        tbr = PersonalTBR.objects.create(enrollment=enrollment)
    old = list(tbr.books.select_for_update())
    confirmed_at = tbr.confirmed_at
    # Only this in-memory parent is draft during validation; the persisted lock
    # never changes. The public model and Reader paths retain their lock guards.
    tbr.confirmed_at = None
    candidates = [PersonalTBRBook(personal_tbr=tbr, **_book_values(book)) for book in books]
    identities, catalog_ids = set(), set()
    for candidate in candidates:
        candidate.personal_tbr = PersonalTBR(enrollment=enrollment)
        candidate.full_clean(exclude=["personal_tbr"], validate_constraints=False)
        candidate.personal_tbr = tbr
        identity = (candidate.normalized_title, candidate.normalized_author)
        if identity in identities or (candidate.catalog_book_id and candidate.catalog_book_id in catalog_ids):
            raise ValidationError("The same book cannot appear twice on the Challenge TBR.")
        identities.add(identity)
        if candidate.catalog_book_id:
            catalog_ids.add(candidate.catalog_book_id)
    def signature(book):
        return tuple(getattr(book, name) for name in (
            "position", "catalog_book_id", "catalog_edition_id", "title_snapshot",
            "author_snapshot", "page_count_snapshot", "cover_url_snapshot", "source_url_snapshot",
        ))
    unchanged = {signature(book): book for book in old}
    proposed = {signature(book) for book in candidates}
    for book in old:
        if signature(book) not in proposed and (book.matches.exists() or book.completion_award_snapshots.exists() or book.reader_selected_submissions.exists()):
            raise ValidationError(
                f'“{book.title_snapshot}” has match, award or Reader selection history. Keep its selection and position unchanged; '
                "this correction would alter preserved scoring history."
            )
    retained_ids = [book.pk for key, book in unchanged.items() if key in proposed]
    tbr.books.exclude(pk__in=retained_ids).delete()
    for candidate in candidates:
        if signature(candidate) not in unchanged:
            candidate.save()
    tbr.confirmed_at = confirmed_at or (timezone.now() if complete else None)
    tbr.save(update_fields=["confirmed_at", "updated_at"])
    _record_tbr_change(tbr, actor, staff=True)
    return tbr


def staff_tbr_book_lock_reason(book):
    if book.matches.exists() or book.completion_award_snapshots.exists() or book.reader_selected_submissions.exists():
        return "This book has match, award, or Reader selection history and its title and author are locked."
    return ""


def _staff_tbr_book_state(book):
    return {
        "list": book.personal_tbr_id, "entry": book.pk,
        "list_updated": book.personal_tbr.updated_at.isoformat(),
        "values": [getattr(book, field) for field in (
            "position", "title_snapshot", "author_snapshot", "display_title",
            "display_author", "catalog_book_id", "catalog_edition_id",
        )],
    }


def staff_tbr_book_version(book):
    return signing.dumps(_staff_tbr_book_state(book), salt="staff-tbr-book-edit")


@transaction.atomic
def edit_staff_tbr_book(*, enrollment, book_id, actor, title, author, version):
    from django.core.exceptions import PermissionDenied
    from .permissions import can_manage_challenge_tbr, challenge_history_locked

    month = ChallengeMonth.objects.select_for_update().get(pk=enrollment.month_id)
    enrollment = MonthEnrollment.objects.select_for_update().get(pk=enrollment.pk, month=month)
    if not actor.is_active or not can_manage_challenge_tbr(actor, enrollment):
        raise PermissionDenied("Challenge TBR staff authority is required.")
    from .permissions import staff_correction_window
    if not staff_correction_window(actor,month,planning=True) or not month.tbr_enabled:
        raise ValidationError("This Challenge TBR cannot be edited.")
    tbr = PersonalTBR.objects.select_for_update().filter(enrollment=enrollment).first()
    book = PersonalTBRBook.objects.select_for_update().filter(pk=book_id, personal_tbr=tbr).first() if tbr else None
    try:
        expected = signing.loads(version, salt="staff-tbr-book-edit")
    except signing.BadSignature:
        expected = None
    if book is None or expected != _staff_tbr_book_state(book):
        raise ValidationError("This book changed. Reopen Edit Book before saving.")
    if reason := staff_tbr_book_lock_reason(book):
        raise ValidationError(reason)

    title, author = title.strip(), author.strip()
    normalized_title, normalized_author = map(normalize_book_identity, (title, author))
    errors = {}
    for field, value, normalized in (("title", title, normalized_title), ("author", author, normalized_author)):
        if not normalized or len(value) > 300 or len(normalized) > 300:
            errors[field] = f"Enter a valid book {field}."
    if errors:
        raise ValidationError(errors)
    before = {"title": book.title_snapshot, "author": book.author_snapshot}
    after = {"title": title, "author": author}
    if before == after:
        return False

    if book.catalog_book_id:
        for field, value in after.items():
            if value != before[field] and normalize_book_identity(value) != normalize_book_identity(getattr(book.catalog_book, field)):
                errors[field] = f"This {field} conflicts with the linked catalog book."
    if tbr.books.exclude(pk=book.pk).filter(normalized_title=normalized_title, normalized_author=normalized_author).exists():
        errors["title"] = "This title and author are already on the Personal TBR."
    if errors:
        raise ValidationError(errors)

    updates = {}
    for field, normalized in (("title", normalized_title), ("author", normalized_author)):
        if before[field] != after[field]:
            updates.update({f"{field}_snapshot": after[field], f"normalized_{field}": normalized, f"display_{field}": after[field]})
    # The regular model save protects confirmed lists. This exception changes only book text.
    PersonalTBRBook.objects.filter(pk=book.pk).update(**updates)
    tbr.save(update_fields=["updated_at"])
    AuditEvent.objects.create(
        actor=actor, group=month.group, action="challenge_tbr.book_edited",
        object_type="PersonalTBRBook", object_id=str(book.pk),
        summary=json.dumps({"challenge_id": month.pk, "personal_tbr_id": tbr.pk, "before": before, "after": after}),
    )
    return True


def change_staff_tbr_entry(**kwargs):
    from .staff_tbr_entries import change
    return change(**kwargs)
