"""Combined initial edits and protected actions through the same book workspace."""
from copy import copy
from unittest.mock import patch
from django.core.exceptions import ValidationError
from django.test import TransactionTestCase, TestCase
from django.urls import reverse
from . import test_book_audit as audit_fixture
from . import test_staff_qualification_corrections as correction_fixture
from .models import BookSubmission, ThemeClaim, ImmersiveRequest, AuditEvent, BotmBook, BotmMatch
from .administrative_matching import preview_credit, apply_credit

class CombinedInitialAuditTests(TestCase):
    setUp = audit_fixture.BookAuditTests.setUp
    prepare_pending = audit_fixture.BookAuditTests.prepare_pending
    audit_url = audit_fixture.BookAuditTests.audit_url
    payload = audit_fixture.BookAuditTests.payload
    protected = audit_fixture.BookAuditTests.protected
    def prompt(self, number=1, kind='bingo', **values):
        result=audit_fixture.BookAuditTests.prompt(self,number=number,kind=kind,**values)
        if number==1 and kind=='bingo':
            self.alternative=audit_fixture.BookAuditTests.prompt(self,number=3,kind=kind,
                description='Read a book set in a library.')
        return result
    token = audit_fixture.BookAuditTests.token
    settings = audit_fixture.BookAuditTests.settings
    pending = audit_fixture.BookAuditTests.pending

    def edited_payload(self):
        self.prepare_pending()
        data=self.payload(status='approved')
        data.update({'book-title':'Corrected reader title','book-author':self.book.author,
            'book-book_format':self.book.book_format,'book-recorded_pages':400,
            'book-completed_on':str(self.book.completed_on),'book-reference_url':'https://example.invalid/corrected',
            'book-themes':list(self.book.theme_claims.values_list('theme_id',flat=True)),
            'book-bingo_prompt':self.bingo.pk,'book-scavenger_prompt':self.scavenger.pk})
        return data

    def test_edit_and_all_five_decisions_commit_together(self):
        data=self.edited_payload()
        destination=self.alternative
        data['book-bingo_prompt']=destination.pk
        request=self.book.immersive_requests.get()
        data.update({'claims-0-status':'approved',f'immersive_{request.pk}':'approved',
                     'prompt_bingo':'qualified','prompt_scavenger':'rejected',
                     'prompt_reason_scavenger':'This book does not satisfy this prompt.'})
        response=self.client.post(self.audit_url(),data)
        self.assertEqual(response.status_code,302)
        self.book.refresh_from_db()
        self.assertEqual((self.book.title,self.book.submitted_pages,self.book.approved_pages),
                         ('Corrected reader title',400,368))
        request.refresh_from_db();self.assertEqual(request.status,'approved')
        self.assertEqual(self.book.theme_claims.filter(status='pending').count(),1)
        self.assertTrue(self.book.prompt_claims.filter(is_current=True,prompt=destination,state='qualified').exists())

    def test_new_theme_selection_has_an_explicit_independent_decision(self):
        from .models import MonthTheme
        data=self.edited_payload()
        theme=MonthTheme.objects.create(month=self.month,name='New Theme',starts_on=self.month.starts_on,ends_on=self.month.ends_on)
        data['book-themes'].append(theme.pk)
        data[f'book-new_theme_decision_{theme.pk}']='approved'
        self.assertEqual(self.client.post(self.audit_url(),data).status_code,302)
        self.assertTrue(self.book.theme_claims.filter(theme=theme,status='approved').exists())
        self.assertEqual(self.book.theme_claims.filter(status='pending').count(),2)

    def test_edit_and_invalid_secondary_roll_back_everything(self):
        data=self.edited_payload()
        request=self.book.immersive_requests.get()
        data[f'immersive_{request.pk}']='approved'
        before=self.protected()
        with patch('core.immersive.review_immersive',side_effect=ValidationError('Eligibility changed.')):
            response=self.client.post(self.audit_url(),data)
        self.assertEqual(response.status_code,200)
        self.assertEqual(self.protected(),before)

    def test_stale_initial_edit_cannot_bypass_original_review_token(self):
        data=self.edited_payload()
        BookSubmission.objects.filter(pk=self.book.pk).update(author='Concurrent staff correction')
        before=self.protected()
        self.assertContains(self.client.post(self.audit_url(),data),'Nothing was saved')
        self.assertEqual(self.protected(),before)

    def test_removed_theme_cannot_be_simultaneously_approved(self):
        data=self.edited_payload()
        data['book-themes']=[self.book.theme_claims.last().theme_id]
        data['claims-0-status']='approved'
        before=self.protected()
        self.assertContains(self.client.post(self.audit_url(),data),'Nothing was saved')
        self.assertEqual(self.protected(),before)

    def test_unchanged_secondary_decisions_survive_metadata_edits(self):
        data=self.edited_payload()
        data['status']=''
        old=list(self.book.theme_claims.values())
        self.assertEqual(self.client.post(self.audit_url(),data).status_code,302)
        self.book.refresh_from_db();self.assertEqual(self.book.status,'pending')
        self.assertEqual(list(self.book.theme_claims.values()),old)
        self.assertTrue(self.book.immersive_requests.filter(status='pending',reviewed_by=None).exists())

