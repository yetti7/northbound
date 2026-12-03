"""Small Reader interfaces; staff correction and review permissions stay separate."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import DatabaseError
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from .models import BookSubmission, HardcoverConnection
from . import reader_submissions as service
from .reader_book_selection import picker_groups, preview_selection
from .submission_activity import submission_timeline


def _submission(group_slug,month_pk,pk):
    return get_object_or_404(BookSubmission.objects.select_related('month__group','participant__user',
        'catalog_book','catalog_edition','scoring_catalog_edition'),pk=pk,month_id=month_pk,month__group__slug=group_slug)


def _url(s, name='reader-submission'):
    return reverse(name,args=[s.month.group.slug,s.month_id,s.pk])


@login_required
def detail(request, group_slug, month_pk, pk):
    s=_submission(group_slug,month_pk,pk)
    if not service.owns(request.user,s):
        raise PermissionDenied
    error=''
    if request.method=='POST':
        if request.POST.get('action')=='withdraw-correction':
            from . import reader_corrections
            from .models import ReaderCorrectionRequest
            item=get_object_or_404(ReaderCorrectionRequest,pk=request.POST.get('request_id'),submission=s)
            try:reader_corrections.withdraw(item=item,actor=request.user)
            except ValidationError as exc:messages.error(request,' '.join(exc.messages))
            else:messages.success(request,'Correction request withdrawn. Existing credit is unchanged.')
            return redirect(_url(s))
        try:
            if s.status=='approved':
                from .reader_corrections import create
                domain=request.POST.get('domain')
                if domain not in service.DOMAINS:raise ValidationError('Choose BOTM or Personal TBR.')
                target=service.selected_book(s,request.user,domain,request.POST.get('target'))
                create(submission=s,actor=request.user,domain=domain,data={'version':request.POST.get('version'),'operation':'add','target':str(target.pk)})
            else:
                service.request_qualification(submission=s,actor=request.user,domain=request.POST.get('domain'),
                    token=request.POST.get('target'),state=request.POST.get('version'))
        except PermissionDenied:
            raise
        except (ValidationError,DatabaseError) as exc:
            error=' '.join(exc.messages) if isinstance(exc,ValidationError) else 'Another update prevented saving. Reload before trying again.'
        else:
            messages.success(request,'Correction requested. Existing credit is unchanged.' if s.status=='approved' else 'Qualification request saved for review. No credit has been awarded.')
            return redirect(_url(s))
        s=service.load(s.pk)
    elif request.method!='GET':
        return HttpResponse('Use GET or POST.',status=405)
    return render(request,'core/reader_submission.html',{'submission':s,'month':s.month,'error':error,
        'can_reader_edit':service.can_edit_reader(request.user,s),'qualification_groups':service.qualifications(s,request.user),
        'correction_requests':s.correction_requests.select_related('requested_by','reviewed_by').order_by('-requested_at','-pk'),'can_request_correction':s.status=='approved' and service.eligible(request.user,s),
        'request_version':service.version(s,request.user),'timeline':submission_timeline(request.user,s)})


@login_required
def edit(request,group_slug,month_pk,pk):
    s=_submission(group_slug,month_pk,pk)
    if s.status=='approved':
        return _edit_approved(request,s)
    if not service.eligible(request.user,s,editing=True):
        raise PermissionDenied('Only your eligible Pending submission can be edited.')
    if request.method=='POST' and request.POST.get('action') in {'search','link','editions','edition'}:
        from .views import _submission_catalog_action
        return _submission_catalog_action(request,s.month)
    feedback=[]
    if request.method=='POST':
        # Feedback is read-only. Real selection evidence is checked under lock on save.
        preview_data={key:request.POST.get(key,'') for key in ('title','author','catalog_selection')}
        try:
            feedback=preview_selection(data=preview_data,month=s.month,participant=s.participant,actor=request.user,allow_finalizing=True)
            for item in feedback:
                if request.POST.get(item['domain']+'_choice'):
                    item['message']='Your selection will request qualification review when you Save Submission. No credit is guaranteed.'
        except ValidationError:
            if request.POST.get('action')=='intent-preview':
                return JsonResponse({'ok':False,'message':'Check the Hardcover selection or use manual entry.'},status=400)
        if request.POST.get('action')=='intent-preview':
            return JsonResponse({'ok':True,'feedback':feedback})
    form=service.PendingReaderForm(request.POST or None,month=s.month,instance=s)
    if request.method=='POST':
        if request.POST.get('action')=='qualification-preview' or 'qualification-preview' in request.GET:
            form.is_valid()
        elif form.is_valid():
            try:
                saved=service.save_pending(submission=s,actor=request.user,data=request.POST)
            except PermissionDenied:
                # A reviewer may have decided the book while the form was open.
                return HttpResponse('This submission is no longer eligible for Reader editing. Nothing was saved.',status=409)
            except (ValidationError,DatabaseError) as exc:
                form.add_error(None,' '.join(exc.messages) if isinstance(exc,ValidationError) else 'Another update prevented saving. Reload before trying again.')
            else:
                messages.success(request,'Submission saved. It remains Pending for review.')
                return redirect(_url(saved))
    elif request.method!='GET':
        return HttpResponse('Use GET or POST.',status=405)
    form.initial['version']=service.version(service.load(s.pk),request.user)
    selection_data=request.POST.copy() if request.method=='POST' else {}
    if request.method=='GET':
        for domain in service.DOMAINS:
            selected=service.requested_entry_id(s,domain)
            if not selected:
                model,field=service.DOMAINS[domain]
                original=getattr(s,'selected_'+domain+'_book_id')
                if original and model.objects.filter(submission=s,status='pending_review',**{field+'_id':original}).exists():
                    selected=original
            if selected:
                selection_data['selected_'+domain]=selected

    return render(request,'core/reader_submission_edit.html',{'form':form,'submission':s,'month':s.month,
        'cancel_url':_url(s),'picker_preview_url':_url(s,'reader-submission-edit'),'qualification_feedback':feedback,'hardcover_available':HardcoverConnection.objects.filter(group=s.month.group,is_valid=True).exists(),
        'challenge_book_groups':picker_groups(month=s.month,participant=s.participant,actor=request.user,
            data=selection_data,allow_finalizing=True)})


def _edit_approved(request,submission):
    if not service.can_edit_reader(request.user,submission):raise PermissionDenied('Reader editing is unavailable for this book.')
    if request.method not in {'GET','POST'}:return HttpResponse('Use GET or POST.',status=405)
    form=service.ApprovedReaderForm(request.POST if request.method=='POST' else None,submission=submission,
        initial={'version':service.version(submission,request.user)})
    if request.method=='POST' and form.is_valid():
        try:saved=service.save_approved(submission=submission,actor=request.user,data=request.POST)
        except PermissionDenied:return HttpResponse('This book is no longer available for Reader editing. Nothing was saved.',status=409)
        except (ValidationError,DatabaseError) as exc:
            form.add_error(None,' '.join(exc.messages) if isinstance(exc,ValidationError) else 'Another update prevented saving. Reload and try again.')
        else:
            messages.success(request,'Book details saved. Approved credit is unchanged.')
            return redirect(_url(saved))
    return render(request,'core/reader_submission_edit.html',{'form':form,'submission':submission,
        'month':submission.month,'approved_details':True,'cancel_url':_url(submission)})


@login_required
def correction_request(request,group_slug,month_pk,pk):
    from . import reader_corrections as corrections
    from .models import ReaderCorrectionRequest
    s=_submission(group_slug,month_pk,pk)
    if not corrections.eligible(request.user,s):raise PermissionDenied('Only your eligible approved book can receive correction requests.')
    if request.method not in {'GET','POST'}:return HttpResponse('Use GET or POST.',status=405)
    domain=request.POST.get('domain',request.GET.get('domain','pages'))
    if domain not in ReaderCorrectionRequest.Domain.values:return HttpResponse('Choose a correction type.',status=400)
    query=request.GET.get('q','').strip()
    form=corrections.RequestForm(request.POST if request.method=='POST' else None,book=s,domain=domain,query=query,initial={'version':service.version(s,request.user)})
    if request.method=='POST' and form.is_valid():
        try:corrections.create(submission=s,actor=request.user,domain=domain,data=request.POST,query=query)
        except (ValidationError,DatabaseError) as exc:form.add_error(None,' '.join(exc.messages) if isinstance(exc,ValidationError) else 'Another update prevented saving. Reload and try again.')
        else:
            messages.success(request,'Correction requested. Your approved credit stays unchanged until approval.')
            return redirect(_url(s))
    return render(request,'core/reader_correction_request.html',{'form':form,'submission':s,'month':s.month,'domain':domain,'domains':ReaderCorrectionRequest.Domain.choices,'query':query,'searchable':domain in service.DOMAINS,'cancel_url':_url(s)})
