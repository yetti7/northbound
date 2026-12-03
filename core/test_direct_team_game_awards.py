"""H2: dedicated Team credit, frozen correction history and independent personal scores."""
from datetime import datetime,date,timezone as utc
from uuid import uuid4
from unittest.mock import patch
from django.test import TestCase,TransactionTestCase
from django.core.exceptions import ValidationError
from django.db import transaction,IntegrityError,connection
from django.db.migrations.executor import MigrationExecutor
from django.urls import reverse
from django.utils import timezone
from . import test_games_management_ui as fixture
from .models import (Team,TeamGameCredit,GameRewardApplication,GameRewardRecipient,ModifierProvenance,
    BookSubmission,ChallengeMonth,MonthEnrollment,TeamAssignment,AuditEvent,RecoveryOperation)
from .game_rewards import apply_game_reward,preview_game_reward,void_game_reward
from .game_reward_changes import version,preview_change,apply_change,transition_award
from .score_aggregation import challenge_score_totals,challenge_team_totals,direct_team_game_totals

class DirectTeamAwardTests(TestCase):
    setUp=fixture.GamesManagementUITests.setUp
    member=fixture.GamesManagementUITests.member
    def award(self,mode='team_direct',amount=20,key=None,actor=None,team=None):
        return apply_game_reward(game=self.game,actor=actor or self.host_user,target_type=mode,amount=amount,
            target_team=(team or self.team) if mode in {'team','team_direct'} else None,
            target_participant=self.reader if mode=='reader' else None,reason='Game award',idempotency_key=key or uuid4())[0]
    def snapshot(self):
        return {m.__name__:list(m.objects.order_by('pk').values()) for m in
            (GameRewardApplication,GameRewardRecipient,TeamGameCredit,ModifierProvenance,BookSubmission,AuditEvent)}
    def total(self,team=None,**bounds):return challenge_team_totals(month=self.month,team_ids=[(team or self.team).pk],**bounds)[(team or self.team).pk]
    def change(self,app,operation,amount=None,actor=None,key=None):
        actor=actor or self.host_user;key=key or uuid4();identity=version(app,actor)
        values={'application':app,'actor':actor,'operation':operation,'amount':amount,'note':'','key':key,'identity':identity}
        before=self.snapshot();impact,token=preview_change(**values);self.assertEqual(before,self.snapshot())
        result=apply_change(**values,token=token);return result,impact
    def request(self,app,mode):
        from .recovery import RecoveryRequest
        from .recovery_modifiers import game_application_label
        label=game_application_label(app)
        return RecoveryRequest(actor=self.root,tier=2,action='game_reward.'+mode,target_type='GameRewardApplication',
            target_id=str(app.pk),target_label=label,reason='Exceptional repair',required_confirmation=label,
            supplied_confirmation=label,confirmation_method='exact target label',group=self.group,challenge=self.month)
    def test_direct_award_once_without_reader_credit(self):
        before=challenge_score_totals(month=self.month);app=self.award()
        self.assertEqual(self.total(),20);self.assertEqual(before,challenge_score_totals(month=self.month))
        self.assertEqual(app.team_credit.amount,20);self.assertFalse(app.recipients.exists());self.assertFalse(ModifierProvenance.objects.exists())
    def test_all_four_assignment_modes_keep_existing_values_and_recipient_semantics(self):
        direct=self.award();team=self.award('team');challenge=self.award('challenge');reader=self.award('reader')
        self.assertEqual((team.target_type,challenge.target_type,reader.target_type),('team','challenge','reader'))
        self.assertEqual([a.recipients.count() for a in (direct,team,challenge,reader)],[0,2,2,1])
        self.assertEqual(self.total(),120);scores=challenge_score_totals(month=self.month)
        self.assertEqual((scores[self.reader.pk]['total_pages'],scores[self.leader.pk]['total_pages']),(60,40))
    def test_multiple_intentional_awards_and_same_request_deduplication(self):
        key=uuid4();first=self.award(key=key);second=self.award(key=key)
        self.assertEqual(first.pk,second.pk);self.assertEqual(TeamGameCredit.objects.count(),1)
        self.award();self.assertEqual(self.total(),40)
        before=self.snapshot()
        with self.assertRaises(ValidationError):self.award(amount=30,key=key)
        self.assertEqual(before,self.snapshot())
    def test_empty_team_and_archived_team_rules(self):
        empty=Team.objects.create(month=self.month,name='Empty')
        app=self.award(team=empty);self.assertEqual(self.total(empty),20)
        Team.objects.filter(pk=empty.pk).update(is_archived=True)
        before=self.snapshot()
        with self.assertRaises(ValidationError):self.award(team=empty)
        self.assertEqual(before,self.snapshot());self.assertEqual(self.total(empty),20)
        self.change(app,'void');self.change(app,'restore');self.assertEqual(self.total(empty),20)
    def test_transfers_never_move_direct_team_credit(self):
        app=self.award();other=Team.objects.create(month=self.month,name='Destination')
        TeamAssignment.objects.filter(participant=self.reader,ended_at__isnull=True).update(ended_at=timezone.now())
        TeamAssignment.objects.create(month=self.month,participant=self.reader,team=other)
        self.assertEqual(self.total(),20);self.assertEqual(self.total(other),0);self.assertEqual(app.team_credit.team_id,self.team.pk)
    def test_effective_group_date_used_for_period_reports_and_preserved_in_correction(self):
        self.group.timezone='America/Los_Angeles';self.group.save(update_fields=['timezone'])
        with patch('core.game_rewards.timezone.now',return_value=datetime(2026,8,2,1,tzinfo=utc.utc)):app=self.award()
        self.assertEqual(app.team_credit.effective_date,date(2026,8,1))
        self.assertEqual(self.total(effective_from=date(2026,8,1),effective_to=date(2026,8,1)),20)
        self.assertEqual(self.total(effective_from=date(2026,8,2)),0)
        replacement,_=self.change(app,'correct',30)
        self.assertEqual(replacement.team_credit.effective_date,date(2026,8,1));self.assertEqual(self.total(effective_to=date(2026,8,1)),30)
    def test_direct_correction_preserves_original_receipt_and_amounts(self):
        app=self.award();receipt=dict(TeamGameCredit.objects.values().get());replacement,impact=self.change(app,'correct',30)
        app.refresh_from_db();self.assertTrue(app.is_voided);self.assertEqual(app.amount,20)
        self.assertEqual(receipt,TeamGameCredit.objects.values().get(pk=receipt['id']))
        self.assertEqual(replacement.replaces_id,app.pk);self.assertEqual(replacement.applied_by_id,self.host_user.pk)
        self.assertEqual((impact['before'],impact['after'],impact['change']),(20,30,10))
        self.assertEqual(self.total(),30);self.assertFalse(ModifierProvenance.objects.exists())
    def test_correction_restoration_prevents_double_active_versions(self):
        app=self.award();replacement,_=self.change(app,'correct',30);before=self.snapshot()
        with self.assertRaises(ValidationError):self.change(app,'restore')
        self.assertEqual(before,self.snapshot())
        self.change(replacement,'void');self.change(app,'restore');self.assertEqual(self.total(),20)
        with self.assertRaises(ValidationError):self.change(replacement,'restore')
    def test_void_restoration_keeps_amount_actor_and_credit_identity(self):
        app=self.award();receipt=TeamGameCredit.objects.get();original=(app.amount,app.applied_by_id,app.applied_at)
        self.change(app,'void');self.assertEqual(self.total(),0)
        self.game.advertised_bonus_pages=45;self.game.save()
        self.change(app,'restore');app.refresh_from_db();self.assertEqual(self.total(),20)
        self.assertEqual(TeamGameCredit.objects.get().pk,receipt.pk);self.assertEqual((app.amount,app.applied_by_id,app.applied_at),original)
    def test_correction_of_member_award_uses_original_recipients_after_transfer_and_departure(self):
        app=self.award('team');old_ids=set(app.recipients.values_list('participant_id',flat=True))
        TeamAssignment.objects.filter(participant=self.reader).update(ended_at=timezone.now())
        MonthEnrollment.objects.filter(participant=self.reader,month=self.month).update(is_active=False)
        replacement,_=self.change(app,'correct',30)
        self.assertEqual(set(replacement.recipients.values_list('participant_id',flat=True)),old_ids)
        self.assertEqual(replacement.recipients.count(),2);self.assertFalse(TeamGameCredit.objects.exists())
    def test_legacy_personal_void_restore_uses_existing_sources(self):
        app=self.award('reader');source=ModifierProvenance.objects.get();void_game_reward(application=app,actor=self.host_user,reason='Removal')
        self.assertEqual(self.total(),0);self.change(app,'restore');self.assertEqual(self.total(),20)
        source.refresh_from_db();self.assertTrue(source.is_active);self.assertEqual(ModifierProvenance.objects.count(),1)
    def test_completed_corrections_and_archived_platform_only(self):
        app=self.award();ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed')
        replacement,_=self.change(app,'correct',30);self.assertEqual(self.total(),30)
        with self.assertRaises(ValidationError):self.award()
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='archived')
        with self.assertRaises(ValidationError):self.change(replacement,'void')
        self.change(replacement,'void',actor=self.root);self.change(replacement,'restore',actor=self.root)
        self.assertEqual(self.total(),30)
    def test_role_boundaries_unchanged(self):
        app=self.award()
        for actor in (self.reader_user,self.floater_user,self.leader_user,self.owner_user,self.ended_user):
            before=self.snapshot()
            with self.assertRaises(ValidationError):self.award(actor=actor)
            with self.assertRaises(ValidationError):self.change(app,'void',actor=actor)
            self.assertEqual(before,self.snapshot())
    def test_restricted_host_only_own_team_and_no_challenge_fanout(self):
        MonthEnrollment.objects.create(month=self.month,participant=self.host)
        TeamAssignment.objects.create(month=self.month,participant=self.host,team=self.team)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(host_review_access='restricted');self.month.refresh_from_db()
        app=self.award();other=Team.objects.create(month=self.month,name='Other')
        with self.assertRaises(ValidationError):self.award(team=other)
        with self.assertRaises(ValidationError):self.award('challenge')
        self.change(app,'void');self.assertEqual(self.total(),0)
    def test_pending_preview_and_invalid_stale_confirmation_are_non_mutating(self):
        app=self.award();values=dict(application=app,actor=self.host_user,operation='correct',amount=30,note='',key=uuid4(),identity=version(app,self.host_user))
        before=self.snapshot();_,token=preview_change(**values);self.assertEqual(before,self.snapshot())
        self.award();after=self.snapshot()
        with self.assertRaises(ValidationError):apply_change(**values,token=token)
        self.assertEqual(after,self.snapshot())
    def test_failed_credit_creation_rolls_back_entire_award_and_correction(self):
        app=self.award();before=self.snapshot()
        with patch('core.game_rewards.TeamGameCredit.objects.create',side_effect=ValidationError('Synthetic failure')):
            with self.assertRaises(ValidationError):self.award()
            with self.assertRaises(ValidationError):self.change(app,'correct',30)
        self.assertEqual(before,self.snapshot());self.assertEqual(self.total(),20)
    def test_amount_limit_and_direct_receipt_invariants(self):
        for amount in (0,51,-1):
            with self.assertRaises(ValidationError):self.award(amount=amount)
        app=self.award();credit=app.team_credit;credit.amount=40
        with self.assertRaises(ValidationError):credit.save()
        with self.assertRaises(ValidationError):GameRewardRecipient.objects.create(application=app,participant=self.reader)
        self.assertFalse(ModifierProvenance.objects.exists());self.assertEqual(self.total(),20)
    def test_team_detail_and_standings_match_without_personal_rows(self):
        self.award();self.client.force_login(self.root)
        page=self.client.get(reverse('team-detail',args=[self.group.slug,self.month.pk,self.team.pk]))
        self.assertEqual(page.status_code,200);self.assertEqual(page.context['team_total'],20)
        self.assertContains(page,'20 direct Team Game points');self.assertEqual(page.context['direct_team_points'],20)
        page=self.client.get(reverse('team-list',args=[self.group.slug,self.month.pk]));self.assertEqual(list(page.context['teams'])[0].score_total,20)
    def test_reader_rumble_and_personal_wrapped_exclude_direct_credit(self):
        from .reader_rumble import build_reader_rumble
        from .recaps import build_recap
        before=build_reader_rumble(actor=self.root,team=self.team,bonuses=True,include_zero=True)
        personal=build_recap(viewer=self.reader_user,perspective='reader',challenge_id=self.month.pk)
        self.award()
        self.assertEqual(before,build_reader_rumble(actor=self.root,team=self.team,bonuses=True,include_zero=True))
        after=build_recap(viewer=self.reader_user,perspective='reader',challenge_id=self.month.pk)
        personal.pop('generated_at',None);after.pop('generated_at',None)
        self.assertEqual(personal,after)
    def test_chronicle_and_wrapped_team_credit_explicitly_separate(self):
        from .recaps import build_recap
        from .recap_slides import build_wrapped_slides
        from .recap_exports import export_data
        self.award()
        for perspective,target in (('team',self.team.pk),('challenge',None)):
            recap=build_recap(viewer=self.root,perspective=perspective,target_id=target,challenge_id=self.month.pk)
            cards={card['key']:card['value'] for section in recap['sections'] for card in section['cards']}
            self.assertEqual(cards['team_game_points'],20)
            slides=build_wrapped_slides(recap);self.assertIn('team_game_points',str(slides));self.assertIn('team_game_points',str(export_data(recap,slides)))
    def test_recovery_void_restore_direct_and_recreate_frozen_target(self):
        from .recovery_modifiers import recover_game_application,recreate_game_application
        app=self.award();recover_game_application(application=app,mode='void',recovery_request=self.request(app,'void'))
        self.assertEqual(self.total(),0)
        recover_game_application(application=app,mode='restore',recovery_request=self.request(app,'restore'));self.assertEqual(self.total(),20)
        recover_game_application(application=app,mode='void',recovery_request=self.request(app,'void'))
        recreate_game_application(application=app,amount=30,recovery_request=self.request(app,'recreate'));self.assertEqual(self.total(),30)
        self.assertFalse(ModifierProvenance.objects.exists());self.assertEqual(TeamGameCredit.objects.count(),2)
    def test_award_ui_all_four_options_and_direct_confirmation(self):
        self.client.force_login(self.host_user)
        page=self.client.get(self.apply_url)
        for label in ('Assign to Team','Assign to Team Members','Assign to Challenge Members','Assign to Individual'):self.assertContains(page,label)
        payload={'target_type':'team_direct','target_team':self.team.pk,'amount':20,'reason':'Game award','idempotency_key':uuid4()}
        page=self.client.post(self.apply_url,payload);self.assertContains(page,'Reader scores stay unchanged.')
        self.assertFalse(TeamGameCredit.objects.exists())
        response=self.client.post(self.apply_url,{**payload,'step':'apply'});self.assertEqual(response.status_code,302);self.assertEqual(self.total(),20)
        self.assertContains(self.client.get(self.detail_url),'Correct award')
    def test_ordinary_remove_ui_one_confirmation_and_stale_identity_rejected(self):
        app=self.award();self.client.force_login(self.host_user)
        url=reverse('game-reward-void',args=[self.group.slug,self.month.pk,self.game.pk,app.pk])
        page=self.client.get(url);self.assertContains(page,'Confirm change');form=page.context['form']
        payload={name:field.value() for name,field in zip(form.fields,form)};payload['action']='confirm';payload['note']='Optional note'
        self.assertEqual(self.client.post(url,payload).status_code,302);self.assertEqual(self.total(),0)
        count=TeamGameCredit.objects.count();self.assertEqual(self.client.post(url,payload).status_code,200);self.assertEqual(TeamGameCredit.objects.count(),count)

    def test_base_only_and_date_filtered_team_detail_do_not_add_unrelated_direct_credit(self):
        with patch('core.game_rewards.timezone.now',return_value=datetime(2026,8,2,12,tzinfo=utc.utc)):self.award()
        self.client.force_login(self.root);url=reverse('team-detail',args=[self.group.slug,self.month.pk,self.team.pk])
        for query in ({'bonuses':'0'},{'from':'2026-08-03','to':'2026-08-04'}):
            page=self.client.get(url,query);self.assertEqual(page.context['team_total'],0);self.assertEqual(page.context['direct_team_points'],0)
    def test_no_double_award_receipt_allowed_by_database(self):
        app=self.award();credit=app.team_credit
        with self.assertRaises(IntegrityError),transaction.atomic():
            TeamGameCredit.objects.bulk_create([TeamGameCredit(application=app,team=self.team,amount=20,effective_date=credit.effective_date)])
        self.assertEqual(self.total(),20)
    def test_current_actor_revocation_and_cross_challenge_targets_fail_safely(self):
        app=self.award();self.host_user.is_active=False;self.host_user.save(update_fields=['is_active'])
        with self.assertRaises(ValidationError):self.change(app,'void')
        other=ChallengeMonth.objects.create(group=self.group,name='Other',status='active',games_enabled=True)
        team=Team.objects.create(month=other,name='Wrong Challenge')
        with self.assertRaises(ValidationError):self.award(team=team,actor=self.root)
        self.assertEqual(self.total(),20)
    def test_correction_failure_after_old_credit_removed_rolls_back(self):
        app=self.award();values=dict(application=app,actor=self.host_user,operation='correct',amount=30,note='',key=uuid4(),identity=version(app,self.host_user))
        _,token=preview_change(**values);before=self.snapshot()
        with patch('core.game_rewards.TeamGameCredit.objects.create',side_effect=ValidationError('Destination failed')):
            with self.assertRaises(ValidationError):apply_change(**values,token=token)
        self.assertEqual(before,self.snapshot());self.assertEqual(self.total(),20)
    def test_correction_double_confirmation_and_invalid_changed_amount_do_not_duplicate(self):
        app=self.award();values=dict(application=app,actor=self.host_user,operation='correct',amount=30,note='',key=uuid4(),identity=version(app,self.host_user))
        _,token=preview_change(**values);before=self.snapshot()
        with self.assertRaises(ValidationError):apply_change(**{**values,'amount':40},token=token)
        self.assertEqual(before,self.snapshot());apply_change(**values,token=token)
        after=self.snapshot()
        with self.assertRaises(ValidationError):apply_change(**values,token=token)
        self.assertEqual(after,self.snapshot());self.assertEqual(self.total(),30)
    def test_challenge_summary_explicitly_includes_team_bonus_without_changing_personal_totals(self):
        from .recaps import build_recap
        self.award();other=ChallengeMonth.objects.create(group=self.group,name='Second',status='active',games_enabled=True)
        Team.objects.create(month=other,name='Other Team')
        recap=build_recap(viewer=self.root,perspective='challenge',group_id=self.group.pk)
        summary={card['key']:card['value'] for card in recap['summary']}
        self.assertEqual(summary['team_game_points'],20);self.assertEqual(summary['competitive_team_points'],20)
        self.assertEqual(summary['total_pages'],0)
    def test_team_retirement_does_not_change_credited_amount_or_allow_new_member_award(self):
        self.award();Team.objects.filter(pk=self.team.pk).update(is_archived=True)
        with self.assertRaises(ValidationError):self.award('team')
        self.assertEqual(self.total(),20)
    def test_correction_uses_original_maximum_and_date_not_changed_configuration(self):
        app=self.award();self.game.advertised_bonus_pages=5;self.game.save()
        replacement,_=self.change(app,'correct',30)
        self.assertEqual(replacement.advertised_bonus_pages_snapshot,50);self.assertEqual(replacement.team_credit.effective_date,app.team_credit.effective_date)
    def test_missing_direct_receipt_blocks_ordinary_restore_without_invented_history(self):
        app=self.award();self.change(app,'void');TeamGameCredit.objects.filter(application=app).delete()
        before=self.snapshot()
        with self.assertRaises(ValidationError):self.change(app,'restore')
        self.assertEqual(before,self.snapshot())

    def test_finalizing_award_outside_challenge_calendar_remains_visible_and_filterable(self):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='finalizing')
        with patch('core.game_rewards.timezone.now',return_value=datetime(2026,9,4,12,tzinfo=utc.utc)):app=self.award()
        self.client.force_login(self.root);url=reverse('team-detail',args=[self.group.slug,self.month.pk,self.team.pk])
        page=self.client.get(url);self.assertEqual(page.context['team_total'],20)
        self.assertEqual(page.context['effective_to'],app.team_credit.effective_date)
        page=self.client.get(url,{'from':'2026-08-01','to':'2026-08-31'});self.assertEqual(page.context['team_total'],0)

    def test_archived_team_historical_correction_is_not_a_new_ordinary_grant(self):
        app=self.award();Team.objects.filter(pk=self.team.pk).update(is_archived=True)
        replacement,_=self.change(app,'correct',30)
        self.assertEqual(replacement.target_team_id,self.team.pk);self.assertEqual(self.total(),30)
        with self.assertRaises(ValidationError):self.award()
    def test_stale_actor_cannot_create_new_direct_award(self):
        from django.contrib.auth import get_user_model
        get_user_model().objects.filter(pk=self.host_user.pk).update(is_active=False)
        with self.assertRaises(ValidationError):self.award()
        self.assertFalse(TeamGameCredit.objects.exists())
    def test_conflicting_correction_key_cannot_void_original_or_create_duplicate(self):
        app=self.award();other=self.award();before=self.snapshot()
        with self.assertRaises(ValidationError):self.change(app,'correct',30,key=other.idempotency_key)
        self.assertEqual(before,self.snapshot());self.assertEqual(self.total(),40)

    def test_ordinary_correction_and_restore_ui_roundtrip(self):
        app=self.award();self.client.force_login(self.host_user)
        url=reverse('game-reward-change',args=[self.group.slug,self.month.pk,self.game.pk,app.pk,'correct'])
        page=self.client.get(url);form=page.context['form'];payload={field.name:field.value() or '' for field in form}
        page=self.client.post(url,{**payload,'amount':30,'action':'preview'});self.assertContains(page,'20 → 30')
        form=page.context['form'];payload={field.name:field.value() or '' for field in form}
        self.assertEqual(self.client.post(url,{**payload,'action':'confirm'}).status_code,302)
        replacement=GameRewardApplication.objects.get(replaces=app);self.assertEqual(self.total(),30)
        self.change(replacement,'void')
        url=reverse('game-reward-change',args=[self.group.slug,self.month.pk,self.game.pk,replacement.pk,'restore'])
        page=self.client.get(url);form=page.context['form'];payload={field.name:field.value() or '' for field in form}
        self.assertEqual(self.client.post(url,{**payload,'action':'confirm'}).status_code,302);self.assertEqual(self.total(),30)
    def test_correction_views_deny_other_roles_and_other_challenges(self):
        app=self.award();url=reverse('game-reward-change',args=[self.group.slug,self.month.pk,self.game.pk,app.pk,'correct'])
        for actor in (self.reader_user,self.leader_user,self.floater_user):
            self.client.force_login(actor);self.assertEqual(self.client.get(url).status_code,403)
        self.client.force_login(self.root)
        wrong=reverse('game-reward-change',args=[self.group.slug,self.month.pk+100,self.game.pk,app.pk,'restore'])
        self.assertEqual(self.client.get(wrong).status_code,404)
    def test_recovery_direct_receipt_verification_is_not_personal_provenance_repair(self):
        from .recovery_modifiers import recover_game_application
        app=self.award();before=self.snapshot()
        recover_game_application(application=app,mode='repair',recovery_request=self.request(app,'repair'))
        for name in ('GameRewardApplication','GameRewardRecipient','TeamGameCredit','ModifierProvenance','BookSubmission'):
            self.assertEqual(before[name],self.snapshot()[name])
        self.assertEqual(self.total(),20)

    def test_award_selector_exposes_direct_team_target_with_neutral_confirmation_label(self):
        self.client.force_login(self.host_user);page=self.client.get(self.apply_url)
        self.assertContains(page,'Review award');self.assertNotContains(page,'Review Recipients')
        self.assertContains(page,'["team","team_direct"].includes(s.value)')
        self.assertContains(page,'data-target-team');self.assertContains(page,'data-target-reader')

