"""Read-only matching summaries and atomic, stale-safe unified review."""
import hashlib
import json
from django import forms
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from .discord_events import observe_book
from .models import ImmersiveRequest, ChallengeMonth, BookSubmission, BotmBook, PersonalTBRBook, BotmMatch, PersonalTBRMatch, MonthEnrollment, normalize_book_identity
from .matching_resolution import identity_evidence, identity_stamp, competing, review_submission_with_matches, _legacy_stamp_matches, assess_entries

SALT = 'northbound.unified-review.v1'


def matching_cards(submission):
    cards = []
    enrolled = MonthEnrollment.objects.filter(month=submission.month,participant=submission.participant,is_active=True).exists()
    if submission.late_approval_evidence or submission.participant.user.is_superuser or submission.is_removed or not submission.participant.is_active or not submission.participant.user.is_active or not enrolled:
        return cards
    for domain, model, field in [('botm',BotmMatch,'botm_book'),('tbr',PersonalTBRMatch,'personal_tbr_book')]:
        from .bingo_tbr import tbr_allowed
        if domain == 'tbr' and not tbr_allowed(submission):continue
        if not getattr(submission.month, 'botm_enabled' if domain == 'botm' else 'tbr_enabled'):
            continue
        books = (BotmBook.objects.filter(month=submission.month,is_retired=False) if domain == 'botm' else
                 PersonalTBRBook.objects.filter(personal_tbr__enrollment__month=submission.month,
                    personal_tbr__enrollment__participant=submission.participant,personal_tbr__confirmed_at__isnull=False))
        if domain=='tbr':
            from .bingo_tbr import tbr_allowed
            books=books.filter(pk__in=[book.pk for book in books if tbr_allowed(submission,book.pk)])
        books = list(books.select_related('catalog_book','catalog_edition__book'))
        matches = list(model.objects.filter(submission=submission).select_related(field+'__catalog_book',field+'__catalog_edition'))
        decisions = [match for match in matches if match.method == 'manual_review']
        administrative = [m for m in decisions if m.decision_evidence.get('authority') == 'administrator']
        if administrative:
            decisions = administrative
        assessed = assess_entries(submission, books, domain)
        if decisions:
            assessed = [(book,*identity_evidence(submission,book)) for book in books
                        if any(getattr(m,field+'_id') == book.pk for m in decisions)]
        for book,strength,reason in assessed:
            match = next((m for m in matches if getattr(m,field+'_id') == book.pk),None)
            state = 'automatic' if strength in {'work','exact'} else 'suggested'
            from .reader_submissions import request_data
            if match and match.status == 'pending_review' and request_data(match):
                state = 'suggested'
            duplicate = competing(model,submission,book,field,match.pk if match else None)
            if strength in {'none','conflict'} or len(assessed)>1 or duplicate:
                state = 'conflict'
            if match and match.status == 'rejected':
                state='conflict'
            if match and match.method == 'manual_review':
                if match.status == 'rejected':state='conflict';reason='A previous review rejected this relationship.'
                elif ((match.decision_evidence and match.decision_evidence.get('fingerprint') != identity_stamp(submission,book))
                      or (not match.decision_evidence and not _legacy_stamp_matches(match,submission))):
                    state='conflict';reason='The book changed after the previous matching decision.'
                elif not duplicate and len(assessed)==1:state='automatic';reason='An existing reviewer decision is preserved.'
            message = ('Credit will be checked automatically after approval.' if state == 'automatic' else
                       'Confirm only if these represent the same eligible book.' if state == 'suggested' else
                       'Matching needs elevated review. You may approve the book without this credit.')
            if state == 'conflict':
                if match and match.status == 'rejected':
                    explanation = ('The Reader withdrew this qualification selection.' if match.decision_evidence.get('reader_withdrawal')
                                   else 'A previous reviewer rejected this relationship.')
                elif duplicate:
                    explanation = 'Another submission or relationship already holds this qualification.'
                elif len(assessed)>1:
                    explanation = 'More than one challenge entry could match this book.'
                elif strength == 'conflict':
                    explanation = reason if reason.startswith(('Volume','Distinct literary')) else 'Hardcover identifies these as different books, or the saved book information is inconsistent.'
                else:
                    explanation = 'The book changed after a previous matching decision, or its identity is not supported.'
            elif state == 'suggested':
                explanation = ('The title or edition differs, or there is not enough book information to verify the match automatically.')
            else:
                explanation = message
            cards.append({'domain':domain,'label':'BOTM' if domain=='botm' else 'Personal TBR',
                'entry':book,'state':state,'message':message,'strength':strength,
                'reason':explanation,'stamp':identity_stamp(submission,book)})
    return cards


