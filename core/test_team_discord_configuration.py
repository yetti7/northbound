"""H3A synthetic destinations; all outbound transport blocked or mocked."""
from datetime import datetime,timezone as utc
from unittest.mock import patch,MagicMock
from django.test import TestCase,TransactionTestCase,override_settings,Client
from django.core.exceptions import ValidationError,PermissionDenied
from django.db import connection,IntegrityError,transaction
from django.db.migrations.executor import MigrationExecutor
from django.urls import reverse
from django.utils import timezone
from . import test_games_management_ui as fixture
from .models import (Team,ChallengeMonth,ChallengeStaffAssignment,MonthEnrollment,TeamAssignment,PlatformSettings,
    TeamDiscordNotification,TeamDiscordDelivery,TeamDiscordGeneration,GroupDiscordNotification,
    DiscordReportSchedule,DiscordManualDelivery,DiscordReportDelivery,DiscordReportGeneration,AuditEvent)
from .team_discord import (can_configure_team_discord,version,save_configuration,TeamNotificationForm,
    test_token as request_token,test_webhook as deliver_test,fingerprint)
from .integrations.secrets import decrypt_token

WEBHOOK='https://discord.com/api/webhooks/12345678901234567/'+'A'*28
OTHER='https://discord.com/api/webhooks/98765432109876543/'+'B'*28
@override_settings(NORTHBOUND_DISCORD_NOTIFICATIONS_ENABLED=True,NORTHBOUND_DISCORD_ALLOW_DEVELOPMENT=True)
class TeamDiscordTests(TestCase):
    setUp_fixture=fixture.GamesManagementUITests.setUp
    member=fixture.GamesManagementUITests.member
    def setUp(self):
        self.setUp_fixture();self.other=Team.objects.create(month=self.month,name='Other Team')
        PlatformSettings.objects.update_or_create(pk=1,defaults={'discord_notifications_override':None})
        self.addCleanup(patch.stopall)
        patch('socket.create_connection',side_effect=AssertionError('No external network in H3A tests')).start()
        patch('socket.socket.connect',side_effect=AssertionError('No external network in H3A tests')).start()
    def url(self,team=None):return reverse('team-discord-settings',args=[self.group.slug,self.month.pk,(team or self.team).pk])
    def data(self,team=None,actor=None,**changes):
        team=team or self.team;actor=actor or self.host_user
        return {'version':version(team,actor),'enabled':'on','webhook_url':WEBHOOK,'frequency':'disabled','slots':20,
            'include_base':'on','delete_previous':'on',**changes}
    def save(self,team=None,actor=None,**changes):
        team=team or self.team;actor=actor or self.host_user
        return save_configuration(team_id=team.pk,actor=actor,data=self.data(team,actor,**changes))
    def state(self):
        return {m.__name__:list(m.objects.order_by('pk').values()) for m in
            (TeamDiscordNotification,TeamDiscordDelivery,TeamDiscordGeneration,GroupDiscordNotification,
             DiscordReportSchedule,DiscordManualDelivery,DiscordReportDelivery,DiscordReportGeneration,AuditEvent)}
    def test_defaults_match_rumble_and_get_does_not_create_records(self):
        from .reader_rumble import ReaderRumbleForm,LIMITS
        self.client.force_login(self.host_user);before=self.state();page=self.client.get(self.url())
        self.assertEqual(page.status_code,200);form=page.context['form']
        self.assertFalse(form.initial['enabled']);self.assertEqual(form.initial['frequency'],'disabled')
        self.assertEqual(form.initial['slots'],ReaderRumbleForm().fields['top'].initial)
        self.assertEqual([n for n,label in form.fields['slots'].choices],list(LIMITS))
        self.assertTrue(form.initial['include_base']);self.assertFalse(form.initial['include_bonus']);self.assertFalse(form.initial['include_zero'])
        self.assertTrue(form.initial['delete_previous']);self.assertEqual(before,self.state())
        self.assertContains(page,'Send Reader Rumble Now')
        self.assertContains(page,'name="action" value="send" disabled')
        self.assertContains(page,'Scheduled reports run during Active and Finalizing Challenges.')
    def test_requested_role_matrix_and_button_visibility(self):
        for actor in (self.root,self.host_user,self.floater_user,self.leader_user):
            self.assertTrue(can_configure_team_discord(actor,self.team));self.client.force_login(actor)
            self.assertEqual(self.client.get(self.url()).status_code,200)
            page=self.client.get(reverse('team-detail',args=[self.group.slug,self.month.pk,self.team.pk]))
            self.assertContains(page,'Edit Discord Notifications')
        for actor in (self.reader_user,self.owner_user,self.ended_user):
            self.assertFalse(can_configure_team_discord(actor,self.team));self.client.force_login(actor)
            self.assertEqual(self.client.get(self.url()).status_code,403)
            self.assertNotContains(self.client.get(reverse('team-detail',args=[self.group.slug,self.month.pk,self.team.pk])),'Edit Discord Notifications')
    def test_team_leader_only_own_team_get_post_and_test(self):
        self.save(team=self.other);self.client.force_login(self.leader_user)
        self.assertEqual(self.client.get(self.url(self.other)).status_code,403)
        self.assertEqual(self.client.post(self.url(self.other),self.data(self.other,self.leader_user)).status_code,403)
        with self.assertRaises(PermissionDenied):self.save(team=self.other,actor=self.leader_user)
        with self.assertRaises(PermissionDenied):deliver_test(team_id=self.other.pk,actor=self.leader_user,token=request_token(self.other,self.leader_user))
        self.save(actor=self.leader_user)
    def test_restricted_host_scope_precedes_other_permissions(self):
        MonthEnrollment.objects.create(month=self.month,participant=self.host)
        TeamAssignment.objects.create(month=self.month,participant=self.host,team=self.team)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(host_review_access='restricted');self.month.refresh_from_db()
        self.save();self.assertFalse(can_configure_team_discord(self.host_user,self.other))
        with self.assertRaises(PermissionDenied):self.save(team=self.other)
    def test_floaters_hosts_cannot_cross_challenge_and_administrator_can(self):
        othermonth=ChallengeMonth.objects.create(group=self.group,name='Outside',status='active')
        team=Team.objects.create(month=othermonth,name='Outside')
        for actor in (self.host_user,self.floater_user,self.leader_user):
            with self.assertRaises(PermissionDenied):self.save(team=team,actor=actor)
        self.save(team=team,actor=self.root)
    def test_save_encrypts_secret_and_audit_status_do_not_contain_it(self):
        config=self.save();self.assertNotEqual(config.encrypted_webhook,WEBHOOK);self.assertEqual(decrypt_token(config.encrypted_webhook),WEBHOOK)
        self.assertEqual(config.configured_by_id,self.host_user.pk)
        self.assertNotIn(WEBHOOK,str(list(AuditEvent.objects.values())))
        self.client.force_login(self.host_user);page=self.client.get(self.url())
        self.assertNotContains(page,WEBHOOK);self.assertNotContains(page,config.encrypted_webhook)
    def test_invalid_bound_form_redacts_entered_webhook(self):
        self.client.force_login(self.host_user)
        page=self.client.post(self.url(),{**self.data(include_base='',include_bonus=''),'action':'save'})
        self.assertEqual(page.status_code,200);self.assertNotContains(page,WEBHOOK);self.assertNotContains(page,'A'*28)
        self.assertFalse(TeamDiscordNotification.objects.exists())
    def test_score_modes_slots_and_validation(self):
        for base,bonus in ((True,False),(False,True),(True,True)):
            config=self.save(include_base='on' if base else '',include_bonus='on' if bonus else '',webhook_url=WEBHOOK)
            self.assertEqual((config.include_base,config.include_bonus),(base,bonus))
        before=self.state()
        for values in ({'include_base':'','include_bonus':''},{'slots':26},{'slots':6},{'frequency':'not-a-schedule'}):
            with self.assertRaises(ValidationError):self.save(**values)
            self.assertEqual(before,self.state())
    def test_at_least_one_score_category_enforced_by_database(self):
        self.save()
        with self.assertRaises(IntegrityError),transaction.atomic():TeamDiscordNotification.objects.update(include_base=False,include_bonus=False)
    def test_existing_schedule_options_and_group_timezone(self):
        for frequency in ('disabled','30m','1h','6h','12h','daily','weekly','custom'):
            config=self.save(frequency=frequency,times='08:00',weekdays=['2'])
            self.assertEqual(config.frequency,frequency);self.assertEqual(config.timezone_name,self.group.timezone)
        self.assertFalse(DiscordReportSchedule.objects.exists());self.assertFalse(TeamDiscordDelivery.objects.exists())
    def test_invalid_times_days_and_weekly_rules_fail_atomically(self):
        self.save();before=self.state()
        for values in ({'frequency':'daily','times':''},{'frequency':'weekly','times':'08:00','weekdays':[]},
            {'frequency':'daily','times':'25:00'},{'frequency':'daily','times':'08:00,09:00'},
            {'frequency':'weekly','times':'08:00','weekdays':['1','2']},{'frequency':'custom','times':'08:00,08:00','weekdays':['1']}):
            with self.assertRaises(ValidationError):self.save(**values)
            self.assertEqual(before,self.state())
    def test_stale_settings_timezone_and_role_changes_rejected(self):
        data=self.data();self.save();before=self.state()
        with self.assertRaises(ValidationError):save_configuration(team_id=self.team.pk,actor=self.host_user,data=data)
        self.assertEqual(before,self.state())
        data=self.data();self.group.timezone='Pacific/Auckland';self.group.save(update_fields=['timezone'])
        with self.assertRaises(ValidationError):save_configuration(team_id=self.team.pk,actor=self.host_user,data=data)
        ChallengeStaffAssignment.objects.filter(month=self.month,membership=self.host).update(ended_at=timezone.now())
        with self.assertRaises(PermissionDenied):self.save()
    def test_cross_team_tokens_and_group_destination_fields_rejected(self):
        self.save();before=self.state()
        with self.assertRaises(ValidationError):save_configuration(team_id=self.other.pk,actor=self.host_user,data=self.data())
        with self.assertRaises(ValidationError):self.save(destination='community')
        self.assertEqual(before,self.state())
    def test_group_and_other_team_settings_unchanged(self):
        GroupDiscordNotification.objects.create(group=self.group,enabled=True,encrypted_webhook='existing-group-ciphertext')
        self.save(team=self.other,webhook_url=OTHER,frequency='weekly',times='09:00',weekdays=['3'])
        other=list(TeamDiscordNotification.objects.filter(team=self.other).values());group=list(GroupDiscordNotification.objects.values())
        self.save(frequency='daily',times='08:00')
        self.assertEqual(other,list(TeamDiscordNotification.objects.filter(team=self.other).values()))
        self.assertEqual(group,list(GroupDiscordNotification.objects.values()))
    def test_remove_preserves_settings_and_tracking_and_disables_destination(self):
        config=self.save();attempt=TeamDiscordDelivery.objects.create(configuration=config,request_id=__import__('uuid').uuid4(),configuration_revision=config.revision,webhook_fingerprint=fingerprint(config))
        generation=TeamDiscordGeneration.objects.create(configuration=config,delivery=attempt,webhook_fingerprint=fingerprint(config),message_ids=['12345678901234567'])
        with patch('core.discord_cleanup.delete_message') as delete:
            config=self.save(webhook_url='',remove_webhook='on');delete.assert_not_called()
        self.assertFalse(config.enabled);self.assertEqual(config.encrypted_webhook,'');generation.refresh_from_db();self.assertEqual(generation.message_ids,['12345678901234567'])
    def test_message_tracking_cannot_cross_team_or_destination(self):
        config=self.save();other=self.save(team=self.other,webhook_url=OTHER)
        attempt=TeamDiscordDelivery.objects.create(configuration=config,request_id=__import__('uuid').uuid4(),configuration_revision=config.revision,webhook_fingerprint=fingerprint(config))
        for destination,identity in ((other,fingerprint(config)),(config,fingerprint(other))):
            with self.assertRaises(ValidationError):TeamDiscordGeneration.objects.create(configuration=destination,delivery=attempt,webhook_fingerprint=identity,message_ids=['12345678901234567'])
    def test_connectivity_test_mocked_deduplicated_and_no_report_tracking(self):
        config=self.save();token=request_token(self.team,self.host_user)
        with patch('core.team_discord.send_webhook',return_value=('sent',0)) as send:
            attempt=deliver_test(team_id=self.team.pk,actor=self.host_user,token=token)
            repeated=deliver_test(team_id=self.team.pk,actor=self.host_user,token=token)
        self.assertEqual(attempt.pk,repeated.pk);self.assertEqual(attempt.outcome,'sent');send.assert_called_once()
        self.assertEqual(send.call_args.args[0],WEBHOOK);self.assertNotIn(self.reader.display_name,str(send.call_args.args[1]))
        self.assertFalse(TeamDiscordGeneration.objects.exists());self.assertFalse(DiscordManualDelivery.objects.exists())
    def test_disabled_and_master_gates_prevent_transport(self):
        self.save()
        for override,environment,development,expected in ((False,True,True,'global_disabled_gui'),(None,False,True,'global_disabled'),(None,True,False,'development_blocked')):
            PlatformSettings.objects.filter(pk=1).update(discord_notifications_override=override)
            with override_settings(NORTHBOUND_DISCORD_NOTIFICATIONS_ENABLED=environment,NORTHBOUND_DISCORD_ALLOW_DEVELOPMENT=development,NORTHBOUND_DEVELOPMENT_BANNER=True),patch('core.team_discord.send_webhook') as send:
                attempt=deliver_test(team_id=self.team.pk,actor=self.host_user,token=request_token(self.team,self.host_user))
                self.assertEqual(attempt.failure_category,expected);send.assert_not_called()
        PlatformSettings.objects.filter(pk=1).update(discord_notifications_override=None);self.save(enabled='')
        with patch('core.team_discord.send_webhook') as send:
            attempt=deliver_test(team_id=self.team.pk,actor=self.host_user,token=request_token(self.team,self.host_user));send.assert_not_called()
        self.assertEqual(attempt.failure_category,'destination_disabled')
    def test_test_token_is_bound_to_team_actor_revision_and_endpoint(self):
        self.save();self.save(team=self.other,webhook_url=OTHER);token=request_token(self.team,self.host_user)
        with self.assertRaises(ValidationError):deliver_test(team_id=self.other.pk,actor=self.host_user,token=token)
        with self.assertRaises(ValidationError):deliver_test(team_id=self.team.pk,actor=self.root,token=token)
        self.save(webhook_url=OTHER)
        with self.assertRaises(ValidationError):deliver_test(team_id=self.team.pk,actor=self.host_user,token=token)
        self.assertFalse(TeamDiscordDelivery.objects.exists())
    def test_config_change_during_transport_guard_blocks_send(self):
        from .discord_notifications import send_webhook as actual_send
        self.save()
        def rotated(url,payload,**kwargs):
            TeamDiscordNotification.objects.filter(team=self.team).update(enabled=False)
            return actual_send(url,payload,**kwargs)
        with patch('core.team_discord.send_webhook',side_effect=rotated),patch('core.discord_notifications.build_opener') as network:
            attempt=deliver_test(team_id=self.team.pk,actor=self.host_user,token=request_token(self.team,self.host_user))
            network.assert_not_called()
        self.assertEqual(attempt.failure_category,'destination_disabled')
    def test_unreadable_webhook_and_transport_errors_are_sanitized(self):
        self.save();TeamDiscordNotification.objects.filter(team=self.team).update(encrypted_webhook='malformed-ciphertext')
        attempt=deliver_test(team_id=self.team.pk,actor=self.host_user,token=request_token(self.team,self.host_user));self.assertEqual(attempt.failure_category,'unreadable_webhook')
        self.save()
        with patch('core.team_discord.send_webhook',side_effect=RuntimeError(WEBHOOK)):
            attempt=deliver_test(team_id=self.team.pk,actor=self.host_user,token=request_token(self.team,self.host_user))
        self.assertEqual(attempt.outcome,'uncertain');self.assertNotIn(WEBHOOK,str(TeamDiscordDelivery.objects.values().get(pk=attempt.pk)))
    def test_rate_limit_does_not_affect_other_team_or_retry_automatically(self):
        self.save();self.save(team=self.other,webhook_url=OTHER)
        with patch('core.team_discord.send_webhook',return_value=('rate_limited',60)) as send:
            first=deliver_test(team_id=self.team.pk,actor=self.host_user,token=request_token(self.team,self.host_user))
            self.assertIsNotNone(first.retry_at)
            deliver_test(team_id=self.team.pk,actor=self.host_user,token=request_token(self.team,self.host_user));self.assertEqual(send.call_count,1)
            deliver_test(team_id=self.other.pk,actor=self.host_user,token=request_token(self.other,self.host_user));self.assertEqual(send.call_count,2)
    def test_default_transport_without_team_guard_remains_compatible(self):
        from .discord_notifications import send_webhook
        response=MagicMock();response.status=204
        with patch('core.discord_notifications.build_opener') as network:
            network.return_value.open.return_value.__enter__.return_value=response
            self.assertEqual(send_webhook(WEBHOOK,{'content':'Synthetic group test'},detailed=True),('sent',0))
            network.return_value.open.assert_called_once()
    def test_disabled_global_ui_and_direct_test_post_do_not_send(self):
        self.save();PlatformSettings.objects.filter(pk=1).update(discord_notifications_override=False)
        self.client.force_login(self.host_user);page=self.client.get(self.url())
        self.assertContains(page,'Test webhook');self.assertContains(page,' disabled')
        with patch('core.team_discord.send_webhook') as send:
            self.client.post(self.url(),{'action':'test','test_token':page.context['test_token']});send.assert_not_called()
    def test_no_automatic_report_registration_or_manual_control(self):
        self.save(frequency='1h')
        self.assertFalse(DiscordReportSchedule.objects.exists());self.assertFalse(TeamDiscordDelivery.objects.exists());self.assertFalse(TeamDiscordGeneration.objects.exists())
        self.client.force_login(self.host_user);page=self.client.get(self.url())
        self.assertNotContains(page,'name="action" value="manual"');self.assertNotContains(page,'Send now')
    def test_csrf_and_cross_challenge_urls_protected(self):
        csrf=Client(enforce_csrf_checks=True);csrf.force_login(self.host_user)
        self.assertEqual(csrf.post(self.url(),{**self.data(),'action':'save'}).status_code,403)
        self.client.force_login(self.root)
        wrong=reverse('team-discord-settings',args=[self.group.slug,self.month.pk+99,self.team.pk])
        self.assertEqual(self.client.get(wrong).status_code,404)

    def test_http_save_and_invalid_test_token_are_safe_and_redacted(self):
        self.client.force_login(self.host_user)
        response=self.client.post(self.url(),{**self.data(),'action':'save'})
        self.assertEqual(response.status_code,302)
        response=self.client.post(self.url(),{'action':'test','test_token':'invalid'})
        self.assertEqual(response.status_code,200);self.assertContains(response,'Reload before testing')
        self.assertNotContains(response,WEBHOOK);self.assertFalse(TeamDiscordDelivery.objects.exists())
    def test_permission_and_master_changes_at_final_transport_gate_block_http(self):
        from .discord_notifications import send_webhook as actual_send
        self.save()
        for category in ('permission_revoked','global_disabled_gui'):
            def guarded(url,payload,**kwargs):
                if category=='permission_revoked':
                    ChallengeStaffAssignment.objects.filter(month=self.month,membership=self.host).update(ended_at=timezone.now())
                else:PlatformSettings.objects.filter(pk=1).update(discord_notifications_override=False)
                return actual_send(url,payload,**kwargs)
            with patch('core.team_discord.send_webhook',side_effect=guarded),patch('core.discord_notifications.build_opener') as network:
                attempt=deliver_test(team_id=self.team.pk,actor=self.host_user,token=request_token(self.team,self.host_user))
                network.assert_not_called();self.assertEqual(attempt.failure_category,category)
            ChallengeStaffAssignment.objects.filter(month=self.month,membership=self.host).update(ended_at=None)
    def test_invalid_webhook_origins_and_scopes_do_not_persist(self):
        before=self.state()
        for url in ('http://discord.com/api/webhooks/1/token','https://example.com/api/webhooks/1/token','https://discord.com/channels/1/2','https://discord.com/api/webhooks/12345678901234567/'+'A'*28+'?wait=true'):
            with self.assertRaises(ValidationError):self.save(webhook_url=url)
            self.assertEqual(before,self.state())
    def test_schedule_uses_existing_dst_rules_without_creating_jobs(self):
        from .discord_scheduling import next_run
        self.group.timezone='America/New_York';self.group.save(update_fields=['timezone'])
        config=self.save(frequency='daily',times='02:30')
        slot=next_run(config,datetime(2027,3,14,6,59,tzinfo=utc.utc),zone_name=config.timezone_name)
        self.assertGreater(slot,datetime(2027,3,14,6,59,tzinfo=utc.utc))
        self.assertFalse(DiscordReportSchedule.objects.exists());self.assertFalse(TeamDiscordDelivery.objects.exists())
    def test_webhook_test_transport_status_never_exposes_credentials(self):
        self.save()
        for result in ('sent','rejected','server_error','network_error','timeout'):
            with patch('core.team_discord.send_webhook',return_value=(result,0)):
                attempt=deliver_test(team_id=self.team.pk,actor=self.host_user,token=request_token(self.team,self.host_user))
            self.assertEqual(attempt.outcome,'sent' if result=='sent' else 'uncertain' if result in ('timeout','network_error') else 'failed')
            self.assertNotIn(WEBHOOK,str(TeamDiscordDelivery.objects.values().get(pk=attempt.pk)))

