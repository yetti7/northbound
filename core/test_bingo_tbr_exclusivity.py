"""G6A: current eligibility, unchanged earned credit and evidence-based restoration."""
from datetime import date
from unittest.mock import patch
from django.core.exceptions import ValidationError, PermissionDenied
from django.test import TransactionTestCase, override_settings
from django.urls import reverse
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from . import test_prompt_scoring as fixture
from .models import (ChallengeMonth, PersonalTBRMatch, PersonalTBRBook, ModifierProvenance,
    PromptClaim, PromptCompletion, AuditEvent, BookSubmission, ReaderCorrectionRequest)
from .bingo_tbr import tbr_allowed, bingo_allowed, tbr_evidence, EVIDENCE
from .personal_tbr_matching import synchronize_submission
from .administrative_matching import preview_credit, apply_credit
from .submission_corrections import correction_version, preview_correction, apply_previewed_correction
from .forms import ChallengeTbrSettingsForm

@override_settings(NORTHBOUND_PROMPT_RESERVATIONS_READY=True, NORTHBOUND_HARDCOVER_WRITEBACK_ENABLED=False)
class BingoTbrPolicyTests(TransactionTestCase):
    setUp=fixture.PromptScoringTests.setUp
    setUp_fixture=fixture.PromptScoringTests.setUp_fixture
    token=fixture.PromptScoringTests.token
    prompt=fixture.PromptScoringTests.prompt
    settings=fixture.PromptScoringTests.settings
    pending=fixture.PromptScoringTests.pending
    reserve=fixture.PromptScoringTests.reserve
    payload=fixture.PromptScoringTests.payload
    hardcover=fixture.PromptScoringTests.hardcover
    tbr=fixture.PromptScoringTests.tbr
    review=fixture.PromptScoringTests.review
    correct=fixture.PromptScoringTests.correct

    def mode(self, exclusive):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(bingo_tbr_exclusive=exclusive)
        self.month.refresh_from_db();self.book.refresh_from_db()
    def matched(self, rate=25):
        self.entry=self.tbr()
        ChallengeMonth.objects.filter(pk=self.month.pk).update(tbr_book_bonus_pages=rate)
        self.book.title='Target';self.book.save();self.book.refresh_from_db()
        synchronize_submission(self.book)
        return PersonalTBRMatch.objects.get(submission=self.book,is_qualifying=True)
    def dual(self, rate=25):
        self.mode(False);match=self.matched(rate)
        self.reserve(bingo=self.bingo[0].pk);self.review(bingo='qualified')
        return match
    def credit(self, operation, entry=None):
        values=dict(domain='tbr',operation=operation,entry_id=(entry or self.entry).pk,reason='')
        before=self.snapshot();_,token=preview_credit(submission=self.book,actor=self.actor,**values)
        self.assertEqual(before,self.snapshot())
        return apply_credit(submission=self.book,actor=self.actor,token=token,**values)
    def snapshot(self):
        return {m.__name__:list(m.objects.order_by('pk').values()) for m in
            (BookSubmission,PersonalTBRMatch,PromptClaim,ModifierProvenance,PromptCompletion,AuditEvent)}
    def config_url(self):return reverse('challenge-signup-settings',args=[self.group.slug,self.month.pk])
    def config_data(self, exclusive):
        return {'action':'save_tbr_settings','tbr-tbr_enabled':'on','tbr-tbr_book_bonus_pages':25,
                'tbr-tbr_completion_bonus_pages':0,'tbr-bingo_tbr_exclusive':str(exclusive)}

    def test_exclusive_default_blocks_new_bingo_after_tbr(self):
        self.assertTrue(self.month.bingo_tbr_exclusive);self.matched()
        with self.assertRaises(ValidationError):self.reserve(bingo=self.bingo[0].pk)
        self.assertFalse(PromptClaim.objects.exists())
    def test_exclusive_blocks_new_tbr_after_bingo(self):
        self.entry=self.tbr();self.reserve(bingo=self.bingo[0].pk)
        self.assertFalse(tbr_allowed(self.book,entry_id=self.entry.pk))
        with self.assertRaises(ValidationError):self.credit('assign')
        self.assertFalse(PersonalTBRMatch.objects.filter(is_qualifying=True).exists())
    def test_nonexclusive_independent_review_and_no_duplicate_credit(self):
        self.mode(False);match=self.matched();self.reserve(bingo=self.bingo[0].pk)
        self.assertEqual(PromptClaim.objects.get().state,'reserved');self.assertTrue(match.is_qualifying)
        self.review(bingo='qualified');self.book.refresh_from_db()
        self.assertEqual(self.book.final_scored_pages,418)
        count=ModifierProvenance.objects.count();self.review(bingo='qualified');synchronize_submission(self.book)
        self.assertEqual(ModifierProvenance.objects.count(),count)
        self.assertEqual(PersonalTBRMatch.objects.filter(is_qualifying=True).count(),1)
    def test_nonexclusive_reader_can_submit_both_pending(self):
        self.mode(False);entry=self.tbr()
        from .matching_intent import selection_token
        response=self.client.post(self.url,self.payload(bingo_prompt=self.bingo[0].pk,
            selected_tbr=entry.pk,tbr_token=selection_token(entry,self.reader.user)))
        self.assertEqual(response.status_code,302)
        book=BookSubmission.objects.latest('pk');self.assertEqual(book.status,'pending')
        self.assertEqual(book.selected_tbr_book_id,entry.pk);self.assertEqual(book.prompt_claims.get().state,'reserved')
        self.assertFalse(ModifierProvenance.objects.filter(submission=book).exists())
    def test_default_reader_dual_submission_rejected(self):
        entry=self.tbr()
        from .matching_intent import selection_token
        response=self.client.post(self.url,self.payload(bingo_prompt=self.bingo[0].pk,
            selected_tbr=entry.pk,tbr_token=selection_token(entry,self.reader.user)))
        self.assertEqual(response.status_code,200);self.assertEqual(BookSubmission.objects.count(),1)
    def test_switch_preserves_earned_dual_and_revalidation(self):
        match=self.dual();before=self.snapshot();self.mode(True)
        self.assertEqual(before,self.snapshot());match.save();synchronize_submission(self.book)
        match.refresh_from_db();self.assertTrue(match.is_qualifying)
        self.assertEqual(PromptClaim.objects.get().state,'qualified')
        self.assertTrue(tbr_allowed(self.book,match=match));self.assertTrue(bingo_allowed(self.book))
        self.assertEqual(list(ModifierProvenance.objects.values()),before['ModifierProvenance'])
    def test_existing_dual_tbr_restore_preserves_original_rate_and_actor(self):
        self.dual();source=ModifierProvenance.objects.get(source_type='tbr_book');old=(source.amount,source.applied_by_id,source.effective_date)
        self.mode(True);self.credit('reverse')
        ChallengeMonth.objects.filter(pk=self.month.pk).update(tbr_book_bonus_pages=999)
        self.credit('restore');source.refresh_from_db()
        self.assertTrue(source.is_active);self.assertEqual((source.amount,source.applied_by_id,source.effective_date),old)
        self.assertEqual(ModifierProvenance.objects.filter(source_type='tbr_book').count(),1)
    def test_existing_dual_bingo_restore_preserves_original_rate(self):
        self.dual();self.mode(True)
        self.correct(prompt_decisions={'bingo':'rejected'})
        self.bingo[0].points=999;self.bingo[0].save()
        self.correct(prompt_decisions={'bingo':'qualified'})
        claim=PromptClaim.objects.get();self.assertEqual(claim.earning_evidence['amount'],25)
        self.assertEqual(ModifierProvenance.objects.get(source_type='bingo_prompt').amount,25)
    def test_new_prompt_cannot_borrow_earned_bingo_evidence(self):
        self.dual();self.mode(True);before=self.snapshot()
        with self.assertRaises(ValidationError):self.correct(bingo_prompt_id=self.bingo[1].pk)
        self.assertEqual(before,self.snapshot())
    def test_new_tbr_entry_cannot_borrow_earned_match_evidence(self):
        match=self.dual();self.mode(True)
        other=PersonalTBRBook.objects.get(personal_tbr=self.entry.personal_tbr,position=2)
        self.assertFalse(tbr_allowed(self.book,entry_id=other.pk))
        match.personal_tbr_book=other
        with self.assertRaises(ValidationError):match.save()
        before=self.snapshot()
        with self.assertRaises(ValidationError):self.credit('assign',other)
        self.assertEqual(before,self.snapshot())
    def test_zero_point_tbr_has_durable_evidence_and_restores_zero(self):
        match=self.dual(rate=0);self.assertEqual(tbr_evidence(match)['amount'],0)
        self.mode(True);self.credit('reverse')
        ChallengeMonth.objects.filter(pk=self.month.pk).update(tbr_book_bonus_pages=999)
        self.credit('restore')
        self.assertFalse(ModifierProvenance.objects.filter(source_type='tbr_book').exists())
        self.assertEqual(AuditEvent.objects.filter(action=EVIDENCE).count(),1)
    def test_pending_bingo_stays_pending_but_current_policy_blocks_earning(self):
        self.mode(False);self.matched();self.reserve(bingo=self.bingo[0].pk)
        before=self.snapshot();self.mode(True);self.assertEqual(before,self.snapshot())
        with self.assertRaises(ValidationError):self.review(bingo='qualified')
        self.assertEqual(before,self.snapshot());self.assertEqual(PromptClaim.objects.get().state,'reserved')
    def test_pending_tbr_cannot_earn_with_bingo_after_switch(self):
        self.mode(False);self.entry=self.tbr();self.reserve(bingo=self.bingo[0].pk)
        self.mode(True);before=self.snapshot()
        with self.assertRaises(ValidationError):self.credit('assign')
        self.assertEqual(before,self.snapshot())
    def test_mode_change_invalidates_correction_preview(self):
        version=correction_version(self.book,self.actor);changes={'page_count':400}
        result=preview_correction(submission=self.book,actor=self.actor,version=version,changes=changes)
        self.mode(False);before=self.snapshot()
        with self.assertRaises(ValidationError):apply_previewed_correction(submission=self.book,actor=self.actor,
            version=version,changes=changes,preview_token=result['token'],confirm_approved=True)
        self.assertEqual(before,self.snapshot())
    def test_settings_only_save_never_runs_scoring_or_changes_business_records(self):
        self.dual();before=self.snapshot();self.client.force_login(self.actor)
        with patch('core.personal_tbr_rewards.synchronize_personal_tbr_book_rewards_for_challenge') as rewards,patch('core.personal_tbr_completion.synchronize_personal_tbr_completions_for_challenge') as awards:
            response=self.client.post(self.config_url(),self.config_data(True))
            self.assertEqual(response.status_code,302);rewards.assert_not_called();awards.assert_not_called()
        self.month.refresh_from_db();self.assertTrue(self.month.bingo_tbr_exclusive)
        after=self.snapshot()
        for key in before:
            if key!='AuditEvent':self.assertEqual(before[key],after[key])
        self.assertEqual(len(after['AuditEvent']),len(before['AuditEvent'])+1)
    def test_legacy_config_post_preserves_nonexclusive_and_invalid_choice_rejected(self):
        self.mode(False);data=self.config_data(False);data.pop('tbr-bingo_tbr_exclusive')
        form=ChallengeTbrSettingsForm(data,instance=self.month,prefix='tbr')
        self.assertTrue(form.is_valid(),form.errors);self.assertFalse(form.save().bingo_tbr_exclusive)
        form=ChallengeTbrSettingsForm(self.config_data('invalid'),instance=self.month,prefix='tbr')
        self.assertFalse(form.is_valid())
    def test_historical_config_not_writable_and_reader_cannot_configure(self):
        self.client.force_login(self.reader.user)
        self.assertEqual(self.client.post(self.config_url(),self.config_data(False)).status_code,403)
        self.client.force_login(self.actor)
        for status in ('completed','archived'):
            ChallengeMonth.objects.filter(pk=self.month.pk).update(status=status)
            self.client.post(self.config_url(),self.config_data(False))
            self.month.refresh_from_db();self.assertTrue(self.month.bingo_tbr_exclusive)
    def test_completed_restore_uses_same_evidence_without_new_historical_rates(self):
        self.dual();self.mode(True)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed',tbr_book_bonus_pages=999)
        self.credit('reverse');self.credit('restore')
        self.assertEqual(ModifierProvenance.objects.get(source_type='tbr_book').amount,25)

    def test_nonexclusive_reader_bingo_request_approved_independently(self):
        self.mode(False);self.matched()
        from . import reader_corrections as requests,reader_submissions as reader
        item=requests.create(submission=self.book,actor=self.reader.user,domain='bingo',data={
            'version':reader.version(reader.load(self.book.pk),self.reader.user),'operation':'add','target':self.bingo[0].pk})
        options={'note':'','approved_pages':None}
        before=self.snapshot();_,token=requests.preview(item=item,actor=self.actor,options=options)
        self.assertEqual(before,self.snapshot())
        requests.decide(item=item,actor=self.actor,decision='approve',token=token,options=options,identity=requests.review_identity(item,self.actor))
        self.assertTrue(PersonalTBRMatch.objects.get(submission=self.book).is_qualifying)
        self.assertEqual(PromptClaim.objects.get().state,'qualified')
    def test_pending_reader_request_rechecked_under_current_setting(self):
        self.mode(False);self.matched()
        from . import reader_corrections as requests,reader_submissions as reader
        item=requests.create(submission=self.book,actor=self.reader.user,domain='bingo',data={
            'version':reader.version(reader.load(self.book.pk),self.reader.user),'operation':'add','target':self.bingo[0].pk})
        options={'note':'','approved_pages':None};_,token=requests.preview(item=item,actor=self.actor,options=options)
        self.mode(True);before=self.snapshot()
        with self.assertRaises(ValidationError):requests.decide(item=item,actor=self.actor,decision='approve',token=token,options=options,identity=requests.review_identity(item,self.actor))
        item.refresh_from_db();self.assertEqual(item.status,'pending');self.assertEqual(before,self.snapshot())
    def test_mode_change_invalidates_audit_signature(self):
        from .submission_review_matching import review_state,validate_review_version,SALT
        from django.core import signing
        token=signing.dumps({'actor':self.actor.pk,'submission':self.book.pk,'state':review_state(self.book)},salt=SALT)
        self.mode(False)
        with self.assertRaises(ValidationError):validate_review_version(self.book,self.actor,token)
    def test_archived_restore_requires_platform_authority_and_keeps_rates(self):
        self.dual();self.mode(True)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='archived',tbr_book_bonus_pages=999)
        with self.assertRaises((PermissionDenied,ValidationError)):self.credit('reverse')
        self.actor=self.users['root'];self.credit('reverse');self.credit('restore')
        self.assertEqual(ModifierProvenance.objects.get(source_type='tbr_book').amount,25)
    def test_nonexclusive_keeps_duplicate_prompt_and_entry_guards(self):
        self.dual();other=self.pending();other.status='approved';other.approved_pages=368;other.save()
        with self.assertRaises(ValidationError):self.reserve(other,bingo=self.bingo[0].pk)
        with self.assertRaises(ValidationError):preview_credit(submission=other,actor=self.actor,
            domain='tbr',operation='assign',entry_id=self.entry.pk,reason='')
        self.assertEqual(PersonalTBRMatch.objects.filter(is_qualifying=True).count(),1)
    def test_bingo_completion_revoke_restore_keeps_original_award(self):
        self.dual()
        from .models import PromptCategory
        PromptCategory.objects.filter(kind='bingo').update(completion_bonus=100)
        books=[]
        for prompt in self.bingo[1:]:
            book=self.pending();book.status='approved';book.approved_pages=368;book.save()
            self.reserve(book,bingo=prompt.pk);self.review(book,bingo='qualified');books.append(book)
        award=PromptCompletion.objects.get();evidence=award.evidence
        self.mode(True);before=self.snapshot();self.assertTrue(award.is_active)
        self.correct(prompt_decisions={'bingo':'rejected'})
        award.refresh_from_db();self.assertFalse(award.is_active)
        PromptCategory.objects.filter(kind='bingo').update(completion_bonus=900)
        self.correct(prompt_decisions={'bingo':'qualified'})
        award.refresh_from_db();self.assertTrue(award.is_active)
        self.assertEqual(award.bonus_amount_snapshot,100);self.assertEqual(award.evidence,evidence)
        self.assertEqual(PromptCompletion.objects.count(),1)
    def test_tbr_completion_revoke_restore_keeps_original_entitlement(self):
        self.dual()
        from .models import PersonalTBRCompletionAward
        ChallengeMonth.objects.filter(pk=self.month.pk).update(tbr_completion_bonus_pages=100)
        for entry in self.entry.personal_tbr.books.exclude(pk=self.entry.pk):
            book=self.pending();book.title=entry.title_snapshot;book.status='approved';book.approved_pages=368;book.save()
            synchronize_submission(book)
        award=PersonalTBRCompletionAward.objects.get();evidence=award.current_completion_evidence
        self.mode(True);self.credit('reverse');award.refresh_from_db();self.assertFalse(award.is_qualifying)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(tbr_completion_bonus_pages=900)
        self.credit('restore');award.refresh_from_db();self.assertTrue(award.is_qualifying)
        self.assertEqual(award.bonus_amount_snapshot,100);self.assertEqual(award.current_completion_evidence,evidence)
        self.assertEqual(PersonalTBRCompletionAward.objects.count(),1)
    def test_restricted_host_cannot_change_challenge_wide_setting(self):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(host_review_access='restricted')
        self.client.force_login(self.users['participating'])
        self.assertEqual(self.client.post(self.config_url(),self.config_data(False)).status_code,403)
        self.month.refresh_from_db();self.assertTrue(self.month.bingo_tbr_exclusive)

    def test_departed_reader_receipt_waits_for_captured_late_rate(self):
        self.mode(False);self.entry=self.tbr()
        from .models import MonthEnrollment
        MonthEnrollment.objects.filter(month=self.month,participant=self.reader).update(is_active=False)
        from .personal_tbr_matching import _confirm_candidate
        match=_confirm_candidate(self.entry,self.book,method='normalized_title_author',evidence_summary='Late test')
        self.assertIsNone(tbr_evidence(match))
        match.decision_evidence={'late_approval_bonus_pages':17};match.save(update_fields=['decision_evidence'])
        self.assertEqual(tbr_evidence(match)['amount'],17)

    def test_unified_pending_review_can_award_bingo_and_tbr_atomically(self):
        self.mode(False);self.entry=self.tbr()
        self.book.status='pending';self.book.approved_pages=None;self.book.title='Target';self.book.save()
        self.reserve(bingo=self.bingo[0].pk)
        from copy import copy
        from django.utils import timezone
        from .submission_review_matching import apply_unified_review,review_token
        current=BookSubmission.objects.get(pk=self.book.pk);proposed=copy(current)
        proposed.status='approved';proposed.approved_pages=368
        apply_unified_review(proposed,[],self.actor,timezone.now(),version=review_token(current,self.actor),
            confirmations=[],prompt_decisions={'bingo':'qualified'})
        self.book.refresh_from_db();self.assertEqual(self.book.final_scored_pages,418)
        self.assertTrue(PersonalTBRMatch.objects.get(submission=self.book).is_qualifying)
        self.assertEqual(PromptClaim.objects.get().state,'qualified')
    def test_reader_tbr_request_after_bingo_uses_current_mode(self):
        self.mode(False);self.entry=self.tbr();self.reserve(bingo=self.bingo[0].pk);self.review(bingo='qualified')
        from . import reader_corrections as requests,reader_submissions as reader
        item=requests.create(submission=self.book,actor=self.reader.user,domain='tbr',data={
            'version':reader.version(reader.load(self.book.pk),self.reader.user),'operation':'add','target':self.entry.pk})
        options={'note':'','approved_pages':None};_,token=requests.preview(item=item,actor=self.actor,options=options)
        requests.decide(item=item,actor=self.actor,decision='approve',token=token,options=options,identity=requests.review_identity(item,self.actor))
        self.assertTrue(PersonalTBRMatch.objects.get(submission=self.book).is_qualifying)
        self.assertEqual(PromptClaim.objects.get().state,'qualified')

