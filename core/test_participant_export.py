"""H4C-2 workbook and read-only historical scoring contract."""
from datetime import date,timedelta
from io import BytesIO
from uuid import uuid4
from unittest.mock import patch
from zipfile import ZipFile
from xml.etree import ElementTree
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from openpyxl import load_workbook
from . import test_reader_planning as fixture
from .models import (ChallengeMonth,MonthEnrollment,Membership,TeamAssignment,Team,ChallengeStaffAssignment,
    BookSubmission,ModifierProvenance,ChallengeSignupQuestion,ChallengeSignupAnswer,Game,GameRewardApplication,
    TeamGameCredit,ReaderCorrectionRequest,ProgressCheckpointResult,AuditEvent)
from .participant_export import HEADERS,build_participant_workbook,can_export_participants
from .reader_planning import historical_reader_planning_data,historical_reader_score_statistics
from .game_rewards import apply_game_reward

class ParticipantExportTests(TestCase):
    setUp=fixture.ChallengeParticipantsPlanningViewTests.setUp
    challenge=fixture.ChallengeParticipantsPlanningViewTests.challenge
    submission=fixture.ChallengeParticipantsPlanningViewTests.submission
    def url(self):return reverse('month-participant-export',args=[self.group.slug,self.current.pk])
    def workbook(self,actor=None,query=None):
        self.client.force_login(actor or self.owner_user)
        response=self.client.get(self.url(),query or {})
        self.assertEqual(response.status_code,200)
        raw=b''.join(response.streaming_content)
        return load_workbook(BytesIO(raw)),response,raw
    def rows(self,book):return list(book['Participants'].values)
    def reader_row(self,book,member=None):
        name=(member or self.reader).user.public_name
        return next(row for row in self.rows(book)[1:] if row[0]==name)
    def credit(self,month,amount,source='game_reward',active=True,submission=None):
        return ModifierProvenance.objects.create(month=month,participant=self.reader,submission=submission,source_type=source,
            source_reference='h4c2:'+str(uuid4()),source_label='Frozen original credit',amount=amount,effective_date=month.starts_on,is_active=active)
    def history(self):
        older=ChallengeMonth.objects.get(group=self.group,name='History')
        self.credit(older,60);self.credit(older,40,source='theme_bonus')
        recent=self.challenge(self.group,'Recent Archived',date(2026,12,1),'archived')
        MonthEnrollment.objects.create(month=recent,participant=self.reader)
        self.submission(recent,self.reader,450,bonus=99999)
        self.credit(recent,150,source='theme_bonus');self.credit(recent,200)
        return older,recent
    def state(self):
        return {m.__name__:list(m.objects.order_by('pk').values()) for m in (BookSubmission,ModifierProvenance,GameRewardApplication,TeamGameCredit,MonthEnrollment,TeamAssignment,AuditEvent,ReaderCorrectionRequest,ProgressCheckpointResult)}
    def test_authorization_and_button_for_existing_challenge_wide_managers(self):
        for actor in (self.owner_user,self.host_user,self.moderator_user):
            self.assertTrue(can_export_participants(actor,self.current));book,_,_=self.workbook(actor)
            page=self.client.get(self.url().removesuffix('export/'))
            self.assertContains(page,'Export Participants');self.assertContains(page,'data-participant-export download')
        for actor in (self.ordinary_user,self.floater_user,self.leader_user,self.user):
            self.assertFalse(can_export_participants(actor,self.current));self.client.force_login(actor)
            self.assertEqual(self.client.get(self.url()).status_code,403)
            self.assertNotContains(self.client.get(self.url().removesuffix('export/')),'Export Participants')
    def test_restricted_host_denied_even_with_group_management_capability(self):
        MonthEnrollment.objects.create(month=self.current,participant=self.host)
        TeamAssignment.objects.create(month=self.current,participant=self.host,team=self.team)
        self.assertFalse(can_export_participants(self.host_user,self.current))
        Membership.objects.filter(pk=self.host.pk).update(permission_overrides={'manage_months':True})
        self.client.force_login(self.host_user);self.assertEqual(self.client.get(self.url()).status_code,403)
    def test_platform_access_group_isolation_and_inactive_actor(self):
        root=get_user_model().objects.create_superuser('export-root');self.workbook(root)
        other_group=self.group.__class__.objects.create(name='Other Export Group',slug='other-export')
        other=self.challenge(other_group,'Outside',date(2026,1,1),'archived')
        self.client.force_login(self.owner_user)
        self.assertEqual(self.client.get(reverse('month-participant-export',args=[other_group.slug,other.pk])).status_code,403)
        self.assertEqual(self.client.get(reverse('month-participant-export',args=[other_group.slug,self.current.pk])).status_code,404)
        self.owner_user.is_active=False;self.assertFalse(can_export_participants(self.owner_user,self.current))
    def test_whole_saved_list_ignores_filters_and_unsaved_payloads(self):
        MonthEnrollment.objects.filter(pk=self.new_enrollment.pk).update(is_active=False,inactive_reason='removed')
        book,response,_=self.workbook(query={'q':'no match','team':'99999','sort':'team','direction':'desc','pending_team':999})
        self.assertEqual(len(self.rows(book))-1,self.current.enrollments.count())
        self.assertEqual(self.reader_row(book)[8],self.team.name)
        self.assertEqual(self.reader_row(book,self.new_reader)[9],'Removed')
        self.assertEqual(response['Content-Type'],'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        self.assertIn('attachment;',response['Content-Disposition']);self.assertIn('no-store',response['Cache-Control'])
    def test_all_six_statistics_share_completed_archived_population(self):
        self.history();book,_,_=self.workbook()
        self.assertEqual(self.reader_row(book)[1:8],(450,800,700,1150,350,575,2))
    def test_eligibility_withdrawn_removed_zero_and_no_date_cutoff(self):
        self.history()
        removed=self.challenge(self.group,'Removed',date(2027,1,1),'completed');MonthEnrollment.objects.create(month=removed,participant=self.reader,is_active=False,inactive_reason='removed');self.submission(removed,self.reader,100)
        withdrawn=self.challenge(self.group,'Withdrawn',date(2027,2,1),'archived');MonthEnrollment.objects.create(month=withdrawn,participant=self.reader,is_active=False,inactive_reason='withdrawn');self.submission(withdrawn,self.reader,9000);self.credit(withdrawn,999)
        zero=self.challenge(self.group,'Latest Zero',date(2027,3,1),'archived');MonthEnrollment.objects.create(month=zero,participant=self.reader)
        book,_,_=self.workbook();self.assertEqual(self.reader_row(book)[1:8],(0,0,800,1250,200,312.5,4))
    def test_no_history_uses_blank_last_average_numeric_zero_totals(self):
        book,_,_=self.workbook();row=self.reader_row(book,self.new_reader)
        self.assertEqual(row[1:8],(None,None,0,0,None,None,0))
        sheet=book.active;index=next(i for i,row in enumerate(sheet.values,1) if row[0]==self.new_reader.user.public_name)
        for col in (4,5,8):self.assertEqual(sheet.cell(index,col).data_type,'n')
    def test_approved_pages_and_saved_provenance_not_cached_totals_or_current_rates(self):
        older,recent=self.history();before=self.state()
        ChallengeMonth.objects.filter(pk=recent.pk).update(immersive_bonus_percent=99)
        self.credit(recent,999,active=False)
        removed=self.submission(recent,self.reader,1000);removed.is_removed=True;removed.save(update_fields=['is_removed']);self.credit(recent,1000,submission=removed)
        # Game/qualification configuration and stale submission score caches do not set frozen amounts.
        book,_,_=self.workbook();self.assertEqual(self.reader_row(book)[1:8],(450,800,700,1150,350,575,2))
        frozen=list(ModifierProvenance.objects.values());books=list(BookSubmission.objects.values())
        self.workbook();self.assertEqual(frozen,list(ModifierProvenance.objects.values()));self.assertEqual(books,list(BookSubmission.objects.values()))
    def test_real_individual_game_award_included_direct_team_award_excluded(self):
        root=get_user_model().objects.create_superuser('award-export-root')
        month=self.challenge(self.group,'Games Archived',date(2026,12,1),'active')
        ChallengeMonth.objects.filter(pk=month.pk).update(games_enabled=True)
        MonthEnrollment.objects.create(month=month,participant=self.reader)
        team=Team.objects.create(month=month,name='Historic Team');TeamAssignment.objects.create(month=month,participant=self.reader,team=team)
        game=Game.objects.create(month=month,name='Historical Game',starts_at=timezone.now(),ends_at=timezone.now()+timedelta(days=1),advertised_bonus_pages=500)
        apply_game_reward(game=game,actor=root,target_type='reader',amount=75,target_participant=self.reader,reason='Individual credit',idempotency_key=uuid4())
        apply_game_reward(game=game,actor=root,target_type='team_direct',amount=500,target_team=team,reason='Team credit',idempotency_key=uuid4())
        ChallengeMonth.objects.filter(pk=month.pk).update(status='archived')
        before=self.state();book,_,_=self.workbook()
        self.assertEqual(self.reader_row(book)[1:8],(0,75,250,325,125,162.5,2))
        self.assertEqual(before,self.state())
    def test_registration_question_types_order_missing_and_zero(self):
        # Questions are already locked by registration; fixture rows are inserted as initial data.
        questions=[ChallengeSignupQuestion(month=self.current,position=4,wording='Number',question_type='number'),
            ChallengeSignupQuestion(month=self.current,position=2,wording='Choice',question_type='single_choice',choices=['One','Two']),
            ChallengeSignupQuestion(month=self.current,position=3,wording='Multiple',question_type='multiple_choice',choices=['A','B'])]
        ChallengeSignupQuestion.objects.bulk_create(questions)
        for question in self.current.signup_questions.exclude(pk=self.question.pk):
            value={'number':'0','single_choice':'Two','multiple_choice':['A','B']}[question.question_type]
            ChallengeSignupAnswer.objects.create(enrollment=self.reader_enrollment,question=question,value=value)
        book,_,_=self.workbook();self.assertEqual(self.rows(book)[0][10:],('Favorite snack?','Choice','Multiple','Number'))
        self.assertEqual(self.reader_row(book)[10:],('Popcorn','Two','A, B',0))
        self.assertTrue(all(value is None for value in self.reader_row(book,self.new_reader)[10:]))
    def test_explicit_strings_prevent_formula_and_hyperlink_injection(self):
        payloads=['=1+1','+SUM(A1:A2)','-1+1','@SUM(A1:A2)',' \t=1+1','https://example.test/','text\x01control']
        for payload in payloads:
            ChallengeSignupAnswer.objects.filter(enrollment=self.reader_enrollment,question=self.question).update(value=payload)
            ChallengeSignupQuestion.objects.filter(pk=self.question.pk).update(wording=payload)
            Team.objects.filter(pk=self.team.pk).update(name=payload)
            book,_,raw=self.workbook();sheet=book.active
            self.assertEqual(sheet.cell(1,11).data_type,'s')
            row=next(i for i,row in enumerate(sheet.values,1) if row[0]==self.reader.user.public_name)
            for col in (9,11):self.assertEqual(sheet.cell(row,col).data_type,'s');self.assertIsNone(sheet.cell(row,col).hyperlink)
            with ZipFile(BytesIO(raw)) as archive:self.assertNotIn(b'<f>',archive.read('xl/worksheets/sheet1.xml'))
    def test_workbook_format_numeric_values_filename_and_xml_readability(self):
        self.history();book,response,raw=self.workbook();sheet=book.active
        self.assertEqual(book.sheetnames,['Participants']);self.assertEqual(sheet.freeze_panes,'A2')
        self.assertEqual(tuple(self.rows(book)[0][:10]),HEADERS)
        self.assertEqual(sheet.auto_filter.ref,f'A1:K{self.current.enrollments.count()+1}')
        self.assertTrue(sheet['A1'].font.bold);self.assertTrue(sheet['A1'].alignment.wrap_text)
        for col in range(2,9):self.assertEqual(sheet.cell(2,col).data_type,'n')
        self.assertGreater(sheet.column_dimensions['A'].width,20)
        self.assertIn('planning-group-current-participants.xlsx',response['Content-Disposition'])
        with ZipFile(BytesIO(raw)) as archive:
            for name in archive.namelist():
                if name.endswith('.xml'):ElementTree.fromstring(archive.read(name))
        self.assertEqual(list(load_workbook(BytesIO(raw),read_only=True,data_only=True).active.values),self.rows(book))
    def test_base_only_consumers_keep_result_shape_and_values(self):
        self.history();before=historical_reader_planning_data(month=self.current,participant_ids=[self.reader.pk])[self.reader.pk]
        book,_,_=self.workbook();after=historical_reader_planning_data(month=self.current,participant_ids=[self.reader.pk])[self.reader.pk]
        self.assertEqual(before,after);self.assertEqual((after.average_pages,after.last_challenge_pages,after.completed_challenges),(350,450,2))
    def test_export_get_only_and_empty_saved_roster(self):
        self.client.force_login(self.owner_user);self.assertEqual(self.client.post(self.url(),{}).status_code,405)
        empty=self.challenge(self.group,'Empty',date(2027,1,1),'upcoming')
        output,filename=build_participant_workbook(month=empty,actor=self.owner_user)
        book=load_workbook(output);self.assertEqual(len(list(book.active.values)),1);self.assertEqual(book.active.auto_filter.ref,'A1:J1')

    def test_reader_display_name_is_literal_text_and_other_group_scores_excluded(self):
        from .models import UserProfile,ReadingGroup
        group=ReadingGroup.objects.create(name='Other history',slug='other-export-history')
        member=Membership.objects.create(group=group,user=self.user)
        month=self.challenge(group,'Other Archived',date(2027,1,1),'archived')
        MonthEnrollment.objects.create(month=month,participant=member)
        self.submission(month,member,9000,bonus=5000)
        ModifierProvenance.objects.create(month=month,participant=member,source_type='game_reward',source_reference='other-group-game',source_label='Other Group',amount=999,effective_date=month.starts_on)
        UserProfile.objects.filter(user=self.user).update(discord_username='=SUM(A1:A2)')
        book,_,_=self.workbook();row=next(row for row in self.rows(book)[1:] if row[0]=='=SUM(A1:A2)')
        self.assertEqual(row[1:8],(250,250,250,250,250,250,1))
        cell=next(row[0] for row in list(book.active.rows)[1:] if row[0].value=='=SUM(A1:A2)')
        self.assertEqual(cell.data_type,'s')
