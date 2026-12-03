from django.db import DatabaseError
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError,PermissionDenied
from django.shortcuts import render,redirect,get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods
from .models import Team,TeamDiscordNotification
from .team_discord import (load,TeamNotificationForm,save_configuration,test_token,test_webhook,test_block)
from .discord_manual import FAILURES
from .team_discord_delivery import send_now, send_token, publication_block
from .team_discord import fingerprint


@login_required
@never_cache
@require_http_methods(['GET','POST'])
@sensitive_post_parameters('webhook_url')
def settings(request,group_slug,month_pk,team_pk):
    get_object_or_404(Team,pk=team_pk,month_id=month_pk,month__group__slug=group_slug)
    team,actor=load(team_pk,request.user)
    config=TeamDiscordNotification.objects.filter(team=team).first()
    form=TeamNotificationForm(request.POST if request.method=='POST' and request.POST.get('action')=='save' else None,
        team=team,actor=actor,config=config)
    error=''
    if request.method=='POST':
        try:
            if request.POST.get('action')=='save':
                save_configuration(team_id=team.pk,actor=actor,data=request.POST)
                messages.success(request,'Team notification settings saved.')
            elif request.POST.get('action')=='send':
                outcome=send_now(team_id=team.pk,actor=actor,token=request.POST.get('send_token'))
                messages.success(request,'Reader Rumble sent.') if outcome.outcome=='sent' else messages.error(request,
                    'No eligible Readers to report.' if outcome.outcome=='empty' else FAILURES.get(outcome.failure_category,'Reader Rumble was not sent. Check delivery status before retrying.'))
            elif request.POST.get('action')=='test':
                outcome=test_webhook(team_id=team.pk,actor=actor,token=request.POST.get('test_token'))
                messages.success(request,'Webhook test sent.') if outcome.outcome=='sent' else messages.error(request,
                    FAILURES.get(outcome.failure_category,'Webhook test blocked or unsuccessful. No automatic retry.'))
            else:raise PermissionDenied('Choose Save settings, Send Reader Rumble Now, or Test webhook.')
        except ValidationError as exc:error=' '.join(exc.messages)
        except DatabaseError:error='Settings or test status are busy. Reload and check the latest status before retrying.'
        else:return redirect('team-discord-settings',group_slug=group_slug,month_pk=month_pk,team_pk=team_pk)
    extra={'permission_revoked':'Configuration permission changed.','destination_changed':'Team settings changed. Reload before testing.','group_inactive':'This Group is inactive.','render_failed':'The graphic could not be generated. Nothing was sent.','challenge_ineligible':'This Challenge is not eligible for this report.'}
    history=[{'time':item.attempted_at,'action':{'test':'Webhook test','manual_rumble':'Reader Rumble','scheduled_rumble':'Scheduled Reader Rumble'}.get(item.action,'Team report'),'outcome':item.outcome,'format':getattr(getattr(item,'generation',None),'output_format',''),'detail':FAILURES.get(item.failure_category,extra.get(item.failure_category,''))} for item in config.deliveries.all()[:10]] if config else []
    blocked=test_block(team.pk,actor.pk,config.revision) if config else 'missing_webhook'
    send_block=publication_block(team.pk,actor.pk,config.revision,fingerprint(config)) if config else 'missing_webhook'
    return render(request,'core/team_discord_settings.html',{'team':team,'month':team.month,'form':form,
        'send_token':send_token(team,actor),'send_block_reason':FAILURES.get(send_block,{'permission_revoked':'Reader score access is required.','challenge_ineligible':'Reports are available during Active, Finalizing and Completed Challenges.','destination_changed':'Save current Team settings before sending.'}.get(send_block,send_block)),'error':error,'webhook_saved':bool(config and config.encrypted_webhook),'history':history,'cleanup_history':list(config.generations.filter(superseded=True).order_by('-pk')[:10]) if config else [],'test_token':test_token(team,actor),
        'test_block_reason':FAILURES.get(blocked,extra.get(blocked,'Save and enable a Team webhook before testing.' if blocked else ''))})
