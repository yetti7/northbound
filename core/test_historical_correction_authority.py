"""G5B-1: lifecycle extension only; original domain scope and earning evidence remain."""
from django.test import TransactionTestCase,TestCase,override_settings
from django.core.exceptions import PermissionDenied,ValidationError
from django.contrib.auth import get_user_model
from django.urls import reverse
from . import test_staff_qualification_corrections as books_fixture
from . import test_tbr_retention as tbr_fixture
from . import test_scavenger_photo_management as photos_fixture
from . import test_book_audit as audit_fixture
from .models import ChallengeMonth,ModifierProvenance,PersonalTBRMatch,ImmersiveRequest,BookSubmission,MonthEnrollment
from .permissions import can_edit_submission,staff_correction_window
from .submission_corrections import correction_version,correct_submission
from .administrative_matching import preview_credit,apply_credit
from .immersive_corrections import preview_immersive_correction,apply_immersive_correction

class HistoricalBookCorrections(TransactionTestCase):
    setUp=books_fixture.StaffQualificationCorrectionTests.setUp
    admin=books_fixture.StaffQualificationCorrectionTests.admin
    submission=books_fixture.StaffQualificationCorrectionTests.submission
    setup_immersive=books_fixture.StaffQualificationCorrectionTests.setup_immersive
    def prepare(self):
        self.setup_immersive();self.root=self.admin('platform')
    def stage(self,status):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status=status)
        self.month.refresh_from_db();self.item.refresh_from_db()
    def test_completed_and_platform_archived_edits_keep_rates_and_submission_history(self):
        self.prepare();sources=list(ModifierProvenance.objects.values())
        for status,actor in [('completed',self.actor),('archived',self.root)]:
            self.stage(status)
            self.assertTrue(can_edit_submission(actor,self.item))
            correct_submission(submission=self.item,actor=actor,changes={'reference_url':'https://example.invalid/'+status},version=correction_version(self.item,actor))
            self.assertEqual(sources,list(ModifierProvenance.objects.values()))
        self.assertFalse(can_edit_submission(self.actor,self.item))
        with self.assertRaises(PermissionDenied):correct_submission(submission=self.item,actor=self.actor,changes={'reference_url':''},version=correction_version(self.item,self.actor))
    def test_historical_tbr_reverse_restore_preserves_original_credit(self):
        self.prepare();match=PersonalTBRMatch.objects.get(submission=self.item,is_qualifying=True)
        original=ModifierProvenance.objects.values().get(source_reference=f'personal_tbr_match:{match.pk}')
        self.stage('completed')
        for operation in ('reverse','restore'):
            values=dict(domain='tbr',operation=operation,entry_id=match.personal_tbr_book_id,reason='')
            _,token=preview_credit(submission=self.item,actor=self.actor,**values)
            apply_credit(submission=self.item,actor=self.actor,token=token,**values)
        self.assertEqual(original,ModifierProvenance.objects.values().get(pk=original['id']))
    def test_completed_and_archived_missed_immersive_uses_truthful_staff_and_captured_percentage(self):
        self.prepare()
        for status,actor in [('completed',self.actor),('archived',self.root)]:
            self.stage(status)
            values=dict(operation='add',reason='')
            impact,token=preview_immersive_correction(submission=self.item,actor=actor,**values)
            apply_immersive_correction(submission=self.item,actor=actor,token=token,**values)
            request=self.item.immersive_requests.get(status='approved')
            self.assertEqual(request.reviewed_by,actor)
            self.assertTrue(ModifierProvenance.objects.filter(source_reference=f'immersive_request:{request.pk}',is_active=True).exists())
            values=dict(operation='revoke',request_id=request.pk,reason='')
            _,token=preview_immersive_correction(submission=self.item,actor=actor,**values)
            apply_immersive_correction(submission=self.item,actor=actor,token=token,**values)
    def test_reader_and_inactive_staff_do_not_gain_historical_edit_or_participation(self):
        self.prepare();self.stage('completed')
        from .reader_submissions import eligible
        from .personal_tbr import can_edit_reader_tbr
        self.assertFalse(eligible(self.reader.user,self.item))
        self.assertFalse(can_edit_reader_tbr(self.reader.user,self.tbr.enrollment))
        self.assertFalse(can_edit_submission(self.reader.user,self.item))
        self.actor.is_active=False;self.actor.save()
        self.assertFalse(can_edit_submission(self.actor,self.item))
    def test_ordinary_management_forms_are_available_in_completed_and_platform_archived(self):
        self.prepare()
        for stage,actor in [('completed',self.actor),('archived',self.root)]:
            self.stage(stage);self.client.force_login(actor)
            response=self.client.get(reverse('submission-manage',args=[self.month.group.slug,self.month.pk,self.item.pk]))
            self.assertEqual(response.status_code,200)
            self.assertIsNotNone(response.context['protected_books'])
            self.assertTrue(response.context['protected_credit'])

    def test_archived_pages_reconcile_immersive_at_original_percentage(self):
        self.prepare()
        values=dict(operation='add',reason='')
        _,token=preview_immersive_correction(submission=self.item,actor=self.actor,**values)
        apply_immersive_correction(submission=self.item,actor=self.actor,token=token,**values)
        request=self.item.immersive_requests.get(status='approved');original_rate=request.captured_percent
        self.stage('archived');ChallengeMonth.objects.filter(pk=self.month.pk).update(immersive_bonus_percent=99)
        from .submission_corrections import preview_correction,apply_previewed_correction
        version=correction_version(self.item,self.root);changes={'approved_page_count':400}
        plan=preview_correction(submission=self.item,actor=self.root,changes=changes,version=version)
        apply_previewed_correction(submission=self.item,actor=self.root,changes=changes,version=version,preview_token=plan['token'],confirm_approved=True)
        request.refresh_from_db();self.assertEqual(request.captured_percent,original_rate)
        self.assertEqual(request.awarded_pages,80)
    def test_cross_scope_and_stale_lifecycle_tokens_fail_without_credit_changes(self):
        self.prepare();self.stage('completed')
        actor=self.admin('team_leader')
        from .models import TeamAssignment
        TeamAssignment.objects.filter(month=self.month,participant=self.reader).delete()
        self.assertFalse(can_edit_submission(actor,self.item))
        version=correction_version(self.item,self.actor)
        self.stage('archived')
        with self.assertRaises(PermissionDenied):correct_submission(submission=self.item,actor=self.actor,changes={'reference_url':''},version=version)


    def test_role_matrix_retains_existing_scope_across_lifecycle_boundary(self):
        self.prepare();actors=[self.actor,self.root]+[self.admin(role) for role in ('owner','moderator','floater','team_leader')]
        for status in ('active','finalizing','completed','archived'):
            self.stage(status)
            for actor in actors:
                expected=(actor.is_superuser if status=='archived' else actor.username!='correction-moderator')
                self.assertEqual(can_edit_submission(actor,self.item),expected,(status,actor.username))
    def test_existing_reader_request_can_be_reviewed_after_completion_without_reader_access(self):
        self.prepare()
        from .models import ReaderCorrectionRequest
        from .reader_corrections import preview,decide,review_identity,can_review
        item=ReaderCorrectionRequest.objects.create(submission=self.item,requested_by=self.reader.user,domain='pages',
            proposed={'value':370},original={'submitted_pages':350,'approved_pages':350},baseline='0'*64)
        self.stage('completed');item.submission=self.item
        self.assertTrue(can_review(self.actor,item))
        options={'approved_pages':370,'note':''}
        _,token=preview(item=item,actor=self.actor,options=options)
        decide(item=item,actor=self.actor,decision='approve',token=token,options=options,identity=review_identity(item,self.actor))
        self.item.refresh_from_db();self.assertEqual(self.item.approved_pages,370)
        from .reader_submissions import eligible
        self.assertFalse(eligible(self.reader.user,self.item))


    def test_platform_token_is_stale_after_completed_to_archived_transition(self):
        self.prepare();self.stage('completed');version=correction_version(self.item,self.root)
        self.stage('archived');before=BookSubmission.objects.values().get(pk=self.item.pk)
        with self.assertRaises(ValidationError):correct_submission(submission=self.item,actor=self.root,
            changes={'reference_url':'https://example.invalid/stale'},version=version)
        self.assertEqual(before,BookSubmission.objects.values().get(pk=self.item.pk))
    def test_historical_theme_correction_uses_earned_percentage_not_changed_configuration(self):
        self.prepare()
        from .models import MonthTheme,ThemeClaim
        theme=MonthTheme.objects.create(month=self.month,name='Historical rate',starts_on=self.month.starts_on,
            ends_on=self.month.ends_on,bonus_rule='percentage',bonus_percentage=20)
        correct_submission(submission=self.item,actor=self.actor,changes={'theme_ids':[theme.pk]},version=correction_version(self.item,self.actor))
        MonthTheme.objects.filter(pk=theme.pk).update(bonus_percentage=99)
        self.stage('completed')
        from .submission_corrections import preview_correction,apply_previewed_correction
        values={'approved_page_count':400,'theme_ids':[theme.pk]};version=correction_version(self.item,self.actor)
        plan=preview_correction(submission=self.item,actor=self.actor,changes=values,version=version)
        apply_previewed_correction(submission=self.item,actor=self.actor,changes=values,version=version,preview_token=plan['token'],confirm_approved=True)
        claim=ThemeClaim.objects.get(submission=self.item,theme=theme)
        self.assertEqual(claim.award_percentage,20);self.assertEqual(claim.approved_bonus_pages,80)


    def test_archived_platform_void_is_visible_and_reverses_legacy_immersive_credit(self):
        self.prepare();values={'operation':'add','reason':''}
        _,token=preview_immersive_correction(submission=self.item,actor=self.actor,**values)
        apply_immersive_correction(submission=self.item,actor=self.actor,token=token,**values)
        self.stage('archived');self.client.force_login(self.root)
        url=reverse('submission-manage',args=[self.month.group.slug,self.month.pk,self.item.pk])
        self.assertContains(self.client.get(url),'Remove book')
        response=self.client.post(reverse('submission-remove',args=[self.month.group.slug,self.month.pk,self.item.pk]),{'reason':'Duplicate record'})
        self.assertEqual(response.status_code,302)
        self.item.refresh_from_db();self.assertTrue(self.item.is_removed)
        self.assertFalse(ModifierProvenance.objects.filter(submission=self.item,source_type='immersive',is_active=True).exists())


