"""Focused G3B requests: durable proposals, existing domain services and queue integration."""
from datetime import date
from unittest.mock import patch
from django.test import TransactionTestCase
from django.core.exceptions import ValidationError,PermissionDenied
from django.db import IntegrityError,transaction
from django.urls import reverse
from . import test_staff_qualification_corrections as fixture
from . import reader_corrections as service
from . import reader_submissions as reader
from .models import (ReaderCorrectionRequest,BookSubmission,ThemeClaim,MonthTheme,ImmersiveRequest,
    AuditEvent,PersonalTBRBook,PersonalTBRMatch,BotmBook,BotmMatch,ModifierProvenance,
    PersonalTBRCompletionAward,BotmCompletionAward,DiscordEventDelivery,ChallengeMonth,MonthEnrollment)

class ReaderCorrectionTests(TransactionTestCase):
    setUp=fixture.StaffQualificationCorrectionTests.setUp
    admin=fixture.StaffQualificationCorrectionTests.admin
    submission=fixture.StaffQualificationCorrectionTests.submission
    def prepare(self):
        self.actor=self.admin();self.item=self.submission();return self.item
    def request(self,domain='pages',**values):
        return service.create(submission=self.item,actor=self.reader.user,domain=domain,data={
            'version':reader.version(reader.load(self.item.pk),self.reader.user),**values})
    def options(self,item,**values):return {'note':'','approved_pages':service.suggested_pages(item) if item.domain=='pages' else None,**values}
    def approve(self,item,**values):
        options=self.options(item,**values)
        impact,token=service.preview(item=item,actor=self.actor,options=options)
        service.decide(item=item,actor=self.actor,decision='approve',token=token,options=options,identity=service.review_identity(item,self.actor))
        return impact
    def protected(self):
        return {m.__name__:list(m.objects.order_by('pk').values()) for m in (BookSubmission,ThemeClaim,PersonalTBRMatch,BotmMatch,ImmersiveRequest,ModifierProvenance,PersonalTBRCompletionAward,BotmCompletionAward,DiscordEventDelivery)}
    def test_request_and_preview_do_not_change_existing_credit(self):
        self.prepare();before=self.protected()
        item=self.request(value=400)
        self.assertEqual(before,self.protected())
        self.assertEqual(item.requested_by_id,self.reader.user_id)
        service.preview(item=item,actor=self.actor,options=self.options(item))
        self.assertEqual(before,self.protected())
        self.assertEqual(ReaderCorrectionRequest.objects.get().status,'pending')
    def test_matching_page_values_suggest_requested_approved_pages(self):
        self.prepare();item=self.request(value=400)
        self.assertEqual(service.suggested_pages(item),400)
        self.approve(item);self.item.refresh_from_db()
        self.assertEqual((self.item.submitted_pages,self.item.approved_pages,self.item.status),(400,400,'approved'))
        item.refresh_from_db();self.assertEqual(item.status,'approved');self.assertEqual(item.reviewed_by_id,self.actor.pk)
        self.assertEqual(item.proposed,{'value':400});self.assertEqual(len(item.decision_history),2)
    def test_different_page_values_keep_approved_pages_by_default(self):
        self.prepare();BookSubmission.objects.filter(pk=self.item.pk).update(submitted_pages=320)
        self.item.refresh_from_db();item=self.request(value=400)
        self.assertEqual(service.suggested_pages(item),350)
        self.approve(item);self.item.refresh_from_db()
        self.assertEqual((self.item.submitted_pages,self.item.approved_pages),(400,350))
    def test_staff_explicitly_adjusts_approved_pages_in_one_approval(self):
        self.prepare();item=self.request(value=400)
        self.approve(item,approved_pages=375);self.item.refresh_from_db()
        self.assertEqual((self.item.submitted_pages,self.item.approved_pages),(400,375))
    def test_rejection_preserves_credit_and_allows_new_request(self):
        self.prepare();item=self.request(value=400);before=self.protected()
        service.decide(item=item,actor=self.actor,decision='reject',token='',options=self.options(item),identity=service.review_identity(item,self.actor))
        self.assertEqual(before,self.protected())
        new=self.request(value=410);self.assertNotEqual(new.pk,item.pk)
        item.refresh_from_db();self.assertEqual(item.status,'rejected')
    def test_duplicate_pending_and_database_constraint_prevent_conflicts(self):
        self.prepare();item=self.request(value=400)
        with self.assertRaises(ValidationError):self.request(value=410)
        with self.assertRaises((IntegrityError,ValidationError)),transaction.atomic():
            ReaderCorrectionRequest.objects.create(submission=self.item,requested_by=self.reader.user,domain='pages',proposed={'value':410},original=item.original,baseline=item.baseline)
        self.assertEqual(ReaderCorrectionRequest.objects.count(),1)
    def test_withdraw_preserves_history_and_allows_replacement(self):
        self.prepare();item=self.request(value=400);before=self.protected()
        service.withdraw(item=item,actor=self.reader.user)
        item.refresh_from_db();self.assertEqual(item.status,'withdrawn');self.assertEqual(item.reviewed_by_id,self.reader.user_id)
        self.request(value=410);self.assertEqual(before,self.protected())
    def test_stale_book_and_changed_options_cannot_be_approved(self):
        self.prepare();item=self.request(value=400);options=self.options(item)
        _,token=service.preview(item=item,actor=self.actor,options=options);identity=service.review_identity(item,self.actor)
        before=self.protected()
        with self.assertRaises(ValidationError):service.decide(item=item,actor=self.actor,decision='approve',token=token,options={**options,'approved_pages':450},identity=identity)
        self.assertEqual(before,self.protected())
        BookSubmission.objects.filter(pk=self.item.pk).update(review_notes='Staff changed the book')
        with self.assertRaises(ValidationError):service.decide(item=item,actor=self.actor,decision='approve',token=token,options=options,identity=identity)
        item.refresh_from_db();self.assertEqual(item.status,'pending')
    def test_duplicate_approval_has_no_duplicate_credit(self):
        self.prepare();item=self.request(value=400);self.approve(item);before=self.protected()
        with self.assertRaises(ValidationError):self.approve(item)
        self.assertEqual(before,self.protected())
    def test_other_reader_cannot_create_withdraw_or_approve(self):
        from django.contrib.auth import get_user_model
        self.prepare();other=get_user_model().objects.create_user('another-reader')
        with self.assertRaises(PermissionDenied):service.create(submission=self.item,actor=other,domain='pages',data={'value':400})
        item=self.request(value=400)
        with self.assertRaises(PermissionDenied):service.withdraw(item=item,actor=other)
        with self.assertRaises(PermissionDenied):service.preview(item=item,actor=other,options=self.options(item))
    def test_date_request_preserves_credit_until_approved(self):
        self.prepare();item=self.request('date',value='2026-11-04');self.item.refresh_from_db()
        self.assertEqual(self.item.completed_on,date(2026,11,3))
        self.approve(item);self.item.refresh_from_db();self.assertEqual(self.item.completed_on,date(2026,11,4))
    def test_pages_request_does_not_approve_unrelated_pending_theme(self):
        self.prepare();theme=MonthTheme.objects.create(month=self.month,name='Pending',starts_on=self.month.starts_on,ends_on=self.month.ends_on)
        claim=ThemeClaim.objects.create(submission=self.item,theme=theme,status='pending')
        item=self.request(value=400);self.approve(item)
        claim.refresh_from_db();self.assertEqual(claim.status,'pending');self.assertIsNone(claim.reviewed_by_id)
    def test_theme_request_approves_only_requested_pending_claim(self):
        self.prepare();themes=[MonthTheme.objects.create(month=self.month,name='Theme '+str(i),starts_on=self.month.starts_on,ends_on=self.month.ends_on,bonus_percentage=10) for i in range(2)]
        claims=[ThemeClaim.objects.create(submission=self.item,theme=t,status='pending') for t in themes]
        item=self.request('theme',operation='add',target=themes[0].pk)
        self.approve(item)
        claims[0].refresh_from_db();claims[1].refresh_from_db()
        self.assertEqual((claims[0].status,claims[1].status),('approved','pending'))
        self.assertEqual(claims[0].reviewed_by_id,self.actor.pk);self.assertIsNone(claims[1].reviewed_by_id)
    def test_missed_immersive_request_uses_existing_services(self):
        self.prepare();ChallengeMonth.objects.filter(pk=self.month.pk).update(immersive_enabled=True,immersive_bonus_percent=20)
        self.item.refresh_from_db();item=self.request('immersive',operation='add')
        self.assertFalse(self.item.immersive_requests.exists());self.approve(item)
        award=ImmersiveRequest.objects.get(submission=self.item)
        self.assertEqual((award.status,award.captured_percent,award.requester_id),('approved',20,self.actor.pk))
        self.assertEqual(item.requested_by_id,self.reader.user_id)
    def test_reassignment_keeps_current_credit_until_approval(self):
        self.prepare();old=PersonalTBRMatch.objects.get(submission=self.item,is_qualifying=True)
        target=PersonalTBRBook.objects.get(personal_tbr=self.tbr,position=2)
        item=self.request('tbr',operation='add',target=target.pk)
        old.refresh_from_db();self.assertTrue(old.is_qualifying)
        self.approve(item,note='Verified this alternate selection')
        old.refresh_from_db();self.assertFalse(old.is_qualifying)
        self.assertTrue(PersonalTBRMatch.objects.get(submission=self.item,personal_tbr_book=target).is_qualifying)
    def test_request_history_cannot_be_rewritten_or_deleted(self):
        self.prepare();item=self.request(value=400)
        item.proposed={'value':999}
        with self.assertRaises(ValidationError):item.save()
        with self.assertRaises(ValidationError):item.delete()
    def test_preview_and_failed_apply_leave_no_partial_changes(self):
        self.prepare();item=self.request(value=400);options=self.options(item)
        _,token=service.preview(item=item,actor=self.actor,options=options);before=self.protected()
        with patch('core.reader_corrections._decision',side_effect=ValidationError('History failed')):
            with self.assertRaises(ValidationError):service.decide(item=item,actor=self.actor,decision='approve',token=token,options=options,identity=service.review_identity(item,self.actor))
        self.assertEqual(before,self.protected());item.refresh_from_db();self.assertEqual(item.status,'pending')
    def test_reader_form_search_and_new_request_after_old_match_decision(self):
        self.prepare();self.client.force_login(self.reader.user)
        match=PersonalTBRMatch.objects.get(submission=self.item,is_qualifying=True)
        PersonalTBRMatch.objects.filter(pk=match.pk).update(status='rejected',is_qualifying=False,method='manual_review')
        url=reverse('reader-correction-request',args=[self.month.group.slug,self.month.pk,self.item.pk])
        response=self.client.get(url,{'domain':'tbr','q':self.book.title})
        self.assertContains(response,'Search selections')
        self.assertTrue(response.context['form'].fields['target'].queryset.filter(pk=match.personal_tbr_book_id).exists())
        item=self.request('tbr',operation='add',target=match.personal_tbr_book_id);self.approve(item)
        match.refresh_from_db();self.assertTrue(match.is_qualifying)
    def test_queue_attention_and_single_action_approval(self):
        from .review_attention import challenge_attention_count
        self.prepare();self.client.force_login(self.actor)
        count=challenge_attention_count(self.actor,self.month);item=self.request(value=400)
        self.assertEqual(challenge_attention_count(self.actor,self.month),count+1)
        queue=reverse('review-queue',args=[self.month.group.slug,self.month.pk])
        page=self.client.get(queue);self.assertContains(page,'Correction · Recorded Pages')
        self.assertEqual(page.context['queue_total'],count+1)
        url=reverse('submission-review',args=[self.month.group.slug,self.month.pk,self.item.pk])
        page=self.client.get(url);self.assertContains(page,'Approve Correction')
        row=page.context['correction_reviews'][0]
        data={'correction_action':'approve','request_id':item.pk,'identity':row['identity'],'token':row['form']['token'].value(),'approved_pages':400,'note':''}
        response=self.client.post(url,data);self.assertEqual(response.status_code,302)
        item.refresh_from_db();self.assertEqual(item.status,'approved')
        self.assertEqual(challenge_attention_count(self.actor,self.month),count)
    def test_impact_refresh_is_read_only_and_shows_custom_approved_pages(self):
        self.prepare();item=self.request(value=400);self.client.force_login(self.actor)
        url=reverse('submission-review',args=[self.month.group.slug,self.month.pk,self.item.pk])
        before=self.protected()
        response=self.client.post(url,{'correction_action':'preview','request_id':item.pk,'approved_pages':375,'note':''},HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(response.status_code,200);self.assertIn('375',response.json()['html'])
        self.assertEqual(before,self.protected())

    def test_reader_post_creates_durable_request_and_renders_history(self):
        self.prepare();self.client.force_login(self.reader.user)
        url=reverse('reader-correction-request',args=[self.month.group.slug,self.month.pk,self.item.pk])
        before=self.protected()
        response=self.client.post(url,{'domain':'pages','value':400,'version':reader.version(self.item,self.reader.user)})
        self.assertEqual(response.status_code,302)
        detail=reverse('reader-submission',args=[self.month.group.slug,self.month.pk,self.item.pk])
        response=self.client.get(detail);self.assertContains(response,'Correction requests')
        self.assertContains(response,'Awaiting review');self.assertContains(response,'400')
        self.assertEqual(before,self.protected())
    def test_no_three_candidate_limit_and_search_is_reader_scoped(self):
        self.prepare()
        # More than three valid candidates must not disappear.
        values=[PersonalTBRBook.objects.get(personal_tbr=self.tbr,position=i) for i in range(2,6)]
        with patch('core.reader_submissions.candidate_reason',return_value=('exact','Same book')):
            unmatched=BookSubmission.objects.create(month=self.month,participant=self.reader,title='Unmatched',author='Writer',book_format='ebook',completed_on=self.item.completed_on,submitted_pages=350,approved_pages=350,status='approved')
            candidates=next(group['candidates'] for group in reader.qualifications(unmatched,self.reader.user) if group['domain']=='tbr')
        self.assertGreaterEqual(len(candidates),4)
        form=service.RequestForm(book=self.item,domain='tbr',query='Other 2')
        ids=list(form.fields['target'].queryset.values_list('pk',flat=True))
        self.assertEqual(ids,[values[0].pk])
    def test_completed_challenge_and_unauthorized_reviewer_stay_blocked(self):
        self.prepare();item=self.request(value=400)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed')
        service.preview(item=item,actor=self.actor,options=self.options(item))
        self.assertTrue(service.pending_for(self.actor,self.month).exists())
        with self.assertRaises(PermissionDenied):service.preview(item=item,actor=self.reader.user,options=self.options(item))
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='archived')
        with self.assertRaises(PermissionDenied):service.preview(item=item,actor=self.actor,options=self.options(item))
    def test_book_audit_token_covers_request_state(self):
        from .submission_review_matching import review_state
        self.prepare();before=review_state(self.item)
        self.request(value=400)
        self.assertNotEqual(before,review_state(self.item))
    def test_frozen_completion_reassignment_stays_protected(self):
        from django.utils import timezone
        self.prepare()
        PersonalTBRCompletionAward.objects.create(personal_tbr=self.tbr,month=self.month,participant=self.reader,
            completion_set_fingerprint='f'*64,qualified_at=timezone.now(),last_qualified_at=timezone.now(),effective_date=self.item.completed_on)
        target=PersonalTBRBook.objects.get(personal_tbr=self.tbr,position=2)
        item=self.request('tbr',operation='add',target=target.pk);before=self.protected()
        with self.assertRaises(ValidationError):service.preview(item=item,actor=self.actor,options=self.options(item,note='Verified alternate selection'))
        self.assertEqual(before,self.protected())
    def test_immersive_rejection_history_can_be_requested_again(self):
        self.prepare();ChallengeMonth.objects.filter(pk=self.month.pk).update(immersive_enabled=True,immersive_bonus_percent=20)
        self.item.refresh_from_db()
        old=ImmersiveRequest.objects.create(submission=self.item,requester=self.reader.user,captured_percent=10,status='rejected')
        item=self.request('immersive',operation='add');self.approve(item)
        old.refresh_from_db();self.assertEqual(old.status,'rejected')
        self.assertEqual(self.item.immersive_requests.filter(status='approved').count(),1)
    def test_pending_immersive_approval_preserves_captured_percentage(self):
        self.prepare();ChallengeMonth.objects.filter(pk=self.month.pk).update(immersive_enabled=True,immersive_bonus_percent=30)
        self.item.refresh_from_db()
        old=ImmersiveRequest.objects.create(submission=self.item,requester=self.reader.user,captured_percent=10)
        item=self.request('immersive',operation='add');self.approve(item)
        old.refresh_from_db();self.assertEqual((old.status,old.captured_percent),('approved',10))
    def test_two_domains_can_be_requested_but_stale_second_approval_is_rejected(self):
        self.prepare();pages=self.request(value=400);day=self.request('date',value='2026-11-04')
        options=self.options(day);_,old_token=service.preview(item=day,actor=self.actor,options=options)
        identity=service.review_identity(day,self.actor)
        self.approve(pages);before=self.protected()
        with self.assertRaises(ValidationError):service.decide(item=day,actor=self.actor,decision='approve',token=old_token,options=options,identity=identity)
        self.assertEqual(before,self.protected())
        self.approve(day);self.item.refresh_from_db();self.assertEqual(self.item.completed_on,date(2026,11,4))

    def test_reject_with_invalid_page_input_needs_no_scoring_preview(self):
        self.prepare();item=self.request(value=400);self.client.force_login(self.actor)
        url=reverse('submission-review',args=[self.month.group.slug,self.month.pk,self.item.pk])
        identity=service.review_identity(item,self.actor);before=self.protected()
        response=self.client.post(url,{'correction_action':'reject','request_id':item.pk,'identity':identity,'approved_pages':'invalid','note':''})
        self.assertEqual(response.status_code,302);item.refresh_from_db();self.assertEqual(item.status,'rejected')
        self.assertEqual(before,self.protected())
    def test_non_javascript_impact_refresh_returns_the_audit_page(self):
        self.prepare();item=self.request(value=400);self.client.force_login(self.actor)
        url=reverse('submission-review',args=[self.month.group.slug,self.month.pk,self.item.pk])
        response=self.client.post(url,{'correction_action':'preview','request_id':item.pk,'approved_pages':375,'note':''})
        self.assertEqual(response.status_code,200);self.assertContains(response,'Approve Correction')
        self.assertIsNone(response.context['form'].errors.get('approved_pages'))
    def test_botm_request_uses_scoped_assignment_and_removal(self):
        self.prepare();ChallengeMonth.objects.filter(pk=self.month.pk).update(botm_enabled=True)
        self.item.refresh_from_db();target=BotmBook.objects.create(month=self.month,position=1,title_snapshot=self.item.title,author_snapshot=self.item.author,page_count_snapshot=350,bonus_pages=30)
        BotmBook.objects.create(month=self.month,position=2,title_snapshot='Another book',author_snapshot='Another author',page_count_snapshot=350,bonus_pages=30)
        item=self.request('botm',operation='add',target=target.pk);self.approve(item)
        match=BotmMatch.objects.get(submission=self.item,botm_book=target);self.assertTrue(match.is_qualifying)
        remove=self.request('botm',operation='remove',target=target.pk);self.approve(remove)
        match.refresh_from_db();self.assertFalse(match.is_qualifying)
    def test_theme_add_remove_and_restore_preserve_prior_claim_identity(self):
        self.prepare();theme=MonthTheme.objects.create(month=self.month,name='New',starts_on=self.month.starts_on,ends_on=self.month.ends_on,bonus_percentage=10)
        item=self.request('theme',operation='add',target=theme.pk);self.approve(item)
        claim=ThemeClaim.objects.get(submission=self.item,theme=theme);claim_id=claim.pk
        remove=self.request('theme',operation='remove',target=theme.pk);self.approve(remove)
        claim.refresh_from_db();self.assertEqual(claim.status,'rejected')
        restore=self.request('theme',operation='add',target=theme.pk);self.approve(restore)
        claim.refresh_from_db();self.assertEqual((claim.pk,claim.status),(claim_id,'approved'))
    def test_legacy_pending_request_blocks_conflicting_new_request(self):
        self.prepare();target=PersonalTBRBook.objects.get(personal_tbr=self.tbr,position=2)
        from .personal_tbr_matching import _pending_candidate
        legacy=_pending_candidate(target,self.item,'Reader requested this selection')
        legacy.decision_evidence={'reader_request':{'actor_id':self.reader.user_id}};legacy.save()
        with self.assertRaises(ValidationError):self.request('tbr',operation='add',target=target.pk)
        self.assertFalse(ReaderCorrectionRequest.objects.exists())
    def test_provider_lookup_is_not_allowed_inside_request_transaction(self):
        from .submission_corrections import correct_submission,correction_version
        self.prepare()
        with patch('core.submission_corrections.fetch_edition_metadata',side_effect=AssertionError('No provider lookup')):
            with self.assertRaises(ValidationError):correct_submission(submission=self.item,actor=self.actor,changes={'catalog_edition_id':self.edition.pk},version=correction_version(self.item,self.actor),_request_transaction=True)

    def test_legacy_reader_post_uses_durable_request_without_rewriting_match(self):
        from .matching_intent import selection_token
        self.prepare();self.client.force_login(self.reader.user)
        target=PersonalTBRBook.objects.get(personal_tbr=self.tbr,position=2)
        before=list(PersonalTBRMatch.objects.order_by('pk').values())
        url=reverse('reader-submission',args=[self.month.group.slug,self.month.pk,self.item.pk])
        response=self.client.post(url,{'domain':'tbr','target':selection_token(target,self.reader.user),'version':reader.version(self.item,self.reader.user)})
        self.assertEqual(response.status_code,302)
        self.assertEqual(ReaderCorrectionRequest.objects.get().proposed['target_id'],target.pk)
        self.assertEqual(before,list(PersonalTBRMatch.objects.order_by('pk').values()))

    def test_pending_tbr_target_is_protected_until_request_is_resolved(self):
        from .personal_tbr import reader_tbr_entry_block_reason
        self.prepare();target=PersonalTBRBook.objects.get(personal_tbr=self.tbr,position=2)
        self.assertEqual(reader_tbr_entry_block_reason(self.tbr,target),'')
        item=self.request('tbr',operation='add',target=target.pk)
        self.assertIn('pending correction request',reader_tbr_entry_block_reason(self.tbr,target))
        service.withdraw(item=item,actor=self.reader.user)
        self.assertEqual(reader_tbr_entry_block_reason(self.tbr,target),'')

