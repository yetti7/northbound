"""Focused G4A: retained identities, ordinary corrections and one entitlement."""
from unittest.mock import patch
from django.test import TestCase,TransactionTestCase
from django.core.exceptions import ValidationError,PermissionDenied
from django.urls import reverse
from django.utils import timezone
from django.db import connection,IntegrityError,transaction
from django.db.migrations.executor import MigrationExecutor
from . import test_personal_tbr_completion as fixture
from .models import (PersonalTBR,PersonalTBRBook,PersonalTBRMatch,PersonalTBRCompletionAward,
    BookSubmission,ModifierProvenance,AuditEvent,ChallengeMonth,ReaderCorrectionRequest)
from .personal_tbr import change_staff_tbr_entry,staff_tbr_entry_version
from .staff_tbr_entries import preview
from .personal_tbr_matching import synchronize_submission
from .personal_tbr_completion import synchronize_personal_tbr_completion_for_reader

class TbrRetentionTests(TestCase):
    setUp=fixture.PersonalTbrCompletionRewardTests.setUp
    locked_tbr=fixture.PersonalTbrCompletionRewardTests.locked_tbr
    submit_for=fixture.PersonalTbrCompletionRewardTests.submit_for
    qualify=fixture.PersonalTbrCompletionRewardTests.qualify
    def prepare(self):
        self.tbr,self.books,self.submissions=self.qualify()
        self.award=PersonalTBRCompletionAward.objects.get(personal_tbr=self.tbr)
        self.entry=self.books[0];self.book=self.submissions[0];self.enrollment=self.tbr.enrollment
    def args(self,op='remove',**extra):
        result=dict(enrollment=self.enrollment,actor=self.host_user,operation=op,book_id=self.entry.pk,
            version=staff_tbr_entry_version(self.enrollment,self.tbr,extra.get('actor',self.host_user)),
            values={'title_snapshot':'Replacement','author_snapshot':'New Author','page_count_snapshot':123})
        result.update(extra);return result
    def change(self,op='remove',**extra):
        args=self.args(op,**extra);impact,token,changed=preview(**args)
        return change_staff_tbr_entry(**args,impact_token=token if changed else ''),impact
    def snapshot(self):
        return {m.__name__:list((m.all_objects if m is PersonalTBRBook else m.objects).order_by('pk').values())
            for m in (PersonalTBRBook,PersonalTBRMatch,PersonalTBRCompletionAward,BookSubmission,ModifierProvenance,AuditEvent)}
    def test_remove_retains_identity_history_and_revokes_only_dependent_credit(self):
        self.prepare();oldbook=BookSubmission.objects.values().get(pk=self.book.pk)
        others=list(BookSubmission.objects.exclude(pk=self.book.pk).values())
        frozen=list(self.award.configured_books.values());source=ModifierProvenance.objects.get(source_type='tbr_completion')
        _,impact=self.change()
        self.assertEqual((impact['before']['tbr_completion_bonus'],impact['after']['tbr_completion_bonus']),(1000,0))
        retired=PersonalTBRBook.all_objects.get(pk=self.entry.pk)
        self.assertTrue(retired.is_retired);self.assertEqual(retired.retired_by,self.host_user)
        self.assertEqual(self.tbr.books.count(),8)
        self.assertEqual(frozen,list(self.award.configured_books.values()))
        source.refresh_from_db();self.assertFalse(source.is_active);self.assertEqual(source.amount,1000)
        self.book.refresh_from_db();self.assertEqual(self.book.status,'approved');self.assertEqual(self.book.approved_pages,100)
        self.assertEqual(others,list(BookSubmission.objects.exclude(pk=self.book.pk).values()))
        for key,value in oldbook.items():
            if key not in {'bonus_pages','final_scored_pages'}:self.assertEqual(getattr(self.book,key),value)
        synchronize_submission(self.book)
        self.assertFalse(PersonalTBRMatch.objects.filter(personal_tbr_book=self.entry,is_qualifying=True).exists())
    def test_revised_list_restores_original_entitlement_and_original_evidence(self):
        self.prepare();oldsource=ModifierProvenance.objects.values().get(source_type='tbr_completion')
        frozen=list(self.award.configured_books.values());fingerprint=self.award.completion_set_fingerprint
        replacement,_=self.change('replace')
        self.assertNotEqual(replacement.pk,self.entry.pk);self.assertEqual(replacement.position,self.entry.position)
        self.assertEqual(replacement.supersedes_id,self.entry.pk)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(tbr_completion_bonus_pages=9000)
        submitted=self.submit_for(replacement);synchronize_submission(submitted)
        self.award.refresh_from_db();self.assertTrue(self.award.is_qualifying)
        self.assertEqual(PersonalTBRCompletionAward.objects.count(),1)
        self.assertEqual(self.award.bonus_amount_snapshot,1000)
        self.assertEqual(self.award.completion_set_fingerprint,fingerprint)
        self.assertEqual(frozen,list(self.award.configured_books.values()))
        self.assertIn(replacement.pk,self.award.current_completion_evidence['entry_ids'])
        self.assertNotIn(self.entry.pk,self.award.current_completion_evidence['entry_ids'])
        self.assertEqual(oldsource,ModifierProvenance.objects.values().get(source_type='tbr_completion'))
        synchronize_personal_tbr_completion_for_reader(month=self.month,participant=self.reader)
        self.assertEqual(AuditEvent.objects.filter(action='completion.restored').count(),1)
    def test_descriptive_edit_preserves_credit_and_original_snapshots_without_preview(self):
        self.prepare();before=list(ModifierProvenance.objects.values());frozen=list(self.award.configured_books.values())
        entry=change_staff_tbr_entry(**self.args('edit'))
        self.assertEqual(entry.title_snapshot,self.entry.title_snapshot)
        self.assertEqual(entry.effective_display_title,'Replacement')
        import json
        receipt=AuditEvent.objects.filter(action='challenge_tbr.staff_updated').latest('pk')
        details=json.loads(receipt.summary)
        self.assertEqual(details['after_display']['pages'],123)
        self.assertEqual(details['requested_change']['values']['title_snapshot'],'Replacement')
        self.assertEqual(before,list(ModifierProvenance.objects.values()))
        self.assertEqual(frozen,list(self.award.configured_books.values()))
        synchronize_submission(self.book)
        self.assertTrue(PersonalTBRMatch.objects.filter(submission=self.book,is_qualifying=True).exists())
    def test_preview_is_read_only_confirmation_is_required_and_failure_rolls_back(self):
        self.prepare();before=self.snapshot();args=self.args()
        impact,token,changed=preview(**args);self.assertTrue(changed);self.assertEqual(before,self.snapshot())
        with self.assertRaises(ValidationError):change_staff_tbr_entry(**args)
        self.assertEqual(before,self.snapshot())
        with patch('core.staff_tbr_entries.reconcile_entry',side_effect=RuntimeError('failure')):
            with self.assertRaises(RuntimeError):change_staff_tbr_entry(**args,impact_token=token)
        self.assertEqual(before,self.snapshot())
    def test_stale_credit_changes_and_actor_tokens_fail_without_partial_updates(self):
        self.prepare();args=self.args();_,token,_=preview(**args)
        BookSubmission.objects.filter(pk=self.book.pk).update(notes='Concurrent correction')
        before=self.snapshot()
        with self.assertRaises(ValidationError):change_staff_tbr_entry(**args,impact_token=token)
        self.assertEqual(before,self.snapshot())
    def test_retired_entry_excluded_from_selection_capacity_and_foreign_keys_still_resolve(self):
        self.prepare();BookSubmission.objects.filter(pk=self.book.pk).update(selected_tbr_book=self.entry)
        self.change()
        self.book.refresh_from_db();self.assertEqual(self.book.selected_tbr_book.pk,self.entry.pk)
        self.assertFalse(PersonalTBRBook.objects.filter(pk=self.entry.pk).exists())
        args=self.args('add',book_id=None);added=change_staff_tbr_entry(**args)
        self.assertEqual(added.position,1);self.assertEqual(self.tbr.books.count(),9)
        from .matching_intent import eligible_entry
        with self.assertRaises(ValidationError):eligible_entry(self.book,'tbr',self.entry.pk)
    def test_duplicate_replacement_rolls_back_retirement(self):
        self.prepare();before=self.snapshot()
        with self.assertRaises(ValidationError):preview(**self.args('replace',values={
            'title_snapshot':self.books[1].title_snapshot,'author_snapshot':self.books[1].author_snapshot}))
        self.assertEqual(before,self.snapshot())
    def test_permission_reader_lock_and_historical_boundaries_unchanged(self):
        self.prepare()
        with self.assertRaises(PermissionDenied):preview(**self.args(actor=self.reader.user))
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed')
        preview(**self.args())
        for status in ('archived',):
            ChallengeMonth.objects.filter(pk=self.month.pk).update(status=status)
            with self.assertRaises(PermissionDenied):preview(**self.args())
        from .personal_tbr import change_reader_tbr_entry,reader_tbr_version
        with self.assertRaises(ValidationError):change_reader_tbr_entry(enrollment=self.enrollment,
            actor=self.reader.user,operation='remove',book_id=self.entry.pk,version=reader_tbr_version(self.tbr))
    def test_ordinary_http_flow_has_single_confirmation_and_list_actions(self):
        self.prepare();self.client.force_login(self.host_user)
        manage=reverse('staff-challenge-tbr',args=[self.group.slug,self.month.pk,self.reader.pk])
        url=reverse('staff-tbr-entry',args=[self.group.slug,self.month.pk,self.reader.pk,self.entry.pk,'remove'])
        self.assertContains(self.client.get(manage),'Remove')
        response=self.client.post(url,{'version':self.args()['version']})
        self.assertContains(response,'Confirm credit change');self.assertTrue(PersonalTBRBook.objects.filter(pk=self.entry.pk).exists())
        response=self.client.post(url,{'version':self.args()['version'],'impact_token':response.context['impact_token']})
        self.assertRedirects(response,manage)
        self.assertTrue(PersonalTBRBook.all_objects.get(pk=self.entry.pk).is_retired)

    def test_pending_selection_and_request_references_are_retained_without_new_credit(self):
        self.tbr,self.books=self.locked_tbr(2);self.entry=self.books[0];self.enrollment=self.tbr.enrollment
        from .matching_intent import entry_evidence
        evidence=entry_evidence(self.entry)
        self.book=BookSubmission.objects.create(month=self.month,participant=self.reader,title='Pending',author='Author',
            submitted_pages=100,completed_on=self.month.starts_on,selected_tbr_book=self.entry,
            reader_intent={'tbr':evidence})
        replacement,impact=self.change('replace')
        self.book.refresh_from_db();self.assertEqual(self.book.selected_tbr_book_id,self.entry.pk)
        self.assertEqual(self.book.status,'pending');self.assertEqual(self.book.reader_intent,{'tbr':evidence})
        self.assertFalse(PersonalTBRMatch.objects.filter(is_qualifying=True).exists())
        self.assertEqual(impact['before']['reader_total_pages'],impact['after']['reader_total_pages'])
        self.assertTrue(PersonalTBRBook.all_objects.get(pk=self.entry.pk).is_retired)
    def test_retired_pending_match_cannot_be_approved_and_no_longer_is_suggested(self):
        self.tbr,self.books=self.locked_tbr(2);self.entry=self.books[0];self.enrollment=self.tbr.enrollment
        self.book=BookSubmission.objects.create(month=self.month,participant=self.reader,title=self.entry.title_snapshot,
            author=self.entry.author_snapshot,submitted_pages=100,completed_on=self.month.starts_on)
        synchronize_submission(self.book)
        # Keep a real pending suggestion; approving a retired target must fail even through the old client.
        match=PersonalTBRMatch.objects.filter(submission=self.book).first()
        if match is None:
            from .personal_tbr_matching import _pending_candidate
            match=_pending_candidate(self.entry,self.book,'Pending selection')
        self.change()
        from .matching_resolution import confirm_suggestion
        with self.assertRaises(ValidationError):confirm_suggestion(match=match,actor=self.host_user,decision='confirmed')
        from .reader_submissions import available_books
        self.assertNotIn(self.entry.pk,[b.pk for b in available_books(self.book,'tbr')])
    def test_same_identity_can_replace_retired_entry_without_changing_unrelated_positions(self):
        self.prepare();others=list(PersonalTBRBook.objects.exclude(pk=self.entry.pk).values())
        replacement,_=self.change('replace',values={'title_snapshot':self.entry.title_snapshot,'author_snapshot':self.entry.author_snapshot})
        self.assertNotEqual(replacement.pk,self.entry.pk)
        self.assertEqual(others,list(PersonalTBRBook.objects.exclude(pk=replacement.pk).values()))
    def test_platform_and_actor_bound_confirmation(self):
        self.prepare();from django.contrib.auth import get_user_model
        admin=get_user_model().objects.create_user('g4-root',is_superuser=True)
        args=self.args();_,token,_=preview(**args)
        with self.assertRaises(ValidationError):change_staff_tbr_entry(**self.args(actor=admin),impact_token=token)
        changed,impact=self.change('replace',actor=admin)
        self.assertEqual(PersonalTBRBook.all_objects.get(pk=self.entry.pk).retired_by,admin)
    def test_repeated_removal_does_not_duplicate_credit_or_history(self):
        self.prepare();args=self.args();_,token,_=preview(**args)
        change_staff_tbr_entry(**args,impact_token=token);before=self.snapshot()
        with self.assertRaises(ValidationError):change_staff_tbr_entry(**args,impact_token=token)
        self.assertEqual(before,self.snapshot());self.assertEqual(AuditEvent.objects.filter(action='completion.revoked').count(),1)
    def test_restricted_host_remains_scoped_to_existing_team(self):
        self.prepare()
        from .models import Team,TeamAssignment,MonthEnrollment,ChallengeStaffAssignment
        self.host.role='member';self.host.save()
        team=Team.objects.create(month=self.month,name='Other')
        MonthEnrollment.objects.get_or_create(month=self.month,participant=self.host)
        TeamAssignment.objects.create(month=self.month,participant=self.host,team=team)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(host_review_access='restricted')
        with self.assertRaises(PermissionDenied):preview(**self.args())

    def test_request_only_entry_history_is_retained(self):
        self.tbr,self.books=self.locked_tbr(2);self.entry=self.books[0];self.enrollment=self.tbr.enrollment
        book=self.submit_for(self.books[1])
        request=ReaderCorrectionRequest.objects.create(submission=book,requested_by=self.reader.user,
            domain='tbr',proposed={'operation':'add','target_id':self.entry.pk},
            original={'qualification':'None'},baseline='0'*64)
        original=ReaderCorrectionRequest.objects.values().get(pk=request.pk)
        self.change('replace')
        self.assertTrue(PersonalTBRBook.all_objects.get(pk=self.entry.pk).is_retired)
        self.assertEqual(original,ReaderCorrectionRequest.objects.values().get(pk=request.pk))
    def test_supersession_chain_survives_removing_unused_replacement(self):
        self.prepare();replacement,_=self.change('replace');old=self.entry;self.entry=replacement
        self.change('remove')
        self.assertEqual(PersonalTBRBook.all_objects.get(pk=replacement.pk).supersedes_id,old.pk)
        self.assertTrue(PersonalTBRBook.all_objects.get(pk=replacement.pk).is_retired)
    def test_current_entry_uniqueness_and_retired_base_lookup(self):
        self.prepare();replacement,_=self.change('replace')
        self.assertEqual(PersonalTBRBook._base_manager.get(pk=self.entry.pk).pk,self.entry.pk)
        with self.assertRaises(IntegrityError),transaction.atomic():
            PersonalTBRBook.objects.bulk_create([PersonalTBRBook(personal_tbr=self.tbr,position=replacement.position,
                title_snapshot='Duplicate slot',author_snapshot='Writer',normalized_title='duplicate slot',normalized_author='writer')])

