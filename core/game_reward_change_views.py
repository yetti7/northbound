from uuid import uuid4
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import Http404,HttpResponseForbidden
from django.shortcuts import get_object_or_404,render,redirect
from django.views.decorators.http import require_http_methods
from .models import GameRewardApplication
from .game_reward_changes import (AwardChangeForm,authorize,version,preview_change,apply_change)


@login_required
@require_http_methods(['GET','POST'])
def award_change(request,group_slug,month_pk,pk,application_pk,operation):
    if operation not in {'correct','void','restore'}:raise Http404
    app=get_object_or_404(GameRewardApplication.objects.select_related('game__month__group','target_team'),
        pk=application_pk,game_id=pk,game__month_id=month_pk,game__month__group__slug=group_slug)
    try:authorize(app,request.user)
    except ValidationError:return HttpResponseForbidden('This award is outside your correction authority.')
    form=AwardChangeForm(request.POST if request.method=='POST' else None,operation=operation,
        initial={'identity':version(app,request.user),'key':uuid4(),'amount':app.amount})
    preview=None
    unavailable_reason=''
    if request.method=='GET' and operation!='correct':
        try:
            preview,token=preview_change(application=app,actor=request.user,operation=operation,
                note='',key=form.initial['key'],identity=form.initial['identity'])
            form.initial['token']=token
        except ValidationError as exc:unavailable_reason=' '.join(exc.messages)
    if request.method=='POST' and form.is_valid():
        values={'application':app,'actor':request.user,'operation':operation,
            **{name:form.cleaned_data.get(name) for name in ('amount','note','key','identity')}}
        try:
            if request.POST.get('action')=='confirm':
                result=apply_change(**values,token=form.cleaned_data.get('token'))
                messages.success(request,'Game award updated.')
                return redirect('game-detail',group_slug=group_slug,month_pk=month_pk,pk=pk)
            preview,token=preview_change(**values)
            form.data=form.data.copy();form.data['token']=token
        except ValidationError as exc:form.add_error(None,' '.join(exc.messages))
    return render(request,'core/game_award_change.html',{'month':app.game.month,'game':app.game,
        'application':app,'form':form,'preview':preview,'operation':operation,
        'unavailable_reason':unavailable_reason,
        'action_label':{'correct':'Correct award','void':'Remove award','restore':'Restore award'}[operation]})