from django.test import TestCase
from . import test_book_audit as qualified_fixture
from .models import PromptClaim,PromptCompletion,ScavengerPhotoSubmission,TeamAssignment

class QualifiedReaderCorrectionTests(TestCase):
    token=qualified_fixture.BookAuditTests.token
    prompt=qualified_fixture.BookAuditTests.prompt
    settings=qualified_fixture.BookAuditTests.settings
    pending=qualified_fixture.BookAuditTests.pending
    def setUp(self):
        qualified_fixture.BookAuditTests.setUp(self)
        self.item=self.book
    request=ReaderCorrectionTests.request
    options=ReaderCorrectionTests.options
    approve=ReaderCorrectionTests.approve
    protected=ReaderCorrectionTests.protected
    def test_bingo_and_scavenger_requests_approve_independently_and_keep_photos(self):
        before_photo=list(ScavengerPhotoSubmission.objects.values())
        bingo=self.request('bingo',operation='add',target=self.bingo.pk)
        self.approve(bingo)
        self.assertTrue(self.item.prompt_claims.filter(category__kind='bingo',is_current=True,state='qualified').exists())
        self.assertTrue(self.item.prompt_claims.filter(category__kind='scavenger',is_current=True,state='reserved').exists())
        scavenger=self.request('scavenger',operation='add',target=self.scavenger.pk);self.approve(scavenger)
        self.assertTrue(self.item.prompt_claims.filter(category__kind='scavenger',is_current=True,state='qualified').exists())
        self.assertEqual(before_photo,list(ScavengerPhotoSubmission.objects.values()))
        self.assertEqual(self.item.theme_claims.filter(status='pending').count(),2)
    def test_photo_prompt_is_not_a_book_correction_target(self):
        with self.assertRaises(ValidationError):self.request('scavenger',operation='add',target=self.photo_prompt.pk)
        self.assertFalse(ReaderCorrectionRequest.objects.exists())
    def test_completion_date_request_cannot_silently_invalidate_earned_prompt(self):
        from .prompt_scoring import review_prompts
        review_prompts(self.item,self.actor,{'bingo':'qualified'})
        item=self.request('date',value='2027-01-05');before=self.protected()
        with self.assertRaises(ValidationError):self.approve(item)
        self.assertEqual(before,self.protected());item.refresh_from_db();self.assertEqual(item.status,'pending')
    def test_scoped_reviewer_and_team_transfer_rechecked(self):
        item=self.request('pages',value=400)
        leader=self.users['leader']
        self.assertTrue(service.can_review(leader,item))
        self.assertFalse(service.can_review(self.users['outsider'],item))
        options=self.options(item);_,token=service.preview(item=item,actor=self.actor,options=options)
        TeamAssignment.objects.filter(month=self.month,participant=self.reader,ended_at__isnull=True).update(team=self.other_team)
        self.assertFalse(service.can_review(leader,item))
        with self.assertRaises(ValidationError):service.decide(item=item,actor=self.actor,decision='approve',token=token,options=options,identity=service.review_identity(item,self.actor))
    def test_queue_origin_returns_to_queue_after_correction(self):
        from urllib.parse import urlsplit,parse_qs
        item=self.request('pages',value=400);self.client.force_login(self.actor)
        queue=reverse('review-queue',args=[self.group.slug,self.month.pk])
        from .navigation_context import contextual_url
        response=self.client.get(queue)
        import re
        links=re.findall(r'href="([^"]*section=review[^"]*)"',response.content.decode())
        links=[link for link in links if '/submissions/'+str(self.item.pk)+'/' in link]
        self.assertTrue(links)
        url=links[0].replace('&amp;','&')
        page=self.client.get(url,follow=True)
        row=page.context['correction_reviews'][0]
        response=self.client.post(page.context['correction_post_url'],{'correction_action':'approve','request_id':item.pk,'identity':row['identity'],'token':row['form']['token'].value(),'approved_pages':400,'note':''})
        self.assertEqual(response.status_code,302)
        self.assertEqual(urlsplit(response.url).path,queue)


    def test_earned_prompt_removal_preserves_original_evidence(self):
        add=self.request('bingo',operation='add',target=self.bingo.pk);self.approve(add)
        claim=self.item.prompt_claims.get(is_current=True,category__kind='bingo')
        evidence=claim.earning_evidence.copy()
        awards={row['id']:row for row in PromptCompletion.objects.values()}
        remove=self.request('bingo',operation='remove')
        self.approve(remove)
        claim.refresh_from_db();self.assertEqual(claim.earning_evidence,evidence)
        self.assertFalse(claim.is_current and claim.state=='qualified')
        for row in PromptCompletion.objects.values():
            if row['id'] in awards:
                for key in row:
                    if key!='is_active':self.assertEqual(row[key],awards[row['id']][key])

