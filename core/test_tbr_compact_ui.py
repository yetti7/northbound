"""Focused compact TBR presentation regressions."""
from unittest.mock import patch
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from . import test_tbr_presentation as fixtures
from .models import PersonalTBR, ChallengeMonth

class ReaderCompactTests(TestCase):
    setUp=fixtures.ReaderTbrPresentationTests.setUp
    get=fixtures.ReaderTbrPresentationTests.get
    action_url=fixtures.ReaderTbrPresentationTests.action_url

    def test_confirmed_default_list_is_compact_and_read_only(self):
        before=fixtures.snapshot()
        response=self.get(self.detail_url)
        for text in ('Reader Open','Confirmed','2 / 9 selected','Dec 2, 2026, 12:00 AM EST','Updated','Original','Keep this','Unused','Add Book'):
            self.assertContains(response,text)
        for text in ('data-tbr-registration','Legacy list setup','Search Hardcover','Registration confirmation and registration closure'):
            self.assertNotContains(response,text)
        self.assertContains(response,'class="button primary"',count=1)
        self.assertEqual(before,fixtures.snapshot())

    def test_empty_confirmed_list(self):
        self.tbr.books.all().delete()
        response=self.get(self.detail_url)
        self.assertContains(response,'No books selected.')
        self.assertContains(response,'Add Book')
        self.assertNotContains(response,'data-tbr-registration')

    def test_legacy_route_is_collapsed_only_when_needed(self):
        response=self.get(self.edit_url)
        self.assertNotContains(response,'data-tbr-registration')
        PersonalTBR.objects.filter(pk=self.tbr.pk).update(confirmed_at=None)
        response=self.get(self.edit_url)
        self.assertContains(response,'<details class="tbr-legacy">')
        self.assertContains(response,'data-tbr-registration')
        self.assertNotContains(response,'Search Hardcover')

    def test_entry_fields_and_catalog_are_operation_specific(self):
        for operation in ('add','replace','edit','remove'):
            response=self.get(self.action_url(operation))
            self.assertEqual(response.status_code,200)
            if operation in ('add','replace'):
                self.assertContains(response,'Search Hardcover')
                self.assertContains(response,'Enter manually')
            else:
                self.assertNotContains(response,'Search Hardcover')
                self.assertNotContains(response,'Enter manually')
            if operation=='remove':
                self.assertNotContains(response,'name="tbr-books-0-title_snapshot"')

    def test_closed_registration_stays_open_and_boundary_hides_actions(self):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(registration_is_open=False)
        self.assertContains(self.get(self.detail_url),'Reader Open')
        with patch('core.personal_tbr.timezone.now',return_value=self.start):
            response=self.client.get(self.detail_url)
        self.assertContains(response,'Reader Locked')
        self.assertNotContains(response,self.action_url('remove'))

class StaffCompactTests(TestCase):
    setUp=fixtures.StaffTbrPresentationTests.setUp
    entry_url=fixtures.StaffTbrPresentationTests.entry_url

    def test_staff_default_has_individual_actions_not_bulk(self):
        before=fixtures.snapshot()
        response=self.client.get(self.url)
        for text in ('Reader Locked','Confirmed','2 / 9 selected','Add Book','tbr-compact-list'):
            self.assertContains(response,text)
        for operation in ('edit','replace','remove'):
            self.assertContains(response,self.entry_url(operation))
        self.assertNotContains(response,'data-tbr-registration')
        self.assertEqual(before,fixtures.snapshot())

    def test_staff_unconfirmed_legacy_is_collapsed(self):
        PersonalTBR.objects.filter(pk=self.tbr.pk).update(confirmed_at=None)
        response=self.client.get(self.url)
        self.assertContains(response,'<details class="tbr-legacy">')
        self.assertContains(response,'name="action" value="complete"')
        self.assertNotContains(response,'Search Hardcover')

    def test_platform_summary(self):
        root=get_user_model().objects.create_user('compact-root',is_superuser=True)
        self.client.force_login(root)
        before=fixtures.snapshot()
        response=self.client.get(reverse('platform-tbr-management'))
        for text in ('Reader Locked','Confirmed','2 / 9 selected','Manage TBR'):
            self.assertContains(response,text)
        self.assertNotContains(response,'Reader lock and staff correction access are separate')
        self.assertEqual(before,fixtures.snapshot())

class ProtectionCompactTests(TestCase):
    setUp=fixtures.StaffTbrPresentationTests.setUp
    entry_url=fixtures.StaffTbrPresentationTests.entry_url

    def test_frozen_protection_is_on_entries_and_bulk_stays_hidden(self):
        from .models import PersonalTBRCompletionAward
        from django.utils import timezone
        PersonalTBRCompletionAward.objects.create(personal_tbr=self.tbr,month=self.month,participant=self.reader,
            completion_set_fingerprint='f'*64,qualified_at=timezone.now(),last_qualified_at=timezone.now(),effective_date=self.month.starts_on)
        before=fixtures.snapshot()
        response=self.client.get(self.url)
        self.assertContains(response,'aria-label="Edit ',count=2)
        self.assertContains(response,'Replace')
        self.assertNotContains(response,'data-tbr-registration')
        self.assertContains(response,self.entry_url('remove'))
        summary=response.content.decode().split('aria-label="TBR status"',1)[1].split('<ul',1)[0]
        self.assertNotIn('frozen completion',summary)
        self.assertEqual(before,fixtures.snapshot())
