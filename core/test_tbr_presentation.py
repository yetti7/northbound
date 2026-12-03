"""D4 presentation only: locking copy, action clarity and protected states."""
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from .personal_tbr import reader_tbr_version
from . import test_reader_tbr_locking as reader_fixture
from . import test_staff_tbr_entries as staff_fixture
from .models import (PersonalTBR,PersonalTBRBook,PersonalTBRCompletionAward,PersonalTBRMatch,
                     BookSubmission,MonthEnrollment,ChallengeMonth,AuditEvent)

def snapshot():
    return {m.__name__:list(m.objects.order_by('pk').values()) for m in
        (PersonalTBR,PersonalTBRBook,PersonalTBRCompletionAward,PersonalTBRMatch,
         BookSubmission,MonthEnrollment,AuditEvent)}

class ReaderTbrPresentationTests(TestCase):
    setUp=reader_fixture.ReaderTbrLockingTests.setUp

    def get(self,url):
        with patch('core.personal_tbr.timezone.now',return_value=self.before):
            return self.client.get(url)

    def action_url(self,action):
        return reverse('personal-tbr-entry-add',args=[self.group.slug,self.month.pk]) if action=='add' else reverse(
            'personal-tbr-entry',args=[self.group.slug,self.month.pk,self.first.pk,action])

    def test_registration_closed_still_describes_editable_reader_window_and_group_timestamp(self):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(registration_is_open=False)
        before=snapshot()
        response=self.get(self.detail_url)
        self.assertContains(response,'Registration Closed')
        self.assertContains(response,'tbr-registration-state')
        self.assertContains(response,'Reader Open')
        self.assertContains(response,'Dec 2, 2026, 12:00 AM EST')
        self.assertNotContains(response,'whichever happens first')
        self.assertContains(response,'css/tbr_management.css')
        self.assertEqual(before,snapshot())

    def test_boundary_and_early_active_render_locked_without_entry_controls(self):
        for status,instant in [('upcoming',self.start),('active',self.before)]:
            ChallengeMonth.objects.filter(pk=self.month.pk).update(status=status)
            before=snapshot()
            with patch('core.personal_tbr.timezone.now',return_value=instant):
                response=self.client.get(self.detail_url)
            self.assertContains(response,'Reader Locked')
            for action in ('edit','replace','remove'):
                self.assertNotContains(response,self.action_url(action))
            self.assertEqual(before,snapshot())

    def test_actions_have_book_context_and_single_entry_labels(self):
        response=self.get(self.detail_url)
        for action in ('Edit','Replace','Remove'):
            self.assertContains(response,'aria-label="'+action+' Original"')
        for action,label in [('add','Add Book'),('edit','Save Changes'),('replace','Replace Book'),('remove','Remove Book')]:
            before=snapshot()
            response=self.get(self.action_url(action))
            self.assertContains(response,label)
            self.assertContains(response,'name="version"')
            self.assertContains(response,'css/tbr_management.css')
            self.assertEqual(before,snapshot())

    def test_protected_entry_shows_reason_and_hides_mutating_actions(self):
        submission=BookSubmission.objects.create(month=self.month,participant=self.reader,title='Reference',author='Writer',
            completed_on=self.start.date(),book_format='ebook',submitted_pages=100)
        PersonalTBRMatch.objects.create(month=self.month,participant=self.reader,submission=submission,
            personal_tbr_book=self.first,method='normalized_title_author',status='pending_review',
            tbr_title_snapshot='Original',tbr_author_snapshot='Writer',
            submission_title_snapshot='Reference',submission_author_snapshot='Writer')
        before=snapshot()
        response=self.get(self.detail_url)
        self.assertContains(response,'Protected')
        self.assertContains(response,'pending')
        self.assertNotContains(response,self.action_url('remove'))
        self.assertEqual(before,snapshot())

    def test_frozen_list_has_no_full_editor_or_unavailable_save_controls(self):
        PersonalTBRCompletionAward.objects.create(personal_tbr=self.tbr,month=self.month,participant=self.reader,
            completion_set_fingerprint='d'*64,qualified_at=self.before,last_qualified_at=self.before,effective_date=self.start.date())
        before=snapshot()
        detail=self.get(self.detail_url)
        self.assertNotContains(detail,'Edit full list')
        response=self.get(self.edit_url)
        self.assertContains(response,'frozen completion history')
        self.assertContains(response,'Reader Locked')
        self.assertNotContains(response,'data-tbr-registration')
        self.assertEqual(before,snapshot())

    def test_full_list_explains_unavailable_add_but_keeps_individual_actions(self):
        self.tbr.confirmed_at=None
        for n in (2,4,5,6,7,8,9):
            PersonalTBRBook.objects.create(personal_tbr=self.tbr,position=n,title_snapshot='Book '+str(n),author_snapshot='Writer')
        before=snapshot()
        response=self.get(self.detail_url)
        self.assertContains(response,'9 / 9 selected')
        self.assertNotContains(response,self.action_url('add'))
        self.assertContains(response,self.action_url('replace'))
        self.assertEqual(before,snapshot())

    def test_invalid_entry_error_is_accessible_and_preserves_state(self):
        data={'version':reader_tbr_version(self.tbr),
            'tbr-books-TOTAL_FORMS':'1','tbr-books-INITIAL_FORMS':'0','tbr-books-MAX_NUM_FORMS':'1',
            'tbr-books-0-title_snapshot':'Keep this','tbr-books-0-author_snapshot':'Writer'}
        before=snapshot()
        with patch('core.personal_tbr.timezone.now',return_value=self.before):
            response=self.client.post(self.action_url('replace'),data)
        self.assertContains(response,'role="alert"')
        self.assertEqual(before,snapshot())

    def test_no_timestamp_message_uses_existing_active_transition_rule(self):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(starts_at=None)
        before=snapshot()
        response=self.get(self.detail_url)
        self.assertContains(response,'Starts not configured')
        self.assertContains(response,'Starts not configured')
        self.assertNotContains(response,'whichever happens first')
        self.assertEqual(before,snapshot())

    def test_empty_confirmed_list_has_actionable_neutral_copy(self):
        self.tbr.books.all().delete()
        before=snapshot()
        response=self.get(self.detail_url)
        self.assertContains(response,'No books selected.')
        self.assertContains(response,'Add Book')
        self.assertNotContains(response,'locked Personal TBR')
        self.assertEqual(before,snapshot())

