"""Durable Reader proposals; all credit application stays in existing domain services."""
import hashlib
import json
from copy import copy
from django import forms
from django.contrib.auth import get_user_model
from django.core import signing
from django.core.exceptions import PermissionDenied,ValidationError
from django.db import transaction,DatabaseError
from django.db.models import Q
from django.utils import timezone
from .models import (ReaderCorrectionRequest as Request,BookSubmission,MonthEnrollment,
    AuditEvent,MonthTheme,ThemeClaim,ImmersiveRequest,ChallengePrompt,PersonalTBRMatch,BotmMatch)
from . import reader_submissions as reader
from .submission_corrections import _fingerprint,correction_version,correct_submission
from .permissions import can_edit_submission,staff_correction_window

SALT='northbound.reader-correction-review.v1'

def eligible(actor,book):
    return book.status=='approved' and reader.eligible(actor,book)

def baseline(book):
    data={'book':_fingerprint(book),'month':list(type(book.month).objects.filter(pk=book.month_id).values()),
          'enrollment':list(MonthEnrollment.objects.filter(month_id=book.month_id,participant_id=book.participant_id).values()),
          'teams':list(book.participant.team_assignments.filter(month_id=book.month_id).order_by('pk').values())}
    return hashlib.sha256(json.dumps(data,sort_keys=True,default=str).encode()).hexdigest()

def can_review(actor,item):
    book=item.submission
    if book.status!='approved' or book.is_removed or not staff_correction_window(actor,book.month):return False
    if item.domain=='immersive':
        from .immersive import can_review_immersive
        return can_review_immersive(submission=book,actor=actor)
    if item.domain=='theme' and item.proposed.get('operation')=='add' and book.theme_claims.filter(theme_id=item.proposed.get('target_id'),status='pending').exists():
        from .permissions import can_review_submission
        return can_review_submission(actor,book)
    if item.domain in {'bingo','scavenger'}:
        from .permissions import can_review_submission
        return can_edit_submission(actor,book) and can_review_submission(actor,book)
    if item.domain in reader.DOMAINS:
        from .administrative_matching import can_manage_credit
        return can_manage_credit(actor,book)
    return can_edit_submission(actor,book)

def pending_for(actor,month):
    query=Request.objects.filter(submission__month=month,status='pending').select_related('submission__month__group','submission__participant__user','requested_by')
    return query.filter(pk__in=[item.pk for item in query if can_review(actor,item)])

class TargetChoice(forms.ModelChoiceField):
    def label_from_instance(self,obj):
        if hasattr(obj,'title_snapshot'):return obj.title_snapshot+' — '+obj.author_snapshot
        if hasattr(obj,'number'):return str(obj.number)+'. '+obj.description
        return obj.name

