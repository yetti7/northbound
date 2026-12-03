"""E2: contextual restrictions and owner-aware navigation, without scoring changes."""
from unittest.mock import patch
from django.test import TestCase
from django.urls import reverse
from .test_submission_hotfix import SubmissionHotfixTests
from .test_reader_submissions import ReaderSubmissionTests
from .reader_corrections import RequestForm
from .reader_submissions import version
from .models import ReaderCorrectionRequest


class ReaderUsabilityTests(TestCase):
    setUp = SubmissionHotfixTests.setUp
    submission = ReaderSubmissionTests.submission

    def test_exclusive_unavailable_action_is_explained_and_not_offered(self):
        book = self.submission(status='approved')
        url = reverse('reader-correction-request', args=['hotfix', self.month.pk, book.pk])
        with patch('core.bingo_tbr.tbr_allowed', return_value=False):
            response = self.client.get(url, {'domain': 'tbr'})
            self.assertContains(response, 'allows Bingo or Personal TBR')
            self.assertNotContains(response, '>Request Correction</button>')
            response = self.client.post(url, {'domain': 'tbr', 'operation': 'add',
                'target': self.tbr.books.first().pk, 'version': version(book, self.reader.user)})
            self.assertEqual(response.status_code, 200)
            self.assertFalse(ReaderCorrectionRequest.objects.exists())

    def test_existing_eligible_correction_controls_remain_available(self):
        book = self.submission(status='approved')
        with patch('core.bingo_tbr.tbr_allowed', return_value=True):
            form = RequestForm(book=book, domain='tbr')
            self.assertFalse(form.unavailable_reason)
            self.assertIn(('remove', 'Remove qualification'), form.fields['operation'].choices)
            self.assertTrue(form.fields['target'].queryset.exists())

    def test_owner_challenge_and_stats_book_links_open_reader_workspace(self):
        book = self.submission(status='approved')
        expected = reverse('reader-submission', args=['hotfix', self.month.pk, book.pk])
        for url in (reverse('month-detail', args=['hotfix', self.month.pk]), reverse('my-stats')):
            response = self.client.get(url)
            self.assertContains(response, 'href="' + expected + '"')
