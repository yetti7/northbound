"""Shared staff correction services: preview isolation, provenance and atomic moves."""
from unittest.mock import patch
from django.core.exceptions import ValidationError, PermissionDenied
from django.test import TransactionTestCase
from . import test_submission_corrections as fixture
from .models import (BookSubmission, ThemeClaim, ImmersiveRequest, ModifierProvenance, AuditEvent,
                     BotmBook, BotmMatch, PersonalTBRBook, PersonalTBRMatch, ChallengeMonth,
                     DiscordEventDelivery, BotmCompletionAward, PersonalTBRCompletionAward)
from .immersive_corrections import preview_immersive_correction, apply_immersive_correction
from .administrative_matching import preview_credit, apply_credit


class StaffQualificationCorrectionTests(TransactionTestCase):
    setUp = fixture.SubmissionCorrectionTests.setUp
    admin = fixture.SubmissionCorrectionTests.admin
    submission = fixture.SubmissionCorrectionTests.submission

    def setup_immersive(self):
        self.actor = self.admin()
        self.item = self.submission()
        ChallengeMonth.objects.filter(pk=self.month.pk).update(immersive_enabled=True, immersive_bonus_percent=20)
        self.item.refresh_from_db()

    def snapshot(self):
        return {m.__name__:list(m.objects.order_by('pk').values()) for m in
                (BookSubmission,ThemeClaim,ImmersiveRequest,ModifierProvenance,AuditEvent,DiscordEventDelivery,
                 BotmMatch,PersonalTBRMatch,BotmCompletionAward,PersonalTBRCompletionAward)}

    def test_staff_add_preview_is_ephemeral_and_provenance_truthful(self):
        self.setup_immersive()
        before = self.snapshot()
        values = {'operation':'add','reason':'Reader omitted the immersive selection.'}
        impact, token = preview_immersive_correction(submission=self.item, actor=self.actor, **values)
        self.assertEqual(before, self.snapshot())
        self.assertEqual(impact['after']['bonus_pages']-impact['before']['bonus_pages'],70)
        apply_immersive_correction(submission=self.item, actor=self.actor, token=token, **values)
        request = ImmersiveRequest.objects.get(submission=self.item)
        self.assertEqual((request.requester_id,request.reviewed_by_id,request.captured_percent),(self.actor.pk,self.actor.pk,20))
        self.assertIn('omitted',request.review_reason)
        self.item.refresh_from_db(); self.assertEqual((self.item.status,self.item.approved_pages),('approved',350))
        before = self.snapshot()
        with self.assertRaises(ValidationError): apply_immersive_correction(submission=self.item,actor=self.actor,token=token,**values)
        self.assertEqual(before,self.snapshot())

    def test_rate_change_invalidates_preview_and_revocation_preserves_history(self):
        self.setup_immersive()
        values={'operation':'add','reason':'Verified missed selection.'}
        _,token=preview_immersive_correction(submission=self.item,actor=self.actor,**values)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(immersive_bonus_percent=30)
        with self.assertRaises(ValidationError): apply_immersive_correction(submission=self.item,actor=self.actor,token=token,**values)
        _,token=preview_immersive_correction(submission=self.item,actor=self.actor,**values)
        apply_immersive_correction(submission=self.item,actor=self.actor,token=token,**values)
        request=ImmersiveRequest.objects.get()
        values={'operation':'revoke','request_id':request.pk,'reason':'Reader confirmed this qualification was selected by mistake.'}
        before=self.snapshot()
        _,token=preview_immersive_correction(submission=self.item,actor=self.actor,**values)
        self.assertEqual(before,self.snapshot())
        apply_immersive_correction(submission=self.item,actor=self.actor,token=token,**values)
        request.refresh_from_db();self.assertEqual((request.status,request.captured_percent,request.awarded_pages),('revoked',30,105))
        self.assertTrue(ModifierProvenance.objects.filter(source_type='immersive',is_active=False).exists())

    def test_staff_creation_permissions_lifecycle_and_reasons(self):
        self.setup_immersive()
        for actor in (self.reader.user,self.admin('moderator')):
            with self.assertRaises(PermissionDenied):preview_immersive_correction(submission=self.item,actor=actor,operation='add',reason='Verified.')
        before=self.snapshot()
        preview_immersive_correction(submission=self.item,actor=self.actor,operation='add',reason=' ')
        self.assertEqual(before,self.snapshot())
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed')
        preview_immersive_correction(submission=self.item,actor=self.actor,operation='add',reason='')
        for status in ('archived',):
            ChallengeMonth.objects.filter(pk=self.month.pk).update(status=status)
            with self.assertRaises((ValidationError,PermissionDenied)):preview_immersive_correction(submission=self.item,actor=self.actor,operation='add',reason='Verified.')

    def test_atomic_tbr_reassignment_preview_and_history(self):
        actor=self.admin();item=self.submission()
        old=PersonalTBRMatch.objects.get(submission=item,is_qualifying=True)
        target=PersonalTBRBook.objects.get(personal_tbr=self.tbr,position=2)
        values={'domain':'tbr','operation':'reassign','source_entry_id':old.personal_tbr_book_id,
                'entry_id':target.pk,'reason':'Correct the selected list entry.','acknowledge':True}
        before=self.snapshot()
        _,token=preview_credit(submission=item,actor=actor,**values)
        self.assertEqual(before,self.snapshot())
        apply_credit(submission=item,actor=actor,token=token,**values)
        old.refresh_from_db();self.assertFalse(old.is_qualifying)
        self.assertTrue(PersonalTBRMatch.objects.get(submission=item,personal_tbr_book=target).is_qualifying)
        self.assertTrue(AuditEvent.objects.filter(action='submission.credit_reassigned').exists())
        before=self.snapshot()
        with self.assertRaises(ValidationError):apply_credit(submission=item,actor=actor,token=token,**values)
        self.assertEqual(before,self.snapshot())

    def test_reassignment_failure_restores_original_match(self):
        actor=self.admin();item=self.submission()
        old=PersonalTBRMatch.objects.get(submission=item,is_qualifying=True)
        target=PersonalTBRBook.objects.get(personal_tbr=self.tbr,position=2)
        values={'domain':'tbr','operation':'reassign','source_entry_id':old.personal_tbr_book_id,
                'entry_id':target.pk,'reason':'Correct selection.','acknowledge':True}
        from . import administrative_matching as service
        operate=service._operate
        def fail_destination(*args,**kwargs):
            if kwargs['operation']!='reverse': raise ValidationError('Destination became unavailable.')
            return operate(*args,**kwargs)
        before=self.snapshot()
        _,token=preview_credit(submission=item,actor=actor,**values)
        with patch.object(service,'_operate',side_effect=fail_destination):
            with self.assertRaises(ValidationError):preview_credit(submission=item,actor=actor,**values)
        self.assertEqual(before,self.snapshot())

    def test_reassignment_apply_failure_rolls_back_reversal(self):
        actor=self.admin();item=self.submission()
        old=PersonalTBRMatch.objects.get(submission=item,is_qualifying=True)
        target=PersonalTBRBook.objects.get(personal_tbr=self.tbr,position=2)
        values={'domain':'tbr','operation':'reassign','source_entry_id':old.personal_tbr_book_id,
                'entry_id':target.pk,'reason':'Correct selection.','acknowledge':True}
        _,token=preview_credit(submission=item,actor=actor,**values)
        from . import administrative_matching as service
        operate=service._operate
        def fail_destination(*args,**kwargs):
            if kwargs['operation']!='reverse':raise ValidationError('Destination changed.')
            return operate(*args,**kwargs)
        before=self.snapshot()
        with patch.object(service,'_operate',side_effect=fail_destination):
            with self.assertRaises(ValidationError):
                apply_credit(submission=item,actor=actor,token=token,**values)
        self.assertEqual(before,self.snapshot())
