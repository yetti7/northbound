"""Bounded G2: optional notes, single confirmation, neutral edits and safeguards."""
from unittest.mock import patch
from django.test import TransactionTestCase
from django.core.exceptions import ValidationError, PermissionDenied
from django.urls import reverse
from . import test_staff_qualification_corrections as fixture
from .models import AuditEvent, ImmersiveRequest, ModifierProvenance, PersonalTBRMatch
from .submission_corrections import correction_version, correct_submission, score_neutral_changes, preview_correction, apply_previewed_correction
from .immersive_corrections import preview_immersive_correction, apply_immersive_correction
from .administrative_matching import preview_credit, apply_credit, CreditForm

class G2CorrectionTests(TransactionTestCase):
    setUp=fixture.StaffQualificationCorrectionTests.setUp
    admin=fixture.StaffQualificationCorrectionTests.admin
    submission=fixture.StaffQualificationCorrectionTests.submission
    setup_immersive=fixture.StaffQualificationCorrectionTests.setup_immersive
    snapshot=fixture.StaffQualificationCorrectionTests.snapshot

    def test_neutral_notes_skip_scoring_and_record_actor_and_before_after(self):
        actor=self.admin();item=self.submission()
        version=correction_version(item,actor)
        with patch('core.submission_corrections.refresh_submission_score',side_effect=AssertionError('Scoring must not run')):
            correct_submission(submission=item,actor=actor,version=version,changes={'review_notes':'Checked reference','reference_url':'https://example.invalid/book'})
        item.refresh_from_db();self.assertEqual(item.review_notes,'Checked reference')
        self.assertEqual(item.approved_pages,350)
        event=AuditEvent.objects.get(action='submission.corrected')
        self.assertEqual(event.actor_id,actor.pk)
        self.assertIn('Checked reference',event.summary)
        before=self.snapshot()
        with self.assertRaises(ValidationError):
            correct_submission(submission=item,actor=actor,version=version,changes={'review_notes':'stale'})
        self.assertEqual(before,self.snapshot())

    def test_neutral_classifier_does_not_include_identity_pages_or_qualifications(self):
        item=self.submission()
        self.assertEqual(score_neutral_changes(item,{'reference_url':'https://example.invalid'}),{'reference_url':'https://example.invalid'})
        for changes in ({'title':'Different'},{'page_count':351},{'theme_ids':[999]},{'prompt_decisions':{'bingo':'rejected'}},{'recorded_pages':351}):
            self.assertIsNone(score_neutral_changes(item,changes))

    def test_neutral_authorization_unchanged(self):
        item=self.submission();before=self.snapshot()
        with self.assertRaises(PermissionDenied):
            correct_submission(submission=item,actor=self.reader.user,version=correction_version(item,self.reader.user),changes={'review_notes':'not authorized'})
        self.assertEqual(before,self.snapshot())

    def test_immersive_optional_note_preview_rollback_apply_duplicate_and_revoke(self):
        self.setup_immersive();values={'operation':'add','reason':''}
        before=self.snapshot()
        _,token=preview_immersive_correction(submission=self.item,actor=self.actor,**values)
        self.assertEqual(before,self.snapshot())
        apply_immersive_correction(submission=self.item,actor=self.actor,token=token,**values)
        request=ImmersiveRequest.objects.get(submission=self.item)
        self.assertEqual(request.reviewed_by_id,self.actor.pk)
        self.assertEqual(request.review_reason,'')
        before=self.snapshot()
        with self.assertRaises(ValidationError):apply_immersive_correction(submission=self.item,actor=self.actor,token=token,**values)
        self.assertEqual(before,self.snapshot())
        values={'operation':'revoke','request_id':request.pk,'reason':''}
        _,token=preview_immersive_correction(submission=self.item,actor=self.actor,**values)
        apply_immersive_correction(submission=self.item,actor=self.actor,token=token,**values)
        request.refresh_from_db();self.assertEqual(request.status,'revoked')
        self.assertEqual(request.revoked_by_id,self.actor.pk)

    def test_routine_credit_reversal_optional_note_and_preview_rollback(self):
        actor=self.admin();item=self.submission()
        match=PersonalTBRMatch.objects.get(submission=item,is_qualifying=True)
        values={'domain':'tbr','entry_id':match.personal_tbr_book_id,'operation':'reverse','reason':''}
        before=self.snapshot();_,token=preview_credit(submission=item,actor=actor,**values)
        self.assertEqual(before,self.snapshot())
        apply_credit(submission=item,actor=actor,token=token,**values)
        match.refresh_from_db();self.assertFalse(match.is_qualifying)
        self.assertTrue(AuditEvent.objects.filter(actor=actor,action='submission.credit_reverse').exists())

    def test_book_preview_one_confirmation_and_stale_input_rollback(self):
        actor=self.admin();item=self.submission();version=correction_version(item,actor)
        before=self.snapshot();preview=preview_correction(submission=item,actor=actor,version=version,changes={'page_count':351})
        self.assertEqual(before,self.snapshot())
        with self.assertRaises(ValidationError):apply_previewed_correction(submission=item,actor=actor,version=version,changes={'page_count':351},preview_token=preview['token'])
        self.assertEqual(before,self.snapshot())
        apply_previewed_correction(submission=item,actor=actor,version=version,changes={'page_count':351},preview_token=preview['token'],confirm_approved=True)
        item.refresh_from_db();self.assertEqual(item.approved_pages,351)

    def test_audit_immersive_apply_button_is_confirmation_without_checkbox(self):
        self.setup_immersive();self.client.force_login(self.actor)
        url=reverse('submission-review',args=[self.month.group.slug,self.month.pk,self.item.pk])
        data={'audit_action':'immersive-preview','ir-operation':'add','ir-reason':''}
        before=self.snapshot();response=self.client.post(url,data)
        self.assertContains(response,'Confirm add')
        self.assertNotContains(response,'name="ir-confirm"')
        self.assertEqual(before,self.snapshot())
        token=response.context['protected_immersive']['form']['preview_token'].value()
        data.update({'audit_action':'immersive-apply','ir-preview_token':token})
        self.assertEqual(self.client.post(url,data).status_code,302)
        self.assertTrue(ImmersiveRequest.objects.filter(submission=self.item,status='approved',reviewed_by=self.actor).exists())

    def test_editor_neutral_save_requires_no_preview(self):
        actor=self.admin();item=self.submission();self.client.force_login(actor)
        url=reverse('submission-editor',args=[self.month.group.slug,self.month.pk,item.pk])
        data={'version':correction_version(item,actor),'title':item.title,'author':item.author,
              'completed_on':str(item.completed_on),'submitted_pages':item.approved_pages,'review_notes':'Simple note'}
        response=self.client.post(url,data)
        self.assertEqual(response.status_code,302, getattr(response,'context',None))
        item.refresh_from_db();self.assertEqual(item.review_notes,'Simple note')

    def test_credit_form_has_optional_note_and_no_visible_acknowledgment(self):
        item=self.submission();form=CreditForm(submission=item,domain='tbr')
        self.assertFalse(form.fields['reason'].required)
        self.assertTrue(form.fields['acknowledge'].widget.is_hidden)

    def test_workspace_book_changes_use_one_apply_action(self):
        self.setup_immersive();self.client.force_login(self.actor)
        url=reverse('submission-review',args=[self.month.group.slug,self.month.pk,self.item.pk])
        form=self.client.get(url).context['protected_books']['form']
        data={form.add_prefix(name):form[name].value() for name in form.fields if form[name].value() is not None}
        data.update({'audit_action':'book-preview','correction-recorded_pages':410,'correction-submitted_pages':375})
        before=self.snapshot();response=self.client.post(url,data)
        self.assertContains(response,'Confirm changes')
        self.assertNotContains(response,'name="correction-confirm_approved"')
        self.assertEqual(before,self.snapshot())
        data['correction-preview_token']=response.context['protected_books']['form']['preview_token'].value()
        data['audit_action']='book-apply'
        self.assertEqual(self.client.post(url,data).status_code,302)
        self.item.refresh_from_db();self.assertEqual((self.item.submitted_pages,self.item.approved_pages),(410,375))

    def test_identity_override_still_requires_reason_without_acknowledgment(self):
        from .models import PersonalTBRBook
        actor=self.admin();item=self.submission()
        old=PersonalTBRMatch.objects.get(submission=item,is_qualifying=True)
        destination=PersonalTBRBook.objects.get(personal_tbr=self.tbr,position=2)
        values={'domain':'tbr','operation':'reassign','source_entry_id':old.personal_tbr_book_id,'entry_id':destination.pk,'reason':''}
        before=self.snapshot()
        with patch('core.administrative_matching.identity_evidence',return_value=('conflict','Different work')):
            with self.assertRaisesMessage(ValidationError,'Explain the conflicting book identities'):
                preview_credit(submission=item,actor=actor,**values)
            self.assertEqual(before,self.snapshot())
            values['reason']='Verified alternate title; correct selection.'
            impact,token=preview_credit(submission=item,actor=actor,**values)
            self.assertTrue(impact['identity_conflict'])
            self.assertEqual(before,self.snapshot())
            apply_credit(submission=item,actor=actor,token=token,**values)
        self.assertTrue(PersonalTBRMatch.objects.get(submission=item,personal_tbr_book=destination).is_qualifying)

    def test_historical_revocation_keeps_reason_requirement(self):
        from .models import ChallengeMonth
        from .immersive import review_immersive
        self.setup_immersive();values={'operation':'add','reason':''}
        _,token=preview_immersive_correction(submission=self.item,actor=self.actor,**values)
        apply_immersive_correction(submission=self.item,actor=self.actor,token=token,**values)
        request=ImmersiveRequest.objects.get(submission=self.item)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed')
        before=self.snapshot()
        review_immersive(request=request,actor=self.actor,decision='revoked',reason='')
        request.refresh_from_db();self.assertEqual(request.status,'revoked')
        self.item.refresh_from_db();self.assertEqual(self.item.status,'approved')
        self.assertEqual(request.captured_percent,20)

    def test_failed_credit_apply_preserves_entire_preview_state(self):
        actor=self.admin();item=self.submission()
        match=PersonalTBRMatch.objects.get(submission=item,is_qualifying=True)
        values={'domain':'tbr','entry_id':match.personal_tbr_book_id,'operation':'reverse','reason':''}
        _,token=preview_credit(submission=item,actor=actor,**values)
        before=self.snapshot()
        with self.assertRaises(ValidationError):apply_credit(submission=item,actor=actor,token=token+'invalid',**values)
        self.assertEqual(before,self.snapshot())

    def test_legacy_immersive_staff_approval_has_no_attestation_checkbox(self):
        self.setup_immersive();self.client.force_login(self.actor)
        request=ImmersiveRequest.objects.create(submission=self.item,requester=self.reader.user,captured_percent=20)
        url=reverse('immersive-action',args=[self.month.group.slug,self.month.pk,request.pk,'approve'])
        response=self.client.get(url)
        self.assertEqual(response.status_code,200)
        self.assertNotIn('name="confirm"',response.content.decode())

    def test_theme_removal_needs_no_separate_acknowledgment_but_is_not_neutral(self):
        from copy import copy
        from .models import ThemeClaim, MonthTheme
        from .book_workspace import WorkspaceCorrectionForm
        actor=self.admin();item=self.submission()
        theme=MonthTheme.objects.create(month=self.month,name='Selected',starts_on=self.month.starts_on,ends_on=self.month.ends_on)
        ThemeClaim.objects.create(submission=item,theme=theme,status='pending')
        data={'version':correction_version(item,actor),'title':item.title,'author':item.author,
              'completed_on':str(item.completed_on),'submitted_pages':item.approved_pages}
        form=WorkspaceCorrectionForm(data,submission=copy(item),actor=actor)
        self.assertTrue(form.is_valid(),form.errors)
        self.assertIsNone(score_neutral_changes(item,form.correction_changes()))

    def test_editor_preview_apply_has_no_extra_checkbox(self):
        actor=self.admin();item=self.submission();self.client.force_login(actor)
        url=reverse('submission-editor',args=[self.month.group.slug,self.month.pk,item.pk])
        data={'version':correction_version(item,actor),'title':item.title,'author':item.author,
              'completed_on':str(item.completed_on),'submitted_pages':375}
        before=self.snapshot();response=self.client.post(url,data)
        self.assertEqual(response.status_code,200)
        self.assertContains(response,'name="confirm_approved" value="1"')
        self.assertNotContains(response,'type="checkbox" name="confirm_approved"')
        self.assertEqual(before,self.snapshot())
        data.update({'preview_token':response.context['preview']['token'],'confirm_approved':'1'})
        self.assertEqual(self.client.post(url,data).status_code,302)
        item.refresh_from_db();self.assertEqual(item.approved_pages,375)

    def test_impact_summary_omits_unchanged_totals(self):
        from .submission_management import preview_effects
        actor=self.admin();item=self.submission()
        preview=preview_correction(submission=item,actor=actor,version=correction_version(item,actor),changes={'page_count':351})
        effects=preview_effects(preview)
        self.assertFalse(any('Before' in row['label'] or 'After' in row['label'] for row in effects))
        self.assertFalse(any('completion awards' in row['label'] for row in effects))
