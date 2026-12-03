from datetime import date, timedelta
from unittest.mock import patch
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.utils import timezone
from . import test_reader_rumble as fixture
from .models import TeamDiscordNotification, ModifierProvenance, MonthEnrollment, TeamAssignment, UserProfile
from .reader_rumble import build_reader_rumble
from .reader_rumble_rendering import RenderResult
from .team_discord_rumble import build_team_rumble, render_team_rumble


class TeamDiscordRumbleTests(TestCase):
    setUpFixture = fixture.ReaderRumbleTests.setUpFixture
    member = fixture.ReaderRumbleTests.member
    book = fixture.ReaderRumbleTests.book
    historical_book = fixture.ReaderRumbleTests.historical_book
    setUp = fixture.ReaderRumbleTests.setUp
    more_reader = fixture.ReaderRumbleTests.more_reader

    def config(self, team=None, **kwargs):
        defaults = dict(enabled=True, configured_by=self.host_user)
        defaults.update(kwargs)
        return TeamDiscordNotification.objects.create(team=team or self.team, **defaults)

    def data(self, actor=None, team=None):
        return build_team_rumble(actor=actor or self.host_user, team=team or self.team)

    def test_three_modes_frozen_evidence_and_browser_default(self):
        config = self.config()
        for base, bonus, expected, label in [(True,False,[200,100,50],'Base Pages'),
                (False,True,[60,20],'Bonus Points'),(True,True,[200,120,110],'Total Challenge Points')]:
            config.include_base=base;config.include_bonus=bonus
            config.save(update_fields=['include_base','include_bonus'])
            data=self.data()
            self.assertEqual([r['value'] for r in data['rows']],expected)
            self.assertEqual(data['metric'],label)
        self.assertEqual(build_reader_rumble(actor=self.host_user,team=self.team)['metric'],'Base Pages')
        with self.assertRaises(ValidationError):
            build_reader_rumble(actor=self.host_user,team=self.team,include_base=False)

    def test_individual_game_and_inactive_credit(self):
        self.config(include_base=False,include_bonus=True)
        ModifierProvenance.objects.create(month=self.month,participant=self.reader,
            source_type='game_reward',source_reference='team-rumble',source_label='Frozen',
            amount=400,effective_date=date(2026,9,15))
        ModifierProvenance.objects.create(month=self.month,participant=self.reader,
            source_type='game_reward',source_reference='inactive-rumble',source_label='Inactive',
            amount=900,is_active=False,effective_date=date(2026,9,15))
        self.assertEqual(self.data()['rows'][0]['value'],420)
        # A Team-only source cannot enter the individual query at all.
        with patch('core.score_aggregation.direct_team_game_totals',side_effect=AssertionError('Team credit queried')):
            self.assertEqual(self.data()['rows'][0]['value'],420)

    def test_config_authority_does_not_grant_score_visibility(self):
        self.config()
        self.month.reader_scores_visibility='hosts';self.month.save(update_fields=['reader_scores_visibility'])
        self.assertTrue(self.data()['rows'])
        with self.assertRaises(PermissionDenied):self.data(actor=self.leader_a_user)
        with self.assertRaises(PermissionDenied):self.data(actor=self.reader_user)
        with self.assertRaises(PermissionDenied):self.data(actor=self.owner_user)
        self.host_user.is_active=False;self.host_user.save(update_fields=['is_active'])
        with self.assertRaises(PermissionDenied):self.data()

    def test_team_isolation_transfers_and_inactive_roster(self):
        self.config();self.config(self.other_team,include_bonus=True)
        self.assertEqual(self.data(team=self.other_team)['rows'],[])
        TeamAssignment.objects.filter(month=self.month,participant=self.reader).update(ended_at=timezone.now())
        TeamAssignment.objects.create(month=self.month,participant=self.reader,team=self.other_team)
        self.assertNotIn(self.reader.pk,[r['participant_id'] for r in self.data()['rows']])
        self.assertEqual(self.data(team=self.other_team)['rows'][0]['value'],120)
        MonthEnrollment.objects.filter(month=self.month,participant=self.reader).update(is_active=False)
        self.assertEqual(self.data(team=self.other_team)['rows'],[])

    def test_disabled_config_and_restricted_host_scope(self):
        with self.assertRaises(PermissionDenied):self.data()
        config=self.config(enabled=False)
        with self.assertRaises(PermissionDenied):self.data()
        config.enabled=True;config.save(update_fields=['enabled'])
        self.config(self.other_team)
        MonthEnrollment.objects.create(month=self.month,participant=self.host)
        TeamAssignment.objects.create(month=self.month,participant=self.host,team=self.team)
        with self.assertRaises(PermissionDenied):self.data(team=self.other_team)

    def test_zero_ties_slots_and_display_name_legacy_privacy(self):
        self.config(include_base=False,include_bonus=True,include_zero=True,slots=5)
        for i in range(7):self.more_reader('zero-'+str(i))
        profile,_=UserProfile.objects.update_or_create(user=self.reader_user,defaults={'discord_username':'Reader Display Name','discord_username_is_public':False})
        before=self.data()
        profile.discord_username_is_public=True;profile.save(update_fields=['discord_username_is_public'])
        self.assertEqual(before,self.data())
        self.assertEqual(len(before['rows']),5)
        self.assertEqual([r['rank'] for r in before['rows']],list(range(1,6)))
        self.assertEqual(before['rows'][1]['display_name'],'Reader Display Name')
        self.assertEqual(before['rows'][2]['value'],0)
        self.assertEqual(set(before['rows'][0]),{'rank','participant_id','display_name','value'})

    def test_renderer_receives_authorized_data_and_same_fallback_payload(self):
        self.config(include_base=False,include_bonus=True)
        with patch('core.team_discord_rumble.render_reader_rumble',return_value=RenderResult(None,{'fallback':'formatted_text_message'})) as render:
            result=render_team_rumble(actor=self.host_user,team=self.team)
        sent=render.call_args.args[0]
        self.assertEqual(result.payload['rows'],sent['rows'])
        self.assertEqual(sent['metric'],'Bonus Points')
        self.assertNotIn('assets',result.payload)
        self.assertTrue(sent['timestamp'])
        self.assertIsNone(result.rendering.png)
        with patch('core.team_discord_rumble.render_reader_rumble') as render:
            with self.assertRaises(PermissionDenied):render_team_rumble(actor=self.reader_user,team=self.team)
            render.assert_not_called()

    def test_real_direct_team_credit_excluded(self):
        from .models import Game, GameRewardApplication, TeamGameCredit
        self.config(include_bonus=True)
        before=self.data()
        game=Game.objects.create(month=self.month,name='Team only',starts_at=timezone.now(),ends_at=timezone.now()+timedelta(minutes=1),advertised_bonus_pages=999)
        app=GameRewardApplication.objects.create(game=game,target_type='team_direct',target_team=self.team,
            target_label=self.team.name,amount=999,game_name_snapshot=game.name,advertised_bonus_pages_snapshot=999,reason='Synthetic award',applied_by=self.host_user)
        TeamGameCredit.objects.create(application=app,team=self.team,amount=999,effective_date=date(2026,9,15))
        self.assertEqual(before,self.data())

    def test_artwork_is_local_normalized_and_not_a_payload_url_fetch(self):
        from io import BytesIO
        from pathlib import Path
        from PIL import Image
        from django.core.files.base import ContentFile
        self.config()
        raw=BytesIO();Image.new('RGB',(10,10),'red').save(raw,format='JPEG')
        self.team.logo.save('team.jpg',ContentFile(raw.getvalue()),save=True)
        def render(payload,*,asset_directory):
            path=Path(asset_directory)/payload['assets']['logo']
            with Image.open(path) as image:self.assertEqual(image.format,'PNG')
            self.assertEqual(payload['rows'],self.data()['rows'])
            return RenderResult(b'png',{})
        with patch('core.team_discord_rumble.render_reader_rumble',side_effect=render):
            self.assertEqual(render_team_rumble(actor=self.host_user,team=self.team).rendering.png,b'png')