class InlineProtectedWorkspaceTests(TransactionTestCase):
    setUp=correction_fixture.StaffQualificationCorrectionTests.setUp
    admin=correction_fixture.StaffQualificationCorrectionTests.admin
    submission=correction_fixture.StaffQualificationCorrectionTests.submission
    setup_immersive=correction_fixture.StaffQualificationCorrectionTests.setup_immersive
    snapshot=correction_fixture.StaffQualificationCorrectionTests.snapshot

    def audit_url(self):
        return reverse('submission-review',args=[self.month.group.slug,self.month.pk,self.item.pk])

    def test_inline_missed_immersive_preview_apply_revoke(self):
        self.setup_immersive();self.client.force_login(self.actor)
        before=self.snapshot()
        data={'audit_action':'immersive-preview','ir-operation':'add','ir-reason':'Reader omitted the selection.'}
        response=self.client.post(self.audit_url(),data)
        self.assertContains(response,'Confirm add')
        self.assertEqual(self.snapshot(),before)
        token=response.context['protected_immersive']['form']['preview_token'].value()
        data.update({'audit_action':'immersive-apply','ir-preview_token':token,'ir-confirm':'on'})
        self.assertEqual(self.client.post(self.audit_url(),data).status_code,302)
        request=ImmersiveRequest.objects.get(submission=self.item)
        self.assertEqual((request.requester_id,request.reviewed_by_id),(self.actor.pk,self.actor.pk))
        data={'audit_action':'immersive-preview','ir-operation':'revoke','ir-request_id':request.pk,
              'ir-reason':'The qualification was entered incorrectly.'}
        before=self.snapshot()
        response=self.client.post(self.audit_url(),data)
        self.assertContains(response,'Confirm remove')
        self.assertEqual(self.snapshot(),before)

    def test_inline_book_preview_keeps_recorded_and_approved_pages_distinct(self):
        self.setup_immersive();self.client.force_login(self.actor)
        response=self.client.get(self.audit_url())
        form=response.context['protected_books']['form']
        data={form.add_prefix(name):form[name].value() for name in form.fields if form[name].value() is not None}
        data.update({'audit_action':'book-preview','correction-recorded_pages':410,
                     'correction-submitted_pages':375})
        response=self.client.post(self.audit_url(),data)
        self.assertContains(response,'Confirm changes')
        self.assertIsNotNone(response.context['protected_books']['preview'])
        data['correction-preview_token']=response.context['protected_books']['form']['preview_token'].value()
        data.update({'audit_action':'book-apply','correction-confirm_approved':'on'})
        self.assertEqual(self.client.post(self.audit_url(),data).status_code,302)
        self.item.refresh_from_db()
        self.assertEqual((self.item.submitted_pages,self.item.approved_pages),(410,375))

    def test_botm_atomic_reassignment_and_frozen_protection(self):
        self.setup_immersive()
        from .models import ChallengeMonth
        from .botm_matching import synchronize_submission
        ChallengeMonth.objects.filter(pk=self.month.pk).update(botm_enabled=True)
        self.item.refresh_from_db()
        source=BotmBook.objects.create(month=self.month,position=1,title_snapshot=self.item.title,author_snapshot=self.item.author,page_count_snapshot=350)
        BotmBook.objects.create(month=self.month,position=2,title_snapshot='Other BOTM',author_snapshot='Other author',page_count_snapshot=350)
        synchronize_submission(self.item)
        old=BotmMatch.objects.get(submission=self.item,is_qualifying=True)
        target=BotmBook.objects.get(month=self.month,position=2)
        values={'domain':'botm','operation':'reassign','source_entry_id':old.botm_book_id,
                'entry_id':target.pk,'reason':'Correct BOTM selection.','acknowledge':True}
        _,token=preview_credit(submission=self.item,actor=self.actor,**values)
        apply_credit(submission=self.item,actor=self.actor,token=token,**values)
        old.refresh_from_db();self.assertFalse(old.is_qualifying)
        self.assertTrue(BotmMatch.objects.filter(submission=self.item,botm_book=target,is_qualifying=True).exists())
