from datetime import timedelta, datetime, timezone as utc
from unittest.mock import patch, MagicMock
from types import SimpleNamespace
from django.test import TestCase, SimpleTestCase, override_settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import reverse
from django.utils import timezone
from . import test_reader_rumble as fixture
from .models import TeamDiscordNotification,TeamDiscordDelivery,TeamDiscordGeneration,PlatformSettings,MonthEnrollment,TeamAssignment,ChallengeMonth
from .integrations.secrets import encrypt_token
from .reader_rumble_rendering import RenderResult
from .team_discord_rumble import TeamRumbleGraphic
from .team_discord_delivery import send_now,send_token,deliver_team_schedule,publication_block
from .discord_policy import DeliveryPolicy

WEBHOOK='https://discord.com/api/webhooks/12345678901234567/'+'A'*28
PNG=bytes.fromhex('89504e470d0a1a0a')+b'synthetic'

@override_settings(NORTHBOUND_DISCORD_NOTIFICATIONS_ENABLED=True,NORTHBOUND_DISCORD_ALLOW_DEVELOPMENT=True,NORTHBOUND_DISCORD_SCHEDULER_ENABLED=True)
class TeamRumbleDeliveryTests(TestCase):
    setUpFixture=fixture.ReaderRumbleTests.setUpFixture
    member=fixture.ReaderRumbleTests.member
    book=fixture.ReaderRumbleTests.book
    historical_book=fixture.ReaderRumbleTests.historical_book
    fixture_setup=fixture.ReaderRumbleTests.setUp

    def setUp(self):
        self.fixture_setup()
        self.month.status='active';ChallengeMonth.objects.filter(pk=self.month.pk).update(status=self.month.status)
        PlatformSettings.objects.update_or_create(pk=1,defaults={'discord_notifications_override':None})
        self.config=TeamDiscordNotification.objects.create(team=self.team,enabled=True,
            configured_by=self.host_user,encrypted_webhook=encrypt_token(WEBHOOK),timezone_name=self.group.timezone,
            frequency='30m',include_base=True,include_bonus=True)
        self.addCleanup(patch.stopall)
        patch('socket.socket.connect',side_effect=AssertionError('No real delivery')).start()
        self.send=patch('core.team_discord_delivery.discord.send_webhook',return_value=('sent',0,'12345678901234567')).start()
        self.render=patch('core.team_discord_delivery.render_team_rumble',return_value=TeamRumbleGraphic(
            {'rows':[{'display_name':'Reader','rank':1,'value':120}]},RenderResult(PNG,{}))).start()
        self.now=datetime(2026,12,2,12,0,30,tzinfo=utc.utc)
        TeamDiscordNotification.objects.filter(pk=self.config.pk).update(updated_at=self.now-timedelta(days=1))
        self.config.refresh_from_db()

    def manual(self,actor=None,token=None,team=None):
        actor=actor or self.host_user;team=team or self.team
        return send_now(team_id=team.pk,actor=actor,token=token or send_token(team,actor))

    def test_manual_png_tracking_and_duplicate_token(self):
        token=send_token(self.team,self.host_user)
        first=self.manual(token=token);second=self.manual(token=token)
        self.assertEqual(first.pk,second.pk);self.assertEqual(first.outcome,'sent')
        self.send.assert_called_once()
        self.assertEqual(self.send.call_args.kwargs['attachment'],PNG)
        self.assertTrue(self.send.call_args.kwargs['capture_message'])
        self.assertEqual(self.send.call_args.args[0],WEBHOOK)
        self.assertEqual(self.send.call_args.args[1]['allowed_mentions'],{'parse':[]})
        generation=TeamDiscordGeneration.objects.get(delivery=first)
        self.assertEqual(generation.message_ids,['12345678901234567']);self.assertTrue(generation.complete)

    def test_completed_manual_only_and_archived_upcoming_denied(self):
        self.month.status='completed';ChallengeMonth.objects.filter(pk=self.month.pk).update(status=self.month.status)
        self.assertEqual(self.manual().outcome,'sent')
        self.assertEqual(deliver_team_schedule(self.config.pk,now=self.now),'challenge_ineligible')
        for status in ['archived','upcoming','draft']:
            self.month.status=status;ChallengeMonth.objects.filter(pk=self.month.pk).update(status=self.month.status)
            result=self.manual();self.assertEqual(result.failure_category,'challenge_ineligible')
        self.assertEqual(self.send.call_count,1)

    def test_schedule_active_finalizing_slot_dedup_and_no_catchup(self):
        self.assertEqual(deliver_team_schedule(self.config.pk,now=self.now),'sent')
        self.assertEqual(deliver_team_schedule(self.config.pk,now=self.now),'sent')
        self.send.assert_called_once()
        self.month.status='finalizing';ChallengeMonth.objects.filter(pk=self.month.pk).update(status=self.month.status)
        self.assertEqual(deliver_team_schedule(self.config.pk,now=self.now+timedelta(minutes=30)),'sent')
        self.assertEqual(deliver_team_schedule(self.config.pk,now=self.now+timedelta(minutes=2)),'not_due')
        self.assertEqual(self.send.call_count,2)

    def test_daily_schedule_timezone_and_dst(self):
        self.group.timezone='America/New_York';self.group.save(update_fields=['timezone'])
        self.config.frequency='daily';self.config.times=['01:30'];self.config.timezone_name=self.group.timezone
        self.config.save();TeamDiscordNotification.objects.filter(pk=self.config.pk).update(updated_at=datetime(2026,10,30,tzinfo=utc.utc))
        first=datetime(2026,11,1,5,30,10,tzinfo=utc.utc)
        self.assertEqual(deliver_team_schedule(self.config.pk,now=first),'sent')
        self.assertEqual(deliver_team_schedule(self.config.pk,now=first+timedelta(hours=1)),'not_due')
        self.config.times=['02:30'];self.config.save();TeamDiscordNotification.objects.filter(pk=self.config.pk).update(updated_at=datetime(2026,3,1,tzinfo=utc.utc))
        self.assertEqual(deliver_team_schedule(self.config.pk,now=datetime(2026,3,8,7,30,tzinfo=utc.utc)),'not_due')

    def test_no_backfill_on_save_or_timezone_change(self):
        TeamDiscordNotification.objects.filter(pk=self.config.pk).update(updated_at=self.now)
        self.assertEqual(deliver_team_schedule(self.config.pk,now=self.now),'not_due')
        self.group.timezone='UTC' if self.group.timezone!='UTC' else 'America/New_York';self.group.save(update_fields=['timezone'])
        self.assertEqual(deliver_team_schedule(self.config.pk,now=self.now),'rescheduled')
        self.send.assert_not_called()

    def test_scheduled_authority_revoked_and_configuration_alone_insufficient(self):
        self.config.configured_by=self.leader_a_user;self.config.save()
        TeamDiscordNotification.objects.filter(pk=self.config.pk).update(updated_at=self.now-timedelta(days=1))
        self.month.reader_scores_visibility='hosts';self.month.save(update_fields=['reader_scores_visibility'])
        self.assertEqual(deliver_team_schedule(self.config.pk,now=self.now),'blocked')
        receipt=TeamDiscordDelivery.objects.get();self.assertEqual(receipt.failure_category,'permission_revoked')
        with self.assertRaises(PermissionDenied):self.manual(actor=self.leader_a_user)
        self.send.assert_not_called()

    def test_manual_reader_cross_team_and_stale_token_denied(self):
        with self.assertRaises(PermissionDenied):self.manual(actor=self.reader_user)
        with self.assertRaises(PermissionDenied):self.manual(actor=self.leader_a_user,team=self.other_team)
        token=send_token(self.team,self.host_user)
        self.config.revision+=1;self.config.save()
        with self.assertRaises(ValidationError):self.manual(token=token)
        with self.assertRaises(ValidationError):self.manual(token=send_token(self.other_team,self.host_user))
        self.send.assert_not_called()

    def test_recheck_during_render_and_immediately_at_transport(self):
        def render(**kwargs):
            TeamDiscordNotification.objects.filter(pk=self.config.pk).update(revision=22)
            return TeamRumbleGraphic({'rows':[{}]},RenderResult(PNG,{}))
        self.render.side_effect=render
        self.assertEqual(self.manual().failure_category,'destination_changed');self.send.assert_not_called()
        self.render.side_effect=None;self.config.refresh_from_db()
        def transport(*args,**kwargs):
            self.host_user.is_active=False;self.host_user.save(update_fields=['is_active'])
            return kwargs['delivery_guard'](),0,None
        self.send.side_effect=transport
        self.assertEqual(self.manual().failure_category,'permission_revoked')

    def test_master_controls_and_development_isolation(self):
        for override in [False]:
            PlatformSettings.objects.filter(pk=1).update(discord_notifications_override=override)
            self.assertEqual(self.manual().failure_category,'global_disabled_gui')
        PlatformSettings.objects.filter(pk=1).update(discord_notifications_override=True)
        with override_settings(NORTHBOUND_DEVELOPMENT_BANNER=True,NORTHBOUND_DISCORD_ALLOW_DEVELOPMENT=False):
            self.assertEqual(self.manual().failure_category,'development_blocked')
        self.render.assert_not_called();self.send.assert_not_called()
        with override_settings(NORTHBOUND_DISCORD_SCHEDULER_ENABLED=False):
            self.assertEqual(deliver_team_schedule(self.config.pk,now=self.now),'environment_disabled')

    def test_empty_roster_skipped_and_render_failure_uses_text(self):
        self.render.return_value=TeamRumbleGraphic({'rows':[]},RenderResult(None,{'error':'empty_roster'}))
        self.assertEqual(deliver_team_schedule(self.config.pk,now=self.now),'empty')
        from .team_discord_rumble import build_team_rumble
        self.render.return_value=TeamRumbleGraphic(build_team_rumble(actor=self.host_user,team=self.team),RenderResult(None,{'error':'render_timeout'}))
        self.assertEqual(self.manual().outcome,'sent')
        self.send.assert_called_once();self.assertNotIn('attachment',self.send.call_args.kwargs)
        self.assertEqual(TeamDiscordGeneration.objects.get().output_format,'text')

    def test_uncertain_network_and_rate_limit_never_repost_same_claim(self):
        for status in ['timeout','network_error','uncertain']:
            self.send.return_value=(status,0,None);token=send_token(self.team,self.host_user)
            self.assertEqual(self.manual(token=token).outcome,'uncertain')
            count=self.send.call_count;self.manual(token=token);self.assertEqual(self.send.call_count,count)
        self.send.return_value=('rate_limited',120,None)
        receipt=self.manual();self.assertIsNotNone(receipt.retry_at)
        count=self.send.call_count
        self.assertEqual(self.manual().failure_category,'rate_limited');self.assertEqual(self.send.call_count,count)

    def test_other_team_generation_and_message_tracking_isolated(self):
        other=TeamDiscordNotification.objects.create(team=self.other_team,enabled=True,configured_by=self.host_user,
            encrypted_webhook=encrypt_token(WEBHOOK.replace('A'*28,'B'*28)),timezone_name=self.group.timezone)
        first=self.manual();second=self.manual(team=self.other_team)
        self.assertNotEqual(first.configuration_id,second.configuration_id)
        self.assertEqual(TeamDiscordGeneration.objects.filter(configuration=self.config).count(),1)
        self.assertEqual(TeamDiscordGeneration.objects.filter(configuration=other).count(),1)
        self.assertFalse(TeamDiscordGeneration.objects.exclude(deleted_ids=[]).exists())

    def test_settings_manual_action_and_delivery_history(self):
        self.client.force_login(self.host_user)
        url=reverse('team-discord-settings',args=[self.group.slug,self.month.pk,self.team.pk])
        page=self.client.get(url);self.assertContains(page,'Send Reader Rumble Now')
        response=self.client.post(url,{'action':'send','send_token':page.context['send_token']})
        self.assertEqual(response.status_code,302);self.send.assert_called_once()
        self.assertContains(self.client.get(url),'Recent deliveries')

    def test_existing_scheduler_dispatches_team_jobs(self):
        from .discord_scheduling import process_due_reports
        with patch('core.discord_cleanup.retry_cleanup'),patch('core.team_discord_delivery.deliver_team_schedule',return_value='sent') as job:
            result=process_due_reports(now=self.now)
        job.assert_called_once_with(self.config.pk,now=self.now)
        self.assertIn(('team-'+str(self.config.pk),'sent'),result)


    def test_claimed_request_is_never_reposted(self):
        from django.core import signing
        from .team_discord_delivery import SALT
        from .team_discord import fingerprint
        token=send_token(self.team,self.host_user)
        key=signing.loads(token,salt=SALT)['request']
        TeamDiscordDelivery.objects.create(configuration=self.config,actor=self.host_user,request_id=key,
            action='manual_rumble',configuration_revision=self.config.revision,webhook_fingerprint=fingerprint(self.config))
        self.assertEqual(self.manual(token=token).outcome,'claimed')
        self.render.assert_not_called();self.send.assert_not_called()

    def test_unreadable_webhook_and_secret_exception_are_sanitized(self):
        self.config.encrypted_webhook='invalid-ciphertext';self.config.save()
        receipt=self.manual();self.assertEqual(receipt.failure_category,'unreadable_webhook')
        self.assertNotIn(WEBHOOK,str(list(TeamDiscordDelivery.objects.values())))
        self.config.encrypted_webhook=encrypt_token(WEBHOOK);self.config.save()
        self.send.side_effect=RuntimeError(WEBHOOK)
        receipt=self.manual();self.assertEqual(receipt.outcome,'uncertain')
        self.assertNotIn(WEBHOOK,str(list(TeamDiscordDelivery.objects.values())))

    def test_fresh_configuration_disabled_and_missing_actor_block_schedule(self):
        self.config.configured_by=None;self.config.save()
        TeamDiscordNotification.objects.filter(pk=self.config.pk).update(updated_at=self.now-timedelta(days=1))
        self.assertEqual(deliver_team_schedule(self.config.pk,now=self.now),'permission_revoked')
        self.config.enabled=False;self.config.save()
        self.assertEqual(deliver_team_schedule(self.config.pk,now=self.now),'disabled')
        self.send.assert_not_called()


