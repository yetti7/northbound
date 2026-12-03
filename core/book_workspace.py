"""Shared book workspace adapters; decisions remain in existing domain services."""
from copy import copy
from django import forms
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.urls import reverse
from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth import get_user_model
from .models import BookSubmission, ChallengeMonth, MonthTheme, ThemeClaim, PromptClaim
from .forms import SubmissionCorrectionForm
from .permissions import can_edit_submission, can_review_submission
from .submission_corrections import (correction_version, preview_correction, apply_previewed_correction,
                                    correct_pending_for_audit)
from .submission_review_matching import (review_token, validate_review_version, apply_unified_review)
from .discord_events import observe_book
from .submission_workspace import operation_url, section_url


class PendingAuditEditForm(forms.Form):
    title = forms.CharField(max_length=300)
    author = forms.CharField(max_length=200)
    book_format = forms.ChoiceField(choices=BookSubmission.Format.choices, label='Reading format')
    recorded_pages = forms.IntegerField(min_value=1, label='Recorded Pages')
    completed_on = forms.DateField(widget=forms.DateInput(attrs={'type':'date'}), label='Completed on')
    reference_url = forms.URLField(required=False, max_length=1000, label='Reader reference URL')
    themes = forms.ModelMultipleChoiceField(queryset=MonthTheme.objects.none(), required=False, widget=forms.CheckboxSelectMultiple)

    def __init__(self, *args, submission, **kwargs):
        super().__init__(*args, **kwargs)
        self.submission = submission
        self.original = {k: getattr(submission, 'submitted_pages' if k == 'recorded_pages' else k)
                         for k in ('title','author','book_format','recorded_pages','completed_on','reference_url')}
        self.initial.update(self.original)
        self.fields['book_format'].disabled = submission.verification_method != 'manual'
        claims = list(submission.theme_claims.select_related('theme'))
        self.original_themes = {c.theme_id for c in claims if c.status != 'rejected'}
        self.initial['themes'] = list(self.original_themes)
        self.fields['themes'].queryset = submission.month.themes.filter(
            Q(is_active=True,is_visible=True) | Q(pk__in=[c.theme_id for c in claims]))
        self.new_theme_rows=[]
        for theme in self.fields['themes'].queryset:
            if theme.pk not in {c.theme_id for c in claims}:
                decision=f'new_theme_decision_{theme.pk}'
                reason=f'new_theme_reason_{theme.pk}'
                self.fields[decision]=forms.ChoiceField(required=False,choices=[('','Leave unchanged'),('approved','Approve qualification'),('rejected','Reject qualification')],widget=forms.RadioSelect)
                self.fields[reason]=forms.CharField(required=False,max_length=4000,label='Rejection reason',widget=forms.Textarea(attrs={'rows':2}))
                self.new_theme_rows.append({'theme':theme,'decision':self[decision],'reason':self[reason]})
            if theme.prompt:
                name = f'theme_response_{theme.pk}'
                self.fields[name] = forms.CharField(required=False, label=theme.prompt, widget=forms.Textarea(attrs={'rows':2}))
                self.initial[name] = next((c.response for c in claims if c.theme_id == theme.pk), '')
        from .prompt_reservations import available_prompts, category_available
        for kind in ('bingo','scavenger'):
            if not category_available(submission.month,kind): continue
            self.fields[kind+'_prompt'] = forms.ModelChoiceField(queryset=available_prompts(submission,kind),
                required=False,label='Bingo prompt' if kind=='bingo' else 'Scavenger Hunt book prompt')
            self.fields[kind+'_prompt'].label_from_instance = lambda p: f'{p.number}. {p.description}'
            claim = submission.prompt_claims.filter(is_current=True,category__kind=kind).first()
            self.initial[kind+'_prompt'] = claim.prompt_id if claim else None

    def clean(self):
        cleaned=super().clean()
        selected={t.pk for t in cleaned.get('themes',[])}
        for row in self.new_theme_rows:
            name=row['decision'].name
            decision=cleaned.get(name)
            if decision and row['theme'].pk not in selected:
                self.add_error(name,'Select this Theme before deciding its qualification.')
            if decision=='rejected' and not cleaned.get(row['reason'].name,'').strip():
                self.add_error(row['reason'].name,'Explain the reason for rejection.')
        return cleaned

    def changes(self):
        values = {k:v for k,v in self.cleaned_data.items() if k in self.original and v != self.original[k]}
        selected = {t.pk for t in self.cleaned_data['themes']}
        responses = {t.pk:self.cleaned_data.get(f'theme_response_{t.pk}','') for t in self.cleaned_data['themes']}
        if selected != self.original_themes:
            values['theme_ids'] = sorted(selected)
        for claim in self.submission.theme_claims.all():
            if claim.theme_id in responses and responses[claim.theme_id] != claim.response:
                values['theme_responses'] = responses
        if selected != self.original_themes:
            values['theme_responses'] = responses
        for kind in ('bingo','scavenger'):
            if kind+'_prompt' in self.fields:
                selected = self.cleaned_data.get(kind+'_prompt')
                pk = selected.pk if selected else None
                if pk != self.initial[kind+'_prompt']:
                    values[kind+'_prompt_id'] = pk
        decisions={row['theme'].pk:{'status':self.cleaned_data[row['decision'].name],
                    'reason':self.cleaned_data.get(row['reason'].name,'')}
                   for row in self.new_theme_rows if self.cleaned_data.get(row['decision'].name)}
        if decisions:values['new_theme_decisions']=decisions
        return values


