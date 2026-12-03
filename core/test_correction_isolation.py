"""Coordinated B/C checkpoint 1: unrelated Theme decisions and attribution."""
from django.test import TransactionTestCase
from . import test_submission_corrections as fixture
from .models import MonthTheme, ThemeClaim
from .submission_corrections import correction_version, preview_correction, apply_previewed_correction


class CorrectionIsolationTests(TransactionTestCase):
    setUp = fixture.SubmissionCorrectionTests.setUp
    admin = fixture.SubmissionCorrectionTests.admin
    submission = fixture.SubmissionCorrectionTests.submission
    correct = fixture.SubmissionCorrectionTests.correct

    def pending_claim(self, item):
        theme = MonthTheme.objects.create(month=self.month, name='Pending independent qualification',
            starts_on=self.month.starts_on, ends_on=self.month.ends_on, bonus_percentage=25)
        return ThemeClaim.objects.create(submission=item, theme=theme)

    def test_page_correction_does_not_approve_or_attribute_pending_theme(self):
        item = self.submission()
        claim = self.pending_claim(item)
        before = ThemeClaim.objects.filter(pk=claim.pk).values().get()
        self.correct(item, {'page_count': 400})
        self.assertEqual(ThemeClaim.objects.filter(pk=claim.pk).values().get(), before)

    def test_editor_retained_selections_do_not_imply_pending_approval(self):
        item = self.submission()
        claim = self.pending_claim(item)
        before = ThemeClaim.objects.filter(pk=claim.pk).values().get()
        self.correct(item, {'title': 'Corrected text', 'theme_ids': [claim.theme_id]})
        self.assertEqual(ThemeClaim.objects.filter(pk=claim.pk).values().get(), before)

    def test_explicit_new_selection_and_frozen_page_reconciliation_remain_supported(self):
        item = self.submission()
        claim = self.pending_claim(item)
        added = MonthTheme.objects.create(month=self.month, name='Explicit new qualification',
            starts_on=self.month.starts_on, ends_on=self.month.ends_on, bonus_percentage=10)
        self.correct(item, {'theme_ids': [claim.theme_id, added.pk]})
        retained = ThemeClaim.objects.get(pk=claim.pk)
        self.assertEqual((retained.status, retained.reviewed_by_id), ('pending', None))
        new = ThemeClaim.objects.get(submission=item, theme=added)
        self.assertEqual((new.status, new.award_bonus_pages), ('approved', 35))
        reviewer = new.reviewed_by_id; reviewed_at = new.reviewed_at
        item.refresh_from_db()
        self.correct(item, {'page_count': 400})
        new.refresh_from_db()
        self.assertEqual((new.status, new.award_bonus_pages), ('approved', 40))
        self.assertEqual((new.reviewed_by_id, new.reviewed_at), (reviewer, reviewed_at))