class StaffTbrPresentationTests(TestCase):
    setUp=staff_fixture.StaffTbrEntryTests.setUp
    entry_url=staff_fixture.StaffTbrEntryTests.entry_url

    def test_confirmed_selection_is_not_presented_as_reading_completion(self):
        before=snapshot()
        response=self.client.get(self.url)
        self.assertContains(response,'Confirmed')
        self.assertContains(response,'Confirmed')
        self.assertContains(response,'Reader Locked')
        self.assertContains(response,'Add Book')
        self.assertNotContains(response,'This TBR is complete.')
        self.assertNotContains(response,'data-tbr-registration')
        self.assertEqual(before,snapshot())

    def test_unconfirmed_list_confirmation_label_keeps_existing_operation_value(self):
        PersonalTBR.objects.filter(pk=self.tbr.pk).update(confirmed_at=None)
        before=snapshot()
        response=self.client.get(self.url)
        self.assertContains(response,'Confirm 9-book list')
        self.assertContains(response,'name="action" value="complete"')
        self.assertContains(response,'name="action" value="save"')
        self.assertEqual(before,snapshot())

    def test_frozen_staff_list_hides_bulk_editor_and_explains_existing_protected_path(self):
        PersonalTBRCompletionAward.objects.create(personal_tbr=self.tbr,month=self.month,participant=self.reader,
            completion_set_fingerprint='e'*64,qualified_at=timezone.now(),
            last_qualified_at=timezone.now(),effective_date=self.month.starts_on)
        before=snapshot()
        response=self.client.get(self.url)
        self.assertNotContains(response,'data-tbr-registration')
        self.assertContains(response,'Replace')
        protected=self.client.get(self.entry_url('edit'))
        self.assertContains(protected,'Save Changes')
        self.assertContains(protected,'name="version"')
        self.assertEqual(before,snapshot())

    def test_platform_directory_uses_shared_responsive_cards_and_separate_lock_status(self):
        root=get_user_model().objects.create_user('d4-root',is_superuser=True)
        self.client.force_login(root)
        before=snapshot()
        response=self.client.get(reverse('platform-tbr-management'))
        self.assertContains(response,'class="tbr-directory"')
        self.assertContains(response,'css/tbr_management.css')
        self.assertContains(response,'Reader Locked')
        self.assertContains(response,'Confirmed')
        self.assertContains(response,'aria-label="Manage TBR for')
        self.assertContains(response,'aria-label="TBR management pages"')
        self.assertEqual(before,snapshot())

    def test_platform_search_keeps_query_and_empty_guidance(self):
        root=get_user_model().objects.create_user('d4-search-root',is_superuser=True)
        self.client.force_login(root)
        response=self.client.get(reverse('platform-tbr-management'),{'q':'No such Challenge & Reader'})
        self.assertContains(response,'No eligible TBR enrollments found.')
        self.assertContains(response,'value="No such Challenge &amp; Reader"')
