"""G3A approved-book descriptive edits; no correction requests or scoring changes."""
from datetime import date
from unittest.mock import patch
from django.test import TestCase
from django.core.exceptions import ValidationError, PermissionDenied
from django.urls import reverse
from django.contrib.auth import get_user_model
from . import test_reader_submissions as fixture
from . import reader_submissions as service
from .models import (BookSubmission,AuditEvent,MonthEnrollment,ChallengeMonth,ThemeClaim,MonthTheme,
    PersonalTBRMatch,PersonalTBRCompletionAward,BotmMatch,BotmCompletionAward,ModifierProvenance,ImmersiveRequest,DiscordEventDelivery)

class ReaderApprovedDetailsTests(TestCase):
    setUp=fixture.ReaderSubmissionTests.setUp
    submission=fixture.ReaderSubmissionTests.submission
    url_for=fixture.ReaderSubmissionTests.url_for

    def data(self,book,**changes):
        data={field:('' if getattr(book,field) is None else str(getattr(book,field))) for field in service.APPROVED_READER_FIELDS}
        data['version']=service.version(book,self.reader.user);data.update(changes)
        return data

    def protected(self,book):
        row=BookSubmission.objects.values().get(pk=book.pk)
        for field in service.APPROVED_READER_FIELDS:row.pop(field)
        return {'book':row,**{model.__name__:list(model.objects.order_by('pk').values()) for model in (
            ThemeClaim,PersonalTBRMatch,BotmMatch,PersonalTBRCompletionAward,BotmCompletionAward,
            ModifierProvenance,ImmersiveRequest,DiscordEventDelivery,PromptClaim,PromptCompletion)}}

    def save(self,book,**changes):
        return service.save_approved(submission=book,actor=self.reader.user,data=self.data(book,**changes))

    def test_owned_approved_editor_and_simple_save_preserve_credit(self):
        book=self.submission(status='approved');before=self.protected(book)
        response=self.client.get(self.url_for(book,'reader-submission-edit'))
        self.assertContains(response,'Save Changes')
        self.assertNotContains(response,'Find on Hardcover')
        self.assertNotContains(response,'name="reason"')
        self.assertContains(self.client.get(self.url_for(book)),'Edit Submission')
        data=self.data(book,notes='My reading notes',reference_url='https://example.invalid/reference',started_on='2026-10-30')
        response=self.client.post(self.url_for(book,'reader-submission-edit'),data)
        self.assertEqual(response.status_code,302)
        book.refresh_from_db();self.assertEqual(book.notes,'My reading notes')
        self.assertEqual(book.started_on,date(2026,10,30))
        self.assertEqual(before,self.protected(book))
        event=AuditEvent.objects.get(action='submission.reader_edited')
        self.assertEqual(event.actor_id,self.reader.user_id)
        self.assertIn('My reading notes',event.summary)
        self.assertContains(self.client.get(self.url_for(book)),'My reading notes')

    def test_typographic_title_author_and_unqualified_format_are_neutral(self):
        book=self.submission(status='approved');before=self.protected(book)
        with patch('core.scoring.refresh_submission_score',side_effect=AssertionError('No scoring reconciliation')):
            self.save(book,title='DEATH VALLEY!',author='KARIN HALE',book_format='paperback')
        book.refresh_from_db()
        self.assertEqual((book.title,book.author,book.book_format),('DEATH VALLEY!','KARIN HALE','paperback'))
        self.assertEqual(before,self.protected(book))

    def test_catalog_text_can_be_corrected_to_canonical_without_changing_work(self):
        book=self.submission(status='approved',catalog_book=self.book,catalog_edition=self.edition)
        before=self.protected(book)
        self.save(book,title=self.book.title,author=self.book.author)
        book.refresh_from_db();self.assertEqual(book.title,self.book.title)
        self.assertEqual(before,self.protected(book))

    def test_arbitrary_identity_change_requires_review_and_is_atomic(self):
        book=self.submission(status='approved');before=list(BookSubmission.objects.values())
        with self.assertRaises(ValidationError):self.save(book,title='Another book',notes='Must not save partially')
        self.assertEqual(before,list(BookSubmission.objects.values()))
        self.assertFalse(AuditEvent.objects.filter(action='submission.reader_edited').exists())

    def test_completion_date_changes_require_review_even_inside_challenge(self):
        book=self.submission(status='approved');before=list(BookSubmission.objects.values())
        response=self.client.post(self.url_for(book,'reader-submission-edit'),self.data(book,completed_on='2026-11-04',notes='Do not save'))
        self.assertContains(response,'This change needs review')
        self.assertEqual(before,list(BookSubmission.objects.values()))

    def test_invalid_start_date_rejected_without_writes(self):
        book=self.submission(status='approved');before=list(BookSubmission.objects.values())
        with self.assertRaises(ValidationError):self.save(book,started_on='2026-11-04')
        self.assertEqual(before,list(BookSubmission.objects.values()))

    def test_forged_scoring_or_qualification_fields_rejected(self):
        book=self.submission(status='approved');before=list(BookSubmission.objects.values())
        for key,value in [('approved_pages',999),('submitted_pages',999),('status','pending'),('themes','1'),('review_notes','staff only'),('catalog_book_id',self.book.pk),('participant_id',999)]:
            with self.subTest(key=key),self.assertRaises(ValidationError):self.save(book,notes='Do not save',**{key:value})
            self.assertEqual(before,list(BookSubmission.objects.values()))

    def test_nonowner_staff_and_other_reader_cannot_use_reader_path(self):
        book=self.submission(status='approved')
        other=get_user_model().objects.create_user('other-reader')
        for actor in (other,get_user_model().objects.create_user('root',is_superuser=True)):
            with self.assertRaises(PermissionDenied):service.save_approved(submission=book,actor=actor,data=self.data(book,notes='No'))
            self.client.force_login(actor)
            self.assertEqual(self.client.get(self.url_for(book,'reader-submission-edit')).status_code,403)

    def test_stale_form_and_concurrent_staff_change_do_not_overwrite(self):
        book=self.submission(status='approved');data=self.data(book,notes='Stale')
        BookSubmission.objects.filter(pk=book.pk).update(review_notes='Staff update')
        before=list(BookSubmission.objects.values())
        with self.assertRaises(ValidationError):service.save_approved(submission=book,actor=self.reader.user,data=data)
        self.assertEqual(before,list(BookSubmission.objects.values()))

    def test_lifecycle_and_participation_rechecked_on_submit(self):
        book=self.submission(status='approved');data=self.data(book,notes='No')
        for status in ('completed','archived','draft','upcoming'):
            ChallengeMonth.objects.filter(pk=self.month.pk).update(status=status)
            self.assertFalse(service.can_edit_reader(self.reader.user,service.load(book.pk)))
            with self.assertRaises(PermissionDenied):service.save_approved(submission=book,actor=self.reader.user,data=data)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='active')
        MonthEnrollment.objects.filter(month=self.month,participant=self.reader).update(is_active=False)
        with self.assertRaises(PermissionDenied):service.save_approved(submission=book,actor=self.reader.user,data=data)

    def test_finalizing_book_remains_editable_but_rejected_or_voided_does_not(self):
        book=self.submission(status='approved')
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='finalizing')
        book.refresh_from_db()
        self.save(book,notes='Finalizing note')
        for fields in ({'status':'rejected'},{'status':'approved','is_removed':True}):
            BookSubmission.objects.filter(pk=book.pk).update(**fields)
            with self.assertRaises(PermissionDenied):self.save(book,notes='No')

    def test_qualified_format_is_disabled_and_forged_change_rejected(self):
        book=self.submission(status='approved')
        theme=MonthTheme.objects.create(month=self.month,name='Theme',starts_on=self.month.starts_on,ends_on=self.month.ends_on)
        ThemeClaim.objects.create(submission=book,theme=theme,status='approved')
        form=service.ApprovedReaderForm(submission=book)
        self.assertTrue(form.fields['book_format'].disabled)
        before=self.protected(book)
        with self.assertRaises(ValidationError):self.save(book,book_format='audio',notes='Do not save')
        self.assertEqual(before,self.protected(book))

    def test_verified_format_cannot_be_changed(self):
        book=self.submission(status='approved',catalog_book=self.book,catalog_edition=self.edition,
            scoring_catalog_edition=self.edition,metadata_pages=384,verification_method='hardcover')
        with self.assertRaises(ValidationError):self.save(book,book_format='audio')
        self.assertTrue(service.ApprovedReaderForm(submission=book).fields['book_format'].disabled)

    def test_replayed_edit_is_stale_and_no_duplicate_history(self):
        book=self.submission(status='approved');data=self.data(book,notes='Once')
        service.save_approved(submission=book,actor=self.reader.user,data=data)
        with self.assertRaises(ValidationError):service.save_approved(submission=book,actor=self.reader.user,data=data)
        self.assertEqual(AuditEvent.objects.filter(action='submission.reader_edited').count(),1)

    def test_save_and_history_are_atomic(self):
        book=self.submission(status='approved');before=list(BookSubmission.objects.values())
        with patch('core.reader_submissions.AuditEvent.objects.create',side_effect=ValidationError('History failed')):
            with self.assertRaises(ValidationError):self.save(book,notes='Must roll back')
        self.assertEqual(before,list(BookSubmission.objects.values()))

    def test_existing_matches_and_frozen_completion_evidence_stay_unchanged(self):
        from .personal_tbr_matching import synchronize_submission
        from django.utils import timezone
        book=self.submission(status='approved',catalog_book=self.book,catalog_edition=self.edition)
        synchronize_submission(book)
        self.assertTrue(book.personal_tbr_matches.filter(is_qualifying=True).exists())
        PersonalTBRCompletionAward.objects.create(personal_tbr=self.tbr,month=self.month,participant=self.reader,
            completion_set_fingerprint='a'*64,qualified_at=timezone.now(),last_qualified_at=timezone.now(),effective_date=book.completed_on)
        before=self.protected(book)
        self.save(book,notes='Keep awards',title=book.title.upper(),author=book.author.upper())
        self.assertEqual(before,self.protected(book))

    def test_match_fingerprint_change_needs_review_even_for_canonical_catalog_text(self):
        from .personal_tbr_matching import synchronize_submission
        book=self.submission(status='approved',catalog_book=self.book,catalog_edition=self.edition)
        synchronize_submission(book)
        before=self.protected(book)
        with self.assertRaises(ValidationError):self.save(book,title=self.book.title,author=self.book.author)
        self.assertEqual(before,self.protected(book))

    def test_token_cannot_be_used_for_another_book(self):
        first=self.submission(status='approved');second=self.submission(status='approved')
        data=self.data(first,notes='Wrong book')
        with self.assertRaises(ValidationError):service.save_approved(submission=second,actor=self.reader.user,data=data)
        second.refresh_from_db();self.assertEqual(second.notes,'')

    def test_empty_start_and_notes_can_be_removed_without_touching_credit(self):
        book=self.submission(status='approved',started_on=date(2026,10,31),notes='Old')
        before=self.protected(book);self.save(book,started_on='',notes='')
        book.refresh_from_db();self.assertIsNone(book.started_on);self.assertEqual(book.notes,'')
        self.assertEqual(before,self.protected(book))

    def test_pending_editor_still_uses_existing_pending_workflow(self):
        book=self.submission()
        response=self.client.get(self.url_for(book,'reader-submission-edit'))
        self.assertContains(response,'Save Submission')
        self.assertNotContains(response,'Approved Pages and existing credit stay unchanged')