def review_state(submission):
    from .bingo_tbr import exclusive
    from .late_approval import enrollment_for, matching_configuration
    enrollment = enrollment_for(submission)
    from .prompt_reservations import prompt_state
    data = {'reader_corrections':list(submission.correction_requests.order_by('pk').values()), 'prompt_reservations':prompt_state(submission), 'submission':BookSubmission.objects.filter(pk=submission.pk).values().get(),
            'claims':list(submission.theme_claims.order_by('pk').values()),
            'immersive':list(submission.immersive_requests.order_by('pk').values()),
            'botm':list(submission.botm_matches.order_by('pk').values()),
            'tbr':list(submission.personal_tbr_matches.order_by('pk').values()),
            'cards':[(c['domain'],c['entry'].pk,c['state'],c['stamp']) for c in matching_cards(submission)],
            'lifecycle':submission.month.status, 'bingo_tbr_exclusive':exclusive(submission),
            'enrollment': (enrollment.is_active, enrollment.awaiting_scoring_team, enrollment.inactivated_at,
                           enrollment.inactive_reason, enrollment.credited_team_id) if enrollment else None,
            'periods': list(enrollment.participation_periods.order_by('pk').values()) if enrollment else [],
            'teams': list(submission.participant.team_assignments.filter(month=submission.month).order_by('pk').values()),
            'bonus_evidence': matching_configuration(submission) if enrollment and not enrollment.is_active else None}
    return hashlib.sha256(json.dumps(data,sort_keys=True,default=str).encode()).hexdigest()


def review_token(submission, actor):
    return signing.dumps({'actor':actor.pk,'submission':submission.pk,'state':review_state(submission)},salt=SALT)


def audit_permissions(actor, submission):
    """Compose existing authorities, without granting one domain another's scope."""
    from .permissions import can_review_submission,staff_correction_window
    from .immersive import can_review_immersive
    from .immersive_ui import _readable
    ordinary = (not submission.is_removed and (submission.month.status in {'active','finalizing'} or (submission.status=='approved' and staff_correction_window(actor,submission.month)))
                and can_review_submission(actor, submission))
    immersive = (not submission.is_removed and _readable(actor, submission) and can_review_immersive(submission=submission, actor=actor)
                 and (submission.immersive_requests.exists() or (submission.status == 'approved' and submission.month.immersive_enabled and submission.month.status in {'active', 'finalizing'})))
    return ordinary, immersive


def immersive_audit_rows(submission, actor):
    """Explain existing request eligibility, including a prospective base approval."""
    from copy import copy
    from .immersive import can_review_immersive, _book_eligible, _late_request_eligible
    from .permissions import is_active_floater, challenge_review_scope
    ordinary, authority = audit_permissions(actor, submission)
    rows = []
    for request in submission.immersive_requests.order_by('-requested_at', '-pk'):
        reason = ''
        approval_blocked = False
        dependency = submission.status == 'pending'
        if request.status != 'pending':
            reason = 'Recorded decision. Earned credit changes use the existing correction workflow.'
        elif not authority or not can_review_immersive(submission=submission, actor=actor):
            reason = 'Immersive review authority is required.'
        else:
            candidate = copy(submission)
            if dependency and ordinary:
                candidate.status = 'approved'
                candidate.approved_pages = submission.submitted_pages
            request.submission = candidate
            late = _late_request_eligible(request)
            if not _book_eligible(candidate, earned=late):
                reason = 'The underlying book must be approved and the Reader eligible before this request can be decided.'
            elif is_active_floater(submission.month, submission.participant_id):
                approval_blocked = True
            elif late and (challenge_review_scope(actor, submission.month) or ('',))[0] != 'challenge':
                reason = 'Challenge-wide authority is required for a departed Reader.'
        rows.append({'request': request, 'can_decide': not reason, 'blocked_reason': reason,
                     'dependency': dependency, 'approval_blocked': approval_blocked})
    return rows


