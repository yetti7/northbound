"""Previewed configuration recovery; never unfreezes or reconciles scoring."""
from contextvars import ContextVar
import hashlib
import json
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.contrib.auth import get_user_model
from .models import ChallengeMonth, PromptCategory, ChallengePrompt, AuditEvent
from .prompt_configuration import can_configure_prompts, automation_excluded, _state
from .prompt_reservations import atomic_reservations

_FIELDS=('number','description','points','is_active','is_optional','submission_type')
_context=ContextVar('optional_prompt_recovery', default={})
_SALT='northbound.optional-prompt-recovery.v1'


def _snapshot(prompt):
    return {field:getattr(prompt,field) for field in _FIELDS}


def recovery_allows(prompt, old):
    binding=_context.get().get(prompt.pk)
    return bool(old and binding and old.category_id==prompt.category_id and
                binding=={'before':_snapshot(old),'after':_snapshot(prompt)})


def _contains_prompt(value, ids):
    if isinstance(value,dict):
        if type(value.get('prompt_id')) is int and value['prompt_id'] in ids:return True
        return any(_contains_prompt(item,ids) for item in value.values())
    if isinstance(value,list):return any(_contains_prompt(item,ids) for item in value)
    return False


def _plan(month_id,kind,actor,prompt_ids,reason):
    if not isinstance(prompt_ids,(list,tuple)) or not prompt_ids or any(type(pk) is not int for pk in prompt_ids) or len(set(prompt_ids))!=len(prompt_ids):
        raise ValidationError('Choose explicit, distinct prompt identities.')
    reason=(reason or '').strip()
    if not reason or len(reason)>2000:raise ValidationError('A recovery reason of at most 2000 characters is required.')
    month=ChallengeMonth.objects.select_for_update().select_related('group').get(pk=month_id)
    actor=get_user_model().objects.get(pk=actor.pk)
    if kind not in PromptCategory.Kind.values or not can_configure_prompts(actor,month):
        raise PermissionDenied('Current challenge-wide prompt configuration authority is required.')
    category=PromptCategory.objects.select_for_update().filter(month=month,kind=kind).first()
    if not category or not category.enabled or automation_excluded(month):
        raise ValidationError('Recovery requires an enabled, nonexcluded prompt category.')
    prompts=list(ChallengePrompt.objects.select_for_update().filter(category=category,pk__in=prompt_ids).order_by('pk'))
    if len(prompts)!=len(prompt_ids):raise ValidationError('A target prompt is outside this Challenge/category.')
    required={row['id'] for row in category.frozen_prompt_set}
    before={};after={};checks={}
    for prompt in prompts:
        claims=prompt.claims.exists()
        award_dependency=any(prompt.pk in {row['id'] for row in award.frozen_prompt_set} or
            _contains_prompt(award.evidence,{prompt.pk}) for award in category.completions.all())
        checks[str(prompt.pk)]={'retired':not prompt.is_active,'outside_required_set':prompt.pk not in required,
            'no_claim_history':not claims,'no_award_dependency':not award_dependency}
        if not all(checks[str(prompt.pk)].values()):
            raise ValidationError('Recovery requires retired prompts outside the frozen required set with no claim or award dependencies.')
        before[str(prompt.pk)]=_snapshot(prompt)
        after[str(prompt.pk)]={**before[str(prompt.pk)],'is_active':True,'is_optional':True}
    dependencies={'claims':list(category.claims.order_by('pk').values()),
                  'awards':list(category.completions.order_by('pk').values())}
    dependency_key=hashlib.sha256(json.dumps(dependencies,sort_keys=True,default=str).encode()).hexdigest()
    binding={'month':month.pk,'category':category.pk,'kind':kind,'actor':actor.pk,'prompt_ids':sorted(prompt_ids),
        'reason':reason,'state':_state(month,kind),'dependencies':dependency_key,'before':before,'after':after,'checks':checks}
    return month,actor,prompts,binding


@atomic_reservations
def preview_prompt_recovery(*,month_id,kind,actor,prompt_ids,reason):
    _,_,_,binding=_plan(month_id,kind,actor,prompt_ids,reason)
    return {**binding,'token':signing.dumps(binding,salt=_SALT)}


@atomic_reservations
def apply_prompt_recovery(*,month_id,kind,actor,prompt_ids,reason,preview_token):
    month,actor,prompts,binding=_plan(month_id,kind,actor,prompt_ids,reason)
    try:expected=signing.loads(preview_token,salt=_SALT,max_age=1800)
    except (signing.BadSignature,TypeError):raise ValidationError('Recovery preview expired or is invalid. Preview again.') from None
    if expected!=binding:raise ValidationError('Recovery configuration or activity changed. Preview again.')
    token=_context.set({p.pk:{'before':binding['before'][str(p.pk)],'after':binding['after'][str(p.pk)]} for p in prompts})
    try:
        for prompt in prompts:
            prompt.is_optional=True;prompt.is_active=True;prompt.save()
    finally:_context.reset(token)
    if not can_configure_prompts(get_user_model().objects.get(pk=actor.pk),month):
        raise PermissionDenied('Configuration authority changed. Nothing was saved.')
    AuditEvent.objects.create(actor=actor,group=month.group,action='prompt.optional_recovered',
        object_type='PromptCategory',object_id=str(binding['category']),summary=json.dumps(binding,sort_keys=True))
    return prompts
