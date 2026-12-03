"""H1 visibility windows are read-only presentation, not Game award rules."""
from datetime import datetime,timedelta,timezone as utc
from itertools import product
from unittest.mock import patch
from zoneinfo import ZoneInfo
from django.test import TestCase,TransactionTestCase
from django.urls import reverse
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from . import test_games_management_ui as fixture
from .models import (Game,ChallengeMonth,GameRewardApplication,GameRewardRecipient,ModifierProvenance,
    BookSubmission,AuditEvent,MonthEnrollment,TeamAssignment)
from .game_visibility import visible_games
from .score_aggregation import challenge_score_totals,challenge_team_totals

class GameVisibilityTests(TestCase):
    setUp=fixture.GamesManagementUITests.setUp
    member=fixture.GamesManagementUITests.member
    apply_reward=fixture.GamesManagementUITests.apply_reward
    def window(self,**flags):
        self.start=datetime(2026,12,2,12,tzinfo=utc.utc);self.end=self.start+timedelta(hours=2)
        Game.objects.filter(pk=self.game.pk).update(starts_at=self.start,ends_at=self.end,**flags)
        self.game.refresh_from_db()
    def listed(self,now,actor=None):
        return visible_games(month=self.month,actor=actor or self.reader_user,now=now).filter(pk=self.game.pk).exists()
    def state(self):
        return {m.__name__:list(m.objects.order_by('pk').values()) for m in
            (GameRewardApplication,GameRewardRecipient,ModifierProvenance,BookSubmission)}
    def url(self,name):return reverse(name,args=[self.group.slug,self.month.pk,self.game.pk])
    def test_defaults_preserve_visibility_before_and_after_window(self):
        self.window();self.assertFalse(self.game.hide_until_opening);self.assertFalse(self.game.hide_after_closing)
        self.assertTrue(self.listed(self.start-timedelta(days=10)));self.assertTrue(self.listed(self.end+timedelta(days=10)))
    def test_all_flag_combinations_and_exact_inclusive_open_exclusive_close(self):
        for opening,closing in product((False,True),repeat=2):
            self.window(hide_until_opening=opening,hide_after_closing=closing)
            for now,expected in ((self.start-timedelta(microseconds=1),not opening),(self.start,True),
                    (self.end-timedelta(microseconds=1),True),(self.end,not closing),(self.end+timedelta(microseconds=1),not closing)):
                with self.subTest(opening=opening,closing=closing,now=now):self.assertEqual(self.listed(now),expected)
    def test_hidden_direct_urls_and_list_are_filtered_before_and_after(self):
        self.window(hide_until_opening=True,hide_after_closing=True);self.client.force_login(self.reader_user)
        for now in (self.start-timedelta(seconds=1),self.end):
            with patch('core.game_visibility.timezone.now',return_value=now):
                self.assertEqual(self.client.get(self.detail_url).status_code,404)
                self.assertNotContains(self.client.get(self.list_url),self.game.name)
        with patch('core.game_visibility.timezone.now',return_value=self.start):
            self.assertEqual(self.client.get(self.detail_url).status_code,200)
    def test_challenge_preview_and_counts_exclude_hidden_games(self):
        self.window(hide_until_opening=True)
        for n in range(4):Game.objects.create(month=self.month,name='Visible '+str(n),starts_at=self.start,ends_at=self.end,advertised_bonus_pages=1)
        self.client.force_login(self.reader_user);before=self.state()
        with patch('core.game_visibility.timezone.now',return_value=self.start-timedelta(seconds=1)):
            page=self.client.get(self.month.get_absolute_url())
            self.assertNotContains(page,self.game.name);self.assertEqual(len(page.context['game_preview']),3)
            self.assertEqual(page.context['game_more_count'],1)
        self.assertEqual(before,self.state())
    def test_hidden_game_not_counted_when_every_game_is_hidden(self):
        self.window(hide_after_closing=True);self.client.force_login(self.reader_user)
        with patch('core.game_visibility.timezone.now',return_value=self.end):
            page=self.client.get(self.month.get_absolute_url())
            self.assertEqual(page.context['game_preview'],[]);self.assertEqual(page.context['game_more_count'],0)
    def test_existing_managers_retain_hidden_game_management_and_previews(self):
        self.window(hide_until_opening=True)
        for actor in (self.host_user,self.root):
            self.client.force_login(actor)
            with patch('core.game_visibility.timezone.now',return_value=self.start-timedelta(seconds=1)):
                self.assertContains(self.client.get(self.list_url),self.game.name)
                self.assertEqual(self.client.get(self.detail_url).status_code,200)
                self.assertEqual(self.client.get(self.url('game-edit')).status_code,200)
                page=self.client.get(self.month.get_absolute_url());self.assertIn(self.game,list(page.context['game_preview']))
    def test_other_staff_and_group_owner_do_not_gain_hidden_game_access(self):
        self.window(hide_until_opening=True)
        for actor in (self.floater_user,self.leader_user,self.owner_user,self.ended_user):
            self.client.force_login(actor)
            with patch('core.game_visibility.timezone.now',return_value=self.start-timedelta(seconds=1)):
                self.assertEqual(self.client.get(self.detail_url).status_code,404)
                self.assertEqual(self.client.get(self.url('game-edit')).status_code,403)
    def test_restricted_host_keeps_existing_game_management_authority(self):
        from .models import TeamAssignment
        MonthEnrollment.objects.create(month=self.month,participant=self.host)
        TeamAssignment.objects.create(month=self.month,participant=self.host,team=self.team)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(host_review_access='restricted');self.month.refresh_from_db()
        self.window(hide_until_opening=True)
        self.assertTrue(self.listed(self.start-timedelta(seconds=1),self.host_user))
        self.client.force_login(self.host_user)
        with patch('core.game_visibility.timezone.now',return_value=self.start-timedelta(seconds=1)):
            self.assertEqual(self.client.get(self.detail_url).status_code,200)
    def test_hidden_retired_games_stay_retired_and_do_not_leak(self):
        self.window(hide_after_closing=True);Game.objects.filter(pk=self.game.pk).update(is_active=False)
        self.client.force_login(self.reader_user)
        with patch('core.game_visibility.timezone.now',return_value=self.end):self.assertNotContains(self.client.get(self.list_url),self.game.name)
        self.client.force_login(self.host_user)
        with patch('core.game_visibility.timezone.now',return_value=self.end):self.assertContains(self.client.get(self.list_url),'Retired Games')
        self.game.refresh_from_db();self.assertFalse(self.game.is_active)
    def test_disabled_games_keep_reader_gate_and_manager_access(self):
        self.window(hide_until_opening=True);ChallengeMonth.objects.filter(pk=self.month.pk).update(games_enabled=False)
        self.client.force_login(self.reader_user);self.assertEqual(self.client.get(self.detail_url).status_code,403)
        page=self.client.get(self.month.get_absolute_url());self.assertEqual(page.context['game_preview'],[])
        self.client.force_login(self.host_user);self.assertEqual(self.client.get(self.detail_url).status_code,200)
    def test_fall_dst_repeated_wall_clock_uses_distinct_instants(self):
        zone=ZoneInfo('America/New_York');self.group.timezone=zone.key;self.group.save(update_fields=['timezone'])
        opening=datetime(2026,11,1,1,30,tzinfo=zone,fold=1);closing=datetime(2026,11,1,2,30,tzinfo=zone)
        Game.objects.filter(pk=self.game.pk).update(starts_at=opening,ends_at=closing,hide_until_opening=True,hide_after_closing=True)
        self.assertFalse(self.listed(datetime(2026,11,1,1,45,tzinfo=zone,fold=0)))
        self.assertTrue(self.listed(opening));self.assertFalse(self.listed(closing))
    def test_spring_dst_window_uses_existing_aware_timestamps(self):
        zone=ZoneInfo('America/New_York');opening=datetime(2027,3,14,1,30,tzinfo=zone);closing=datetime(2027,3,14,3,30,tzinfo=zone)
        Game.objects.filter(pk=self.game.pk).update(starts_at=opening,ends_at=closing,hide_until_opening=True,hide_after_closing=True)
        self.assertTrue(self.listed(datetime(2027,3,14,7,0,tzinfo=utc.utc)))
        self.assertTrue(self.listed(opening));self.assertFalse(self.listed(closing))
    def test_existing_game_form_saves_flags_using_group_timezone_and_actor_history(self):
        self.group.timezone='America/New_York';self.group.save(update_fields=['timezone'])
        self.client.force_login(self.host_user);url=self.url('game-edit');page=self.client.get(url)
        self.assertContains(page,'Hide Until Opening');self.assertContains(page,'Hide After Closing')
        before=self.state();response=self.client.post(url,{'name':self.game.name,'starts_at':'2026-12-02T09:00',
            'ends_at':'2026-12-02T10:00','advertised_bonus_pages':50,'hide_until_opening':'on','hide_after_closing':'on'})
        self.assertEqual(response.status_code,302);self.game.refresh_from_db()
        self.assertTrue(self.game.hide_until_opening);self.assertTrue(self.game.hide_after_closing)
        self.assertEqual(self.game.starts_at,datetime(2026,12,2,14,tzinfo=utc.utc));self.assertEqual(before,self.state())
        self.assertTrue(AuditEvent.objects.filter(action='game.updated',actor=self.host_user,summary__contains='hide_until_opening').exists())
    def test_visibility_does_not_change_award_participation_or_scoring(self):
        application=self.apply_reward();before=self.state()
        scores=challenge_score_totals(month=self.month);teams=challenge_team_totals(month=self.month,team_ids=[self.team.pk])
        self.window(hide_until_opening=True,hide_after_closing=True)
        from .game_rewards import game_reward_application_unavailable_reason,preview_game_reward
        self.assertEqual(game_reward_application_unavailable_reason(self.game),'')
        recipients,_=preview_game_reward(game=self.game,actor=self.host_user,target_type='team',target_team=self.team)
        self.assertEqual({m.pk for m in recipients},{self.reader.pk,self.leader.pk})
        for now in (self.start-timedelta(days=1),self.end+timedelta(days=1)):self.assertFalse(self.listed(now))
        self.assertEqual(before,self.state());self.assertEqual(scores,challenge_score_totals(month=self.month))
        self.assertEqual(teams,challenge_team_totals(month=self.month,team_ids=[self.team.pk]))
    def test_create_form_retains_default_off_settings_when_omitted(self):
        self.client.force_login(self.host_user)
        response=self.client.post(reverse('game-create',args=[self.group.slug,self.month.pk]),{'name':'New default game',
            'starts_at':'2026-12-02T09:00','ends_at':'2026-12-02T10:00','advertised_bonus_pages':25})
        self.assertEqual(response.status_code,302)
        game=Game.objects.get(name='New default game');self.assertFalse(game.hide_until_opening);self.assertFalse(game.hide_after_closing)