class WorkspaceCorrectionForm(SubmissionCorrectionForm):
    book_format = forms.ChoiceField(choices=BookSubmission.Format.choices, label='Reading format')
    recorded_pages = forms.IntegerField(min_value=1, label='Recorded Pages')
    reference_url = forms.URLField(required=False, max_length=1000, label='Reader reference URL')
    verification_url = forms.URLField(required=False, max_length=1000, label='Verification URL')
    review_notes = forms.CharField(required=False,widget=forms.Textarea(attrs={'rows':2}))

    def __init__(self, *args, submission, actor, **kwargs):
        self.correction_actor=actor
        self.extra_original = {k:getattr(submission,'submitted_pages' if k=='recorded_pages' else k)
                               for k in ('book_format','recorded_pages','reference_url','verification_url','review_notes')}
        super().__init__(*args,instance=submission,month=submission.month,**kwargs)
        self.initial.update(self.extra_original)
        # Legacy correction clients may omit newly exposed fields; omission
        # preserves their recorded values rather than clearing reader evidence.
        if self.is_bound:
            self.data=self.data.copy()
            for name,value in self.extra_original.items():
                if self.add_prefix(name) not in self.data:
                    self.data[self.add_prefix(name)]='' if value is None else value
        chosen = self.data.get(self.add_prefix('edition'), '') if self.is_bound else None
        if str(chosen).isdecimal():
            from .models import CatalogEdition
            self.fields['edition'].queryset = CatalogEdition.objects.filter(pk__in=[int(chosen), self.original_edition_id or 0])
        self.fields['submitted_pages'].label = 'Approved Pages' if self.original_status == 'approved' else 'Recorded Pages'
        self.fields['book_format'].disabled = submission.verification_method != 'manual'
        if self.fields['book_format'].disabled:
            self.fields['book_format'].help_text = 'Format follows the verified Hardcover edition.'
        if not can_review_submission(actor,submission):
            self.fields.pop('review_notes')
        if self.original_status != 'approved':
            self.fields['submitted_pages'].widget = forms.HiddenInput()
        self.fields['manual_page_override'].widget = forms.HiddenInput()
        for kind in ('bingo','scavenger'):
            if kind+'_prompt' in self.fields:self.fields[kind+'_prompt'].help_text=''
            decision='prompt_decision_'+kind
            if decision in self.fields:
                self.fields[decision].widget=forms.RadioSelect()
                self.fields[decision].choices=[('','Leave unchanged'),('qualified','Restore'),('rejected','Remove')]
                self.fields[decision].help_text=''
                self.initial[decision]=''
                self.fields[decision].label='Bingo decision' if kind=='bingo' else 'Scavenger Hunt decision'

    def correction_changes(self):
        values = super().correction_changes()
        if 'page_count' in values:
            value = values.pop('page_count')
            values['approved_page_count' if self.original_status=='approved' else 'recorded_pages'] = value
        for k, old in self.extra_original.items():
            if k in self.fields and self.cleaned_data[k] != old:
                values[k] = self.cleaned_data[k]
        # Omitted decisions stay independent; unchanged selections need no resave.
        if set(values.get('theme_ids',[]))==self.original_theme_ids:
            responses={claim.theme_id:claim.response for claim in self.instance.theme_claims.all()}
            if all(responses.get(key,'')==value for key,value in values.get('theme_responses',{}).items()):
                values.pop('theme_ids',None);values.pop('theme_responses',None)
        for kind in ('bingo','scavenger'):
            key=kind+'_prompt_id'
            if key in values and values[key]==self.instance.prompt_claims.filter(
                    is_current=True,category__kind=kind).values_list('prompt_id',flat=True).first():values.pop(key)
        return values