def initial_prompt_review_allowed(submission, actor, claim):
    from copy import copy
    from .prompt_scoring import _allowed
    from .prompt_reservations import available_prompts, category_available
    if not audit_permissions(actor, submission)[0]:
        return False
    candidate = copy(submission)
    if candidate.status == 'pending':
        candidate.status = 'approved'
    try:
        _allowed(candidate, claim.category,actor)
        if not category_available(candidate.month, claim.category.kind,actor=actor) or not available_prompts(candidate, claim.category.kind,actor=actor).filter(pk=claim.prompt_id).exists():
            return False
    except (PermissionDenied, ValidationError):
        return False
    enrollment = MonthEnrollment.objects.filter(month=submission.month, participant=submission.participant).first()
    return bool(enrollment and not enrollment.awaiting_scoring_team and submission.participant.is_active
                and submission.participant.user.is_active and (enrollment.is_active or submission.late_approval_evidence))


def validate_review_version(current, actor, version):
    try:
        expected=signing.loads(version,salt=SALT,max_age=1800)
    except signing.BadSignature:
        raise ValidationError('This review expired. Reload the page before reviewing again.') from None
    if expected != {'actor':actor.pk,'submission':current.pk,'state':review_state(current)}:
        raise ValidationError('This submission or its matching information changed. Reload before reviewing again.')



def can_add_missing_immersive_audit(submission, actor):
    """Existing staff scope and prospective approval eligibility, without writes."""
    from copy import copy
    from .immersive import _staff, _book_eligible
    from .permissions import is_active_floater
    if (submission.status != 'pending' or not submission.month.immersive_enabled
            or submission.month.status not in {'active', 'finalizing'}
            or submission.immersive_requests.exists() or submission.late_approval_evidence
            or not audit_permissions(actor, submission)[0]
            or is_active_floater(submission.month, submission.participant_id)):
        return False
    try:
        _staff(actor, submission)
    except PermissionDenied:
        return False
    candidate=copy(submission)
    candidate.status='approved'
    candidate.approved_pages=submission.submitted_pages
    return _book_eligible(candidate)


