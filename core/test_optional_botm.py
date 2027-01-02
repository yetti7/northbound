"""Optional BOTM contracts, including a synthetic January and durable award preservation."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, OperationalError, close_old_connections, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.template.loader import render_to_string
from django.test import TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .botm_completion import completion_set_fingerprint
from .botm_configuration import add_botm_book, update_botm_book
from .botm_matching import synchronize_submission
from .botm_presentation import build_botm_reader_presentation
from .forms import BotmBookForm
from .game_rewards import eligible_game_readers
from .models import (
    AuditEvent, BookSubmission, BotmBook, BotmCompletionAward, BotmMatch,
    ChallengeMonth, ChallengeStaffAssignment, Membership, ModifierProvenance,
    MonthEnrollment, ProgressCheckpoint, ProgressCheckpointResult, ReadingGroup,
    Team, TeamAssignment,
)
from .score_aggregation import challenge_score_totals, challenge_team_totals


class OptionalBotmFixture:
    def setUp(self):
        self.user = get_user_model().objects.create_user('optional-reader')
        self.host_user = get_user_model().objects.create_user('optional-host')
        self.group = ReadingGroup.objects.create(name='Optional BOTM', slug='optional-botm')
        self.reader = Membership.objects.create(group=self.group, user=self.user, display_name='Reader')
        self.host = Membership.objects.create(group=self.group, user=self.host_user, display_name='Host')
        self.month = ChallengeMonth.objects.create(group=self.group, name='January 2027',
            starts_on=date(2027, 1, 1), ends_on=date(2027, 1, 31), status='active',
            botm_enabled=True, botm_completion_bonus_pages=200)
        ChallengeStaffAssignment.objects.create(month=self.month, membership=self.host, role='host')
        self.enrollment = MonthEnrollment.objects.create(month=self.month, participant=self.reader)
        self.team = Team.objects.create(month=self.month, name='North')
        TeamAssignment.objects.create(month=self.month, participant=self.reader, team=self.team)

    def entry(self, position=1, optional=False, bonus=10, service=False):
        values = dict(position=position, title_snapshot=f'Selection {position}', author_snapshot=f'Author {position}',
            page_count_snapshot=100, bonus_pages=bonus, is_optional=optional)
        return (add_botm_book(month=self.month, actor=self.host_user, values=values)
                if service else BotmBook.objects.create(month=self.month, **values))

    def submit(self, entry, status='approved', participant=None):
        book = BookSubmission.objects.create(month=self.month, participant=participant or self.reader,
            title=entry.title_snapshot, author=entry.author_snapshot, book_format='ebook',
            completed_on=date(2027, 1, 5), submitted_pages=100,
            approved_pages=100 if status == 'approved' else None, status=status)
        synchronize_submission(book)
        return book

    def presentation(self):
        return build_botm_reader_presentation(month=self.month, participant=self.reader,
                                             books=self.month.botm_books.filter(is_retired=False))

    def score(self):
        return challenge_score_totals(month=self.month, participant_ids=[self.reader.pk])[self.reader.pk]

    def frozen_award(self):
        award = BotmCompletionAward.objects.get(participant=self.reader)
        return (dict(BotmCompletionAward.objects.filter(pk=award.pk).values(
            'id', 'completion_set_fingerprint', 'configured_book_count', 'bonus_amount_snapshot',
            'qualified_at', 'effective_date', 'is_qualifying').get()),
            list(award.configured_books.order_by('pk').values()),
            ModifierProvenance.objects.filter(source_type='botm_completion',
                 source_reference=f'botm_completion:{award.pk}').values().get())


class OptionalBotmTests(OptionalBotmFixture, TestCase):
    def test_required_and_optional_entries_share_nine_entry_cap(self):
        for position in range(1, 10):
            self.entry(position, optional=position % 2 == 0, service=True)
        self.assertEqual(self.month.botm_books.filter(is_retired=False).count(), 9)
        for optional in (False, True):
            with self.subTest(optional=optional), self.assertRaisesMessage(ValidationError, "at most nine"), transaction.atomic():
                self.entry(9, optional=optional, service=True)
        from .botm_configuration import retire_botm_book
        book=self.month.botm_books.get(position=8)
        retire_botm_book(month=self.month,book=book,actor=self.host_user)
        replacement=self.entry(8,optional=False,service=True)
        self.assertFalse(replacement.is_optional)
        self.assertEqual(self.month.botm_books.filter(is_retired=False).count(),9)

    def test_existing_default_and_active_optional_creation_are_audited(self):
        required = BotmBook.objects.create(month=self.month, position=1, title_snapshot='Required',
            author_snapshot='Author', page_count_snapshot=100)
        self.assertFalse(required.is_optional)
        optional = self.entry(2, optional=True, bonus=250, service=True)
        self.assertTrue(optional.is_optional)
        self.assertIn('optional', AuditEvent.objects.get(action='botm.book_created').summary)
        self.assertFalse(BotmCompletionAward.objects.exists())

    def test_january_existing_award_and_exact_score_delta(self):
        required = [self.entry(i) for i in range(1, 4)]
        for entry in required:
            self.submit(entry)
        # Approved before the optional entry exists, without touching a live database.
        prospective = BotmBook(month=self.month, position=4, title_snapshot='Selection 4', author_snapshot='Author 4')
        self.submit(prospective)
        before_award = self.frozen_award()
        before_submissions = list(BookSubmission.objects.order_by('pk').values('id', 'status', 'approved_pages'))
        before_assignments = list(TeamAssignment.objects.values())
        before_eligible = set(eligible_game_readers(self.month).values_list('pk', flat=True))
        before_score = self.score()
        before_team = challenge_team_totals(month=self.month, team_ids=[self.team.pk])[self.team.pk]
        optional = self.entry(4, optional=True, bonus=250, service=True)
        self.assertEqual(self.frozen_award(), before_award)
        self.assertEqual(list(BookSubmission.objects.order_by('pk').values('id', 'status', 'approved_pages')), before_submissions)
        self.assertEqual(list(TeamAssignment.objects.values()), before_assignments)
        self.assertEqual(set(eligible_game_readers(self.month).values_list('pk', flat=True)), before_eligible)
        self.assertEqual(self.score(), {**before_score, 'modifier_pages': before_score['modifier_pages']+250,
                                      'total_pages': before_score['total_pages']+250})
        self.assertEqual(challenge_team_totals(month=self.month, team_ids=[self.team.pk])[self.team.pk], before_team+250)
        state = self.presentation()
        self.assertEqual((state['completed_count'], state['configured_count'], state['optional_completed_count'], state['optional_count']), (3,3,1,1))
        self.assertEqual(BotmMatch.objects.filter(botm_book=optional, is_qualifying=True).count(), 1)
        self.submit(optional)
        self.assertEqual(ModifierProvenance.objects.filter(source_type='botm_book', source_label=optional.title_snapshot, is_active=True).count(), 1)
        self.assertEqual(self.frozen_award(), before_award)

    def test_required_optional_combinations_and_zero_required(self):
        required = [self.entry(i) for i in range(1,4)]
        optional = self.entry(4, optional=True, bonus=250)
        self.submit(required[0]); self.submit(required[1]); self.submit(optional)
        self.assertFalse(BotmCompletionAward.objects.exists())
        self.assertEqual((self.presentation()['completed_count'], self.presentation()['optional_completed_count']), (2,1))
        self.submit(required[2])
        self.assertTrue(self.presentation()['completion_award'])
        self.assertEqual(BotmCompletionAward.objects.get().configured_books.count(), 3)

    def test_three_required_without_optional_is_complete(self):
        required = [self.entry(i) for i in range(1,4)]
        self.entry(4, optional=True, bonus=250)
        for entry in required:
            self.submit(entry)
        state=self.presentation()
        self.assertEqual((state['completed_count'],state['optional_completed_count']), (3,0))
        self.assertTrue(state['completion_award'])

    def test_optional_late_approval_hold_cannot_block_required_completion(self):
        required=self.entry();optional=self.entry(2,optional=True,bonus=250)
        book=self.submit(optional)
        match=BotmMatch.objects.get(submission=book,is_qualifying=True)
        match.decision_evidence={'late_approval_completion_held':True}
        match.save(update_fields=['decision_evidence'])
        self.submit(required)
        self.assertTrue(BotmCompletionAward.objects.get().is_qualifying)

    def test_optional_only_awards_individual_credit_without_completion(self):
        self.submit(self.entry(optional=True, bonus=250))
        self.assertEqual(self.score(),dict(base_pages=100,modifier_pages=250,total_pages=350))
        self.assertFalse(BotmCompletionAward.objects.exists())
        self.assertFalse(ModifierProvenance.objects.filter(source_type='botm_completion').exists())
        text=render_to_string('core/includes/botm_progress.html', {'botm_reader': self.presentation()})
        self.assertIn('No required BOTM selections',text)
        self.assertIn('Optional BOTM: 1 / 1 completed',text)
        self.assertNotIn('0 / 0',text)

    def test_pending_rejected_and_removed_optional_award_nothing(self):
        optional=self.entry(optional=True,bonus=250)
        pending=self.submit(optional,'pending'); self.submit(optional,'rejected')
        self.assertFalse(ModifierProvenance.objects.exists())
        self.assertEqual(self.presentation()['optional_completed_count'],0)
        pending.status='approved';pending.approved_pages=100;pending.save();synchronize_submission(pending)
        self.assertEqual(self.score()['modifier_pages'],250)
        pending.is_removed=True;pending.save();synchronize_submission(pending)
        self.assertEqual(self.score()['modifier_pages'],0)

    def test_optional_revocation_restore_preserves_required_award(self):
        required=self.entry();self.submit(required)
        optional=self.entry(2,optional=True,bonus=250);book=self.submit(optional)
        before=self.frozen_award()
        source=ModifierProvenance.objects.get(source_type='botm_book',submission=book)
        book.status='rejected';book.approved_pages=None;book.save();synchronize_submission(book)
        self.assertEqual(self.frozen_award(),before)
        source.refresh_from_db();self.assertFalse(source.is_active)
        book.status='approved';book.approved_pages=100;book.save();synchronize_submission(book)
        self.assertEqual(self.frozen_award(),before)
        source.refresh_from_db();self.assertTrue(source.is_active)
        self.assertEqual(ModifierProvenance.objects.filter(submission=book,source_type='botm_book').count(),1)

    def test_required_revocation_and_restore_reuse_award(self):
        required=self.entry();book=self.submit(required)
        self.submit(self.entry(2,optional=True,bonus=250))
        before=self.frozen_award()
        book.is_removed=True;book.save();synchronize_submission(book)
        self.assertFalse(BotmCompletionAward.objects.get().is_qualifying)
        book.is_removed=False;book.save();synchronize_submission(book)
        self.assertEqual(self.frozen_award(),before)

    def test_model_and_service_reject_active_classification_changes_both_directions(self):
        for index, optional in enumerate([False,True],1):
            book=self.entry(index,optional=optional)
            with self.assertRaises(ValidationError), transaction.atomic():
                update_botm_book(month=self.month,book=book,actor=self.host_user,values={'is_optional':not optional})
            book.is_optional=not optional
            with self.assertRaises(ValidationError), transaction.atomic():book.save()
            book.refresh_from_db();self.assertEqual(book.is_optional,optional)

    def test_prestart_unused_classification_can_change_but_history_locks_it(self):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='upcoming');self.month.refresh_from_db()
        book=self.entry()
        update_botm_book(month=self.month,book=book,actor=self.host_user,values={'is_optional':True})
        book.refresh_from_db();self.assertTrue(book.is_optional)
        submission=self.submit(book,'pending')
        BookSubmission.objects.filter(pk=submission.pk).update(selected_botm_book=book)
        book.is_optional=False
        with self.assertRaises(ValidationError), transaction.atomic():book.save()

    def test_match_and_frozen_completion_history_lock_prestart_classification(self):
        book=self.entry();self.submit(book)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='upcoming');self.month.refresh_from_db()
        self.assertTrue(book.classification_locked)
        # Completion children independently lock classification after match history is purged by recovery.
        BotmMatch.objects.filter(botm_book=book).delete()
        self.assertTrue(book.classification_locked)
        book.is_optional=True
        with self.assertRaises(ValidationError), transaction.atomic():book.save()

    def test_permission_and_lifecycle_enforcement(self):
        with self.assertRaises(ValidationError):
            add_botm_book(month=self.month,actor=self.user,values=dict(position=1,title_snapshot='Book',author_snapshot='A',page_count_snapshot=100,is_optional=True))
        ChallengeStaffAssignment.objects.create(month=self.month,membership=self.reader,role='team_leader',team=self.team)
        with self.assertRaises(ValidationError):
            add_botm_book(month=self.month,actor=self.user,values=dict(position=1,title_snapshot='Book',author_snapshot='A',page_count_snapshot=100,is_optional=True))
        for status in ['finalizing','completed','archived']:
            ChallengeMonth.objects.filter(pk=self.month.pk).update(status=status);self.month.refresh_from_db()
            with self.assertRaises(ValidationError):self.entry(optional=True,service=True)

    def test_form_disabled_field_ignores_forged_toggle_and_new_field_defaults_false(self):
        book=self.entry()
        data=dict(position=1,title_snapshot=book.title_snapshot,author_snapshot=book.author_snapshot,
                  page_count_snapshot=100,bonus_pages=10,is_optional='on')
        form=BotmBookForm(data,instance=book,month=self.month)
        self.assertTrue(form.is_valid(),form.errors)
        self.assertFalse(form.service_values()['is_optional'])
        new=BotmBookForm(month=self.month)
        self.assertFalse(new.fields['is_optional'].initial)
        self.assertEqual(new.fields['is_optional'].label,'Optional — Exclude from completion bonus requirements')

    def test_active_create_route_and_badges_in_reader_and_staff_surfaces(self):
        self.client.force_login(self.host_user)
        url=reverse('botm-book-create',args=[self.group.slug,self.month.pk])
        response=self.client.post(url,dict(position=1,title_snapshot='Optional Book',author_snapshot='A',page_count_snapshot=100,bonus_pages=250,is_optional='on'))
        self.assertEqual(response.status_code,302)
        book=BotmBook.objects.get();self.assertTrue(book.is_optional)
        for name,args in [('botm-list',[self.group.slug,self.month.pk]),('month-detail',[self.group.slug,self.month.pk])]:
            response=self.client.get(reverse(name,args=args))
            self.assertContains(response,'Optional</span>')
        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse('botm-list',args=[self.group.slug,self.month.pk])),'No required BOTM selections')
        from .reader_book_selection import picker_groups
        groups=picker_groups(month=self.month,participant=self.reader,actor=self.user)
        html=render_to_string('core/includes/challenge_book_picker.html',{'challenge_book_groups':groups,'month':self.month})
        self.assertIn('Optional</span>',html)
        self.assertTrue(groups[0]['books'][0].is_optional)
        self.assertIn('Optional',render_to_string('core/includes/botm_optional_badge.html',{'book':book}))

    def test_team_filters_and_sort_use_required_progress(self):
        required=[self.entry(i) for i in range(1,4)];optional=self.entry(4,optional=True)
        for book in required:self.submit(book)
        other_user=get_user_model().objects.create_user('optional-other')
        other=Membership.objects.create(group=self.group,user=other_user,display_name='Other')
        MonthEnrollment.objects.create(month=self.month,participant=other)
        TeamAssignment.objects.create(month=self.month,participant=other,team=self.team)
        for book in required[:2]+[optional]:self.submit(book,participant=other)
        self.client.force_login(self.host_user)
        url=reverse('team-detail',args=[self.group.slug,self.month.pk,self.team.pk])
        response=self.client.get(url,{'botm':'complete'})
        self.assertEqual([row.participant_id for row in response.context['roster']],[self.reader.pk])
        self.assertContains(response,'Required BOTM: 3 / 3')
        self.assertContains(response,'Optional BOTM: 0 / 1')
        response=self.client.get(url,{'botm':'incomplete'})
        self.assertEqual([row.participant_id for row in response.context['roster']],[other.pk])
        response=self.client.get(url,{'sort':'botm','direction':'desc'})
        self.assertEqual(response.context['roster'][0].participant_id,self.reader.pk)

    def test_acceptance_and_reader_intent_capture_classification(self):
        from .submission_acceptance import record_acceptance
        from .matching_intent import entry_evidence
        book=self.entry(optional=True)
        submission=BookSubmission(month=self.month,participant=self.reader,title='Book',author='Author',
                                  submitted_pages=100,completed_on=date(2027,1,5))
        record_acceptance(submission,enrollment=self.enrollment,themes=[],immersive_requested=False)
        self.assertTrue(submission.acceptance_claims['botm']['books'][0]['is_optional'])
        self.assertTrue(entry_evidence(book)['is_optional'])

    def test_configuration_fingerprints_include_classification(self):
        from .late_approval import matching_configuration
        from .submission_corrections import _fingerprint
        book=self.entry();submission=self.submit(book,'pending')
        before=_fingerprint(submission)
        self.assertFalse(matching_configuration(submission)['botm'][0]['is_optional'])
        # Simulates corrupt/stale evidence to ensure existing previews cannot silently apply.
        BotmBook.objects.filter(pk=book.pk).update(is_optional=True)
        self.assertNotEqual(before,_fingerprint(submission))

    def test_checkpoint_and_other_challenge_history_are_preserved(self):
        from .progress_checkpoints import evaluate_progress_checkpoint
        self.submit(self.entry())
        checkpoint=ProgressCheckpoint.objects.create(month=self.month,position=1,scheduled_at=timezone.now(),
            threshold_percentage=100,progress_basis='total',target_basis='fixed',fixed_target_pages=100)
        evaluate_progress_checkpoint(checkpoint,now=timezone.now())
        before=list(ProgressCheckpointResult.objects.values())
        self.entry(2,optional=True,bonus=250,service=True)
        self.assertEqual(list(ProgressCheckpointResult.objects.values()),before)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed');self.month.refresh_from_db()
        old=self.frozen_award()
        other=ChallengeMonth.objects.create(group=self.group,name='Other',starts_on=date(2027,2,1),ends_on=date(2027,2,28),status='active')
        BotmBook.objects.create(month=other,position=1,title_snapshot='Other',author_snapshot='Other',page_count_snapshot=100,is_optional=True)
        self.assertEqual(self.frozen_award(),old)

    def test_database_constraint_rejects_second_qualifying_match(self):
        entry=self.entry(optional=True,bonus=250);first=self.submit(entry)
        second=self.submit(entry)
        BotmMatch.objects.filter(submission=second).delete()
        with self.assertRaises(IntegrityError),transaction.atomic():
            BotmMatch.objects.bulk_create([BotmMatch(botm_book=entry,month=self.month,participant=self.reader,submission=second,
                status='confirmed',is_qualifying=True,method='catalog_work')])
        self.assertEqual(BotmMatch.objects.filter(botm_book=entry,is_qualifying=True).count(),1)


class OptionalBotmConcurrencyTests(OptionalBotmFixture, TransactionTestCase):
    def test_concurrent_optional_qualification_never_duplicates_credit(self):
        entry=self.entry(optional=True,bonus=250)
        books=[self.submit(entry,'pending') for _ in range(2)]
        BookSubmission.objects.filter(pk__in=[book.pk for book in books]).update(status='approved',approved_pages=100)
        barrier=Barrier(2)
        def qualify(pk):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                synchronize_submission(BookSubmission.objects.get(pk=pk))
                return 'ok'
            except OperationalError as error:
                if connection.vendor != 'sqlite' or not any(word in str(error).lower() for word in ['locked', 'busy']):raise
                return 'busy'
            finally:connection.close()
        with ThreadPoolExecutor(max_workers=2) as executor:results=list(executor.map(qualify,[book.pk for book in books]))
        # A busy SQLite transaction may roll back; the ordinary retry must still be idempotent.
        for book in books:synchronize_submission(book)
        self.assertIn('ok',results)
        self.assertEqual(BotmMatch.objects.filter(botm_book=entry,is_qualifying=True).count(),1)
        self.assertEqual(ModifierProvenance.objects.filter(source_type='botm_book',is_active=True).count(),1)
        self.assertEqual(self.score()['modifier_pages'],250)


class OptionalBotmMigrationTests(TransactionTestCase):
    def test_existing_rows_and_frozen_award_survive_schema_upgrade(self):
        executor=MigrationExecutor(connection)
        old_target=[('core','0099_checkpoint_acknowledgement')]
        try:
            executor.migrate(old_target)
            apps=executor.loader.project_state(old_target).apps
            user=apps.get_model('auth','User').objects.create(username='migration-optional')
            group=apps.get_model('core','ReadingGroup').objects.create(name='Historical',slug='migration-optional')
            reader=apps.get_model('core','Membership').objects.create(group=group,user=user,display_name='Reader')
            month=apps.get_model('core','ChallengeMonth').objects.create(group=group,name='January',status='active')
            entry=apps.get_model('core','BotmBook').objects.create(month=month,position=1,title_snapshot='Existing',author_snapshot='Author',page_count_snapshot=100,normalized_title='existing',normalized_author='author')
            award=apps.get_model('core','BotmCompletionAward').objects.create(month=month,participant=reader,
                completion_set_fingerprint=completion_set_fingerprint([entry]),configured_book_count=1,bonus_amount_snapshot=200,
                qualified_at=timezone.now(),last_qualified_at=timezone.now(),effective_date=date(2027,1,5))
            apps.get_model('core','BotmCompletionAwardBook').objects.create(award=award,botm_book=entry,position_snapshot=1,title_snapshot='Existing',author_snapshot='Author')
            apps.get_model('core','ModifierProvenance').objects.create(month=month,participant=reader,
                source_type='botm_completion',source_reference=f'botm_completion:{award.pk}',source_label='Completion',amount=200,effective_date=date(2027,1,5))
            apps.get_model('core','MonthEnrollment').objects.create(month=month,participant=reader)
            team=apps.get_model('core','Team').objects.create(month=month,name='Existing Team')
            apps.get_model('core','TeamAssignment').objects.create(month=month,participant=reader,team=team)
            submission=apps.get_model('core','BookSubmission').objects.create(month=month,participant=reader,
                title='Existing',author='Author',book_format='ebook',completed_on=date(2027,1,5),
                submitted_pages=100,approved_pages=100,status='approved')
            apps.get_model('core','BotmMatch').objects.create(month=month,participant=reader,submission=submission,
                botm_book=entry,status='confirmed',is_qualifying=True,method='normalized_title_author',
                botm_title_snapshot='Existing',botm_author_snapshot='Author',submission_title_snapshot='Existing',submission_author_snapshot='Author')
            historical=apps.get_model('core','ChallengeMonth').objects.create(group=group,name='Historical',status='archived')
            apps.get_model('core','BotmBook').objects.create(month=historical,position=1,title_snapshot='Historical',
                author_snapshot='Author',page_count_snapshot=100,normalized_title='historical',normalized_author='author')
            before={name:list(apps.get_model('core',name).objects.order_by('pk').values()) for name in
                    ['BotmBook','BotmCompletionAward','BotmCompletionAwardBook','ModifierProvenance',
                     'BookSubmission','BotmMatch','MonthEnrollment','Team','TeamAssignment','ChallengeMonth']}
            executor=MigrationExecutor(connection);executor.migrate([('core','0100_botm_optional_entries')])
            after_apps=executor.loader.project_state([('core','0100_botm_optional_entries')]).apps
            for name,rows in before.items():
                after=list(after_apps.get_model('core',name).objects.order_by('pk').values())
                if name=='BotmBook':
                    for row in after:self.assertFalse(row.pop('is_optional'))
                self.assertEqual(after,rows)
            with connection.cursor() as cursor:
                if connection.vendor=='sqlite':self.assertEqual(cursor.execute('PRAGMA foreign_key_check').fetchall(),[])
        finally:
            executor=MigrationExecutor(connection);executor.migrate(executor.loader.graph.leaf_nodes())


class OptionalBotmLateApprovalTests(TestCase):
    # Reuse the established late-approval fixture without inheriting/repeating its test inventory.
    from . import test_late_approval as fixture
    setUp = fixture.LateApprovalTests.setUp
    activate = fixture.LateApprovalTests.activate
    assign = fixture.LateApprovalTests.assign
    depart = fixture.LateApprovalTests.depart
    submit = fixture.LateApprovalTests.submit
    approve = fixture.LateApprovalTests.approve

    def configure(self, *, required=True):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(botm_enabled=True,botm_completion_bonus_pages=35)
        self.month.refresh_from_db()
        if required:
            BotmBook.objects.create(month=self.month,position=1,title_snapshot='Book',author_snapshot='Author',page_count_snapshot=400,bonus_pages=25)
        return BotmBook.objects.create(month=self.month,position=2,title_snapshot='Extra',author_snapshot='Author',page_count_snapshot=400,bonus_pages=250,is_optional=True)

    def test_late_required_completion_ignores_qualified_optional_entry(self):
        self.configure()
        extra=self.submit(title='Extra');self.approve(extra)
        book=self.submit();self.depart();self.approve(book)
        award=BotmCompletionAward.objects.get()
        self.assertEqual((award.configured_book_count,award.bonus_amount_snapshot,award.is_qualifying),(1,35,True))
        self.assertEqual(challenge_score_totals(month=self.month)[self.reader.pk]['modifier_pages'],310)
        self.assertEqual(award.configured_books.get().botm_book.title_snapshot,'Book')

    def test_legacy_acceptance_missing_classification_and_new_optional_after_acceptance(self):
        self.configure()
        optional=BotmBook.objects.get(is_optional=True)
        optional.delete()
        book=self.submit()
        evidence=book.acceptance_claims
        for entry in evidence['botm']['books']:entry.pop('is_optional',None)
        BookSubmission.objects.filter(pk=book.pk).update(acceptance_claims=evidence)
        BotmBook.objects.create(month=self.month,position=2,title_snapshot='Extra',author_snapshot='Author',page_count_snapshot=400,bonus_pages=250,is_optional=True)
        self.depart();self.approve(book)
        self.assertEqual(BotmCompletionAward.objects.get().bonus_amount_snapshot,35)

    def test_late_optional_only_has_no_completion(self):
        self.configure(required=False)
        extra=self.submit(title='Extra');self.depart();self.approve(extra)
        self.assertFalse(BotmCompletionAward.objects.exists())
        self.assertEqual(challenge_score_totals(month=self.month)[self.reader.pk]['modifier_pages'],250)

    def test_late_optional_preserves_existing_required_completion(self):
        self.configure()
        book=self.submit();self.approve(book)
        before=list(BotmCompletionAward.objects.values('id','completion_set_fingerprint','bonus_amount_snapshot','effective_date','is_qualifying'))
        extra=self.submit(title='Extra');self.depart();self.approve(extra)
        self.assertEqual(list(BotmCompletionAward.objects.values('id','completion_set_fingerprint','bonus_amount_snapshot','effective_date','is_qualifying')),before)
        self.assertEqual(challenge_score_totals(month=self.month)[self.reader.pk]['modifier_pages'],310)


class OptionalBotmCorrectionTests(OptionalBotmFixture, TransactionTestCase):
    def test_book_identity_correction_revokes_only_optional_and_restores_existing_credit(self):
        from .submission_corrections import correct_submission,correction_version
        self.submit(self.entry());optional=self.entry(2,optional=True,bonus=250);book=self.submit(optional)
        before=self.frozen_award()
        source=ModifierProvenance.objects.get(submission=book,source_type='botm_book')
        corrected=correct_submission(submission=book,actor=self.host_user,changes={'title':'Different book'},version=correction_version(book,self.host_user))
        source.refresh_from_db();self.assertFalse(source.is_active)
        self.assertEqual(self.frozen_award(),before)
        correct_submission(submission=corrected,actor=self.host_user,changes={'title':optional.title_snapshot},version=correction_version(corrected,self.host_user))
        source.refresh_from_db();self.assertTrue(source.is_active)
        self.assertEqual(self.frozen_award(),before)

    def test_administrative_optional_reverse_restore_preserves_completion(self):
        from .administrative_matching import preview_credit,apply_credit
        self.submit(self.entry());optional=self.entry(2,optional=True,bonus=250);book=self.submit(optional)
        before=self.frozen_award()
        for operation in ['reverse','restore']:
            values=dict(domain='botm',operation=operation,entry_id=optional.pk,reason='Verified optional selection.',acknowledge=True)
            impact,token=preview_credit(submission=book,actor=self.host_user,**values)
            self.assertTrue(impact['is_optional'])
            apply_credit(submission=book,actor=self.host_user,token=token,**values)
            self.assertEqual(self.frozen_award(),before)
        self.assertEqual(self.score()['modifier_pages'],460)

    def test_recovery_optional_rejection_restore_preserves_completion(self):
        from .recovery import RecoveryRequest
        from .recovery_modifiers import recover_botm_match,botm_match_label
        root=get_user_model().objects.create_superuser('optional-recovery')
        self.submit(self.entry());optional=self.entry(2,optional=True,bonus=250);book=self.submit(optional)
        before=self.frozen_award();match=BotmMatch.objects.get(submission=book,is_qualifying=True)
        for decision in ['rejected','confirmed']:
            label=botm_match_label(match)
            request=RecoveryRequest(actor=root,tier=2,action='botm_match.recover',target_type='BotmMatch',
                target_id=str(match.pk),target_label=label,reason='Restore verified optional qualification.',
                required_confirmation=label,supplied_confirmation=label,confirmation_method='exact target label')
            recover_botm_match(match=match,decision=decision,target_book=optional,recovery_request=request)
            self.assertEqual(self.frozen_award(),before)
        self.assertEqual(self.score()['modifier_pages'],460)


class OptionalBotmReportingTests(OptionalBotmFixture, TestCase):
    def test_discord_review_counts_and_score_report_follow_existing_rules(self):
        from .discord_notifications import group_pending_review_counts
        from .reader_rumble import build_reader_rumble
        optional=self.entry(optional=True,bonus=250)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(discord_moderator_opt_in=True)
        pending=self.submit(optional,'pending')
        self.assertEqual(group_pending_review_counts(self.group)['total'],1)
        before=build_reader_rumble(actor=self.host_user,team=self.team,bonuses=True,include_zero=True)
        pending.status='approved';pending.approved_pages=100;pending.save();synchronize_submission(pending)
        self.assertEqual(group_pending_review_counts(self.group)['total'],0)
        after=build_reader_rumble(actor=self.host_user,team=self.team,bonuses=True)
        base=build_reader_rumble(actor=self.host_user,team=self.team,bonuses=False)
        self.assertEqual(before['rows'][0]['value'],0)
        self.assertEqual(after['rows'][0]['value'],350)
        self.assertEqual(base['rows'][0]['value'],100)


@override_settings(NORTHBOUND_DISCORD_EVENTS_ENABLED=True,
                   NORTHBOUND_DISCORD_NOTIFICATIONS_ENABLED=True,
                   NORTHBOUND_DISCORD_ALLOW_DEVELOPMENT=True)
class OptionalBotmDiscordCorrectionTests(TransactionTestCase):
    from . import test_correction_discord_events as fixture
    setUp = fixture.CorrectionDiscordEventTests.setUp
    admin = fixture.CorrectionDiscordEventTests.admin
    submission = fixture.CorrectionDiscordEventTests.submission
    setup_immersive = fixture.CorrectionDiscordEventTests.setup_immersive
    snapshot = fixture.CorrectionDiscordEventTests.snapshot
    activate_events = fixture.CorrectionDiscordEventTests.activate_events

    def test_optional_reverse_restore_does_not_publish_extra_events(self):
        from .administrative_matching import preview_credit,apply_credit
        from .models import DiscordEventDelivery
        self.activate_events()
        ChallengeMonth.objects.filter(pk=self.month.pk).update(botm_enabled=True)
        self.item.refresh_from_db()
        entry=BotmBook.objects.create(month=self.month,position=1,title_snapshot=self.item.title,
            author_snapshot=self.item.author,page_count_snapshot=350,bonus_pages=250,is_optional=True)
        synchronize_submission(self.item)
        for operation in ['reverse','restore']:
            values=dict(domain='botm',operation=operation,entry_id=entry.pk,reason='Verified optional book.',acknowledge=True)
            _,token=preview_credit(submission=self.item,actor=self.actor,**values)
            apply_credit(submission=self.item,actor=self.actor,token=token,**values)
            self.assertFalse(DiscordEventDelivery.objects.exists())


class OptionalBotmInterfaceTests(OptionalBotmFixture, TestCase):
    def test_badges_on_participant_history_review_and_recovery(self):
        optional=self.entry(optional=True,bonus=250);book=self.submit(optional)
        self.client.force_login(self.host_user)
        for name, args in [
            ('challenge-participant-detail',[self.group.slug,self.month.pk,self.reader.pk]),
            ('submission-history',[self.group.slug,self.month.pk,book.pk]),
            ('submission-review',[self.group.slug,self.month.pk,book.pk]),
        ]:
            with self.subTest(surface=name):
                response=self.client.get(reverse(name,args=args))
                self.assertContains(response,'Optional</span>')
        root=get_user_model().objects.create_superuser('optional-ui-root')
        self.client.force_login(root)
        for name,args in [('recovery-botm-list',[]),('recovery-botm-book-detail',[optional.pk])]:
            self.assertContains(self.client.get(reverse(name,args=args)),'Optional</span>')
        from .recovery_forms import BotmMatchRecoveryForm
        form=BotmMatchRecoveryForm(month=self.month,expected_confirmation='Optional recovery')
        self.assertIn('Optional',form.fields['target_book'].label_from_instance(optional))
        html=render_to_string('core/includes/botm_relationships.html',{'submission':book})
        self.assertIn('Optional</span>',html)

    def test_matching_suggestion_badge_uses_explicit_classification(self):
        html=render_to_string('core/includes/qualification_feedback.html',{
            'qualification_feedback':[{'domain':'botm','message':'Possible match','suggestions':[
                {'title':'Member Selection','author':'Author','is_optional':True,'token':'test'}]}]})
        self.assertIn('Optional</span>',html)
