"""Permission-aware submission presentation; operations stay in their existing services."""
from copy import copy
from urllib.parse import urlencode, urlsplit, parse_qsl
from django.shortcuts import render
from django.urls import reverse, resolve
from .models import BookSubmission, MonthEnrollment, TeamAssignment, BotmMatch, PersonalTBRMatch
from .permissions import can_edit_submission, can_review_submission, staff_correction_window
from .administrative_matching import can_manage_credit
from .navigation_context import contextual_url, unpack

SECTIONS=(('review','Book workspace'),('edit','Edition & advanced details'),('history','History'))


def can_enter(actor, submission):
    # Identical to the existing Manage GET authorization. Not a new staff predicate.
    return bool(can_edit_submission(actor,submission) or can_manage_credit(actor,submission)
                or (actor.is_active and actor.is_superuser))


def operation_url(request,name,args):
    """Preserve only an authenticated, same-context signed origin on a form action."""
    url=reverse(name,args=args)
    token=request.GET.get('nav','')
    destination=copy(request);destination.resolver_match=resolve(url)
    if token and unpack(destination,token):
        url+='?'+urlencode({'nav':token})
    return url


def section_url(request,submission,section='overview',**query):
    url=reverse('submission-manage',args=[submission.month.group.slug,submission.month_id,submission.pk])
    return contextual_url(request,url+'?'+urlencode({'section':section,**query}))


def query_url(url,**query):
    parts=urlsplit(url);values=dict(parse_qsl(parts.query));values.update(query)
    return parts._replace(query=urlencode(values)).geturl()


def audit_return_url(request, submission):
    data = unpack(request, request.GET.get('nav', ''))
    if data and data['name'] == 'review-queue':
        url = reverse(data['name'], kwargs=data['kwargs'])
        return url + ('?' + urlencode(data['query']) if data['query'] else '')
    if request.POST.get('workspace_return') == '1':
        return section_url(request, submission, 'review')
    return reverse('review-queue', args=[submission.month.group.slug, submission.month_id])


def state_return_url(request,submission):
    if can_enter(request.user,submission):
        return section_url(request,submission)
    from .submission_activity import submission_timeline
    if submission_timeline(request.user,submission) is not None:
        return operation_url(request,'submission-history',[submission.month.group.slug,submission.month_id,submission.pk])
    return submission.month.get_absolute_url()


def immersive_context(actor, submission):
    from .immersive_ui import _readable
    from .immersive import can_request_immersive, can_review_immersive, review_queue_requests
    if not _readable(actor,submission):
        return {'claims':[],'can_request':False,'readable':False}
    claims=list(submission.immersive_requests.select_related('reviewed_by','revoked_by').order_by('-requested_at','-pk'))
    reviewable=set(review_queue_requests(actor=actor,month=submission.month).filter(submission=submission).values_list('pk',flat=True))
    for claim in claims:
        claim.can_review=claim.pk in reviewable
        claim.can_revoke=claim.status=='approved' and can_review_immersive(submission=submission,actor=actor)
        claim.can_withdraw=claim.status=='pending' and claim.requester_id==actor.pk and submission.month.status!='archived'
    return {'claims':claims,'can_request':can_request_immersive(submission=submission,actor=actor),'readable':True}