from .administrative_matching import CreditForm


class WorkspaceCreditForm(CreditForm):
    """Plain actions over existing assign/reassign/reverse/restore services."""
    def __init__(self,*args,submission,domain,**kwargs):
        super().__init__(*args,submission=submission,domain=domain,**kwargs)
        self.submission=submission;self.domain=domain
        choices=([('reassign','Change'),('reverse','Remove')] if self.current_match else [('assign','Add')])
        # Retain supported old inline POST values; new controls use plain actions.
        if self.is_bound and self.data.get(self.add_prefix('operation'))=='restore':
            choices.append(('restore','Add'))
        self.fields['operation'].widget=forms.RadioSelect()
        self.fields['operation'].choices=choices
        if not self.current_match:self.fields['operation'].widget=forms.HiddenInput()
        self.fields['operation'].label='Action'
        self.fields['reason'].label='Note (optional)'
        self.fields['entry'].label='Choose book'
        self.fields['entry'].required=False
        self.initial['operation']='reassign' if self.current_match else 'assign'
        self.initial['entry']=None
        if self.is_bound and self.data.get(self.add_prefix('operation'))=='reverse' and self.current_match:
            self.data=self.data.copy()
            self.data[self.add_prefix('entry')]=getattr(self.current_match,'botm_book_id' if domain=='botm' else 'personal_tbr_book_id')

    def clean(self):
        cleaned=super().clean()
        if cleaned.get('operation')!='reverse' and not cleaned.get('entry'):
            self.add_error('entry','Choose a book.')
        return cleaned

    def operation_data(self,domain):
        values=super().operation_data(domain)
        if values['operation']=='assign':
            from .models import BotmMatch,PersonalTBRMatch
            model,field=(BotmMatch,'botm_book') if domain=='botm' else (PersonalTBRMatch,'personal_tbr_book')
            if model.objects.filter(submission=self.submission,**{field+'_id':values['entry_id']},
                    status='rejected',method='manual_review').exists():values['operation']='restore'
        return values


class ImmersiveCorrectionForm(forms.Form):
    operation = forms.ChoiceField(choices=[('add','Add missed qualification'),('revoke','Revoke approved credit')],widget=forms.HiddenInput())
    request_id = forms.IntegerField(required=False,widget=forms.HiddenInput())
    reason = forms.CharField(required=False,max_length=4000,label='Note (optional)',widget=forms.Textarea(attrs={'rows':2}))
    preview_token = forms.CharField(required=False,widget=forms.HiddenInput())
    confirm = forms.BooleanField(required=False,label='Confirm this correction and its scoring impact')

    def values(self):
        values = {k:self.cleaned_data[k] for k in ('operation','reason')}
        if self.cleaned_data['operation']=='revoke': values['request_id']=self.cleaned_data['request_id']
        return values


@transaction.atomic
@observe_book
def save_pending_audit(*, submission, actor, changes, claims, reviewed_at, **review):
    """Validate the original token, correct the locked pending record, then review."""
    actor = get_user_model().objects.get(pk=actor.pk)
    ChallengeMonth.objects.select_for_update().get(pk=submission.month_id)
    current = BookSubmission.objects.select_for_update().select_related('month__group','participant__user').get(pk=submission.pk)
    if not can_review_submission(actor,current) or current.status!='pending':
        raise PermissionDenied('Current pending-book review authority is required.')
    validate_review_version(current,actor,review.pop('version'))
    changes=dict(changes)
    new_decisions=changes.pop('new_theme_decisions',{})
    original_ids=set(current.theme_claims.values_list('theme_id',flat=True))
    corrected = correct_pending_for_audit(submission=current,actor=actor,changes=changes)
    claims=list(claims)
    for theme_id,decision in new_decisions.items():
        if theme_id in original_ids:
            raise ValidationError('Only newly selected Themes use a new selection decision.')
        claim=corrected.theme_claims.get(theme_id=theme_id,status='pending')
        claim.status=decision['status'];claim.rejection_reason=decision['reason']
        claims.append(claim)
    proposed = copy(corrected)
    for field in ('status','approved_pages','verification_url','review_notes'):
        setattr(proposed,field,getattr(submission,field))
    return apply_unified_review(proposed,claims,actor,reviewed_at,version=review_token(corrected,actor),**review)


