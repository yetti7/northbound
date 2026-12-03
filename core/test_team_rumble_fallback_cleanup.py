import json
from datetime import date, timedelta
from uuid import uuid4
from unittest.mock import patch
from django.test import TestCase,TransactionTestCase,override_settings
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone
from . import test_team_rumble_delivery as fixture
from .models import TeamDiscordGeneration,TeamDiscordNotification,PlatformSettings
from .team_discord_delivery import text_payloads,send_token,deliver_team_schedule
from .team_discord_rumble import TeamRumbleGraphic,render_team_rumble,build_team_rumble
from .reader_rumble_rendering import RenderResult
from .team_discord_cleanup import clean_team_generation,retry_team_cleanup
from .integrations.secrets import encrypt_token
from .discord_embeds import units,embed_units
from .discord_cleanup import delete_message as transport_delete


@override_settings(NORTHBOUND_DISCORD_NOTIFICATIONS_ENABLED=True,NORTHBOUND_DISCORD_ALLOW_DEVELOPMENT=True,NORTHBOUND_DISCORD_SCHEDULER_ENABLED=True)
class TeamFallbackCleanupTests(TestCase):
    setUpFixture=fixture.TeamRumbleDeliveryTests.setUpFixture
    fixture_setup=fixture.TeamRumbleDeliveryTests.fixture_setup
    member=fixture.TeamRumbleDeliveryTests.member
    book=fixture.TeamRumbleDeliveryTests.book
    historical_book=fixture.TeamRumbleDeliveryTests.historical_book
    manual=fixture.TeamRumbleDeliveryTests.manual

    def setUp(self):
        fixture.TeamRumbleDeliveryTests.setUp(self)
        self.delete=patch('core.discord_cleanup.delete_message',return_value=('deleted',0)).start()
        self.payload={'team':self.team.name,'challenge':self.month.name,'metric':'Total Challenge Points',
            'top':20,'timezone':self.group.timezone,'timestamp':'Dec 2, 2026 12:00 EST',
            'rows':[{'display_name':'Reader @everyone <@12345678901234567>','rank':1,'value':120}]}
        self.render.return_value=TeamRumbleGraphic(self.payload,RenderResult(fixture.PNG,{}))
        self.counter=12345678901234560
        def sent(*args,**kwargs):
            self.counter+=1
            return ('sent',0,str(self.counter))
        self.send.side_effect=sent

    def fallback(self,payload=None):
        self.render.return_value=TeamRumbleGraphic(payload or self.payload,RenderResult(None,{'error':'private-render-error'}))

    def large(self):
        return {**self.payload,'top':25,'team':'🌙'*120,'challenge':'🌙'*200,
            'rows':[{'rank':n,'display_name':'🌙'*100,'value':9999999999999999999} for n in range(1,26)]}

    def test_fallback_uses_same_rows_format_settings_and_diagnostics(self):
        self.fallback();result=self.manual()
        self.assertEqual(result.outcome,'sent');self.send.assert_called_once()
        args=self.send.call_args
        self.assertNotIn('attachment',args.kwargs)
        message=json.dumps(args.args[1],ensure_ascii=False)
        for value in [self.team.name,self.month.name,'120',self.group.timezone,'Total Challenge Points','Top 20']:
            self.assertIn(value,message)
        self.assertNotIn('private-render-error',message)
        self.assertEqual(args.args[1]['allowed_mentions']['parse'],[])
        generation=TeamDiscordGeneration.objects.get();self.assertEqual(generation.output_format,'text');self.assertTrue(generation.complete)
        self.client.force_login(self.host_user)
        from django.urls import reverse
        self.assertContains(self.client.get(reverse('team-discord-settings',args=[self.group.slug,self.month.pk,self.team.pk])),'Text fallback')

    def test_embed_limits_unicode_order_and_safe_mentions(self):
        payload=self.large();messages=text_payloads(payload)
        self.assertGreater(len(messages),1)
        ranks=[]
        for message in messages:
            self.assertLessEqual(len(message['embeds']),10)
            self.assertLessEqual(sum(embed_units(e) for e in message['embeds']),6000)
            self.assertEqual(message['allowed_mentions'],{'parse':[],'users':[],'roles':[],'replied_user':False})
            for embed in message['embeds']:
                self.assertLessEqual(units(embed['title']),256);self.assertLessEqual(units(embed['description']),4096)
                self.assertLessEqual(len(embed['fields']),25)
                for field in embed['fields']:
                    self.assertLessEqual(units(field['value']),1024)
                    ranks.extend(int(line.split('.')[0]) for line in field['value'].splitlines())
        self.assertEqual(ranks,list(range(1,26)))

    def test_png_ambiguous_transport_never_sends_fallback_or_deletes(self):
        first=self.manual()
        self.send.side_effect=None;self.send.return_value=('timeout',0,None)
        with patch('core.team_discord_delivery.text_payloads',side_effect=AssertionError('No fallback after POST')):
            result=self.manual()
        self.assertEqual(result.outcome,'uncertain');self.assertEqual(self.send.call_count,2)
        self.assertFalse(TeamDiscordGeneration.objects.get(delivery=first).superseded)
        self.delete.assert_not_called()

    def test_replacement_png_to_text_deletes_only_after_confirmation(self):
        first=self.manual();old=TeamDiscordGeneration.objects.get(delivery=first)
        self.fallback()
        original=self.send.side_effect
        def confirmed(*args,**kwargs):
            self.delete.assert_not_called()
            return original(*args,**kwargs)
        self.send.side_effect=confirmed
        self.assertEqual(self.manual().outcome,'sent')
        old.refresh_from_db();self.assertEqual(old.cleanup_state,'done');self.assertEqual(old.deleted_ids,old.message_ids)
        self.assertEqual(self.delete.call_args.args[1],old.message_ids[0])
        self.assertFalse(self.delete.call_args.kwargs['require_scheduler'])
        self.assertFalse(self.delete.call_args.kwargs['delivery_guard']())

    def test_text_to_png_cleans_all_confirmed_parts_and_duplicate_is_safe(self):
        self.fallback(self.large());first=self.manual();old=TeamDiscordGeneration.objects.get(delivery=first)
        self.assertGreater(len(old.message_ids),1)
        self.render.return_value=TeamRumbleGraphic(self.payload,RenderResult(fixture.PNG,{}))
        token=send_token(self.team,self.host_user);self.manual(token=token)
        count=self.send.call_count;deleted=self.delete.call_count;self.manual(token=token)
        self.assertEqual(self.send.call_count,count);self.assertEqual(self.delete.call_count,deleted)
        old.refresh_from_db();self.assertEqual(old.deleted_ids,old.message_ids)

    def test_partial_text_failure_retains_previous_and_never_reposts(self):
        first=self.manual();old=TeamDiscordGeneration.objects.get(delivery=first)
        self.fallback(self.large());self.send.side_effect=[('sent',0,'12345678901234588'),('network_error',0,None)]
        token=send_token(self.team,self.host_user);result=self.manual(token=token)
        self.assertEqual(result.outcome,'uncertain');self.assertFalse(TeamDiscordGeneration.objects.get(delivery=result).complete)
        old.refresh_from_db();self.assertFalse(old.superseded);self.delete.assert_not_called()
        count=self.send.call_count;self.manual(token=token);self.assertEqual(self.send.call_count,count)

    def test_preference_and_global_controls_pause_cleanup(self):
        self.config.delete_previous=False;self.config.save()
        first=self.manual();self.manual();self.delete.assert_not_called()
        self.config.delete_previous=True;self.config.save()
        self.delete.return_value=('network_error',0);self.manual()
        old=TeamDiscordGeneration.objects.get(delivery=first)
        PlatformSettings.objects.filter(pk=1).update(discord_notifications_override=False)
        self.delete.reset_mock();self.assertEqual(clean_team_generation(old.pk,now=old.cleanup_after),'paused')
        self.delete.assert_not_called();self.assertEqual(retry_team_cleanup(),[])

    def test_webhook_rotation_and_other_teams_never_share_cleanup(self):
        first=self.manual();old=TeamDiscordGeneration.objects.get(delivery=first)
        self.config.encrypted_webhook=encrypt_token(fixture.WEBHOOK.replace('A'*28,'B'*28));self.config.revision+=1;self.config.save()
        self.manual();self.delete.assert_not_called();old.refresh_from_db();self.assertFalse(old.superseded)
        TeamDiscordNotification.objects.create(team=self.other_team,enabled=True,configured_by=self.host_user,
            encrypted_webhook=encrypt_token(fixture.WEBHOOK),timezone_name=self.group.timezone)
        self.manual(team=self.other_team);self.delete.assert_not_called()

    def test_bounded_retry_does_not_repost_rankings(self):
        first=self.manual();self.delete.return_value=('network_error',0);self.manual()
        old=TeamDiscordGeneration.objects.get(delivery=first);self.assertEqual(old.cleanup_attempts,1)
        for attempt in range(2,6):
            clean_team_generation(old.pk,now=old.cleanup_after);old.refresh_from_db();self.assertEqual(old.cleanup_attempts,attempt)
        self.assertEqual(old.cleanup_state,'abandoned')
        self.assertEqual(clean_team_generation(old.pk,now=old.cleanup_after),'not_due')
        self.assertEqual(self.send.call_count,2);self.assertEqual(self.delete.call_count,5)

    def test_partial_delete_retry_only_remaining_and_rate_limit(self):
        self.fallback(self.large());first=self.manual();old=TeamDiscordGeneration.objects.get(delivery=first)
        self.delete.side_effect=[('deleted',0),('rate_limited',7)];self.manual()
        old.refresh_from_db();self.assertEqual(old.deleted_ids,[old.message_ids[0]])
        self.assertEqual(old.cleanup_failure,'rate_limited')
        self.delete.reset_mock();self.delete.side_effect=None;self.delete.return_value=('deleted',0)
        with patch('core.team_discord_delivery.timezone.now',return_value=old.cleanup_after):
            self.assertEqual(clean_team_generation(old.pk,now=old.cleanup_after),'done')
        self.assertEqual([c.args[1] for c in self.delete.call_args_list],old.message_ids[1:])

    def test_revoked_publication_authority_prevents_cleanup(self):
        first=self.manual();self.delete.return_value=('network_error',0);self.manual()
        old=TeamDiscordGeneration.objects.get(delivery=first)
        self.host_user.is_active=False;self.host_user.save(update_fields=['is_active'])
        self.delete.reset_mock();self.assertEqual(clean_team_generation(old.pk,now=old.cleanup_after),'paused')
        self.delete.assert_not_called()

    def test_manual_cleanup_without_scheduler_and_scheduler_retry_hook(self):
        with override_settings(NORTHBOUND_DISCORD_SCHEDULER_ENABLED=False):
            self.manual();self.manual();self.assertEqual(self.delete.call_count,1)
        from .discord_cleanup import retry_cleanup
        with patch('core.team_discord_cleanup.retry_team_cleanup',return_value=[('team-1','done')]) as retry:
            self.assertIn(('team-1','done'),retry_cleanup(now=self.now))
            retry.assert_called_once_with(now=self.now)

    def test_scheduled_fallback_and_cleanup_use_same_path(self):
        self.fallback();self.assertEqual(deliver_team_schedule(self.config.pk,now=self.now),'sent')
        self.assertEqual(deliver_team_schedule(self.config.pk,now=self.now+timedelta(minutes=30)),'sent')
        self.assertEqual(TeamDiscordGeneration.objects.filter(output_format='text',complete=True).count(),2)
        self.assertEqual(self.delete.call_count,1)

    def test_unexpected_render_failure_retains_authorized_payload(self):
        expected=build_team_rumble(actor=self.host_user,team=self.team)
        with patch('core.team_discord_rumble._render_team_rumble',side_effect=RuntimeError('private')):
            result=render_team_rumble(actor=self.host_user,team=self.team)
        self.assertEqual(result.payload,expected);self.assertIsNone(result.rendering.png)
        self.assertNotIn('private',str(result.rendering.metadata))

    def test_final_delete_guard_rechecks_preference(self):
        # The transport itself, not merely the adapter's earlier check, enforces it.
        self.manual()
        def changed(url, message_id, **kwargs):
            self.config.delete_previous=False;self.config.save()
            # Bypass the test mock to exercise the actual guarded DELETE helper.
            return transport_delete(url,message_id,**kwargs)
        self.delete.side_effect=changed
        with patch('core.discord_notifications.build_opener',side_effect=AssertionError('No DELETE after revocation')):
            self.manual()
        old=TeamDiscordGeneration.objects.order_by('pk').first()
        self.assertEqual(old.cleanup_state,'pending');self.assertEqual(old.cleanup_failure,'paused')
        self.assertEqual(old.deleted_ids,[])

    def test_cleanup_lease_waits_then_recovers_without_posting(self):
        first=self.manual();self.delete.return_value=('network_error',0);self.manual()
        old=TeamDiscordGeneration.objects.get(delivery=first)
        lease=timezone.now()+timedelta(minutes=5)
        TeamDiscordGeneration.objects.filter(pk=old.pk).update(cleanup_state='cleaning',cleanup_claim=uuid4(),cleanup_after=lease)
        self.delete.reset_mock();self.assertEqual(clean_team_generation(old.pk,now=lease-timedelta(seconds=1)),'not_due')
        self.delete.assert_not_called();self.delete.return_value=('deleted',0)
        self.assertEqual(clean_team_generation(old.pk,now=lease),'done')
        self.assertEqual(self.send.call_count,2)


