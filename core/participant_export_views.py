from django.contrib.auth.decorators import login_required
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from .models import ChallengeMonth
from .participant_export import build_participant_workbook


@login_required
@never_cache
@require_GET
def export(request,group_slug,month_pk):
    month=get_object_or_404(ChallengeMonth.objects.select_related('group'),pk=month_pk,group__slug=group_slug)
    output,filename=build_participant_workbook(month=month,actor=request.user)
    response=FileResponse(output,as_attachment=True,filename=filename,
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['X-Content-Type-Options']='nosniff'
    return response