def qualification_overview(actor, submission):
    """Read-only presentation of existing features, never an activation or decision."""
    from .prompt_progress import categories, reporting_scope
    from .prompt_reservations import reservations_ready, category_available
    from .prompt_configuration import automation_excluded
    month=submission.month
    prompt_claims=list(submission.prompt_claims.filter(is_current=True).select_related('category','prompt'))
    configured=list(month.prompt_categories.all())
    prompts=[]
    labels={'reserved':'Pending confirmation','qualified':'Qualified','rejected':'Rejected',
            'released':'Released','withdrawn':'Withdrawn','voided':'Voided'}
    for kind,label in [('bingo','Bingo'),('scavenger','Scavenger Hunt')]:
        claims=[claim for claim in prompt_claims if claim.category.kind==kind]
        category=next((category for category in configured if category.kind==kind),None)
        if not claims and not (category and category.enabled):
            continue
        operational=bool(category and category_available(month,kind,actor=actor))
        if automation_excluded(month):
            availability='Unavailable: this Challenge is excluded from automated prompts.'
        elif not category or not category.enabled:
            availability='Recorded history only; this category is disabled.'
        elif not reservations_ready():
            availability='Recorded history only; prompt workflows are unavailable.'
        elif month.status in {'draft','upcoming'}:
            availability='Available when the Challenge is Active.'
        elif not staff_correction_window(actor,month):
            availability='Read-only in this Challenge lifecycle stage.'
        elif not operational:
            availability='No active prompts are configured.'
        else:
            availability='Available. Prompt qualification requires an approved book and staff confirmation.'
        prompts.append({'label':label,'operational':operational,'availability':availability,
            'book_prompts':bool(category and category.prompts.filter(submission_type='book',is_active=True).exists()),
            'claims':[{'number':claim.prompt.number,'status':labels.get(claim.state,claim.state)} for claim in claims],
            'separate_photos':bool(kind=='scavenger' and category and category.prompts.filter(submission_type='photo',is_active=True).exists())})
    theme_claims=list(submission.theme_claims.select_related('theme'))
    return {'themes':theme_claims,'show_themes':bool(theme_claims) or month.themes.filter(is_active=True,is_visible=True).exists(),
            'prompts':prompts,'prompt_report':bool(categories(month).exists() and reporting_scope(actor,month) is not None)}