class TeamCleanupMigrationTests(TransactionTestCase):
    def test_preserves_existing_message_history_defaults_and_deleted_id_sequence(self):
        before=('core','0097_team_discord_configuration');after=('core','0098_team_rumble_cleanup_metadata')
        executor=MigrationExecutor(connection)
        try:
            executor.migrate([before]);apps=executor.loader.project_state([before]).apps
            Group=apps.get_model('core','ReadingGroup');Month=apps.get_model('core','ChallengeMonth');Team=apps.get_model('core','Team')
            Config=apps.get_model('core','TeamDiscordNotification');Delivery=apps.get_model('core','TeamDiscordDelivery');Generation=apps.get_model('core','TeamDiscordGeneration')
            group=Group.objects.create(name='Migration',slug='migration-cleanup')
            month=Month.objects.create(group=group,name='Synthetic',starts_on=date(2026,12,1),ends_on=date(2026,12,31))
            team=Team.objects.create(month=month,name='Team');config=Config.objects.create(team=team)
            delivery=Delivery.objects.create(configuration=config,request_id=uuid4(),configuration_revision=0,webhook_fingerprint='f'*64,outcome='sent')
            generation=Generation.objects.create(configuration=config,delivery=delivery,webhook_fingerprint='f'*64,message_ids=['12345678901234567'],complete=True)
            with connection.cursor() as cursor:
                cursor.execute("UPDATE sqlite_sequence SET seq=9000 WHERE name='core_teamdiscordgeneration'")
                cursor.execute('SELECT name,seq FROM sqlite_sequence');sequences=dict(cursor.fetchall())
            executor=MigrationExecutor(connection);executor.migrate([after])
            apps=executor.loader.project_state([after]).apps;Current=apps.get_model('core','TeamDiscordGeneration')
            row=Current.objects.get(pk=generation.pk)
            self.assertEqual(row.message_ids,['12345678901234567']);self.assertTrue(row.complete)
            self.assertEqual((row.output_format,row.cleanup_state,row.cleanup_attempts,row.superseded),('png','none',0,False))
            with connection.cursor() as cursor:
                cursor.execute('SELECT name,seq FROM sqlite_sequence');current=dict(cursor.fetchall())
            for name,value in sequences.items():self.assertGreaterEqual(current[name],value)
        finally:
            executor=MigrationExecutor(connection);executor.migrate(executor.loader.graph.leaf_nodes())
