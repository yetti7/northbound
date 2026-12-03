"""Ordinary-management links only; all repair services retain their own safeguards."""
from django.urls import reverse
from .personal_tbr import can_change_staff_tbr_entry


def tbr_management_url(actor,tbr):
    if not can_change_staff_tbr_entry(actor,tbr.enrollment):return None
    return reverse('staff-challenge-tbr',args=[tbr.enrollment.month.group.slug,
        tbr.enrollment.month_id,tbr.enrollment.participant_id])


def equivalent_title_edit_url(actor,book):
    """Only unused manual entries with identical ordinary edit semantics qualify."""
    from .models import ReaderCorrectionRequest,normalize_book_identity,PersonalTBRCompletionAward,ModifierProvenance
    tbr=book.personal_tbr
    # An earning-evidence repair may block ordinary services; retain the repair path.
    if (PersonalTBRCompletionAward.objects.filter(personal_tbr=tbr).exists()
            or ModifierProvenance.objects.filter(month_id=tbr.enrollment.month_id,
                participant_id=tbr.enrollment.participant_id,source_type='tbr_completion').exists()):return None
    if (not tbr_management_url(actor,tbr) or book.catalog_book_id or book.catalog_edition_id or book.source_url_snapshot
            or book.supersedes_id or book.is_retired or book.matches.exists()
            or book.completion_award_snapshots.exists() or book.reader_selected_submissions.exists()
            or ReaderCorrectionRequest.objects.filter(domain='tbr',proposed__target_id=book.pk,
                submission__month_id=tbr.enrollment.month_id,
                submission__participant_id=tbr.enrollment.participant_id).exists()):return None
    if (not book.normalized_author or book.normalized_author!=normalize_book_identity(book.author_snapshot)
            or book.display_cover_url not in (None,book.cover_url_snapshot)
            or book.effective_display_author!=book.author_snapshot
            or book.effective_display_page_count!=book.page_count_snapshot):return None
    return reverse('staff-tbr-entry',args=[tbr.enrollment.month.group.slug,
        tbr.enrollment.month_id,tbr.enrollment.participant_id,book.pk,'edit'])
