import json
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError,PermissionDenied
from django.db import DatabaseError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from .models import ChallengeMonth
from .participant_management import save_changes


@login_required
@never_cache
@require_POST
def save(request,group_slug,month_pk):
    month=get_object_or_404(ChallengeMonth,pk=month_pk,group__slug=group_slug)
    if request.content_type!='application/json':return JsonResponse({'error':'Submit Team changes from the participant list.'},status=400)
    try:
        data=json.loads(request.body)
        if not isinstance(data,dict) or set(data)-{'token','changes','confirmation'}:raise ValidationError('Invalid Team changes.')
        result=save_changes(month_id=month.pk,actor=request.user,token=data.get('token'),changes=data.get('changes'),confirmation=data.get('confirmation'))
    except (ValueError,UnicodeDecodeError):return JsonResponse({'error':'Invalid Team changes.'},status=400)
    except PermissionDenied:return JsonResponse({'error':'You no longer have permission to make these Team changes.'},status=403)
    except ValidationError as exc:return JsonResponse({'error':' '.join(exc.messages)},status=409)
    except DatabaseError:return JsonResponse({'error':'The roster is busy. Reload to check its latest state before trying again.'},status=409)
    return JsonResponse(result)