def qualification_effects(preview,submission):
    """Changed qualification labels, without record IDs or unchanged history."""
    result=[]
    before,after=preview['before'],preview['after']
    names=dict(submission.month.themes.values_list('pk','name'))
    old={c['theme_id']:c['status'] for c in before['claims']}
    new={c['theme_id']:c['status'] for c in after['claims']}
    for pk in sorted(set(old)|set(new)):
        if old.get(pk)!=new.get(pk):result.append({'label':names.get(pk,'Theme'),
            'value':f"{old.get(pk,'Not selected')} → {new.get(pk,'Removed')}"})
    for key,label in [('PersonalTBRMatch','Personal TBR'),('BotmMatch','Book of the Month')]:
        def status(state):return 'Qualified' if any(row['submission_id']==submission.pk and row['is_qualifying'] for row in state[key]) else 'Not qualified'
        if status(before)!=status(after):result.append({'label':label,'value':status(before)+' → '+status(after)})
    for kind,label in [('bingo','Bingo'),('scavenger','Scavenger Hunt')]:
        def prompt(state):
            state=state.get('prompt_reservations',{})
            ids={row['id'] for row in state.get('categories',[]) if row['kind']==kind}
            claims=[row for row in state.get('claims',[]) if row['submission_id']==submission.pk and row['category_id'] in ids and row['is_current']]
            return ', '.join(row['state'].replace('_',' ') for row in claims) or 'Not selected'
        if prompt(before)!=prompt(after):result.append({'label':label,'value':prompt(before)+' → '+prompt(after)})
    return result


