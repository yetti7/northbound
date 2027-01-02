from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.http import Http404, HttpResponseForbidden
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .models import ChallengeMonth, PromptCategory, ChallengePrompt
from .prompt_configuration import (can_configure_prompts, automation_excluded, configuration_token,
    CategoryConfigurationForm, PromptDefinitionForm, save_category, save_prompt)

from .prompt_recovery import preview_prompt_recovery, apply_prompt_recovery


class PromptRecoveryForm(forms.Form):
    prompt_ids=forms.ModelMultipleChoiceField(queryset=ChallengePrompt.objects.none(),label='Retired prompts to restore as optional')
    reason=forms.CharField(max_length=2000,widget=forms.Textarea(attrs={'rows':2}))
    preview_token=forms.CharField(required=False,widget=forms.HiddenInput)

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['prompt_ids'].label_from_instance=lambda prompt: f'ID {prompt.pk} · Prompt {prompt.number}: {prompt.description} · {prompt.points} points'


@login_required
@never_cache
@require_http_methods(['GET','POST'])
def prompt_settings(request,group_slug,month_pk,kind):
    month=get_object_or_404(ChallengeMonth.objects.select_related('group'),pk=month_pk,group__slug=group_slug)
    if kind not in PromptCategory.Kind.values: raise Http404
    if not can_configure_prompts(request.user,month):
        return HttpResponseForbidden('Challenge-wide prompt configuration is unavailable for your role or this lifecycle stage.')
    category=PromptCategory.objects.filter(month=month,kind=kind).first()
    prompts=ChallengePrompt.objects.filter(category=category).order_by('number') if category else ChallengePrompt.objects.none()
    prompt=get_object_or_404(prompts,pk=request.GET['edit']) if request.GET.get('edit') else None
    token=configuration_token(month,kind,request.user)
    action=request.POST.get('action')
    config_form=CategoryConfigurationForm(request.POST if request.method=='POST' and action=='category' else None,
        prefix='category',kind=kind,month=month,initial={'enabled':category.enabled if category else False,'completion_bonus':category.completion_bonus if category else 0,'exclude_automation':automation_excluded(month),'version':token})
    prompt_form=PromptDefinitionForm(request.POST if request.method=='POST' and action=='prompt' else None,
        prefix='prompt',initial={**({f:getattr(prompt,f) for f in ('number','description','points','is_active','submission_type','is_optional')} if prompt else {'is_active':True,'submission_type':'book'}),'version':token})
    if prompt and category.structure_locked:
        for name in ('number','is_active','submission_type'):
            prompt_form.fields[name].disabled=True
            prompt_form.fields[name].help_text='Locked after the first reservation. Existing prompt identity is preserved.'
    if prompt and (month.status not in {'draft','upcoming'} or category.structure_locked):
        prompt_form.fields['is_optional'].disabled=True
    if not prompt and category and category.structure_locked:
        prompt_form.initial['is_optional']=True
    recovery_form=PromptRecoveryForm(request.POST if request.method=='POST' and action in {'recovery_preview','recovery_apply'} else None,prefix='recovery')
    recovery_form.fields['prompt_ids'].queryset=prompts.filter(is_active=False)
    recovery_preview=None
    if request.method=='POST' and action in {'recovery_preview','recovery_apply'}:
        if recovery_form.is_valid():
            values=recovery_form.cleaned_data
            arguments={'month_id':month.pk,'kind':kind,'actor':request.user,
                'prompt_ids':[p.pk for p in values['prompt_ids']],'reason':values['reason']}
            try:
                if action=='recovery_preview':
                    recovery_preview=preview_prompt_recovery(**arguments)
                    recovery_preview['rows']=[{'id':pk,'before':recovery_preview['before'][str(pk)],'after':recovery_preview['after'][str(pk)]} for pk in recovery_preview['prompt_ids']]
                    recovery_form=PromptRecoveryForm(prefix='recovery',initial={**values,'prompt_ids':arguments['prompt_ids'],'preview_token':recovery_preview['token']})
                    recovery_form.fields['prompt_ids'].queryset=prompts.filter(is_active=False)
                else:
                    apply_prompt_recovery(**arguments,preview_token=values['preview_token'])
                    messages.success(request,'Prompts restored as active optional prompts. Required sets and earned scores were preserved.')
                    return redirect('challenge-prompt-settings',group_slug=group_slug,month_pk=month.pk,kind=kind)
            except (ValidationError,IntegrityError) as exc:
                recovery_form.add_error(None,' '.join(exc.messages) if isinstance(exc,ValidationError) else 'Configuration changed. Preview again.')
    elif request.method=='POST':
        if action not in {'category','prompt'}:return HttpResponseForbidden('Choose a supported configuration action.')
        form=config_form if action=='category' else prompt_form
        if form.is_valid():
            values=dict(form.cleaned_data);version=values.pop('version')
            try:
                if action=='category': _,saved=save_category(month_id=month.pk,kind=kind,actor=request.user,values=values,version=version)
                else: _,saved=save_prompt(month_id=month.pk,kind=kind,actor=request.user,values=values,version=version,prompt_id=prompt.pk if prompt else None)
            except ValidationError as exc:form.add_error(None,' '.join(exc.messages))
            except IntegrityError:form.add_error(None,'Prompt configuration changed concurrently. Reload and try again.')
            else:
                messages.success(request,'Configuration saved. No submissions or scores were changed.' if saved else 'No configuration changes to save.')
                return redirect('challenge-prompt-settings',group_slug=group_slug,month_pk=month.pk,kind=kind)
    return render(request,'core/prompt_settings.html',{'month':month,'category':category,'kind':kind,
        'label':PromptCategory.Kind(kind).label,'prompts':prompts,'prompt':prompt,'config_form':config_form,'prompt_form':prompt_form,
        'recovery_form':recovery_form,'recovery_preview':recovery_preview,
        'structure_locked':category.structure_locked if category else False,'excluded':automation_excluded(month)})