class GameVisibilityMigrationTests(TransactionTestCase):
    setUp=fixture.GamesManagementUITests.setUp
    member=fixture.GamesManagementUITests.member
    apply_reward=fixture.GamesManagementUITests.apply_reward
    def test_additive_defaults_preserve_games_rewards_and_personal_provenance(self):
        self.apply_reward();old=[('core','0094_scavenger_photo_evidence_policy')];new=[('core','0095_game_visibility_windows')]
        executor=MigrationExecutor(connection)
        try:
            executor.migrate(old);apps=executor.loader.project_state(old).apps
            names=('Game','GameRewardApplication','GameRewardRecipient','ModifierProvenance')
            before={name:list(apps.get_model('core',name).objects.order_by('pk').values()) for name in names}
            executor=MigrationExecutor(connection);executor.migrate(new);apps=executor.loader.project_state(new).apps
            after={name:list(apps.get_model('core',name).objects.order_by('pk').values()) for name in names}
            for game in after['Game']:
                self.assertIs(game.pop('hide_until_opening'),False);self.assertIs(game.pop('hide_after_closing'),False)
            self.assertEqual(before,after)
            self.assertEqual(len(executor.loader.disk_migrations[new[0]].operations),2)
        finally:
            executor=MigrationExecutor(connection);executor.migrate(executor.loader.graph.leaf_nodes())

    def test_empty_sqlite_game_table_retains_deleted_id_sequence(self):
        if connection.vendor!='sqlite':self.skipTest('SQLite rebuild safeguard')
        old=[('core','0094_scavenger_photo_evidence_policy')];new=[('core','0095_game_visibility_windows')]
        executor=MigrationExecutor(connection)
        try:
            executor.migrate(old);apps=executor.loader.project_state(old).apps
            GameModel=apps.get_model('core','Game');GameModel.objects.all().delete()
            with connection.cursor() as cursor:
                cursor.execute("SELECT seq FROM sqlite_sequence WHERE name='core_game'");previous=cursor.fetchone()[0]
            executor=MigrationExecutor(connection);executor.migrate(new)
            with connection.cursor() as cursor:
                cursor.execute("SELECT seq FROM sqlite_sequence WHERE name='core_game'");self.assertEqual(cursor.fetchone()[0],previous)
            apps=executor.loader.project_state(new).apps
            game=apps.get_model('core','Game').objects.create(month_id=self.month.pk,name='Never reuse identity',
                starts_at=self.game.starts_at,ends_at=self.game.ends_at,advertised_bonus_pages=10)
            self.assertGreater(game.pk,previous)
            self.assertFalse(game.hide_until_opening);self.assertFalse(game.hide_after_closing)
        finally:
            executor=MigrationExecutor(connection);executor.migrate(executor.loader.graph.leaf_nodes())