class RequestForm(forms.Form):
    version=forms.CharField(widget=forms.HiddenInput())
    def __init__(self,*args,book,domain,query='',**kwargs):
        super().__init__(*args,**kwargs)
        self.book,self.domain=book,domain
        self.unavailable_reason=''
        if domain not in Request.Domain.values:raise ValidationError('Choose a correction type.')
        if domain=='pages':self.fields['value']=forms.IntegerField(min_value=1,max_value=2147483647,label='Requested Recorded Pages',initial=book.submitted_pages)
        elif domain=='date':self.fields['value']=forms.DateField(label='Requested completion date',initial=book.completed_on,widget=forms.DateInput(attrs={'type':'date'}))
        else:
            self.fields['operation']=forms.ChoiceField(choices=[('add','Add or change qualification'),('remove','Remove qualification')])
            if domain in reader.DOMAINS:
                model,field=reader.DOMAINS[domain]
                values=[b for b in reader.available_books(book,domain) if not model.objects.filter(**{field:b},is_qualifying=True).exclude(submission=book).exists()]
                ids=[b.pk for b in values if not query or query.casefold() in (b.title_snapshot+' '+b.author_snapshot).casefold()]
                target_model=model._meta.get_field(field).remote_field.model
                targets=target_model.objects.filter(pk__in=ids).order_by('position','pk')
                self.fields['target']=TargetChoice(queryset=targets,label='Book selection')
            elif domain=='theme':
                targets=book.month.themes.filter(Q(is_active=True,is_visible=True,starts_on__lte=book.completed_on,ends_on__gte=book.completed_on)|Q(pk__in=book.theme_claims.values('theme_id'))).distinct()
                self.fields['target']=TargetChoice(queryset=targets,label='Theme')
                self.fields['response']=forms.CharField(required=False,max_length=4000,label='Theme response (if required)',widget=forms.Textarea(attrs={'rows':2}))
            elif domain in {'bingo','scavenger'}:
                from .prompt_reservations import available_prompts
                self.fields['target']=TargetChoice(required=False,queryset=available_prompts(book,domain).filter(submission_type='book'),label='Book prompt')
        if domain=='tbr':
            from .bingo_tbr import tbr_allowed
            if not tbr_allowed(book):
                self.unavailable_reason='This Challenge allows Bingo or Personal TBR for the same book, not both. This book already has a Bingo selection.'
                for field in self.fields.values():field.disabled=True
    def clean(self):
        data=super().clean()
        if self.errors:return data
        if self.domain=='pages' and data['value']==self.book.submitted_pages:self.add_error('value','Enter a different Recorded Pages value.')
        if self.domain=='date' and (not self.book.month.starts_on or not self.book.month.ends_on or not self.book.month.starts_on<=data['value']<=self.book.month.ends_on):self.add_error('value','Choose a date within this Challenge.')
        if self.domain=='date' and data['value']==self.book.completed_on:self.add_error('value','Choose a different completion date.')
        if self.domain=='date' and self.book.started_on and data['value']<self.book.started_on:self.add_error('value','Completion must be on or after the reading start date.')
        if self.domain in {'bingo','scavenger'} and data['operation']=='add' and not data.get('target'):self.add_error('target','Choose a book prompt.')
        if self.unavailable_reason:self.add_error(None,self.unavailable_reason)
        return data
    def payload(self):
        if self.domain in {'pages','date'}:return {'value':str(self.cleaned_data['value']) if self.domain=='date' else self.cleaned_data['value']}
        values={'operation':self.cleaned_data['operation']}
        target=self.cleaned_data.get('target')
        if target:values.update(target_id=target.pk,target_label=self.fields['target'].label_from_instance(target))
        if self.domain=='theme':values['response']=self.cleaned_data.get('response','')
        return values

def _validate_request(book,domain,values):
    if domain in reader.DOMAINS:
        model,field=reader.DOMAINS[domain]
        from .matching_intent import eligible_entry
        target=eligible_entry(book,domain,values['target_id'])
        if values['operation']=='remove' and not model.objects.filter(submission=book,**{field:target},is_qualifying=True).exists():raise ValidationError('Only current credit can be removed.')
        if values['operation']=='add' and model.objects.filter(submission=book,**{field:target},is_qualifying=True).exists():raise ValidationError('This book selection already qualifies. Choose another selection or Remove.')
        if model.objects.filter(**{field:target},is_qualifying=True).exclude(submission=book).exists():raise ValidationError('Another book already holds this qualification.')
        if domain=='tbr' and values['operation']=='add':
            from .prompt_reservations import assert_tbr_allowed
            assert_tbr_allowed(book,entry_id=target.pk)
    if domain=='immersive':
        if values['operation']=='add' and (not book.month.immersive_enabled or book.immersive_requests.filter(status='approved').exists()):raise ValidationError('Immersive Reading is disabled or this book already qualifies.')
        if values['operation']=='remove' and not book.immersive_requests.filter(status='approved').exists():raise ValidationError('This book has no approved Immersive credit to remove.')
    if domain=='theme':
        theme=MonthTheme.objects.get(pk=values['target_id'],month=book.month)
        claim=book.theme_claims.filter(theme=theme).first()
        if values['operation']=='remove' and (not claim or claim.status=='rejected'):raise ValidationError('Choose an existing Theme qualification.')
        if values['operation']=='add':
            if claim and claim.status=='approved':raise ValidationError('This Theme already qualifies.')
            if not theme.starts_on<=book.completed_on<=theme.ends_on:raise ValidationError('This Theme does not cover the book completion date.')
            if theme.prompt and not (claim.response if claim else values.get('response','')).strip():raise ValidationError('Answer the Theme prompt.')
            if claim and values.get('response') and values['response']!=claim.response:raise ValidationError('The existing Theme response is retained. Leave the response blank to use it.')
    if domain in {'bingo','scavenger'}:
        from .prompt_reservations import _validate_prompt
        if values['operation']=='add':_validate_prompt(book,domain,values['target_id'])
        elif not book.prompt_claims.filter(is_current=True,category__kind=domain).exists():raise ValidationError('This book has no prompt qualification to remove.')

