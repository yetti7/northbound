"""Completion transitions reuse domain calculators and retain immutable earning evidence.

No authority is granted here. Existing entry points still authorize qualification
changes; this boundary locks, validates and receipts their derived completion state.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from inspect import signature
import json
from django.core.exceptions import ValidationError
from django.db import transaction
from .models import (ChallengeMonth,PersonalTBRCompletionAward,BotmCompletionAward,
    PromptCompletion,ModifierProvenance,AuditEvent)

KINDS=('tbr','botm','bingo','scavenger')
SOURCE_TYPES={kind:kind+'_completion' for kind in KINDS}
MUTABLE={'is_qualifying','is_active','inactivated_at','last_qualified_at','updated_at','current_completion_evidence'}
_context=ContextVar('completion_correction',default=None)


def _awards(month_id,participant_id,kinds,*,locked=True):
    for kind in kinds:
        if kind in {'tbr','botm'}:
            model=PersonalTBRCompletionAward if kind=='tbr' else BotmCompletionAward
            query=model.objects.filter(month_id=month_id,participant_id=participant_id)
        else:query=PromptCompletion.objects.filter(category__month_id=month_id,participant_id=participant_id,category__kind=kind)
        if locked:query=query.select_for_update()
        for award in query.order_by('pk'):
            yield kind,award


def capture(month_id,participant_id,kinds):
    state={}
    for kind,award in _awards(month_id,participant_id,kinds):
        row=type(award).objects.values().get(pk=award.pk)
        reference=(f'personal_tbr_completion:{award.pk}' if kind=='tbr' else f'botm_completion:{award.pk}' if kind=='botm' else f'prompt_completion:{award.pk}')
        source=ModifierProvenance.objects.select_for_update().filter(source_type=SOURCE_TYPES[kind],source_reference=reference).values().first()
        if source and (source['month_id'],source['participant_id'],source['submission_id'],source['amount'],source['effective_date'])!=(month_id,participant_id,None,award.bonus_amount_snapshot,award.effective_date):
            raise ValidationError('Completion scoring evidence is inconsistent. Authorized data repair is required.')
        if award.bonus_amount_snapshot and source is None:
            raise ValidationError('Completion scoring evidence is missing. Authorized data repair is required.')
        children=list(award.configured_books.order_by('pk').values()) if kind in {'tbr','botm'} else None
        if children is not None and len(children)!=award.configured_book_count:
            raise ValidationError('The earned completion set is incomplete. Authorized data repair is required.')
        state[(kind,award.pk)]={'row':row,'children':children,'source':source,'active':bool(row.get('is_qualifying',row.get('is_active')))}
    for kind in kinds:
        prefix='personal_tbr_completion:' if kind=='tbr' else 'botm_completion:' if kind=='botm' else 'prompt_completion:'
        known=[prefix+str(key[1]) for key in state if key[0]==kind]
        if ModifierProvenance.objects.select_for_update().filter(month_id=month_id,participant_id=participant_id,source_type=SOURCE_TYPES[kind],source_reference__startswith=prefix).exclude(source_reference__in=known).exists():
            raise ValidationError('Completion earning records are missing for existing scoring evidence. Authorized data repair is required.')
    return state


def _preserved(before,after):
    for key,old in before.items():
        new=after.get(key)
        if new is None or {k:v for k,v in old['row'].items() if k not in MUTABLE}!={k:v for k,v in new['row'].items() if k not in MUTABLE} or old['children']!=new['children']:
            raise ValidationError('Completion correction cannot rewrite original earning evidence.')
        old_source,new_source=old['source'],new['source']
        if old_source and (not new_source or {k:v for k,v in old_source.items() if k!='is_active'}!={k:v for k,v in new_source.items() if k!='is_active'}):
            raise ValidationError('Completion correction cannot rewrite scoring attribution or history.')
    for value in after.values():
        source=value['source']
        if source:
            if source['is_active'] and source['voided_at']:
                raise ValidationError('This completion bonus was explicitly voided. Authorized recovery is required.')
            if source['is_active']!=value['active']:
                raise ValidationError('Completion bonus activity does not match its qualification state.')


def _receipts(before,after,month,actor,subject):
    for key,new in after.items():
        old=before.get(key)
        if old is not None and old['active']==new['active']:continue
        if old is None and not new['active']:continue
        action='earned' if old is None else 'restored' if new['active'] else 'revoked'
        row=new['row']
        AuditEvent.objects.create(actor=actor,group=month.group,action='completion.'+action,
            object_type='CompletionAward',object_id=f'{key[0]}:{key[1]}',
            summary=json.dumps({'kind':key[0],'award_id':key[1],'amount':row['bonus_amount_snapshot'],
                'effective_date':str(row['effective_date']),'was_active':old['active'] if old else False,
                'is_active':new['active'],'source_id':new['source']['id'] if new['source'] else None,
                'subject_type':type(subject).__name__ if subject is not None else None,
                'subject_id':subject.pk if subject is not None else None,
                'completion_evidence':row.get('current_completion_evidence')},sort_keys=True))


@contextmanager
def correction_scope(subject,actor,kinds):
    kinds=set(kinds)
    if not kinds:yield;return
    if not kinds<=set(KINDS):raise ValidationError('Choose supported completion domains.')
    with transaction.atomic():
        month=ChallengeMonth.objects.select_for_update().select_related('group').get(pk=subject.month_id)
        before=capture(month.pk,subject.participant_id,kinds)
        parent=_context.get()
        context={'month':month.pk,'participant':subject.participant_id,'kinds':kinds,'actor':actor,'subject':subject}
        token=_context.set(context)
        try:
            yield
            # A preview intentionally rolls back this savepoint; calculators have
            # already validated each transition. Do not query a rollback-only block.
            if transaction.get_rollback():return
            after=capture(month.pk,subject.participant_id,kinds)
            _preserved(before,after)
            covered=parent['kinds'] if parent and parent['month']==month.pk and parent['participant']==subject.participant_id else set()
            remaining={k:v for k,v in after.items() if k[0] not in covered}
            _receipts(before,remaining,month,actor,subject)
        finally:_context.reset(token)


def completion_service(kind):
    """Guard one existing calculator, including ordinary earning/lifecycle calls."""
    def decorate(function):
        parameters=signature(function)
        @wraps(function)
        def guarded(*args,**kwargs):
            arguments=parameters.bind(*args,**kwargs).arguments
            if kind=='prompt':
                category,participant_id,actor,subject=(arguments[key] for key in ('category','participant_id','actor','book'))
                month_id,domain=category.month_id,category.kind
            else:
                month_id=arguments['month'].pk;participant_id=arguments['participant'].pk
                domain=kind;actor=None;subject=None
            with transaction.atomic():
                month=ChallengeMonth.objects.select_for_update().select_related('group').get(pk=month_id)
                before=capture(month_id,participant_id,{domain})
                result=function(*args,**kwargs)
                after=capture(month_id,participant_id,{domain})
                _preserved(before,after)
                current=_context.get()
                covered=current and current['month']==month_id and current['participant']==participant_id and domain in current['kinds']
                if not covered:_receipts(before,after,month,actor,subject)
                return result
        return guarded
    return decorate


def totals(subject):
    """Read impact totals within the caller's transaction; never synchronize."""
    states=[]
    result={kind+'_completion_bonus':0 for kind in KINDS}
    for kind,award in _awards(subject.month_id,subject.participant_id,KINDS,locked=False):
        identity=award.personal_tbr_id if kind=='tbr' else award.completion_set_fingerprint if kind=='botm' else award.category_id
        states.append([kind,str(identity),award.bonus_amount_snapshot,bool(getattr(award,'is_qualifying',getattr(award,'is_active',False))),str(award.effective_date)])
        if getattr(award,'is_qualifying',getattr(award,'is_active',False)):
            # Aggregation uses active provenance, including explicit voids.
            reference=(f'personal_tbr_completion:{award.pk}' if kind=='tbr' else f'botm_completion:{award.pk}' if kind=='botm' else f'prompt_completion:{award.pk}')
            result[kind+'_completion_bonus']+=sum(ModifierProvenance.objects.filter(source_type=SOURCE_TYPES[kind],source_reference=reference,month_id=subject.month_id,participant_id=subject.participant_id,is_active=True,voided_at__isnull=True).values_list('amount',flat=True))
    result['completion_bonus_total']=sum(result.values())
    # Stable identities/dates, not newly generated award IDs or review times,
    # bind previews to the actual completion earning attribution.
    result['completion_awards']=sorted(states,key=lambda row:(row[0],row[1]))
    from .score_aggregation import challenge_score_totals
    result['reader_total_pages']=challenge_score_totals(month=subject.month,participant_ids=[subject.participant_id])[subject.participant_id]['total_pages']
    return result


def correction_domains(book,changes):
    if changes.get('association_mode')=='only':return set()
    kinds=set(changes.get('prompt_decisions',{}))
    for kind in ('bingo','scavenger'):
        key=kind+'_prompt_id'
        if key in changes and changes[key]!=book.prompt_claims.filter(is_current=True,category__kind=kind).values_list('prompt_id',flat=True).first():kinds.add(kind)
    if any(key in changes and str(changes[key])!=str(getattr(book,key)) for key in ('title','author','catalog_edition_id','completed_on')):kinds.update(('tbr','botm'))
    return kinds
