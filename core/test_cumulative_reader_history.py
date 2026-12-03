"""H4C-1 cumulative base Approved Pages, no historical data rewrites."""
from datetime import date
from unittest.mock import patch
from django.test import TestCase
from django.urls import reverse
from . import test_reader_planning as planning_fixture
from . import test_progress_checkpoints as checkpoint_fixture
from .models import ChallengeMonth,MonthEnrollment,BookSubmission,ModifierProvenance,ProgressCheckpointResult,ProgressCheckpoint
from .reader_planning import historical_reader_planning_data
from .progress_checkpoints import process_due_progress_checkpoints

class CumulativeHistoryTests(TestCase):
    setUp=planning_fixture.HistoricalReaderPlanningDataTests.setUp
    challenge=planning_fixture.HistoricalReaderPlanningDataTests.challenge
    submission=planning_fixture.HistoricalReaderPlanningDataTests.submission
    def history(self,name,day,status,pages=0,**enrollment):
        month=self.challenge(self.group,name,day,status)
        MonthEnrollment.objects.create(month=month,participant=self.reader,**enrollment)
        if pages:self.submission(month,self.reader,pages)
        return month
    def data(self,**kw):return historical_reader_planning_data(participant_ids=[self.reader.pk,self.new_reader.pk],**(kw or {'month':self.current}))[self.reader.pk]
    def test_archiving_only_previous_challenge_keeps_numeric_history(self):
        month=self.history('November',date(2026,11,1),'completed',400)
        before=self.data();ChallengeMonth.objects.filter(pk=month.pk).update(status='archived')
        self.assertEqual(self.data(),before);self.assertEqual(self.data().last_challenge_pages,400)
        self.assertEqual(self.data().completed_challenges,1)
    def test_eligibility_zero_removed_withdrawn_and_group_isolation(self):
        self.history('Completed',date(2026,3,1),'completed',100)
        self.history('Archived',date(2026,4,1),'archived',300)
        self.history('Zero',date(2026,5,1),'archived')
        self.history('Staff removed',date(2026,7,1),'archived',500,is_active=False,inactive_reason='removed')
        self.history('Withdrawn',date(2026,9,1),'archived',900,is_active=False,inactive_reason='withdrawn')
        for status in ('draft','upcoming','active','finalizing'):self.history(status,date(2026,10,1),status,2000)
        other=self.challenge(self.other_group,'Other Group',date(2026,12,1),'archived')
        MonthEnrollment.objects.create(month=other,participant=self.other_membership);self.submission(other,self.other_membership,9999)
        stats=self.data();self.assertEqual((stats.completed_challenges,stats.average_pages,stats.last_challenge_pages),(4,225,500))
        self.assertEqual(stats,self.data(group=self.group))
        fresh=historical_reader_planning_data(month=self.current,participant_ids=[self.new_reader.pk])[self.new_reader.pk]
        self.assertEqual((fresh.completed_challenges,fresh.average_pages,fresh.last_challenge_pages),(0,None,None))
    def test_cumulative_includes_later_challenges_but_excludes_selected(self):
        self.history('Before',date(2026,5,1),'completed',100)
        self.history('After',date(2026,12,1),'archived',500)
        MonthEnrollment.objects.create(month=self.current,participant=self.reader);self.submission(self.current,self.reader,9000)
        for status in ('completed','archived'):
            ChallengeMonth.objects.filter(pk=self.current.pk).update(status=status)
            stats=self.data();self.assertEqual((stats.completed_challenges,stats.average_pages,stats.last_challenge_pages),(2,300,500))
        self.assertEqual(self.data(group=self.group).completed_challenges,3)
    def test_base_pages_exclude_all_modifier_categories_pending_rejected_removed(self):
        month=self.history('Bonuses',date(2026,12,1),'archived',100)
        self.submission(month,self.reader,200,bonus=5000)
        self.submission(month,self.reader,700,status='pending');self.submission(month,self.reader,800,status='rejected');self.submission(month,self.reader,900,removed=True)
        for value,label in ModifierProvenance.SourceType.choices:
            ModifierProvenance.objects.create(month=month,participant=self.reader,source_type=value,source_reference='h4c1:'+value,source_label=label,amount=1000,effective_date=month.starts_on)
        before=list(ModifierProvenance.objects.values())
        self.assertEqual((self.data().average_pages,self.data().last_challenge_pages),(300,300))
        self.assertEqual(before,list(ModifierProvenance.objects.values()))
    def test_latest_uses_challenge_start_then_id_not_creation_or_bonus(self):
        self.history('Latest first-created',date(2026,12,1),'archived',600)
        self.history('Older created later',date(2026,2,1),'completed',100)
        self.assertEqual(self.data().last_challenge_pages,600)
        self.history('Latest same-start tie',date(2026,12,1),'completed',700)
        self.assertEqual(self.data().last_challenge_pages,700)
    def test_latest_eligible_zero_is_numeric_zero_not_missing(self):
        self.history('Earlier',date(2026,1,1),'completed',100)
        self.history('Latest zero',date(2026,12,1),'archived')
        stats=self.data();self.assertEqual((stats.average_pages,stats.last_challenge_pages),(50,0))
        self.assertEqual(stats.last_challenge_pages_display,'0')
    def test_group_directory_uses_archived_cumulative_metrics(self):
        self.history('Directory archive',date(2026,12,1),'archived',400)
        self.client.force_login(self.user)
        response=self.client.get(reverse('participant-list',args=[self.group.slug]))
        row=next(row for row in response.context['participants'] if row.pk==self.reader.pk)
        self.assertEqual((row.planning.average_pages,row.planning.last_challenge_pages,row.planning.completed_challenges),(400,400,1))