@transaction.atomic
def create(*,submission,actor,domain,data,query=''):
    actor=get_user_model().objects.get(pk=actor.pk);book=reader.load(submission.pk,lock=True)
    if not eligible(actor,book):raise PermissionDenied('Only your eligible approved book can receive a correction request.')
    reader.check_version(book,actor,data.get('version'))
    if domain in reader.DOMAINS:
        legacy_model,_=reader.DOMAINS[domain]
        if any(reader.request_data(match) for match in legacy_model.objects.filter(submission=book,status='pending_review')):
            raise ValidationError('An earlier qualification request is awaiting review. Ask staff to resolve it before requesting a replacement.')
    if Request.objects.filter(submission=book,domain=domain,status='pending').exists():raise ValidationError('A request for this correction is already awaiting review. Withdraw it before submitting a replacement.')
    form=RequestForm(data,book=book,domain=domain,query=query)
    if not form.is_valid():raise ValidationError([str(e) for errors in form.errors.values() for e in errors])
    proposed=form.payload();_validate_request(book,domain,proposed)
    original={k:str(getattr(book,k)) if k=='completed_on' else getattr(book,k) for k in ('submitted_pages','approved_pages','completed_on')}
    if domain in reader.DOMAINS:
        model,field=reader.DOMAINS[domain]
        current=model.objects.filter(submission=book,is_qualifying=True).select_related(field).first()
        original['qualification']=str(getattr(current,field).title_snapshot) if current else 'None'
    elif domain=='theme':
        current=book.theme_claims.filter(theme_id=proposed['target_id']).select_related('theme').first()
        original['qualification']=(current.theme.name+' · '+current.get_status_display()) if current else 'None'
    elif domain=='immersive':
        current=book.immersive_requests.filter(status__in=['pending','approved']).first()
        original['qualification']=current.get_status_display() if current else 'None'
    elif domain in {'bingo','scavenger'}:
        current=book.prompt_claims.filter(category__kind=domain,is_current=True).select_related('prompt').first()
        original['qualification']=(str(current.prompt.number)+'. '+current.prompt.description+' · '+current.get_state_display()) if current else 'None'
        if proposed['operation']=='remove' and current:
            proposed['target_id']=current.prompt_id
            proposed['target_label']=str(current.prompt.number)+'. '+current.prompt.description
    history={'status':'pending','actor_id':actor.pk,'at':timezone.now().isoformat()}
    item=Request.objects.create(submission=book,requested_by=actor,domain=domain,proposed=proposed,original=original,baseline=baseline(book),decision_history=[history])
    _audit(item,actor,'requested')
    return item

def _audit(item,actor,action):
    AuditEvent.objects.create(actor=actor,group=item.submission.month.group,object_type='BookSubmission',object_id=str(item.submission_id),
        action='submission.correction_'+action,summary=json.dumps({'request_id':item.pk,'domain':item.domain,'requested_by':item.requested_by_id,'proposed':item.proposed,'original':item.original,'decision':item.decision_history[-1]},sort_keys=True,default=str))

def _decision(item,actor,status,note='',impact=None):
    item.status=status;item.reviewed_by=actor;item.reviewed_at=timezone.now();item.decision_note=note
    item.decision_history=[*item.decision_history,{'status':status,'actor_id':actor.pk,'at':item.reviewed_at.isoformat(),'note':note,'impact':impact}]
    item.save();_audit(item,actor,status)

@transaction.atomic
def withdraw(*,item,actor):
    actor=get_user_model().objects.get(pk=actor.pk);book=reader.load(item.submission_id,lock=True)
    item=Request.objects.select_for_update().get(pk=item.pk)
    if not eligible(actor,book) or item.requested_by_id!=actor.pk:raise PermissionDenied('Only the requesting Reader may withdraw this pending request.')
    if item.status!='pending':raise ValidationError('This request has already been decided.')
    item.submission=book;_decision(item,actor,'withdrawn')


def suggested_pages(item):
    book=item.submission
    return item.proposed['value'] if book.submitted_pages==book.approved_pages else book.approved_pages

class ReviewForm(forms.Form):
    token=forms.CharField(required=False,widget=forms.HiddenInput())
    note=forms.CharField(required=False,max_length=4000,label='Note (optional)',widget=forms.Textarea(attrs={'rows':2}))
    def __init__(self,*args,item,**kwargs):
        kwargs.setdefault('auto_id',f'correction-{item.pk}-%s')
        super().__init__(*args,**kwargs)
        if item.domain=='pages':self.fields['approved_pages']=forms.IntegerField(min_value=1,max_value=2147483647,label='Proposed Approved Pages',initial=suggested_pages(item))
    def options(self):return {'note':self.cleaned_data.get('note',''),'approved_pages':self.cleaned_data.get('approved_pages')}