def workspace_context(request,submission,section):
    from .submission_activity import submission_timeline
    from .submission_review_matching import matching_cards
    from .reader_submissions import request_data, version
    actor=request.user;month=submission.month
    args=[month.group.slug,month.pk,submission.pk]
    review=can_review_submission(actor,submission)
    editable=can_edit_submission(actor,submission)
    active=not submission.is_removed and staff_correction_window(actor,month)
    credit=can_manage_credit(actor,submission)
    cards=matching_cards(submission)
    card_map={(c['domain'],c['entry'].pk):c for c in cards}
    groups=[];requests=[]
    for domain,label,model,field in [('botm','Book of the Month',BotmMatch,'botm_book'),('tbr','Personal TBR',PersonalTBRMatch,'personal_tbr_book')]:
        matches=list(model.objects.filter(submission=submission).select_related(field,'reviewer'))
        rows=[]
        can_adjudicate=review and active
        for match in matches:
            book=getattr(match,field);requested=bool(request_data(match));card=card_map.get((domain,book.pk))
            row={'match':match,'entry':book,'requested':requested,'card':card,'withdrawn':bool(match.decision_evidence.get('reader_withdrawal'))}
            if match.status=='pending_review' and can_adjudicate and not requested:
                route='botm-match-review' if domain=='botm' else 'personal-tbr-match-review'
                if submission.status=='approved' and card and card['state']!='conflict' and not match.conflict_reason:
                    row['confirm_url']=operation_url(request,route,[month.group.slug,month.pk,match.pk,'confirm'])
                row['reject_url']=operation_url(request,route,[month.group.slug,month.pk,match.pk,'reject'])
            if credit and active and submission.status=='approved' and getattr(month,'botm_enabled' if domain=='botm' else 'tbr_enabled'):
                operation='reverse' if match.is_qualifying else 'restore' if match.status=='rejected' and match.method=='manual_review' else None
                if operation:
                    row['correction_url']=section_url(request,submission,'review')+'#qualification-'+domain
                    row['correction_label']='Remove qualification' if operation=='reverse' else 'Restore qualification'
            if requested and match.status=='pending_review' and review and active:
                from .matching_resolution import identity_stamp
                stale=request_data(match).get('fingerprint')!=identity_stamp(submission,book)
                requests.append({'domain':domain,'label':label,'match':match,'book':book,
                    'can_approve':submission.status=='approved' and not stale and bool(card) and card['state']!='conflict' and not match.conflict_reason,
                    'can_reject':not stale,'blocked_reason':'The requested identity changed; authorized correction review is required.' if stale else ''})
            rows.append(row)
        suggestions=[c for c in cards if c['domain']==domain and not any(getattr(m,field+'_id')==c['entry'].pk for m in matches)]
        status=('Qualified' if any(m.is_qualifying for m in matches) else 'Pending review' if any(m.status=='pending_review' for m in matches)
                else 'Rejected / withdrawn' if any(m.status=='rejected' for m in matches) else 'No qualification')
        groups.append({'domain':domain,'label':label,'enabled':getattr(month,'botm_enabled' if domain=='botm' else 'tbr_enabled'),'rows':rows,'suggestions':suggestions,'status':status})
    assignment=TeamAssignment.objects.filter(month=month,participant=submission.participant,ended_at__isnull=True).select_related('team').first()
    enrollment=MonthEnrollment.objects.filter(month=month,participant=submission.participant).select_related('credited_team').first()
    team=assignment.team if assignment else enrollment.credited_team if enrollment else None
    immersive=immersive_context(actor,submission)
    return {'active':section,'navigation':[{'key':key,'label':label,'url':section_url(request,submission,key)} for key,label in SECTIONS],
        'overview_url':section_url(request,submission),'edit_url':section_url(request,submission,'edit'),
        'qualifications_url':section_url(request,submission,'qualifications'),'review_url':section_url(request,submission,'review'),
        'history_url':section_url(request,submission,'history'),'review_post_url':operation_url(request,'submission-review',args),
        'edit_post_url':operation_url(request,'submission-editor',args),'credit_url':operation_url(request,'submission-credit',args),
        'immersive_post_url':operation_url(request,'submission-immersive',args),
        'void_url':operation_url(request,'submission-remove',args)+('&' if '?' in operation_url(request,'submission-remove',args) else '?')+'workspace=1',
        'restore_url':operation_url(request,'submission-restore',args)+('&' if '?' in operation_url(request,'submission-restore',args) else '?')+'workspace=1',
        'can_edit':editable,'can_review':review and active,'can_credit':credit,'credit_enabled':credit and active and submission.status=='approved' and (month.botm_enabled or month.tbr_enabled),
        'team':team,'groups':groups,'reader_requests':requests,'reader_request_version':version(submission,actor) if requests else '',
        'immersive':immersive,'timeline':submission_timeline(actor,submission,request.GET.get('page')),
        'pending_themes':submission.theme_claims.filter(status='pending').count() if review else None,
        'conflicts':any(c['state']=='conflict' for c in cards),
        'read_only':not active,'can_view_notes':review or actor.is_superuser,
        'qualifications':qualification_overview(actor,submission)}


def render_workspace(request,template,context,section):
    context=dict(context)
    saved=BookSubmission.objects.select_related('month__group','participant__user','catalog_book','catalog_edition').get(pk=context['submission'].pk)
    context['workspace']=workspace_context(request,saved,section)
    context['workspace']['submission']=saved
    args=[saved.month.group.slug,saved.month_id,saved.pk]
    for key,route in [('focused_book_url','submission-fix-book'),('focused_pages_url','submission-fix-pages'),('advanced_url','submission-edit')]:
        context[key]=operation_url(request,route,args)
    timeline=context['workspace']['timeline']
    if timeline:
        page=timeline['page']
        if page.has_previous():context['workspace']['history_previous']=section_url(request,saved,'history',page=page.previous_page_number())
        if page.has_next():context['workspace']['history_next']=section_url(request,saved,'history',page=page.next_page_number())
    context.setdefault('month',context['submission'].month)
    return render(request,template,context)