class CumulativeConsumerTests(TestCase):
    setUp=planning_fixture.ChallengeParticipantsPlanningViewTests.setUp
    challenge=planning_fixture.ChallengeParticipantsPlanningViewTests.challenge
    submission=planning_fixture.ChallengeParticipantsPlanningViewTests.submission
    def archive(self):
        month=self.challenge(self.group,'Future Archived',date(2026,12,1),'archived')
        MonthEnrollment.objects.create(month=month,participant=self.reader);self.submission(month,self.reader,550,bonus=10000)
    def test_challenge_reader_detail_uses_shared_metrics_and_scope(self):
        self.archive();self.client.force_login(self.host_user)
        response=self.client.get(reverse('challenge-participant-detail',args=[self.group.slug,self.current.pk,self.reader.pk]))
        self.assertEqual(response.status_code,200);stats=response.context['planning']
        self.assertEqual((stats.average_pages,stats.last_challenge_pages,stats.completed_challenges),(400,550,2))
    def test_team_roster_uses_same_cumulative_base_metrics(self):
        self.archive();self.client.force_login(self.host_user)
        response=self.client.get(reverse('team-detail',args=[self.group.slug,self.current.pk,self.team.pk]),{'show_average':'1','show_last':'1','show_completed':'1'})
        self.assertEqual(response.status_code,200)
        row=next(row for row in response.context['roster'] if row.participant_id==self.reader.pk)
        self.assertEqual((row.planning.average_pages,row.planning.last_challenge_pages,row.planning.completed_challenges),(400,550,2))

class CumulativeCheckpointTests(TestCase):
    setUp=checkpoint_fixture.ProgressCheckpointTests.setUp
    member=checkpoint_fixture.ProgressCheckpointTests.member
    challenge=checkpoint_fixture.ProgressCheckpointTests.challenge
    book=checkpoint_fixture.ProgressCheckpointTests.book
    checkpoint=checkpoint_fixture.ProgressCheckpointTests.checkpoint
    def test_future_evaluation_includes_archived_and_preserves_stored_results(self):
        first=self.checkpoint();process_due_progress_checkpoints(now=self.now)
        stored=list(ProgressCheckpointResult.objects.filter(checkpoint=first).values())
        historical=ChallengeMonth.objects.filter(group=self.group,status='completed')
        historical.update(status='archived')
        from .reader_planning import historical_reader_planning_data
        self.assertIsNotNone(historical_reader_planning_data(month=self.month,participant_ids=[self.reader.pk])[self.reader.pk].average_pages)
        self.assertEqual(process_due_progress_checkpoints(now=self.now),[])
        self.assertEqual(stored,list(ProgressCheckpointResult.objects.filter(checkpoint=first).values()))
        second=self.checkpoint();process_due_progress_checkpoints(now=self.now)
        result=second.results.get(participant=self.reader)
        self.assertIsNotNone(result.target_pages)
        self.assertEqual(stored,list(ProgressCheckpointResult.objects.filter(checkpoint=first).values()))