class RetentionMigrationTests(TransactionTestCase):
    def test_existing_entries_and_award_rows_survive_migration(self):
        executor=MigrationExecutor(connection)
        try:
            executor.migrate([('core','0091_reader_correction_requests')])
            old=executor.loader.project_state([('core','0091_reader_correction_requests')]).apps
            # Migration is structural; copy a minimal legacy list without application services.
            User=old.get_model('auth','User');u=User.objects.create(username='g4-migration')
            Group=old.get_model('core','ReadingGroup');g=Group.objects.create(name='Migration',slug='g4-migration')
            member=old.get_model('core','Membership').objects.create(group_id=g.pk,user_id=u.pk,display_name='Reader')
            month=old.get_model('core','ChallengeMonth').objects.create(group_id=g.pk,name='Migration')
            enrollment=old.get_model('core','MonthEnrollment').objects.create(month_id=month.pk,participant_id=member.pk)
            tbr=old.get_model('core','PersonalTBR').objects.create(enrollment_id=enrollment.pk)
            entry=old.get_model('core','PersonalTBRBook').objects.create(personal_tbr_id=tbr.pk,position=1,
                title_snapshot='Original',author_snapshot='Author',normalized_title='original',normalized_author='author')
            award=old.get_model('core','PersonalTBRCompletionAward').objects.create(personal_tbr_id=tbr.pk,
                month_id=month.pk,participant_id=member.pk,completion_set_fingerprint='a'*64,
                bonus_amount_snapshot=321,qualified_at=timezone.now(),last_qualified_at=timezone.now(),
                effective_date=timezone.now().date())
            old_award=old.get_model('core','PersonalTBRCompletionAward').objects.values().get(pk=award.pk)
            executor=MigrationExecutor(connection);executor.migrate([('core','0092_tbr_entry_retention')])
            current=PersonalTBRBook.objects.get(pk=entry.pk)
            self.assertFalse(current.is_retired);self.assertIsNone(current.supersedes_id)
            self.assertEqual(current.title_snapshot,'Original')
            current_award=PersonalTBRCompletionAward.objects.values().get(pk=award.pk)
            self.assertEqual(current_award.pop('current_completion_evidence'),{})
            self.assertEqual(current_award,old_award)
        finally:
            executor=MigrationExecutor(connection);executor.migrate(executor.loader.graph.leaf_nodes())