class TeamDiscordMigrationTests(TransactionTestCase):
    def test_additive_models_preserve_existing_records_and_id_sequences(self):
        executor=MigrationExecutor(connection)
        previous=[('core','0096_direct_team_game_credit')];target=[('core','0097_team_discord_configuration')]
        try:
            executor.migrate(previous)
            with connection.cursor() as cursor:
                tables=connection.introspection.table_names()
                before={name:list(cursor.execute('SELECT * FROM "'+name+'"')) for name in tables if name not in ('django_migrations','sqlite_sequence')}
                cursor.execute('UPDATE sqlite_sequence SET seq=999 WHERE name=%s',['core_team'])
                if cursor.rowcount==0:cursor.execute('INSERT INTO sqlite_sequence(name,seq) VALUES(%s,%s)',['core_team',999])
                sequences=dict(cursor.execute('SELECT name,seq FROM sqlite_sequence'))
            executor=MigrationExecutor(connection);executor.migrate(target)
            with connection.cursor() as cursor:
                self.assertEqual(set(connection.introspection.table_names())-set(tables),{'core_teamdiscordnotification','core_teamdiscorddelivery','core_teamdiscordgeneration'})
                for name,rows in before.items():self.assertEqual(rows,list(cursor.execute('SELECT * FROM "'+name+'"')),name)
                current=dict(cursor.execute('SELECT name,seq FROM sqlite_sequence'))
                for name,value in sequences.items():
                    if name!='django_migrations':self.assertEqual(current[name],value,name)
                for name in ('core_teamdiscordnotification','core_teamdiscorddelivery','core_teamdiscordgeneration'):
                    self.assertEqual(cursor.execute('SELECT COUNT(*) FROM "'+name+'"').fetchone()[0],0)
        finally:
            executor=MigrationExecutor(connection);executor.migrate(executor.loader.graph.leaf_nodes())