from django.test import override_settings
from . import test_correction_discord_events as event_fixture

@override_settings(NORTHBOUND_DISCORD_EVENTS_ENABLED=True,NORTHBOUND_DISCORD_NOTIFICATIONS_ENABLED=True,NORTHBOUND_DISCORD_ALLOW_DEVELOPMENT=True)
class ReaderCorrectionEventTests(TransactionTestCase):
    setUp=event_fixture.CorrectionDiscordEventTests.setUp
    admin=event_fixture.CorrectionDiscordEventTests.admin
    submission=event_fixture.CorrectionDiscordEventTests.submission
    setup_immersive=event_fixture.CorrectionDiscordEventTests.setup_immersive
    activate_events=event_fixture.CorrectionDiscordEventTests.activate_events
    request=ReaderCorrectionTests.request
    options=ReaderCorrectionTests.options
    approve=ReaderCorrectionTests.approve
    def test_request_preview_replay_and_revocation_preserve_existing_event_policy(self):
        self.activate_events();item=self.request('immersive',operation='add')
        before={m.__name__:list(m.objects.order_by('pk').values()) for m in (AuditEvent,ReaderCorrectionRequest,ImmersiveRequest,DiscordEventDelivery)}
        service.preview(item=item,actor=self.actor,options=self.options(item))
        self.assertEqual(before,{m.__name__:list(m.objects.order_by('pk').values()) for m in (AuditEvent,ReaderCorrectionRequest,ImmersiveRequest,DiscordEventDelivery)})
        self.approve(item)
        self.assertEqual(DiscordEventDelivery.objects.count(),1)
        event=DiscordEventDelivery.objects.get();self.assertEqual((event.source_kind,event.category),('immersive','approved'))
        with self.assertRaises(ValidationError):self.approve(item)
        self.assertEqual(DiscordEventDelivery.objects.count(),1)
        remove=self.request('immersive',operation='remove');self.approve(remove)
        self.assertEqual(DiscordEventDelivery.objects.count(),1)


