"""H4A/H4B synthetic, atomic ordinary roster management."""
import json
from unittest.mock import patch
from django.test import TestCase,Client
from django.urls import reverse
from django.core.exceptions import ValidationError,PermissionDenied
from . import test_challenge_participant_detail as fixture
from .models import (TeamAssignment,MonthEnrollment,ChallengeMonth,ChallengeStaffAssignment,Membership,
    Team,AuditEvent,ParticipationPeriod,BookSubmission,ModifierProvenance,TeamGameCredit,Game,GameRewardApplication)
from .participant_management import snapshot,save_changes
from .score_aggregation import challenge_score_totals,challenge_team_totals

class ParticipantManagementTests(TestCase):
    setUp=fixture.ChallengeParticipantDetailTests.setUp
    detail_url=fixture.ChallengeParticipantDetailTests.detail_url
    def actor(self):return self.users['host']
    def change(self,row=None,team='south'):
        return {'enrollment':(row or self.reader_enrollment).pk,'team':getattr(self,team).pk if team else None}
    def save(self,changes=None,actor=None,token=None,**extra):
        actor=actor or self.actor()
        return save_changes(month_id=self.month.pk,actor=actor,token=token or snapshot(self.month,actor),changes=changes or [self.change()],**extra)
    def state(self):
        return {model.__name__:list(model.objects.order_by('pk').values()) for model in
            (TeamAssignment,MonthEnrollment,ChallengeStaffAssignment,AuditEvent,ParticipationPeriod,BookSubmission,ModifierProvenance,TeamGameCredit)}
    def roster_url(self):return reverse('month-participant-list',args=[self.group.slug,self.month.pk])
    def endpoint(self):return reverse('month-participant-teams-save',args=[self.group.slug,self.month.pk])
    def test_compact_page_actions_controls_and_no_export(self):
        self.client.force_login(self.actor());page=self.client.get(self.roster_url())
        self.assertEqual(page.status_code,200)
        for text in ('Display Name','Avg Pages','Last Challenge','<th>Completed','Edit Team','Manage TBR','Correct Registration Answers'):
            self.assertNotContains(page,text)
        for text in ('Correct Registration','Export Participants','Add Participant','Assign Participant','Remove','All Teams','Unassigned','participant_management.js','participant_management.css'):
            self.assertContains(page,text)
        self.assertContains(page,'Save Changes',count=2);self.assertContains(page,'data-save disabled',count=2)
        self.assertContains(page,self.detail_url(self.members['reader']))
        self.assertNotContains(page,'secret response');self.assertNotContains(page,'Private registration answer')
        self.assertNotContains(page,'participant-planning-table')
    def test_reader_and_team_sorting_and_invalid_sort(self):
        self.client.force_login(self.actor())
        asc=self.client.get(self.roster_url(),{'sort':'team','direction':'asc'}).context['enrollments']
        desc=self.client.get(self.roster_url(),{'sort':'team','direction':'desc'}).context['enrollments']
        self.assertEqual([e.pk for e in asc],list(reversed([e.pk for e in desc])))
        self.assertEqual(self.client.get(self.roster_url(),{'sort':'average'}).context['roster_sort'],'reader')
    def test_score_neutral_changes_save_directly_and_keep_personal_scores(self):
        scores=challenge_score_totals(month=self.month);before=self.state()
        result=self.save([self.change(self.other_enrollment,'north')])
        self.assertTrue(result['saved']);self.assertFalse(result['impact']['requires_confirmation'])
        self.assertEqual(scores,challenge_score_totals(month=self.month))
        self.assertEqual(before['BookSubmission'],self.state()['BookSubmission']);self.assertEqual(before['ModifierProvenance'],self.state()['ModifierProvenance'])
        self.assertTrue(TeamAssignment.objects.filter(month=self.month,participant=self.members['other'],team=self.north,ended_at__isnull=True).exists())
    def test_credit_change_previews_once_and_rolls_back_everything(self):
        before=self.state()
        with patch('core.discord_notifications.send_webhook') as send,patch('core.team_discord.send_webhook') as team_send:
            result=self.save();send.assert_not_called();team_send.assert_not_called()
        self.assertFalse(result['saved']);self.assertEqual(before,self.state())
        self.assertEqual(result['impact']['changes'][0]['points'],125)
        self.assertEqual([(row['before'],row['after']) for row in result['impact']['teams']],[(125,0),(0,125)])
    def test_confirmation_applies_all_changes_atomically_preserving_old_ids(self):
        changes=[self.change(),self.change(self.other_enrollment,'north')]
        token=snapshot(self.month,self.actor());preview=self.save(changes,token=token)
        original=TeamAssignment.objects.get(participant=self.members['reader'],month=self.month,ended_at__isnull=True)
        scores=challenge_score_totals(month=self.month)
        result=self.save(changes,token=token,confirmation=preview['confirmation']);self.assertTrue(result['saved'])
        original.refresh_from_db();self.assertIsNotNone(original.ended_at);self.assertEqual(original.team_id,self.north.pk)
        self.assertEqual(challenge_score_totals(month=self.month),scores)
        with self.assertRaises(ValidationError):self.save(changes,token=token,confirmation=preview['confirmation'])
    def test_unassignment_matches_existing_attribution_rules(self):
        token=snapshot(self.month,self.actor());changes=[self.change(team=None)]
        result=self.save(changes,token=token);self.assertFalse(result['saved'])
        self.save(changes,token=token,confirmation=result['confirmation'])
        self.assertEqual(challenge_score_totals(month=self.month)[self.members['reader'].pk]['total_pages'],125)
        self.assertEqual(challenge_team_totals(month=self.month,team_ids=[self.north.pk])[self.north.pk],0)
        self.reader_enrollment.refresh_from_db();self.assertEqual(self.reader_enrollment.credited_team_id,self.north.pk)
    def test_zero_net_team_swap_still_requires_credit_confirmation(self):
        BookSubmission.objects.create(month=self.month,participant=self.members['other'],title='Equal credit',author='Author',book_format='ebook',completed_on=self.month.starts_on,submitted_pages=125,approved_pages=125,status='approved')
        result=self.save([self.change(),self.change(self.other_enrollment,'north')])
        self.assertFalse(result['saved']);self.assertTrue(all(row['before']==row['after'] for row in result['impact']['teams']))
    def test_team_leader_appointment_ends_with_no_rewriting(self):
        leader=ChallengeStaffAssignment.objects.get(month=self.month,membership=self.members['leader'])
        changes=[self.change(self.leader_enrollment,'south')];token=snapshot(self.month,self.actor())
        result=self.save(changes,token=token);self.assertFalse(result['saved'])
        leader.refresh_from_db();self.assertIsNone(leader.ended_at)
        self.assertTrue(result['impact']['changes'][0]['ends_leadership'])
        self.save(changes,token=token,confirmation=result['confirmation'])
        leader.refresh_from_db();self.assertIsNotNone(leader.ended_at);self.assertEqual(leader.team_id,self.north.pk)
        self.assertEqual(result['impact']['ended_leaders'],[leader.pk])
    def test_role_permissions_and_locked_stages(self):
        for role in ('reader','leader','outsider'):
            with self.assertRaises(PermissionDenied):self.save(actor=self.users[role])
        for role in ('host','floater','platform'):
            before=self.state();self.save(actor=self.users[role]);self.assertEqual(before,self.state())
        Membership.objects.filter(pk=self.members['other'].pk).update(role='owner')
        self.assertFalse(self.save(actor=self.users['other'])['saved'])
        for status in ('finalizing','completed','archived'):
            ChallengeMonth.objects.filter(pk=self.month.pk).update(status=status)
            for role in ('host','floater','platform'):
                with self.assertRaises(PermissionDenied):self.save(actor=self.users[role])
    def test_restricted_host_cross_team_behavior_and_self_denial(self):
        enrollment=MonthEnrollment.objects.create(month=self.month,participant=self.members['host'])
        TeamAssignment.objects.create(month=self.month,participant=self.members['host'],team=self.north)
        self.assertTrue(self.save([self.change(self.other_enrollment,'north')])['saved'])
        self.assertFalse(self.save()['saved'])
        with self.assertRaises(PermissionDenied):self.save([self.change(enrollment,'south')])
    def test_invalid_or_duplicate_rows_do_not_partially_apply(self):
        invalid=[{'enrollment':99999,'team':self.south.pk},self.change(self.other_enrollment,'north')]
        before=self.state()
        for changes in (invalid,[self.change(),self.change()],[],[{'enrollment':True,'team':self.south.pk}],
                [{'enrollment':self.reader_enrollment.pk,'team':True}],[{**self.change(),'extra':1}]):
            with self.assertRaises(ValidationError):save_changes(month_id=self.month.pk,actor=self.actor(),token=snapshot(self.month,self.actor()),changes=changes)
            self.assertEqual(before,self.state())
    def test_cross_challenge_and_archived_team_rejected(self):
        other=ChallengeMonth.objects.create(group=self.group,name='Other',status='active')
        team=Team.objects.create(month=other,name='Other')
        for target in (team.pk,):
            with self.assertRaises(ValidationError):self.save([{'enrollment':self.reader_enrollment.pk,'team':target}])
        Team.objects.filter(pk=self.south.pk).update(is_archived=True)
        with self.assertRaises(ValidationError):self.save()
    def test_stale_roster_credit_and_permission_and_confirmation_inputs(self):
        token=snapshot(self.month,self.actor());preview=self.save(token=token)
        ModifierProvenance.objects.filter(source_reference='cpd-game').update(amount=26)
        with self.assertRaises(ValidationError):self.save(token=token,confirmation=preview['confirmation'])
        token=snapshot(self.month,self.actor());preview=self.save(token=token)
        with self.assertRaises(ValidationError):self.save([self.change(self.other_enrollment,'north')],token=token,confirmation=preview['confirmation'])
        with self.assertRaises(ValidationError):self.save(actor=self.users['platform'],token=token)
        ChallengeStaffAssignment.objects.filter(month=self.month,membership=self.members['host']).update(ended_at=__import__('django.utils.timezone',fromlist=['now']).now())
        with self.assertRaises(PermissionDenied):self.save(token=token)
    def test_late_failure_rolls_back_all_rows_and_audits(self):
        from .participation import assign_participant_to_team
        changes=[self.change(self.other_enrollment,'north'),self.change()];calls=[]
        def fail(**kwargs):
            calls.append(kwargs['participant'].pk)
            if len(calls)==2:raise ValidationError('Late failure')
            return assign_participant_to_team(**kwargs)
        before=self.state()
        with patch('core.participant_management.assign_participant_to_team',side_effect=fail):
            with self.assertRaises(ValidationError):self.save(changes)
        self.assertEqual(before,self.state())
    def test_http_all_changes_confirmation_and_csrf(self):
        self.client.force_login(self.actor());token=snapshot(self.month,self.actor());changes=[self.change(),self.change(self.other_enrollment,'north')]
        response=self.client.post(self.endpoint(),json.dumps({'token':token,'changes':changes}),content_type='application/json')
        self.assertEqual(response.status_code,200);self.assertFalse(response.json()['saved'])
        confirmed=self.client.post(self.endpoint(),json.dumps({'token':token,'changes':changes,'confirmation':response.json()['confirmation']}),content_type='application/json')
        self.assertTrue(confirmed.json()['saved'])
        self.assertEqual(self.client.post(self.endpoint(),json.dumps({'token':token,'changes':changes}),content_type='application/json').status_code,409)
        client=Client(enforce_csrf_checks=True);client.force_login(self.actor())
        self.assertEqual(client.post(self.endpoint(),json.dumps({'token':token,'changes':changes}),content_type='application/json').status_code,403)
    def test_http_denies_unauthorized_or_malformed_requests(self):
        self.client.force_login(self.users['reader'])
        self.assertEqual(self.client.post(self.endpoint(),json.dumps({'changes':[self.change()]}),content_type='application/json').status_code,403)
        self.client.force_login(self.actor())
        for body in ('[]','null','bad json','{"unknown":1}'):
            self.assertIn(self.client.post(self.endpoint(),body,content_type='application/json').status_code,(400,409))
        self.assertEqual(self.client.post(self.endpoint(),{}).status_code,400)
    def test_readonly_page_has_no_editors_or_save_and_no_history_computation(self):
        self.client.force_login(self.users['reader'])
        with patch('core.views.historical_reader_planning_data',side_effect=AssertionError('No history change in H4AB')):
            page=self.client.get(self.roster_url())
        self.assertEqual(page.status_code,200);self.assertNotContains(page,'data-team-select');self.assertNotContains(page,'Save Changes')
    def test_stale_new_assignment_and_withdrawal_and_leader_change(self):
        for model,pk,values in ((TeamAssignment,TeamAssignment.objects.filter(participant=self.members['other']).get().pk,{'ended_at':__import__('django.utils.timezone',fromlist=['now']).now()}),
            (MonthEnrollment,self.other_enrollment.pk,{'is_active':False}),
            (ChallengeStaffAssignment,ChallengeStaffAssignment.objects.get(membership=self.members['leader']).pk,{'ended_at':__import__('django.utils.timezone',fromlist=['now']).now()})):
            token=snapshot(self.month,self.actor());model.objects.filter(pk=pk).update(**values)
            with self.assertRaises(ValidationError):self.save(token=token)

    def test_existing_awaiting_team_fallback_is_score_neutral(self):
        MonthEnrollment.objects.filter(pk=self.reader_enrollment.pk).update(awaiting_scoring_team=True)
        result=self.save([self.change(team=None)]);self.assertTrue(result['saved'])
        self.assertEqual(challenge_team_totals(month=self.month,team_ids=[self.north.pk])[self.north.pk],125)
    def test_direct_team_awards_remain_with_original_team(self):
        from uuid import uuid4
        from .game_rewards import apply_game_reward
        from django.utils import timezone
        from datetime import timedelta
        ChallengeMonth.objects.filter(pk=self.month.pk).update(games_enabled=True)
        game=Game.objects.create(month=self.month,name='Team game',advertised_bonus_pages=20,starts_at=timezone.now(),ends_at=timezone.now()+timedelta(days=1))
        app=apply_game_reward(game=game,actor=self.actor(),target_type='team_direct',amount=20,target_team=self.north,reason='Synthetic Team award',idempotency_key=uuid4())[0]
        record=list(TeamGameCredit.objects.values());token=snapshot(self.month,self.actor());preview=self.save(token=token)
        self.save(token=token,confirmation=preview['confirmation'])
        self.assertEqual(record,list(TeamGameCredit.objects.values()))
        totals=challenge_team_totals(month=self.month,team_ids=[self.north.pk,self.south.pk])
        self.assertEqual(totals,{self.north.pk:20,self.south.pk:125});self.assertFalse(app.recipients.exists())
    def test_inactive_and_foreign_enrollments_are_not_reactivated(self):
        other=ChallengeMonth.objects.create(group=self.group,name='Foreign',status='active')
        enrollment=MonthEnrollment.objects.create(month=other,participant=self.members['reader'])
        with self.assertRaises(ValidationError):self.save([{'enrollment':enrollment.pk,'team':self.south.pk}])
        MonthEnrollment.objects.filter(pk=self.reader_enrollment.pk).update(is_active=False,inactive_reason='withdrawn')
        with self.assertRaises(ValidationError):self.save()
        self.reader_enrollment.refresh_from_db();self.assertFalse(self.reader_enrollment.is_active)
    def test_application_failure_after_preview_rolls_back_everything(self):
        from .participation import assign_participant_to_team
        token=snapshot(self.month,self.actor());changes=[self.change(),self.change(self.other_enrollment,'north')]
        preview=self.save(changes,token=token);before=self.state();calls=[]
        def fail(**kwargs):
            calls.append(kwargs['participant'].pk)
            if len(calls)==4:raise ValidationError('Late application failure')
            return assign_participant_to_team(**kwargs)
        with patch('core.participant_management.assign_participant_to_team',side_effect=fail):
            with self.assertRaises(ValidationError):self.save(changes,token=token,confirmation=preview['confirmation'])
        self.assertEqual(before,self.state())

    def test_stale_inactive_actor_and_expired_tokens(self):
        import time
        token=snapshot(self.month,self.actor())
        with patch('django.core.signing.time.time',return_value=time.time()+7201):
            with self.assertRaises(ValidationError):self.save(token=token)
        self.actor().__class__.objects.filter(pk=self.actor().pk).update(is_active=False)
        with self.assertRaises(PermissionDenied):self.save(token=token)
    def test_cross_group_target_and_signed_state_tampering(self):
        token=snapshot(self.month,self.actor())
        with self.assertRaises(ValidationError):self.save(token=token+'x')
        foreign_group=self.group.__class__.objects.create(name='Foreign Group',slug='foreign-bulk')
        other=ChallengeMonth.objects.create(group=foreign_group,name='Other Group',status='active')
        team=Team.objects.create(month=other,name='Foreign Team')
        with self.assertRaises(ValidationError):self.save([{'enrollment':self.reader_enrollment.pk,'team':team.pk}])
        self.client.force_login(self.actor())
        foreign_url=reverse('month-participant-teams-save',args=[foreign_group.slug,self.month.pk])
        self.assertEqual(self.client.post(foreign_url,json.dumps({'token':token,'changes':[self.change()]}),content_type='application/json').status_code,404)
    def test_stale_confirmation_expiry_leaves_roster_unchanged(self):
        import time
        token=snapshot(self.month,self.actor());preview=self.save(token=token);before=self.state()
        with patch('django.core.signing.time.time',return_value=time.time()+601):
            with self.assertRaises(ValidationError):self.save(token=token,confirmation=preview['confirmation'])
        self.assertEqual(before,self.state())

    def test_locked_stage_ui_and_bulk_http_both_deny_even_administrator(self):
        self.client.force_login(self.users['platform'])
        for status in ('finalizing','completed','archived'):
            ChallengeMonth.objects.filter(pk=self.month.pk).update(status=status)
            page=self.client.get(self.roster_url())
            self.assertContains(page,'Team assignments are locked after the Active stage.')
            self.assertNotContains(page,'data-team-select');self.assertNotContains(page,'Save Changes')
            response=self.client.post(self.endpoint(),json.dumps({'token':snapshot(self.month,self.users['platform']),'changes':[self.change()]}),content_type='application/json')
            self.assertEqual(response.status_code,403)
    def test_inactive_membership_unassignment_retains_existing_service_authority(self):
        Membership.objects.filter(pk=self.members['reader'].pk).update(is_active=False)
        token=snapshot(self.month,self.actor());preview=self.save([self.change(team=None)],token=token)
        self.save([self.change(team=None)],token=token,confirmation=preview['confirmation'])
        self.assertFalse(TeamAssignment.objects.filter(participant=self.members['reader'],month=self.month,ended_at__isnull=True).exists())
    def test_score_change_confirmation_protects_pending_reader_requests(self):
        from .models import ReaderCorrectionRequest
        item=ReaderCorrectionRequest.objects.create(submission=self.submission,requested_by=self.members['reader'].user,
            domain='pages',proposed={'pages':200},original={'pages':100},baseline='a'*64)
        pending=list(ReaderCorrectionRequest.objects.values())
        token=snapshot(self.month,self.actor());before=self.state();preview=self.save(token=token)
        self.save(token=token,confirmation=preview['confirmation'])
        self.assertEqual(before['BookSubmission'],self.state()['BookSubmission'])
        self.assertEqual(before['ModifierProvenance'],self.state()['ModifierProvenance'])
        self.assertEqual(pending,list(ReaderCorrectionRequest.objects.values()))

    def test_page_snapshot_precedes_loading_editable_rows(self):
        from .participation import assign_participant_to_team
        self.client.force_login(self.actor())
        def concurrent(month,actor):
            assign_participant_to_team(month=month,participant=self.members['other'],team=self.north,actor=actor)
            return snapshot(month,actor)
        with patch('core.participant_management.snapshot',side_effect=concurrent):
            response=self.client.get(self.roster_url())
        row=next(row for row in response.context['enrollments'] if row.pk==self.other_enrollment.pk)
        self.assertEqual(row.current_team_id,self.north.pk)

    def test_leader_warning_only_appears_when_an_appointment_will_end(self):
        self.client.force_login(self.actor());page=self.client.get(self.roster_url())
        self.assertNotContains(page,'Changing Team ends');self.assertNotContains(page,'Team Leader appointment.')
        preview=self.save()
        self.assertFalse(preview['impact']['changes'][0]['ends_leadership'])
        self.assertEqual(preview['impact']['ended_leaders'],[])
    def test_same_team_does_not_remove_leadership_or_create_confirmation(self):
        before=self.state()
        with self.assertRaises(ValidationError):self.save([self.change(self.leader_enrollment,'north')])
        self.assertEqual(before,self.state())
