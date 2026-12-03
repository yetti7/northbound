"""D1 only: Reader TBR editability is independent of registration confirmation/closure."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from unittest.mock import patch
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.test import TestCase
from django.urls import reverse
from . import test_personal_tbr_registration as fixture
from .models import (MonthEnrollment,PersonalTBR,PersonalTBRBook,ChallengeMonth,
                     ChallengeSignupAnswer,AuditEvent,PersonalTBRMatch)
from .personal_tbr import (can_edit_reader_tbr,save_reader_challenge_tbr,
                          reader_tbr_version,replace_draft_personal_tbr)

class ReaderTbrLockingTests(TestCase):
    payload=fixture.PersonalTbrRegistrationTests.payload

    def setUp(self):
        fixture.PersonalTbrRegistrationTests.setUp(self)
        self.start=datetime(2026,12,2,0,0,tzinfo=ZoneInfo(self.group.timezone))
        self.before=self.start-timedelta(microseconds=1)
        self.month.starts_at=self.start
        self.month.ends_on=self.start.date()+timedelta(days=30)
        self.month.save(update_fields=['starts_at','starts_on','ends_on'])
        self.enrollment=MonthEnrollment.objects.create(month=self.month,participant=self.reader)
        self.tbr=PersonalTBR.objects.create(enrollment=self.enrollment)
        self.first=PersonalTBRBook.objects.create(personal_tbr=self.tbr,position=1,title_snapshot='Original',author_snapshot='Writer')
        self.kept=PersonalTBRBook.objects.create(personal_tbr=self.tbr,position=3,title_snapshot='Keep this',author_snapshot='Writer')
        self.tbr.confirmed_at=self.start-timedelta(days=5)
        self.tbr.save(update_fields=['confirmed_at'])
        self.edit_url=reverse('personal-tbr-edit',args=[self.group.slug,self.month.pk])
        self.detail_url=reverse('personal-tbr-detail',args=[self.group.slug,self.month.pk])

    def values(self, title='Replacement'):
        return [{'position':1,'title_snapshot':title,'author_snapshot':'Writer'},
                {'position':2,'title_snapshot':'Keep this','author_snapshot':'Writer'}]

    def save(self, **extra):
        return save_reader_challenge_tbr(enrollment=self.enrollment,actor=self.reader_user,
            books=extra.pop('books',self.values()),version=extra.pop('version',reader_tbr_version(self.tbr)),**extra)

    def snapshot(self):
        return {model.__name__:list(model.objects.order_by('pk').values()) for model in
                (MonthEnrollment,PersonalTBR,PersonalTBRBook,ChallengeSignupAnswer,AuditEvent)}

    def post_data(self, title='Replacement', **extra):
        data=self.payload([{'title':title,'author':'Writer'},{'title':'Keep this','author':'Writer'}])
        data['version']=reader_tbr_version(self.tbr)
        data.update(extra)
        return data

    def test_open_confirmed_and_closed_registration_allow_edit_without_reconfirmation(self):
        for opened in (True,False):
            with self.subTest(registration_open=opened):
                ChallengeMonth.objects.filter(pk=self.month.pk).update(registration_is_open=opened)
                enrollment_before=MonthEnrollment.objects.values().get(pk=self.enrollment.pk)
                confirmed=self.tbr.confirmed_at
                with patch('core.personal_tbr.timezone.now',return_value=self.before):
                    self.assertEqual(self.client.get(self.edit_url).status_code,200)
                    self.assertContains(self.client.get(self.detail_url),'Personal TBR')
                    self.assertEqual(self.client.post(self.edit_url,self.post_data()).status_code,302)
                self.tbr.refresh_from_db()
                self.assertEqual(self.tbr.confirmed_at,confirmed)
                self.assertEqual(MonthEnrollment.objects.values().get(pk=self.enrollment.pk),enrollment_before)
                self.assertEqual(ChallengeMonth.objects.get(pk=self.month.pk).registration_is_open,opened)
                self.kept.refresh_from_db();self.assertEqual(self.kept.position,3)

    def test_exact_timestamp_and_delayed_activation_lock_and_stale_forms_fail(self):
        with patch('core.personal_tbr.timezone.now',return_value=self.before):
            self.assertEqual(self.client.get(self.edit_url).status_code,200)
            data=self.post_data()
        for instant in (self.start,self.start+timedelta(microseconds=1),self.start+timedelta(days=1)):
            with self.subTest(now=instant):
                before=self.snapshot()
                with patch('core.personal_tbr.timezone.now',return_value=instant):
                    self.assertEqual(self.client.post(self.edit_url,data).status_code,403)
                    with self.assertRaises(ValidationError):self.save()
                self.assertEqual(before,self.snapshot())
                self.assertEqual(ChallengeMonth.objects.get(pk=self.month.pk).status,'upcoming')

    def test_early_active_and_all_later_lifecycles_remain_locked(self):
        for status in ('active','finalizing','completed','archived','draft'):
            with self.subTest(status=status):
                ChallengeMonth.objects.filter(pk=self.month.pk).update(status=status)
                before=self.snapshot()
                with patch('core.personal_tbr.timezone.now',return_value=self.before):
                    self.assertEqual(self.client.get(self.edit_url).status_code,403)
                    with self.assertRaises(ValidationError):self.save()
                self.assertEqual(before,self.snapshot())

    def test_unconfirmed_draft_service_cannot_bypass_lock(self):
        other_enrollment=MonthEnrollment.objects.create(month=self.month,participant=self.other)
        for status,instant in [('upcoming',self.start),('active',self.before)]:
            ChallengeMonth.objects.filter(pk=self.month.pk).update(status=status)
            with patch('core.personal_tbr.timezone.now',return_value=instant):
                with self.assertRaises(ValidationError):
                    replace_draft_personal_tbr(enrollment=other_enrollment,books=self.values())
            self.assertFalse(PersonalTBR.objects.filter(enrollment=other_enrollment).exists())

    def test_empty_confirmed_list_can_be_saved_without_resetting_registration(self):
        # Synthetic fixture cleanup uses QuerySet deletion, not a product operation.
        self.tbr.books.all().delete()
        before=MonthEnrollment.objects.values().get(pk=self.enrollment.pk)
        confirmed=self.tbr.confirmed_at
        with patch('core.personal_tbr.timezone.now',return_value=self.before):
            self.save(books=[])
        self.tbr.refresh_from_db()
        self.assertEqual(self.tbr.confirmed_at,confirmed)
        self.assertEqual(before,MonthEnrollment.objects.values().get(pk=self.enrollment.pk))

    def test_catalog_access_after_closure_but_not_after_start(self):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(registration_is_open=False)
        with patch('core.views.get_reader_hardcover_token',return_value='synthetic-only'),patch(
                'core.views._personal_tbr_catalog_response',return_value=JsonResponse({'ok':True})) as lookup:
            with patch('core.personal_tbr.timezone.now',return_value=self.before):
                self.assertEqual(self.client.post(self.catalog_url,{'action':'search'}).status_code,200)
            with patch('core.personal_tbr.timezone.now',return_value=self.start):
                self.assertEqual(self.client.post(self.catalog_url,{'action':'search'}).status_code,409)
            self.assertEqual(lookup.call_count,1)

    def test_owner_only_active_membership_and_enrollment(self):
        before=self.snapshot()
        self.client.force_login(self.other_user)
        with patch('core.personal_tbr.timezone.now',return_value=self.before):
            self.assertEqual(self.client.get(self.edit_url).status_code,403)
            with self.assertRaises(ValidationError):
                save_reader_challenge_tbr(enrollment=self.enrollment,actor=self.other_user,
                    books=self.values(),version=reader_tbr_version(self.tbr))
        self.assertEqual(before,self.snapshot())
        self.client.force_login(self.reader_user)
        MonthEnrollment.objects.filter(pk=self.enrollment.pk).update(is_active=False)
        with patch('core.personal_tbr.timezone.now',return_value=self.before):
            self.assertEqual(self.client.post(self.edit_url,self.post_data()).status_code,403)

    def test_stale_list_version_is_rejected_without_changes(self):
        old=reader_tbr_version(self.tbr)
        with patch('core.personal_tbr.timezone.now',return_value=self.before):
            self.save()
            before=self.snapshot()
            with self.assertRaises(ValidationError):self.save(version=old)
            self.assertEqual(before,self.snapshot())

    def test_missing_timestamp_uses_lifecycle_without_new_timezone_fallback(self):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(starts_at=None)
        with patch('core.personal_tbr.timezone.now',return_value=self.start+timedelta(days=1)):
            self.assertEqual(self.client.get(self.edit_url).status_code,200)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='active')
        self.assertEqual(self.client.get(self.edit_url).status_code,403)

    def test_registration_opened_before_boundary_cannot_save_tbr_after_start(self):
        self.client.force_login(self.other_user)
        with patch('core.personal_tbr.timezone.now',return_value=self.before):
            response=self.client.post(self.register_url,self.payload([{'title':'Before start','author':'Writer'}]))
            self.assertContains(response,'Registration Summary')
        before=self.snapshot()
        with patch('core.personal_tbr.timezone.now',return_value=self.start):
            self.assertEqual(self.client.post(self.confirm_url).status_code,302)
        self.assertEqual(before,self.snapshot())
        self.assertFalse(MonthEnrollment.objects.filter(month=self.month,participant=self.other).exists())

    def test_reference_history_is_preserved_even_if_upcoming(self):
        # A pending matching reference is enough to protect the affected entry.
        from .models import BookSubmission
        book=BookSubmission.objects.create(month=self.month,participant=self.reader,title='Original',author='Writer',
            book_format='ebook',submitted_pages=100,completed_on=self.start.date())
        PersonalTBRMatch.objects.create(month=self.month,participant=self.reader,submission=book,
            personal_tbr_book=self.first,tbr_title_snapshot='Original',tbr_author_snapshot='Writer',
            submission_title_snapshot='Original',submission_author_snapshot='Writer',method='normalized_title_author',status='pending_review',evidence_summary='Synthetic reference')
        before=self.snapshot()
        with patch('core.personal_tbr.timezone.now',return_value=self.before):
            with self.assertRaises(ValidationError):self.save()
        self.assertEqual(before,self.snapshot())

    def test_concurrent_entry_edit_invalidates_reader_form_without_touching_parent(self):
        version=reader_tbr_version(self.tbr)
        PersonalTBRBook.objects.filter(pk=self.kept.pk).update(title_snapshot='Staff corrected title')
        before=self.snapshot()
        with patch('core.personal_tbr.timezone.now',return_value=self.before):
            with self.assertRaises(ValidationError):self.save(version=version)
        self.assertEqual(before,self.snapshot())

    def test_crossing_boundary_during_save_rolls_back(self):
        before=self.snapshot()
        with patch('core.personal_tbr.can_edit_reader_tbr',side_effect=[True,False]):
            with self.assertRaises(ValidationError):self.save()
        self.assertEqual(before,self.snapshot())

    def test_first_list_for_registered_reader_does_not_modify_registration(self):
        other_enrollment=MonthEnrollment.objects.create(month=self.month,participant=self.other)
        before=MonthEnrollment.objects.values().get(pk=other_enrollment.pk)
        with patch('core.personal_tbr.timezone.now',return_value=self.before):
            saved=save_reader_challenge_tbr(enrollment=other_enrollment,actor=self.other_user,
                books=[],version=reader_tbr_version(None))
        self.assertIsNotNone(saved.confirmed_at)
        self.assertEqual(before,MonthEnrollment.objects.values().get(pk=other_enrollment.pk))

    def test_existing_staff_service_still_operates_during_active_challenge(self):
        from django.contrib.auth import get_user_model
        from .personal_tbr import save_staff_challenge_tbr, staff_tbr_version
        actor=get_user_model().objects.create_user('d1-platform',is_superuser=True)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='active')
        saved=save_staff_challenge_tbr(enrollment=self.enrollment,actor=actor,
            books=self.values(),version=staff_tbr_version(self.tbr))
        self.assertEqual(saved.confirmed_at,self.tbr.confirmed_at)

    def test_limit_and_duplicate_validation_do_not_mutate_confirmed_list(self):
        before=self.snapshot()
        for books in ([{'position':n+1,'title_snapshot':str(n),'author_snapshot':'Writer'} for n in range(10)],
                      [{'position':1,'title_snapshot':'Duplicate','author_snapshot':'Writer'},
                       {'position':2,'title_snapshot':'Duplicate','author_snapshot':'Writer'}]):
            with patch('core.personal_tbr.timezone.now',return_value=self.before):
                with self.assertRaises(ValidationError):self.save(books=books)
            self.assertEqual(before,self.snapshot())

    def test_frozen_completion_history_blocks_selection_changes(self):
        from .models import PersonalTBRCompletionAward
        award=PersonalTBRCompletionAward.objects.create(personal_tbr=self.tbr,month=self.month,participant=self.reader,
            completion_set_fingerprint='a'*64,qualified_at=self.before,last_qualified_at=self.before,effective_date=self.start.date())
        evidence=PersonalTBRCompletionAward.objects.values().get(pk=award.pk)
        before=self.snapshot()
        with patch('core.personal_tbr.timezone.now',return_value=self.before):
            with self.assertRaisesMessage(ValidationError,'frozen completion'):self.save()
        self.assertEqual(before,self.snapshot())
        self.assertEqual(evidence,PersonalTBRCompletionAward.objects.values().get(pk=award.pk))

    def test_equivalent_utc_instant_obeys_group_timezone_boundary(self):
        from datetime import timezone as datetime_timezone
        instant=self.start.astimezone(datetime_timezone.utc)
        before=self.snapshot()
        with patch('core.personal_tbr.timezone.now',return_value=instant):
            self.assertEqual(self.client.post(self.edit_url,self.post_data()).status_code,403)
        self.assertEqual(before,self.snapshot())