class CorrectionPresentationFixTests(TransactionTestCase):
    setUp = ReaderCorrectionTests.setUp
    admin = ReaderCorrectionTests.admin
    submission = ReaderCorrectionTests.submission
    prepare = ReaderCorrectionTests.prepare
    request = ReaderCorrectionTests.request
    options = ReaderCorrectionTests.options

    def test_request_ids_labels_and_refreshed_fragment_stay_independent(self):
        self.prepare()
        first = self.request(value=400)
        second = self.request('date', value='2026-11-04')
        rows = [service.review_row(item, self.actor) for item in (first, second)]
        ids = [row['form']['note'].id_for_label for row in rows]
        self.assertEqual(len(set(ids)), 2)
        self.assertNotEqual(rows[0]['form']['token'].auto_id, rows[1]['form']['token'].auto_id)
        self.client.force_login(self.actor)
        url = reverse('submission-review', args=[self.month.group.slug,self.month.pk,self.item.pk])
        row = rows[1]
        response = self.client.post(url, {'correction_action':'preview', 'request_id':second.pk,
            'note':'Only the second request'}, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(response.status_code, 200)
        html = response.json()['html']
        self.assertIn('for="'+ids[1]+'"', html)
        self.assertIn('id="'+ids[1]+'"', html)
        self.assertNotIn('id="'+ids[0]+'"', html)
        self.assertIn('name="note"', html)  # Existing JS/POST names remain compatible.

    def test_decisions_preserve_workspace_or_signed_queue_origin(self):
        from django.core import signing
        from .navigation_context import SALT
        self.prepare()
        self.client.force_login(self.actor)
        args=[self.month.group.slug,self.month.pk,self.item.pk]
        url=reverse('submission-review',args=args)
        workspace=reverse('submission-manage',args=args)+'?section=review'
        for queue in (False, True):
            self.item.refresh_from_db()
            item=self.request(value=self.item.submitted_pages+10)
            row=service.review_row(item,self.actor)
            token=''
            if queue:
                token=signing.dumps({'user':self.actor.pk,'name':'review-queue',
                    'kwargs':{'group_slug':self.month.group.slug,'month_pk':self.month.pk},
                    'query':{'q':'Reader'}},salt=SALT,compress=True)
            response=self.client.post(url+('?nav='+token if queue else ''),{
                'correction_action':'approve','request_id':item.pk,'identity':row['identity'],
                'token':row['form'].initial['token'],'approved_pages':service.suggested_pages(item),
                'note':'','workspace_return':'1'})
            expected=reverse('review-queue',args=[self.month.group.slug,self.month.pk])+'?q=Reader' if queue else workspace
            self.assertEqual(response.status_code,302)
            self.assertEqual(response.url,expected)
            item.refresh_from_db();self.assertEqual(item.status,'approved')