class BingoTbrMigrationTests(TransactionTestCase):
    def test_additive_default_true_preserves_existing_rows(self):
        old=[('core','0092_tbr_entry_retention')];new=[('core','0093_bingo_tbr_exclusivity')]
        executor=MigrationExecutor(connection)
        try:
            executor.migrate(old);apps=executor.loader.project_state(old).apps
            group=apps.get_model('core','ReadingGroup').objects.create(name='Migration',slug='mode-migration')
            Month=apps.get_model('core','ChallengeMonth')
            month=Month.objects.create(group=group,name='Old',status='completed',starts_on=date(2026,1,1),ends_on=date(2026,1,31))
            before=Month.objects.values().get(pk=month.pk);tables=set(connection.introspection.table_names())
            executor=MigrationExecutor(connection);executor.migrate(new);apps=executor.loader.project_state(new).apps
            Month=apps.get_model('core','ChallengeMonth');after=Month.objects.values().get(pk=month.pk)
            self.assertTrue(after.pop('bingo_tbr_exclusive'));self.assertEqual(before,after)
            self.assertEqual(tables,set(connection.introspection.table_names()))
            new_month=Month.objects.create(group_id=group.pk,name='New',starts_on=date(2027,1,1),ends_on=date(2027,1,31))
            self.assertTrue(new_month.bingo_tbr_exclusive)
        finally:
            executor=MigrationExecutor(connection);executor.migrate(executor.loader.graph.leaf_nodes())