class HistoricalTbrCorrections(TransactionTestCase):
    setUp=tbr_fixture.TbrRetentionTests.setUp
    locked_tbr=tbr_fixture.TbrRetentionTests.locked_tbr
    submit_for=tbr_fixture.TbrRetentionTests.submit_for
    qualify=tbr_fixture.TbrRetentionTests.qualify
    prepare=tbr_fixture.TbrRetentionTests.prepare
    args=tbr_fixture.TbrRetentionTests.args
    change=tbr_fixture.TbrRetentionTests.change
    def test_completed_and_platform_archived_entries_keep_entitlement_history(self):
        self.prepare();frozen=list(self.award.configured_books.values())
        for status,actor in [('completed',self.host_user),('archived',get_user_model().objects.create_user('history-root',is_superuser=True))]:
            ChallengeMonth.objects.filter(pk=self.month.pk).update(status=status)
            self.month.refresh_from_db();self.enrollment.month=self.month
            entry,impact=self.change('replace',actor=actor)
            self.assertEqual(frozen,list(self.award.configured_books.values()))
            self.entry=entry
        from .personal_tbr import can_change_staff_tbr_entry
        self.assertFalse(can_change_staff_tbr_entry(self.host_user,self.enrollment))

@override_settings(NORTHBOUND_PROMPT_RESERVATIONS_READY=True)
class HistoricalPhotoCorrections(TestCase):
    setUp=photos_fixture.PhotoManagementTests.setUp
    token=photos_fixture.PhotoManagementTests.token
    prompt=photos_fixture.PhotoManagementTests.prompt
    settings=photos_fixture.PhotoManagementTests.settings
    create=photos_fixture.PhotoManagementTests.create
    review=photos_fixture.PhotoManagementTests.review
    def approved(self):return self.review(self.create())
    def test_completed_metadata_and_archived_platform_metadata_preserve_photo_receipts(self):
        photo=self.approved();original=list(ModifierProvenance.objects.values())
        from .photo_actions import correct_photo,management_version
        root=get_user_model().objects.create_user('photo-history-root',is_superuser=True)
        for status,actor in [('completed',self.actor),('archived',root)]:
            ChallengeMonth.objects.filter(pk=photo.month_id).update(status=status);photo.refresh_from_db()
            correct_photo(photo_id=photo.pk,actor=actor,version=management_version(photo,actor,'correct'),prompt_id=photo.prompt_claim.prompt_id)
            self.assertEqual(original,list(ModifierProvenance.objects.values()))

    def test_completed_and_platform_archived_photo_credit_restores_original_receipts(self):
        from .photo_actions import change_photo_credit,management_version
        photo=self.approved();original=list(ModifierProvenance.objects.values())
        root=get_user_model().objects.create_user('photo-credit-root',is_superuser=True)
        for stage,actor in [('completed',self.actor),('archived',root)]:
            ChallengeMonth.objects.filter(pk=photo.month_id).update(status=stage);photo.refresh_from_db()
            for action in ('void','restore'):
                photo=change_photo_credit(photo_id=photo.pk,actor=actor,version=management_version(photo,actor,action),action=action,reason='')
            self.assertEqual(original,list(ModifierProvenance.objects.values()))
    def test_historical_photo_reader_and_archived_non_admin_remain_denied(self):
        photo=self.approved()
        from .photo_actions import can_correct_photo,can_change_photo_credit
        from .photo_submissions import can_edit_pending_photo
        for status in ('completed','archived'):
            ChallengeMonth.objects.filter(pk=photo.month_id).update(status=status);photo.refresh_from_db()
            self.assertFalse(can_correct_photo(self.reader.user,photo));self.assertFalse(can_edit_pending_photo(self.reader.user,photo))
        self.assertFalse(can_correct_photo(self.actor,photo));self.assertFalse(can_change_photo_credit(self.actor,photo,'void'))

    complete=photos_fixture.PhotoManagementTests.complete
    def test_historical_photo_completion_and_accepted_team_restore_original_amount(self):
        first,second=self.complete()
        from .photo_actions import change_photo_credit,management_version
        from .models import PromptCompletion,PromptCategory
        original=list(ModifierProvenance.objects.values());accepted=first.acceptance_evidence.copy();team=first.accepted_team_assignment_id
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed');first.refresh_from_db()
        first=change_photo_credit(photo_id=first.pk,actor=self.actor,version=management_version(first,self.actor,'void'),action='void',reason='')
        self.assertFalse(PromptCompletion.objects.get().is_active)
        PromptCategory.objects.filter(month=self.month,kind='scavenger').update(completion_bonus=900)
        root=get_user_model().objects.create_user('bonus-history-root',is_superuser=True)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='archived');first.refresh_from_db()
        first=change_photo_credit(photo_id=first.pk,actor=root,version=management_version(first,root,'restore'),action='restore',reason='')
        self.assertEqual(original,list(ModifierProvenance.objects.values()))
        self.assertEqual(first.acceptance_evidence,accepted);self.assertEqual(first.accepted_team_assignment_id,team)
        self.assertEqual(PromptCompletion.objects.get().bonus_amount_snapshot,100)
    def test_pending_historical_photo_approval_retains_captured_points_and_date(self):
        photo=self.create();captured=photo.prompt_claim.selection_evidence['points'];accepted=photo.acceptance_evidence.copy()
        from .models import ChallengePrompt
        ChallengePrompt.objects.filter(pk=photo.prompt_claim.prompt_id).update(points=900)
        root=get_user_model().objects.create_user('pending-photo-history-root',is_superuser=True)
        ChallengeMonth.objects.filter(pk=photo.month_id).update(status='archived');photo.refresh_from_db()
        photo=self.review(photo,actor=root)
        self.assertEqual(photo.prompt_claim.earning_evidence['amount'],captured)
        self.assertEqual(photo.acceptance_evidence,accepted)


    def test_ordinary_photo_management_routes_available_to_historical_staff(self):
        photo=self.approved();root=get_user_model().objects.create_user('photo-ui-history-root',is_superuser=True)
        for status,actor in [('completed',self.actor),('archived',root)]:
            ChallengeMonth.objects.filter(pk=photo.month_id).update(status=status);photo.refresh_from_db()
            self.client.force_login(actor)
            response=self.client.get(reverse('photo-correct',args=[self.group.slug,self.month.pk,photo.pk]))
            self.assertEqual(response.status_code,200)