class MatchingReviewForm(forms.Form):
    matching_version = forms.CharField(widget=forms.HiddenInput())
    confirm_botm = forms.BooleanField(required=False,label='Confirm the suggested BOTM relationship')
    confirm_tbr = forms.BooleanField(required=False,label='Confirm the suggested Personal TBR relationship')

    def __init__(self,*args,submission,actor,cards,**kwargs):
        super().__init__(*args,**kwargs)
        self.initial['matching_version']=review_token(submission,actor)
        self.immersive_rows = immersive_audit_rows(submission, actor)
        if can_add_missing_immersive_audit(submission, actor):
            self.fields['immersive_create']=forms.ChoiceField(required=False,
                choices=[('', 'Leave unchanged'),('approved','Add and approve qualification')],
                initial='',label='Missing Immersive Reading qualification',widget=forms.RadioSelect)
            self.fields['immersive_create_reason']=forms.CharField(required=False,max_length=4000,
                label='Note (optional)',widget=forms.Textarea(attrs={'rows':2}))
        for row in self.immersive_rows:
            if row['can_decide']:
                pk = row['request'].pk
                self.fields[f'immersive_{pk}'] = forms.ChoiceField(required=False,
                    choices=[('', 'Leave unchanged')] + ([] if row['approval_blocked'] else [('approved', 'Approve qualification')])
                            + [('rejected', 'Reject qualification')],
                    label='Immersive Reading decision', widget=forms.RadioSelect)
                self.fields[f'immersive_reason_{pk}'] = forms.CharField(required=False, max_length=4000,
                    label='Reason this book does not qualify for Immersive Reading',
                    help_text='Required for rejection; visible to the Reader.', widget=forms.Textarea(attrs={'rows': 2}))
                row['decision_name'] = f'immersive_{pk}'
                row['reason_name'] = f'immersive_reason_{pk}'
        for domain in ('botm','tbr'):
            if not any(c['domain']==domain and c['state']=='suggested' for c in cards):
                self.fields.pop('confirm_'+domain)

        from .prompt_reservations import reservations_ready
        from .prompt_configuration import automation_excluded
        if reservations_ready() and not automation_excluded(submission.month):
            for claim in submission.prompt_claims.filter(is_current=True,state='reserved',category__enabled=True).select_related('category'):
                if not claim.earning_evidence and initial_prompt_review_allowed(submission, actor, claim):
                    self.fields['prompt_'+claim.category.kind]=forms.ChoiceField(required=False,choices=[('', 'Leave unchanged'),('qualified','Confirm qualification'),('rejected','Reject qualification')],label=claim.category.get_kind_display()+' qualification', widget=forms.RadioSelect)
                    self.fields['prompt_reason_'+claim.category.kind]=forms.CharField(required=False,max_length=4000,label='Reason this book does not qualify for the selected '+claim.category.get_kind_display()+' prompt',widget=forms.Textarea(attrs={'rows':2}))


    def clean(self):
        data=super().clean()
        from .reader_rejections import validate_reason
        for kind in ('bingo','scavenger'):
            if data.get('prompt_'+kind)=='rejected':
                try:data['prompt_reason_'+kind]=validate_reason(data.get('prompt_reason_'+kind,''))
                except ValidationError as exc:self.add_error('prompt_reason_'+kind,exc)
        for row in self.immersive_rows:
            name = row.get('decision_name')
            if name and data.get(name) == 'rejected':
                reason = row['reason_name']
                try: data[reason] = validate_reason(data.get(reason, ''))
                except ValidationError as exc: self.add_error(reason, exc)
        return data