def _summary(book):
    book.refresh_from_db()
    from .completion_reconciliation import totals
    return {**{key:getattr(book,key) for key in ('submitted_pages','approved_pages','bonus_pages','final_scored_pages','completed_on')},**totals(book)}

def _run(item,actor,options):
    book=item.submission;domain=item.domain;payload=item.proposed
    _validate_request(book,domain,payload)
    changes={}
    if domain=='pages':
        changes={'recorded_pages':payload['value']}
        if options['approved_pages']!=book.approved_pages:changes['approved_page_count']=options['approved_pages']
    elif domain=='date':changes={'completed_on':payload['value']}
    elif domain in reader.DOMAINS:
        from .administrative_matching import _operate_credit
        model,field=reader.DOMAINS[domain]
        current=model.objects.filter(submission=book,is_qualifying=True).first()
        old=model.objects.filter(submission=book,**{field+'_id':payload['target_id']}).first()
        op='reverse' if payload['operation']=='remove' else 'reassign' if current else 'restore' if old and old.status=='rejected' and old.method=='manual_review' else 'assign'
        values={'domain':domain,'entry_id':payload['target_id'],'reason':options['note']}
        if op=='reassign':values['source_entry_id']=getattr(current,field+'_id')
        _operate_credit(book,actor,operation=op,**values);return
    elif domain=='immersive':
        from .immersive_corrections import _operate
        from .immersive import review_immersive
        pending=book.immersive_requests.filter(status='pending').first()
        if payload['operation']=='add' and pending:review_immersive(request=pending,actor=actor,decision='approved',reason=options['note'])
        else:
            current=book.immersive_requests.filter(status='approved').first()
            _operate(book,actor,operation='add' if payload['operation']=='add' else 'revoke',reason=options['note'],request_id=current.pk if current else None)
        return
    elif domain=='theme':
        theme_id=payload['target_id'];claim=book.theme_claims.filter(theme_id=theme_id).first()
        selected=set(book.theme_claims.exclude(status='rejected').values_list('theme_id',flat=True))
        if payload['operation']=='remove':selected.discard(theme_id)
        else:selected.add(theme_id)
        changes={'theme_ids':sorted(selected),'theme_responses':{theme_id:payload.get('response','')}}
        if payload['operation']=='add' and claim and claim.status=='pending':
            from .submission_corrections import _theme_plan
            from .scoring import decide_pending_themes
            _theme_plan(book,changes)
            proposed=copy(claim);proposed.status='approved'
            decide_pending_themes(book,[proposed],actor,timezone.now());return
    elif domain in {'bingo','scavenger'}:
        changes={domain+'_prompt_id':payload.get('target_id') if payload['operation']=='add' else None}
        if payload['operation']=='add':changes['prompt_decisions']={domain:'qualified'}
    from .submission_corrections import preview_correction,apply_previewed_correction
    version=correction_version(book,actor)
    plan=preview_correction(submission=book,actor=actor,changes=changes,version=version,_request_transaction=True)
    apply_previewed_correction(submission=book,actor=actor,changes=changes,version=version,preview_token=plan['token'],confirm_approved=True,confirm_work=True,_request_transaction=True)


def _state(item):
    return [item.pk,item.status,item.baseline,item.proposed,item.decision_history]

def _authorized(item,actor):
    if not can_review(actor,item):raise PermissionDenied('Current correction authority is required.')
    if item.status!='pending':raise ValidationError('This correction has already been decided.')

def review_identity(item,actor):return signing.dumps({'request':_state(item),'actor':actor.pk},salt=SALT+'.identity',compress=True)

@transaction.atomic
def preview(*,item,actor,options):
    actor=get_user_model().objects.get(pk=actor.pk);book=reader.load(item.submission_id,lock=True)
    item=Request.objects.get(pk=item.pk);item.submission=book;_authorized(item,actor)
    if not reader.eligible(item.requested_by,book,correction_reviewer=actor):raise ValidationError('Reader participation changed. The request needs to be replaced.')
    current_state=baseline(book)
    from .discord_events import observe_book_changes
    with transaction.atomic():
        before=_summary(book)
        with observe_book_changes(book):_run(item,actor,options)
        impact={'before':before,'after':_summary(book)}
        transaction.set_rollback(True)
    impact=json.loads(json.dumps(impact,default=str))
    token=signing.dumps({'request':_state(item),'actor':actor.pk,'current_state':current_state,'options':options,'impact':impact},salt=SALT,compress=True)
    return impact,token