class PngTransportTests(SimpleTestCase):
    def send(self,**kwargs):
        from .discord_notifications import send_webhook
        return send_webhook(WEBHOOK,{'allowed_mentions':{'parse':[]}},detailed=True,capture_message=True,**kwargs)

    @patch('core.discord_notifications.delivery_policy',return_value=DeliveryPolicy(True,'test'))
    @patch('core.discord_notifications.build_opener')
    def test_multipart_attachment_and_message_id(self,opener,policy):
        response=MagicMock();response.status=200;response.read.return_value=b'{"id":"12345678901234567"}'
        opener.return_value.open.return_value.__enter__.return_value=response
        self.assertEqual(self.send(attachment=PNG),('sent',0,'12345678901234567'))
        request=opener.return_value.open.call_args.args[0]
        self.assertIn('multipart/form-data',request.headers['Content-type'])
        self.assertIn(b'name="payload_json"',request.data);self.assertIn(b'name="files[0]"',request.data)
        self.assertIn(PNG,request.data);self.assertIn('?wait=true',request.full_url)

    @patch('core.discord_notifications.delivery_policy',return_value=DeliveryPolicy(True,'test'))
    @patch('core.discord_notifications.build_opener')
    def test_guard_and_invalid_attachment_prevent_post(self,opener,policy):
        self.assertEqual(self.send(attachment=PNG,delivery_guard=lambda:'permission_revoked')[0],'permission_revoked')
        self.assertEqual(self.send(attachment=b'invalid')[0],'invalid_attachment')
        opener.assert_not_called()

    @patch('core.discord_notifications.delivery_policy',return_value=DeliveryPolicy(False,'test','development_blocked'))
    @patch('core.discord_notifications.build_opener')
    def test_global_gate_prevents_attachment_delivery(self,opener,policy):
        self.assertEqual(self.send(attachment=PNG)[0],'development_blocked');opener.assert_not_called()