from . import test_book_audit as qualified_fixture
from .models import PromptClaim,PromptCompletion

class ReaderQualifiedApprovedTests(TestCase):
    setUp=qualified_fixture.BookAuditTests.setUp
    token=qualified_fixture.BookAuditTests.token
    prompt=qualified_fixture.BookAuditTests.prompt
    settings=qualified_fixture.BookAuditTests.settings
    pending=qualified_fixture.BookAuditTests.pending
    data=ReaderApprovedDetailsTests.data
    protected=ReaderApprovedDetailsTests.protected

    def test_notes_and_start_preserve_all_pending_qualification_domains(self):
        before=self.protected(self.book)
        prompts=list(PromptClaim.objects.order_by('pk').values())
        data=self.data(self.book,notes='Reader note',started_on=str(self.book.completed_on))
        service.save_approved(submission=self.book,actor=self.reader.user,data=data)
        self.assertEqual(before,self.protected(self.book))
        self.assertEqual(prompts,list(PromptClaim.objects.order_by('pk').values()))

    def test_earned_prompt_identity_cannot_be_silently_invalidated(self):
        from .prompt_scoring import review_prompts
        review_prompts(self.book,self.actor,{'bingo':'qualified','scavenger':'qualified'})
        before=self.protected(self.book)
        prompts=list(PromptClaim.objects.order_by('pk').values())
        for field,value in [('title',self.book.title.upper()),('author',self.book.author.upper()),('book_format','audio')]:
            data=self.data(self.book,**{field:value})
            with self.assertRaises(ValidationError):service.save_approved(submission=self.book,actor=self.reader.user,data=data)
        self.assertEqual(before,self.protected(self.book))
        self.assertEqual(prompts,list(PromptClaim.objects.order_by('pk').values()))
        service.save_approved(submission=self.book,actor=self.reader.user,data=self.data(self.book,notes='Earned credit stays'))
        self.assertEqual(before,self.protected(self.book))

    def test_disabled_identity_fields_preserve_exact_stored_text(self):
        original=self.book.title+' '
        BookSubmission.objects.filter(pk=self.book.pk).update(title=original)
        self.book.refresh_from_db()
        data=self.data(self.book,notes='Only notes')
        for name in service.approved_field_limits(self.book):data.pop(name,None)
        service.save_approved(submission=self.book,actor=self.reader.user,data=data)
        self.book.refresh_from_db();self.assertEqual(self.book.title,original)