def protected_workspace(request, submission):
    """Prepare inline shared correction forms; never fold protected writes into Save Audit."""
    from .administrative_matching import CreditForm, can_manage_credit, preview_credit, apply_credit
    from .immersive import can_review_immersive, _book_eligible
    from .immersive_corrections import preview_immersive_correction, apply_immersive_correction
    from .permissions import is_active_floater
    from .submission_management import preview_effects
    action = request.POST.get('audit_action') if request.method=='POST' else None
    if action and action not in {'book-preview','book-apply','immersive-preview','immersive-apply','credit-preview','credit-apply'}:
        raise ValidationError('Choose an available workspace action.')
    context = {'protected_action': action, 'protected_books': None, 'protected_immersive': None, 'protected_credit': []}
    args=[submission.month.group.slug,submission.month_id,submission.pk]
    context['audit_post_url']=operation_url(request,'submission-review',args)
    editable = can_edit_submission(request.user,submission)
    if editable and (submission.status != 'pending' or submission.modifier_provenance.exists() or not can_review_submission(request.user,submission)):
        bound=action in {'book-preview','book-apply'}
        form=WorkspaceCorrectionForm(request.POST if bound else None,submission=copy(submission),actor=request.user,
            prefix='correction',initial={'version':correction_version(submission,request.user)})
        entry={'form':form,'preview':None,'responses':[form[n] for n in form.fields if n.startswith('theme_response_')]}
        context['protected_books']=entry
        if bound and form.is_valid():
            try:
                changes=form.correction_changes()
                if 'catalog_edition_id' in changes:
                    raise ValidationError('Use the verified Hardcover edition tool in Edit Book for provider verification.')
                from .submission_corrections import score_neutral_changes, correct_submission
                if score_neutral_changes(submission,changes) is not None:
                    correct_submission(submission=submission,actor=request.user,changes=changes,version=form.cleaned_data['version'])
                    messages.success(request,'Book updated.')
                    return context,redirect(section_url(request,submission,'review'))
                if action=='book-apply':
                    apply_previewed_correction(submission=submission,actor=request.user,changes=changes,
                        version=form.cleaned_data['version'],preview_token=form.cleaned_data['preview_token'],
                        confirm_approved=True,confirm_work=True)
                    messages.success(request,'Book correction saved. The audit has refreshed.')
                    return context, redirect(section_url(request,submission,'review'))
                preview=preview_correction(submission=submission,actor=request.user,changes=changes,version=form.cleaned_data['version'])
                from .submission_corrections import descriptive_preview_is_neutral
                if descriptive_preview_is_neutral(preview,changes):
                    apply_previewed_correction(submission=submission,actor=request.user,changes=changes,
                        version=form.cleaned_data['version'],preview_token=preview['token'],
                        confirm_approved=True,confirm_work=True)
                    messages.success(request,'Book updated.')
                    return context,redirect(section_url(request,submission,'review'))
                data=form.data.copy();data['correction-preview_token']=preview['token']
                entry['form']=WorkspaceCorrectionForm(data,submission=copy(submission),actor=request.user,prefix='correction')
                entry['preview']=preview;entry['effects']=qualification_effects(preview,submission)
                entry['field_changes']=[{'label':label,'before':preview['before']['submission'].get(key),
                    'after':preview['after']['submission'].get(key)} for key,label in
                    [('book_format','Reading format'),('reference_url','Reader reference URL'),
                     ('verification_url','Verification URL'),('review_notes','Review notes'),('completed_on','Completed on')]
                    if preview['before']['submission'].get(key)!=preview['after']['submission'].get(key)]
            except ValidationError as exc:
                form.add_error(None,' '.join(exc.messages));entry['form']=form
    elif action in {'book-preview','book-apply'}:
        raise PermissionDenied('Book correction authority is required.')
    immersive_allowed=can_review_immersive(submission=submission,actor=request.user)
    existing=submission.immersive_requests.filter(status='approved').first()
    from .permissions import staff_correction_window
    new_allowed=(staff_correction_window(request.user,submission.month) and submission.month.immersive_enabled
                 and _book_eligible(submission) and not submission.late_approval_evidence
                 and not is_active_floater(submission.month,submission.participant_id)
                 and not submission.immersive_requests.filter(status__in=['pending','approved']).exists())
    if immersive_allowed and (existing or new_allowed):
        bound=action in {'immersive-preview','immersive-apply'}
        form=ImmersiveCorrectionForm(request.POST if bound else None,prefix='ir',
            initial={'operation':'revoke' if existing else 'add','request_id':existing.pk if existing else None})
        entry={'form':form,'preview':None,'label':'Immersive Reading','current':existing,'operation_label':'Remove' if existing else 'Add'}
        context['protected_immersive']=entry
        if bound and form.is_valid():
            try:
                values=form.values()
                if action=='immersive-apply':
                    apply_immersive_correction(submission=submission,actor=request.user,token=form.cleaned_data['preview_token'],**values)
                    messages.success(request,'Immersive correction saved. The audit has refreshed.')
                    return context,redirect(section_url(request,submission,'review'))
                impact,token=preview_immersive_correction(submission=submission,actor=request.user,**values)
                data=form.data.copy();data['ir-preview_token']=token
                entry['form']=ImmersiveCorrectionForm(data,prefix='ir');entry['preview']=impact
            except ValidationError as exc:
                form.add_error(None,' '.join(exc.messages));entry['form']=form
    elif action in {'immersive-preview','immersive-apply'}:
        raise PermissionDenied('This Immersive correction is unavailable.')
    credit=can_manage_credit(request.user,submission) and submission.status=='approved' and not submission.is_removed and staff_correction_window(request.user,submission.month)
    for domain,label in [('botm','Book of the Month'),('tbr','Personal TBR')]:
        if not credit or not getattr(submission.month,domain+'_enabled'): continue
        bound=action in {'credit-preview','credit-apply'} and request.POST.get('credit_domain')==domain
        form=WorkspaceCreditForm(request.POST if bound else None,submission=submission,domain=domain,prefix=domain)
        form.initial['operation']='reassign' if form.current_match else 'assign'
        entry={'form':form,'domain':domain,'label':label,'preview':None,'current':form.current_match,
               'available':form.fields['entry'].queryset.exists()}
        if domain=='tbr':
            from .models import MonthEnrollment
            from .personal_tbr import can_change_staff_tbr_entry
            enrollment=MonthEnrollment.objects.filter(month=submission.month,participant=submission.participant).first()
            if enrollment and can_change_staff_tbr_entry(request.user,enrollment):
                entry['manage_url']=reverse('staff-challenge-tbr',args=[submission.month.group.slug,submission.month_id,submission.participant_id])
        context['protected_credit'].append(entry)
        if bound and form.is_valid():
            try:
                values=form.operation_data(domain)
                if action=='credit-apply':
                    apply_credit(submission=submission,actor=request.user,token=form.cleaned_data['preview_token'],**values)
                    messages.success(request,'Qualification corrected. The audit has refreshed.')
                    return context,redirect(section_url(request,submission,'review'))
                impact,token=preview_credit(submission=submission,actor=request.user,**values)
                data=form.data.copy();data[domain+'-preview_token']=token
                entry['form']=WorkspaceCreditForm(data,submission=submission,domain=domain,prefix=domain);entry['preview']=impact
            except ValidationError as exc:
                form.add_error(None,' '.join(exc.messages));entry['form']=form
    if action in {'credit-preview','credit-apply'} and not any(e['domain']==request.POST.get('credit_domain') for e in context['protected_credit']):
        raise PermissionDenied('This credit correction is unavailable.')
    return context, None