@transaction.atomic
def decide(*,item,actor,decision,token,options,identity):
    actor=get_user_model().objects.get(pk=actor.pk);book=reader.load(item.submission_id,lock=True)
    item=Request.objects.select_for_update().get(pk=item.pk);item.submission=book;_authorized(item,actor)
    try:expected=signing.loads(identity,salt=SALT+'.identity',max_age=1800)
    except (signing.BadSignature,TypeError):raise ValidationError('Review expired. Reload this book.') from None
    if expected!={'request':_state(item),'actor':actor.pk}:raise ValidationError('The request changed. Reload before deciding.')
    if decision=='reject':_decision(item,actor,'rejected',options['note']);return
    if decision!='approve':raise ValidationError('Choose Approve or Reject.')
    try:expected=signing.loads(token,salt=SALT,max_age=600)
    except (signing.BadSignature,TypeError):raise ValidationError('Impact review expired. Reload before approving.') from None
    impact,_=preview(item=item,actor=actor,options=options)
    if expected!={'request':_state(item),'actor':actor.pk,'current_state':baseline(book),'options':options,'impact':impact}:raise ValidationError('The proposed values or scoring impact changed. Refresh the summary before approving.')
    from .discord_events import observe_book_changes
    with observe_book_changes(book):_run(item,actor,options)
    actual=json.loads(json.dumps({'before':impact['before'],'after':_summary(book)},default=str))
    if actual!=impact:raise ValidationError('The scoring impact changed. Nothing was saved.')
    _decision(item,actor,'approved',options['note'],impact)


def review_row(item,actor,data=None):
    item.submission=reader.load(item.submission_id)
    form=ReviewForm(data,item=item)
    options={'note':'','approved_pages':suggested_pages(item) if item.domain=='pages' else None}
    if data is not None:
        # Token is generated by the preview, not an input required for its refresh.
        form.fields['token'].required=False
        if form.is_valid():options=form.options()
    row={'item':item,'form':form,'identity':review_identity(item,actor),'impact':None,'error':'','updated':baseline(item.submission)!=item.baseline}
    if data is None or form.is_valid():
        try:
            impact,token=preview(item=item,actor=actor,options=options)
            row['impact']=impact
            form.initial['token']=token
            if form.is_bound:
                form.data=form.data.copy();form.data['token']=token
        except (ValidationError,PermissionDenied,DatabaseError) as exc:
            row['error']='Another update prevented the impact review. Reload and try again.' if isinstance(exc,DatabaseError) else ' '.join(getattr(exc,'messages',[str(exc)]))
    return row



def workspace(request,book):
    from django.shortcuts import get_object_or_404,redirect
    from django.http import JsonResponse,HttpResponseForbidden
    from django.template.loader import render_to_string
    from django.contrib import messages
    from .submission_workspace import operation_url,section_url,audit_return_url
    action=request.POST.get('correction_action') if request.method=='POST' else None
    url=operation_url(request,'submission-review',[book.month.group.slug,book.month_id,book.pk])
    if action:
        item=get_object_or_404(Request,pk=request.POST.get('request_id'),submission=book)
        if not can_review(request.user,item):return {},HttpResponseForbidden('This correction is outside your current authority.')
        if action=='preview':
            row=review_row(item,request.user,request.POST)
            html=render_to_string('core/includes/correction_request_review.html',{'row':row,'correction_post_url':url},request=request)
            if request.headers.get('X-Requested-With')=='XMLHttpRequest':return {},JsonResponse({'html':html})
            return {'correction_reviews':[row],'correction_post_url':url},None
        form=ReviewForm(request.POST,item=item)
        if action=='reject':form.fields.pop('approved_pages',None)
        if form.is_valid():
            try:decide(item=item,actor=request.user,decision=action,token=form.cleaned_data['token'],options=form.options(),identity=request.POST.get('identity',''))
            except (ValidationError,PermissionDenied,DatabaseError) as exc:
                explanation='Another update prevented saving. Reload and try again.' if isinstance(exc,DatabaseError) else ' '.join(getattr(exc,'messages',[str(exc)]))
                messages.error(request,'Nothing was changed. '+explanation)
                return {},redirect(section_url(request,book,'review'))
            messages.success(request,'Correction '+('approved.' if action=='approve' else 'rejected. Existing credit is unchanged.'))
            return {},redirect(audit_return_url(request,book))
        messages.error(request,'Check the proposed Approved Pages and note before deciding.')
        return {},redirect(section_url(request,book,'review'))
    rows=[review_row(item,request.user) for item in book.correction_requests.filter(status='pending').select_related('requested_by') if can_review(request.user,item)]
    return {'correction_reviews':rows,'correction_post_url':url},None