@transaction.atomic
@observe_book
def apply_unified_review(submission, claims, actor, reviewed_at, *, version, confirmations, prompt_decisions=None, prompt_rejection_reasons=None, immersive_decisions=None, immersive_reasons=None, immersive_create=False, immersive_create_reason=''):
    from django.contrib.auth import get_user_model
    actor = get_user_model().objects.get(pk=actor.pk)
    ChallengeMonth.objects.select_for_update().get(pk=submission.month_id)
    current=BookSubmission.objects.select_for_update(of=('self',)).select_related('month','participant__user','catalog_book','catalog_edition').get(pk=submission.pk)
    ordinary, immersive_authority = audit_permissions(actor, current)
    if not ordinary and not immersive_authority:
        raise PermissionDenied('This submission can no longer be reviewed.')
    if type(immersive_create) is not bool:
        raise ValidationError('Choose an explicit missing Immersive decision.')
    if immersive_create and (not can_add_missing_immersive_audit(current,actor) or submission.status!='approved'):
        raise ValidationError('Missing Immersive qualification requires an eligible pending book approved in this audit.')
    immersive_decisions = immersive_decisions or {}
    if (not isinstance(immersive_decisions, dict)
            or any(type(pk) is not int or value not in {'approved', 'rejected'} for pk, value in immersive_decisions.items())):
        raise ValidationError('Choose supported pending Immersive decisions.')
    requests = {r.pk: r for r in current.immersive_requests.select_for_update().filter(pk__in=immersive_decisions)}
    if set(requests) != set(immersive_decisions) or any(r.status != 'pending' for r in requests.values()):
        raise ValidationError('Only pending Immersive requests on this book may be decided.')
    fields = ('status', 'approved_pages', 'verification_url', 'review_notes', 'title', 'author',
              'book_format', 'completed_on', 'submitted_pages', 'catalog_book_id', 'catalog_edition_id',
              'scoring_catalog_edition_id', 'participant_id', 'month_id', 'is_removed', 'verification_method')
    unchanged_book = all(getattr(current, key) == getattr(submission, key) for key in fields)
    existing_themes = {c.pk: c for c in current.theme_claims.select_for_update()}
    claims = list(claims)
    if any(c.pk not in existing_themes for c in claims) or len({c.pk for c in claims}) != len(claims):
        raise ValidationError('Select distinct Theme claims belonging to this book.')
    claims = [c for c in claims if c.status != existing_themes[c.pk].status]
    from .models import ModifierProvenance
    for proposed in claims:
        saved = existing_themes[proposed.pk]
        if (saved.status != 'pending' or saved.award_finalized or saved.approved_bonus_pages
                or ModifierProvenance.objects.filter(source_type='theme_bonus', source_reference=f'theme_claim:{saved.pk}').exists()):
            raise ValidationError('Finalized Theme decisions require the signed Edit Book correction preview.')
    if not ordinary and (not unchanged_book or claims or confirmations or prompt_decisions):
        raise PermissionDenied('Only Immersive decisions are authorized in this audit.')
    if immersive_decisions and not immersive_authority:
        raise PermissionDenied('Immersive review authority is required.')
    if submission.status != 'approved' and (any(c.status == 'approved' for c in claims)
            or immersive_decisions or prompt_decisions):
        raise ValidationError('Approve the book before deciding these secondary qualifications.')
    if submission.status == 'pending' and claims:
        raise ValidationError('Approve the book before deciding Theme qualifications.')
    validate_review_version(current, actor, version)
    if current.status == 'approved' and confirmations:
        raise ValidationError('Use Qualifications for qualification decisions, or the signed Edit Book preview for approved scoring corrections.')
    if current.status=='approved' and prompt_decisions:
        eligible=set(current.prompt_claims.filter(is_current=True,state='reserved',earning_evidence={},category__enabled=True).values_list('category__kind',flat=True))
        if set(prompt_decisions)-eligible:
            raise ValidationError('Only initial pending prompt claims may be reviewed here. Earned credit changes require the signed correction preview.')
    if confirmations and submission.status != 'approved':
        raise ValidationError('Matching confirmation requires approving the book. Clear the confirmations for another decision.')
    cards=matching_cards(current);suggestions={}
    for domain in confirmations:
        candidates=[c for c in cards if c['domain']==domain and c['state']=='suggested']
        if len(candidates)!=1:
            raise ValidationError('This suggestion is no longer available. Reload, or approve without confirming matching credit.')
        from .botm_matching import synchronize_submission as botm_sync
        from .personal_tbr_matching import synchronize_submission as tbr_sync
        # Only the existing foundation generates candidates, scoped to this submission.
        (botm_sync if domain=='botm' else tbr_sync)(current)
        model,field=(BotmMatch,'botm_book') if domain=='botm' else (PersonalTBRMatch,'personal_tbr_book')
        match=model.objects.get(submission=current,**{field:candidates[0]['entry']})
        suggestions[domain]={'match_id':match.pk,'fingerprint':match.suggestion_fingerprint}
    # An independent prompt decision must not reapprove a departed Reader's
    # already-approved book or rewrite its existing review attribution.
    existing_themes=dict(current.theme_claims.values_list('pk','status'))
    unchanged_themes=all(existing_themes.get(claim.pk)==claim.status for claim in claims)
    if unchanged_book and unchanged_themes and not confirmations:
        result=current
    else:
        result=review_submission_with_matches(submission,claims,actor,reviewed_at,suggestions=suggestions)
    from .prompt_scoring import review_prompts
    review_prompts(result,actor,prompt_decisions or {},rejection_reasons=prompt_rejection_reasons)
    from .immersive import review_immersive
    for pk, decision in immersive_decisions.items():
        request = requests[pk]
        request.submission = result
        review_immersive(request=request, actor=actor, decision=decision,
                         reason=(immersive_reasons or {}).get(pk, ''))
    if immersive_create:
        # Initial decision, within the outer audit transaction/observer. Reuse
        # truthful staff provenance, current captured rate and duplicate guards.
        from .immersive_corrections import _operate
        _operate(result,actor,operation='add',reason=immersive_create_reason)
    result.refresh_from_db()
    return result
