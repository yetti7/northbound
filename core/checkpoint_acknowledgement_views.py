from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_POST

from .checkpoint_acknowledgements import (
    AcknowledgementBusy, RETRY_AFTER_SECONDS, acknowledge_checkpoints,
    can_acknowledge_checkpoints, visible_checkpoint_results,
)
from .models import ChallengeMonth


def authorized_month(user, month_id):
    month = get_object_or_404(ChallengeMonth.objects.select_related('group'), pk=month_id)
    if not can_acknowledge_checkpoints(user, month):
        raise Http404
    return month


def acknowledgement_busy_response():
    # No request/context processors: rendering Needs Attention while SQLite is
    # locked would query the DB again, exceed the budget and risk another error.
    body = render_to_string('core/checkpoint_acknowledge_busy.html', {
        'return_url': reverse('needs-attention'),
    })
    response = HttpResponse(body, status=503)
    response['Retry-After'] = str(RETRY_AFTER_SECONDS)
    response['Cache-Control'] = 'no-store'
    return response


@transaction.non_atomic_requests
@login_required
@require_POST
def acknowledge_checkpoint(request, month_id, pk):
    try:
        acknowledge_checkpoints(request.user, month_id, result_ids=[pk])
    except PermissionDenied:
        raise Http404 from None
    except AcknowledgementBusy:
        return acknowledgement_busy_response()
    return redirect('needs-attention')


@transaction.non_atomic_requests
@login_required
@require_http_methods(['GET', 'POST'])
def acknowledge_all_checkpoints(request, month_id):
    if request.method == 'GET':
        month = authorized_month(request.user, month_id)
        results = visible_checkpoint_results(request.user, month).filter(
            acknowledgement__isnull=True,
        ).select_related('participant__user', 'checkpoint')
        return render(request, 'core/checkpoint_acknowledge_all.html', {
            'month': month, 'results': results,
        })
    if request.POST.get('confirm') != 'yes':
        return HttpResponseBadRequest('Confirm acknowledgement of these checkpoints.')
    try:
        ids = {int(value) for value in request.POST.getlist('result_ids')}
    except (TypeError, ValueError):
        return HttpResponseBadRequest('Invalid checkpoint selection.')
    try:
        count = acknowledge_checkpoints(request.user, month_id, result_ids=ids)
    except PermissionDenied:
        raise Http404 from None
    except AcknowledgementBusy:
        return acknowledgement_busy_response()
    messages.success(request, f'Acknowledged {count} progress checkpoint notification(s).')
    return redirect('needs-attention')