class TeamAwardMigrationTests(TransactionTestCase):
    setUp=fixture.GamesManagementUITests.setUp
    member=fixture.GamesManagementUITests.member
    apply_reward=fixture.GamesManagementUITests.apply_reward
    def test_additive_schema_preserves_old_targets_and_scoring_with_id_sequences(self):
        self.apply_reward();old=[('core','0095_game_visibility_windows')];new=[('core','0096_direct_team_game_credit')]
        executor=MigrationExecutor(connection)
        try:
            executor.migrate(old);apps=executor.loader.project_state(old).apps
            names=('GameRewardApplication','GameRewardRecipient','ModifierProvenance')
            before={name:list(apps.get_model('core',name).objects.order_by('pk').values()) for name in names}
            if connection.vendor=='sqlite':
                with connection.cursor() as cursor:
                    cursor.execute("UPDATE sqlite_sequence SET seq=777 WHERE name='core_gamerewardapplication'")
                    cursor.execute('SELECT name,seq FROM sqlite_sequence');sequences=dict(cursor.fetchall())
            executor=MigrationExecutor(connection);executor.migrate(new);apps=executor.loader.project_state(new).apps
            after={name:list(apps.get_model('core',name).objects.order_by('pk').values()) for name in names}
            for row in after['GameRewardApplication']:self.assertIsNone(row.pop('replaces_id'))
            self.assertEqual(before,after);self.assertEqual(apps.get_model('core','TeamGameCredit').objects.count(),0)
            self.assertEqual(after['GameRewardApplication'][0]['target_type'],'team')
            if connection.vendor=='sqlite':
                with connection.cursor() as cursor:
                    cursor.execute('SELECT name,seq FROM sqlite_sequence');current=dict(cursor.fetchall())
                for name,value in sequences.items():self.assertEqual(current.get(name),value+(1 if name=='django_migrations' else 0),name)
        finally:
            executor=MigrationExecutor(connection);executor.migrate(executor.loader.graph.leaf_nodes())
    def test_empty_sqlite_application_allocator_is_preserved(self):
        if connection.vendor!='sqlite':self.skipTest('SQLite rebuild safeguard')
        old=[('core','0095_game_visibility_windows')];new=[('core','0096_direct_team_game_credit')]
        executor=MigrationExecutor(connection)
        try:
            executor.migrate(old)
            with connection.cursor() as cursor:
                cursor.execute("INSERT INTO sqlite_sequence(name,seq) SELECT 'core_gamerewardapplication',91 WHERE NOT EXISTS (SELECT 1 FROM sqlite_sequence WHERE name='core_gamerewardapplication')")
                cursor.execute("UPDATE sqlite_sequence SET seq=91 WHERE name='core_gamerewardapplication'")
            executor=MigrationExecutor(connection);executor.migrate(new)
            with connection.cursor() as cursor:
                cursor.execute("SELECT seq FROM sqlite_sequence WHERE name='core_gamerewardapplication'");self.assertEqual(cursor.fetchone()[0],91)
        finally:
            executor=MigrationExecutor(connection);executor.migrate(executor.loader.graph.leaf_nodes())