@override_settings(NORTHBOUND_PROMPT_RESERVATIONS_READY=True)
class HistoricalPromptCorrections(TransactionTestCase):
    setUp=audit_fixture.BookAuditTests.setUp
    token=audit_fixture.BookAuditTests.token
    prompt=audit_fixture.BookAuditTests.prompt
    settings=audit_fixture.BookAuditTests.settings
    pending=audit_fixture.BookAuditTests.pending
    audit=audit_fixture.BookAuditTests.audit
    def test_completed_and_platform_archived_initial_prompt_review_keeps_captured_rates(self):
        from .models import ChallengePrompt
        root=get_user_model().objects.create_user('prompt-history-root',is_superuser=True)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed')
        ChallengePrompt.objects.filter(pk__in=[self.bingo.pk,self.scavenger.pk]).update(points=900)
        self.book.refresh_from_db()
        old=self.book.prompt_claims.get(category__kind='bingo').selection_evidence['points']
        self.audit(prompt_decisions={'bingo':'qualified'})
        claim=self.book.prompt_claims.get(category__kind='bingo');self.assertEqual(claim.earning_evidence['amount'],old)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='archived');self.book.refresh_from_db()
        from .submission_review_matching import review_token
        self.audit(actor=root,version=review_token(self.book,root),prompt_decisions={'scavenger':'qualified'})
        self.assertNotEqual(self.book.prompt_claims.get(category__kind='scavenger').earning_evidence['amount'],900)
    def test_archived_earned_prompt_correction_restores_same_bonus_and_other_domains(self):
        self.audit(prompt_decisions={'bingo':'qualified','scavenger':'qualified'})
        original=list(ModifierProvenance.objects.values())
        root=get_user_model().objects.create_user('prompt-credit-history-root',is_superuser=True)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='archived');self.book.refresh_from_db()
        from .submission_corrections import preview_correction,apply_previewed_correction
        for decision in ('rejected','qualified'):
            changes={'prompt_decisions':{'bingo':decision},'prompt_rejection_reasons':{'bingo':'Wrong prompt.'}}
            version=correction_version(self.book,root)
            plan=preview_correction(submission=self.book,actor=root,changes=changes,version=version)
            apply_previewed_correction(submission=self.book,actor=root,changes=changes,version=version,preview_token=plan['token'],confirm_approved=True)
        self.assertEqual(original,list(ModifierProvenance.objects.values()))
    def test_historical_queue_and_attention_only_include_approved_book_qualifications(self):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed');self.book.refresh_from_db()
        self.month.refresh_from_db();self.client.force_login(self.actor)
        response=self.client.get(reverse('review-queue',args=[self.group.slug,self.month.pk]))
        self.assertEqual(response.status_code,200)
        from .review_attention import challenge_attention_count,needs_attention_summary
        self.assertEqual(response.context['queue_total'],challenge_attention_count(self.actor,self.month))
        self.assertTrue(any(row['month'].pk==self.month.pk for row in needs_attention_summary(self.actor)['challenges']))
    def test_reader_cannot_create_new_historical_book_or_photo_activity(self):
        from .photo_submissions import create_photo_submission
        from .prompt_reservations import category_available
        for status in ('completed','archived'):
            ChallengeMonth.objects.filter(pk=self.month.pk).update(status=status);self.month.refresh_from_db()
            self.assertFalse(category_available(self.month,'scavenger'))
            with self.assertRaises((ValidationError,PermissionDenied)):
                create_photo_submission(month_id=self.month.pk,actor=self.reader.user,prompt_id=self.photo_prompt.pk,reader_confirmed=True)

    def test_historical_queue_caption_matches_qualification_authority(self):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed')
        self.client.force_login(self.actor)
        response=self.client.get(reverse('review-queue',args=[self.group.slug,self.month.pk]))
        self.assertTrue(response.context['can_review_books'])
        self.assertContains(response,'Review submissions, qualifications and existing requests.')
        self.assertNotContains(response,'Normal book reviews remain closed.')
        self.assertFalse(any(row.pk==self.second.pk for row in response.context['submissions']))
