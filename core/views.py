from .permissions import staff_correction_window
from .discord_events import observe_challenge
from .photo_history import reader_photo_history
from .photo_submissions import can_submit_photo
from .prompt_scoring import pending_submission_ids as pending_prompt_submissions
from .prompt_reservations import reservations_ready as prompt_reservations_ready
from django.contrib import messages
from django.conf import settings
from django.core import signing
from django.core.paginator import Paginator
from django.core.exceptions import PermissionDenied, ValidationError
from django.contrib.auth import get_user_model, login
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import DatabaseError, transaction
from django.db import connection
from django.db.models import Count, F, OuterRef, Prefetch, Q, Subquery
from django.db.models.deletion import ProtectedError
from django.forms import inlineformset_factory
from django.http import FileResponse, Http404, HttpResponse, HttpResponseForbidden, JsonResponse, QueryDict
from django.shortcuts import get_object_or_404, redirect, render
from django.template.defaultfilters import filesizeformat
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_GET, require_POST
from types import SimpleNamespace
import secrets
import hashlib
import csv
import json
import sqlite3
import zipfile
import os
import signal
import threading
from functools import wraps
from uuid import uuid4
from pathlib import Path
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from .forms import DisplayNameConfirmationForm, AccountProfileForm, BookSubmissionForm, BotmBookForm, BotmReactivateForm, ChallengeAnnouncementForm, ChallengeBotmSettingsForm, ChallengeCreateForm, ChallengeFloaterAssignmentForm, ChallengeGamesSettingsForm, ChallengeGeneralSettingsForm, ChallengeHostAssignmentForm, ChallengeMonthForm, ChallengeRegistrationForm, ChallengeRegistrationSettingsForm, ChallengeScheduleForm, ChallengeSignupQuestionFormSet, ChallengeTbrSettingsForm, ChallengeTeamLeaderAssignmentForm, CompetitionVisibilityForm, FirstRunSetupForm, GameForm, GameRewardApplyForm, GameRewardVoidForm, GroupAccessCodeForm, GroupCreateForm, GroupEditForm, GroupJoinForm, HardcoverConnectionForm, HardcoverOAuthApplicationForm, MemberCreateForm, MembershipPermissionsForm, MembershipRoleForm, MonthEnrollmentForm, MonthParticipantEditForm, MonthThemeForm, PersonalTbrRegistrationBookFormSet, PlatformAccountIdentityForm, PlatformBackupSettingsForm, PlatformOwnerAcceptanceForm, PlatformOwnerInvitationForm, PlatformSettingsForm, ProgressCheckpointFormSet, PublicRegistrationForm, ReaderHardcoverConnectionForm, ReaderHardcoverSyncPreferenceForm, RootAuthenticationForm, SubmissionReviewForm, TeamAssignmentForm, TeamForm, ThemeClaimReviewForm
from .integrations.hardcover import HardcoverConnectionError, HardcoverLinkError, list_book_editions, lookup_edition, lookup_hardcover_url, resolve_scoring_edition, search_books, test_catalog_connection
from .integrations.secrets import TokenDecryptionError, decrypt_token, encrypt_token
from .identity import public_name_order, public_name_expression
from .models import AuditEvent, BookSubmission, BotmBook, BotmCompletionAward, BotmMatch, CatalogEdition, ChallengeMonth, ChallengeSignupAnswer, ChallengeSignupQuestion, ChallengeStaffAssignment, Game, GameRewardApplication, HardcoverConnection, HardcoverOAuthApplication, Membership, ModifierProvenance, MonthEnrollment, MonthTheme, PersonalTBR, PersonalTBRBook, PersonalTBRCompletionAward, PersonalTBRMatch, PlatformBackupSettings, PlatformOwnerInvitation, ProgressCheckpoint, ProgressCheckpointResult, ReaderHardcoverConnection, ReaderHardcoverSyncPreference, ReadingGroup, RecoveryOperation, Team, TeamAssignment, ThemeClaim, UserProfile, audit_action_label, hash_platform_owner_invitation_token, safe_audit_summary
from .permissions import (
    can_view_challenge_card_statistics, challenge_history_locked,
    challenge_roster_read_scope, roster_read_scope_includes,
    restricted_host_team_ids, host_scope_allows_reader, can_run_challenge_wide_operations, is_active_floater, group_directory_visible_member_ids,
)
from .permissions import can_configure_competition_visibility, can_manage_challenge_announcements, can_manage_challenge_hosts, can_manage_group, can_manage_group_announcements, can_manage_months, can_manage_participants, can_manage_permissions, can_operate_challenge, can_review_challenge, can_review_submission, can_restore_submission, can_void_submission, can_transition_challenge, can_view_access_code, can_view_challenge, can_view_reader_scores, can_view_team_standings, challenge_review_scope, membership_for, scope_reviewable_submissions, visible_challenges_for
from .backups import automatic_backup_directory, create_stored_backup, list_automatic_backups, list_stored_backups, next_scheduled_backup, pending_restore_path, stage_restore, stage_stored_restore, stored_backup_path
from .platform_config import get_platform_settings, get_platform_timezone
from .maintenance import AUDIT_RETENTION_YEARS, audit_prune_preview, cleanup_disposable_cache, disposable_cache_usage, optimize_sqlite_database, prune_audit_history, storage_overview
from .maintenance_lock import MaintenanceBusyError
from .system_status import build_system_status
from .review_attention import needs_attention_summary
from .participation import activate_participation, assign_participant_to_team, deactivate_participation, end_team_assignment
from .reader_planning import historical_reader_planning_data
from .scoring import apply_submission_review
from .score_aggregation import challenge_score_totals, challenge_team_totals, challenge_team_attribution
from .game_rewards import apply_game_reward, game_reward_application_unavailable_reason, preview_game_reward, void_game_reward
from .botm_configuration import add_botm_book, delete_unused_botm_book, reactivate_botm_book, retire_botm_book, update_botm_book
from .botm_matching import adjudicate_match, synchronize_challenge, synchronize_submission
from .botm_presentation import build_botm_reader_presentation
from .reader_hardcover import ReaderHardcoverUnavailable, save_reader_hardcover_connection, test_reader_hardcover_connection
from .reader_hardcover import get_reader_hardcover_token
from .hardcover_oauth import (
    OAUTH_ISSUER, OAUTH_SCOPES, STATE_TTL_SECONDS, HardcoverOAuthError, authorization_url,
    canonical_oauth_urls, exchange_authorization_code, generate_pkce,
    oauth_application_status, revoke_oauth_token, save_oauth_application,
)
from .hardcover_sync import make_existing_reader_events_due, reader_sync_capability, reader_sync_health
from .health import health_response
from .permissions import can_manage_team_assignments, can_view_team_books
from .submission_activity import can_view_staff_activity, submission_timeline
from .personal_tbr import confirm_personal_tbr, replace_draft_personal_tbr, save_staff_challenge_tbr, staff_tbr_version, reader_tbr_window_open, can_edit_reader_tbr, save_reader_challenge_tbr, reader_tbr_version
from .permissions import can_manage_challenge_tbr
from .forms import StaffChallengeTbrBookFormSet
from .personal_tbr_matching import adjudicate_match as adjudicate_personal_tbr_match
from .personal_tbr_matching import synchronize_submission as synchronize_personal_tbr_submission
from .personal_tbr_presentation import build_personal_tbr_reader_presentation
from .recovery import stored_backup_advisory
from .recovery import RecoveryRequest
from .recovery_domain import (
    challenge_purge_impact, correct_enrollment_origin, correct_membership_role, correct_staffing_role,
    delete_unused_team, purge_challenge, reassign_team_assignment,
    set_enrollment_active, restore_inactive_host_scope, set_group_active, set_membership_active,
    set_staffing_active, set_team_archived, set_team_assignment_active,
    set_user_active, transfer_group_ownership,
)
from .recovery_scoring import (
    correct_unused_theme, purge_malformed_provenance, purge_submission,
    rebuild_provenance, recover_theme_claim, set_submission_removed,
    set_theme_active, submission_purge_impact, submission_recovery_label,
    void_provenance,
)
from .recovery_modifiers import (
    botm_match_label, correct_botm_book, game_application_label,
    purge_botm_match, purge_tbr_match, rebuild_locked_tbr,
    recover_botm_match, recover_game_application, recover_tbr_match,
    recreate_game_application, repair_tbr_entry, set_botm_book_retired,
    set_game_active, tbr_label, tbr_match_label,
)
from .recovery_checkpoints import (
    checkpoint_configuration_snapshot, checkpoint_recovery_label,
    checkpoint_reset_impact, checkpoint_result_summary,
    release_checkpoint_evaluation, reset_checkpoint_evaluation,
)
from .recovery_credentials import (
    clear_group_hardcover_connection, clear_reader_hardcover_connection,
    group_credential_label, reader_credential_label,
    sanitized_credential_status,
)
from .recovery_forms import (
    BotmMatchRecoveryForm, EnrollmentOriginRecoveryForm, GameReplacementRecoveryForm,
    LockedTbrListBookFormSet, MembershipRoleRecoveryForm, OwnershipTransferForm,
    RecoveryBookIdentityForm, RecoveryConfirmationForm, SafeDeleteConfirmationForm,
    StaffingRoleRecoveryForm, TbrMatchRecoveryForm, TeamReassignmentRecoveryForm,
    ThemeClaimRecoveryForm, UnusedThemeRecoveryForm,
)


CONFIGURABLE_MONTH_STATUSES = {
    ChallengeMonth.Status.DRAFT,
    ChallengeMonth.Status.UPCOMING,
    ChallengeMonth.Status.ACTIVE,
}
REVIEWABLE_MONTH_STATUSES = {ChallengeMonth.Status.ACTIVE, ChallengeMonth.Status.FINALIZING}


def month_is_configurable(month):
    return month.status in CONFIGURABLE_MONTH_STATUSES


def can_configure_challenge_registration(user, month):
    return can_manage_months(user, month.group) or can_operate_challenge(user, month)


def can_view_challenge_registration_answers(user, month):
    return can_manage_months(user, month.group) or can_operate_challenge(user, month)


def reject_locked_month(request, month, action="change this Challenge"):
    if month_is_configurable(month):
        return False
    messages.error(request, f"{month.get_status_display()} Challenges are read-only. You cannot {action}.")
    return True


LIFECYCLE_STATUS_LABELS = {
    "draft": "Draft", "upcoming": "Coming Soon", "active": "In Progress",
    "finalizing": "Reviewing Results", "completed": "Completed", "archived": "Archived",
}
LIFECYCLE_FORWARD_ACTIONS = {
    "upcoming": ("Publish Challenge", "Group members will be able to see this Challenge."),
    "active": ("Start Challenge", "Eligible Readers can start submitting books."),
    "finalizing": ("End Submissions", "Readers will no longer be able to submit new books. Staff can still review existing submissions."),
    "completed": ("Make Results Final", "Results will become final, and ordinary submission and scoring changes will be locked."),
    "archived": ("Archive Challenge", "The Challenge and its results will be kept for reference. This cannot be undone through normal settings."),
}
LIFECYCLE_BACKWARD_ACTIONS = {
    "draft": "Return to Draft", "upcoming": "Return to Coming Soon",
    "active": "Resume Submissions", "finalizing": "Reopen Results for Review",
}


def lifecycle_transition_targets(month):
    order = month.lifecycle_order()
    index = order.index(month.status)
    if month.status == month.Status.ARCHIVED:
        return []
    targets = []
    if index + 1 < len(order):
        value = order[index + 1]
        targets.append({"value": value, "label": LIFECYCLE_FORWARD_ACTIONS[value][0], "backward": False})
    if index > 0:
        value = order[index - 1]
        targets.append({"value": value, "label": LIFECYCLE_BACKWARD_ACTIONS[value], "backward": True})
    return targets


@login_required
def needs_attention(request):
    summary = needs_attention_summary(request.user)
    from .reader_rejections import outstanding,notice_cards
    from django.core.paginator import Paginator
    notices=outstanding(request.user).select_related('month__group','book__month__group','book__participant__user','photo__prompt_claim','immersive_request')
    page=Paginator(notices,25).get_page(request.GET.get('rejections_page'))
    summary.update(rejection_cards=list(notice_cards(request.user,page.object_list)),rejections_page=page)
    return render(request, "core/needs_attention.html", summary)


class RootLoginView(LoginView):
    authentication_form = RootAuthenticationForm
    template_name = "registration/config_login.html"

    def get_success_url(self):
        return reverse("config-dashboard")

    def form_valid(self, form):
        response = super().form_valid(form)
        AuditEvent.objects.create(
            actor=self.request.user,
            action="platform.root_login",
            object_type="User",
            object_id=str(self.request.user.pk),
            summary="Platform owner signed into platform administration.",
        )
        return response


class NorthboundPasswordChangeView(PasswordChangeView):
    template_name = "registration/password_change.html"
    success_url = "/account/"

    def form_valid(self, form):
        response = super().form_valid(form)
        profile, _ = UserProfile.objects.get_or_create(user=self.request.user)
        if profile.must_change_password:
            profile.must_change_password = False
            profile.save(update_fields=["must_change_password"])
            AuditEvent.objects.create(
                actor=self.request.user,
                action="account.temporary_password_replaced",
                object_type="User",
                object_id=str(self.request.user.pk),
                summary="User replaced a platform-owner-issued temporary password.",
            )
        messages.success(self.request, "Your password was changed.")
        return response


@login_required
def account(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    confirming = (profile.display_name_confirmed_at is None
                  and (request.method != "POST" or "confirm_display_name" in request.POST
                       or "username" not in request.POST))
    form_class = DisplayNameConfirmationForm if confirming else AccountProfileForm
    account_data = request.POST.copy() if request.method == "POST" else None
    if account_data is not None and "discord_username" in account_data and "display_name" not in account_data:
        account_data["display_name"] = account_data["discord_username"]
    form = form_class(account_data,
                      **({"user": request.user} if confirming else {"files": request.FILES or None, "instance": request.user}))
    if request.method == "POST" and form.is_valid():
        try:
            form.save()
        except (ValidationError, DatabaseError):
            form.add_error(None, "These account details could not be saved. Please check your sign-in identifiers and try again.")
        else:
            messages.success(request, "Your Display Name has been confirmed." if confirming else "Your account details were updated.")
            if confirming:
                request.session.pop("display_name_return_to", None)
            return redirect("account")
    if confirming:
        return render(request, "core/display_name_confirmation.html", {"form": form})
    connection = ReaderHardcoverConnection.objects.filter(user=request.user).first()
    oauth_application = HardcoverOAuthApplication.objects.first()
    oauth_urls = canonical_oauth_urls()
    oauth_status = oauth_application_status(oauth_application, oauth_urls)
    sync_preference = ReaderHardcoverSyncPreference.objects.filter(user=request.user).first()
    sync_preference = sync_preference or ReaderHardcoverSyncPreference(user=request.user)
    sync_write_available, sync_unavailable_reason = reader_sync_capability(connection)
    return render(request, "core/account.html", {
        "form": form,
        "confirming_display_name": confirming,
        "reader_hardcover_form": ReaderHardcoverConnectionForm(),
        "reader_hardcover_connection": connection,
        "reader_hardcover_oauth_available": oauth_status["key"] == "configured",
        "reader_hardcover_oauth_status": oauth_status,
        "reader_hardcover_sync_form": ReaderHardcoverSyncPreferenceForm(
            instance=sync_preference,
            write_available=sync_write_available,
            unavailable_reason=sync_unavailable_reason,
        ),
        "reader_hardcover_sync_write_available": sync_write_available,
        "reader_hardcover_sync_unavailable_reason": sync_unavailable_reason,
        "reader_hardcover_sync_health": reader_sync_health(request.user),
    })


READER_OAUTH_SESSION_KEY = "reader_hardcover_oauth_flows"


@login_required
def reader_hardcover_oauth_start(request):
    if request.method != "POST":
        return redirect("account")
    application = HardcoverOAuthApplication.objects.first()
    urls = canonical_oauth_urls()
    if oauth_application_status(application, urls)["key"] != "configured":
        messages.error(request, "Reader OAuth is unavailable until the installation configuration is corrected.")
        return redirect("account")
    state = secrets.token_urlsafe(48)
    state_hash = hashlib.sha256(state.encode("ascii")).hexdigest()
    verifier, challenge = generate_pkce()
    now = int(timezone.now().timestamp())
    from .models import HardcoverOAuthStateUse
    HardcoverOAuthStateUse.objects.filter(created_at__lt=timezone.now() - timedelta(days=1)).delete()
    flows = request.session.get(READER_OAUTH_SESSION_KEY, {})
    flows = {
        key: value for key, value in flows.items()
        if isinstance(value, dict) and now - int(value.get("created_at", 0)) <= STATE_TTL_SECONDS
    }
    flows[state_hash] = {
        "user_id": request.user.pk,
        "created_at": now,
        "code_verifier": encrypt_token(verifier),
        "application_fingerprint": hashlib.sha256((application.client_id + application.encrypted_client_secret).encode()).hexdigest(),
        "redirect_uri": urls.redirect_uri,
        "return_to": reverse("account"),
    }
    request.session[READER_OAUTH_SESSION_KEY] = dict(list(flows.items())[-5:])
    return redirect(authorization_url(
        application=application,
        redirect_uri=urls.redirect_uri,
        state=state,
        code_challenge=challenge,
    ))


@login_required
@sensitive_variables("code", "state", "flow", "token_set")
def reader_hardcover_oauth_callback(request):
    state = request.GET.get("state", "")
    code = request.GET.get("code", "")
    if request.GET.get("iss") != OAUTH_ISSUER:
        messages.error(request, "That Hardcover authorization came from an unexpected issuer. Start again from My Account.")
        return redirect("account")
    state_hash = hashlib.sha256(state.encode("utf-8")).hexdigest() if state else ""
    flows = request.session.get(READER_OAUTH_SESSION_KEY, {})
    flow = flows.pop(state_hash, None)
    request.session[READER_OAUTH_SESSION_KEY] = flows
    now = int(timezone.now().timestamp())
    if not flow or flow.get("user_id") != request.user.pk or now - int(flow.get("created_at", 0)) > STATE_TTL_SECONDS:
        messages.error(request, "That Hardcover authorization could not be verified. Start again from My Account.")
        return redirect("account")
    from .models import HardcoverOAuthStateUse
    _, claimed = HardcoverOAuthStateUse.objects.get_or_create(state_hash=state_hash)
    if not claimed:
        messages.error(request, "That Hardcover authorization could not be verified. Start again from My Account.")
        return redirect("account")
    # Never accept a return destination from a serialized session flow.
    flow["return_to"] = reverse("account")
    if request.GET.get("error"):
        messages.error(request, "Hardcover did not authorize the connection. Your previous connection was not changed.")
        return redirect(flow["return_to"])
    if not code:
        messages.error(request, "Hardcover did not return an authorization code. Your previous connection was not changed.")
        return redirect(flow["return_to"])
    application = HardcoverOAuthApplication.objects.first()
    urls = canonical_oauth_urls()
    if oauth_application_status(application, urls)["key"] != "configured" or flow.get("redirect_uri") != urls.redirect_uri or flow.get("application_fingerprint") != hashlib.sha256((application.client_id + application.encrypted_client_secret).encode()).hexdigest():
        messages.error(request, "The installation OAuth configuration changed during authorization. Start again.")
        return redirect(flow["return_to"])
    try:
        token_set = exchange_authorization_code(
            application=application,
            code=code,
            code_verifier=decrypt_token(flow["code_verifier"]),
            redirect_uri=urls.redirect_uri,
        )
        test_catalog_connection(token_set.access_token)
    except (HardcoverOAuthError, HardcoverConnectionError, TokenDecryptionError):
        messages.error(request, "Hardcover could not validate the new OAuth connection. Your previous connection was not changed.")
        return redirect(flow["return_to"])
    with transaction.atomic():
        if not HardcoverOAuthStateUse.objects.filter(state_hash=state_hash, completed_or_cancelled=False).update(completed_or_cancelled=True):
            messages.error(request, "That Hardcover authorization was cancelled. Start again from My Account.")
            return redirect("account")
        previous = ReaderHardcoverConnection.objects.select_for_update().filter(user=request.user).first()
        connection, created = ReaderHardcoverConnection.objects.update_or_create(
            user=request.user,
            defaults={
                "connection_method": ReaderHardcoverConnection.ConnectionMethod.OAUTH,
                "encrypted_token": encrypt_token(token_set.access_token),
                "encrypted_refresh_token": encrypt_token(token_set.refresh_token) if token_set.refresh_token else "",
                "token_hint": "",
                "access_expires_at": token_set.expires_at,
                "granted_scopes": list(token_set.scopes),
                "refreshed_at": None,
                "tested_at": timezone.now(),
                "is_valid": True,
                "reconnect_required": False,
                "last_error": "",
            },
        )
        AuditEvent.objects.create(
            actor=request.user,
            action="reader_hardcover.connected" if created else "reader_hardcover.replaced",
            object_type="ReaderHardcoverConnection",
            object_id=str(connection.pk),
            summary="Connected a personal Hardcover account with OAuth." if created else "Replaced the personal Hardcover connection with OAuth.",
        )
    messages.success(request, "Your personal Hardcover account was connected with OAuth.")
    make_existing_reader_events_due(request.user)
    return redirect(flow["return_to"])


@login_required
@sensitive_post_parameters("api_token")
@sensitive_variables("token")
def reader_hardcover_connect(request):
    if request.method != "POST":
        return redirect("account")
    form = ReaderHardcoverConnectionForm(request.POST)
    connection = ReaderHardcoverConnection.objects.filter(user=request.user).first()
    if form.is_valid():
        token = form.cleaned_data["api_token"]
        try:
            saved_connection, created = save_reader_hardcover_connection(request.user, token)
        except HardcoverConnectionError:
            form.add_error("api_token", "Hardcover could not validate that token. Check it and try again.")
        else:
            AuditEvent.objects.create(
                actor=request.user,
                action="reader_hardcover.connected" if created else "reader_hardcover.replaced",
                object_type="ReaderHardcoverConnection",
                object_id=str(saved_connection.pk),
                summary="Connected a personal Hardcover account." if created else "Replaced the personal Hardcover credential.",
            )
            messages.success(request, "Your personal Hardcover account was connected successfully.")
            make_existing_reader_events_due(request.user)
            return redirect("account")
    sync_preference = ReaderHardcoverSyncPreference.objects.filter(user=request.user).first()
    sync_preference = sync_preference or ReaderHardcoverSyncPreference(user=request.user)
    sync_write_available, sync_unavailable_reason = reader_sync_capability(connection)
    return render(request, "core/account.html", {
        "form": AccountProfileForm(instance=request.user),
        "reader_hardcover_form": form,
        "reader_hardcover_connection": connection,
        "reader_hardcover_oauth_available": oauth_application_status(
            HardcoverOAuthApplication.objects.first(), canonical_oauth_urls()
        )["key"] == "configured",
        "reader_hardcover_sync_form": ReaderHardcoverSyncPreferenceForm(
            instance=sync_preference,
            write_available=sync_write_available,
            unavailable_reason=sync_unavailable_reason,
        ),
        "reader_hardcover_sync_write_available": sync_write_available,
        "reader_hardcover_sync_unavailable_reason": sync_unavailable_reason,
        "reader_hardcover_sync_health": reader_sync_health(request.user),
    }, status=400)


@login_required
@sensitive_variables("connection")
def reader_hardcover_test(request):
    if request.method != "POST":
        return redirect("account")
    try:
        connection = test_reader_hardcover_connection(request.user)
    except ReaderHardcoverUnavailable as exc:
        messages.error(request, str(exc))
    else:
        AuditEvent.objects.create(
            actor=request.user,
            action="reader_hardcover.tested",
            object_type="ReaderHardcoverConnection",
            object_id=str(connection.pk),
            summary="Tested the personal Hardcover connection successfully.",
        )
        messages.success(request, "Your personal Hardcover connection is working.")
    return redirect("account")


@login_required
def reader_hardcover_disconnect(request):
    if request.method != "POST":
        return redirect("account")
    from .models import HardcoverOAuthStateUse
    for state_hash in request.session.pop(READER_OAUTH_SESSION_KEY, {}):
        HardcoverOAuthStateUse.objects.get_or_create(state_hash=state_hash)
        HardcoverOAuthStateUse.objects.filter(state_hash=state_hash).update(completed_or_cancelled=True)
    connection = ReaderHardcoverConnection.objects.filter(user=request.user).first()
    if connection:
        object_id = str(connection.pk)
        # Disable local access and consent before waiting on provider revocation.
        # Keep this in-memory snapshot solely for best-effort revocation below.
        ReaderHardcoverConnection.objects.filter(pk=connection.pk).update(is_valid=False, reconnect_required=True)
        preference = ReaderHardcoverSyncPreference.objects.filter(user=request.user).first()
        if preference and (preference.sync_completed_books or preference.sync_completion_dates):
            if preference.sync_completed_books:
                AuditEvent.objects.create(
                    actor=request.user,
                    action="reader_hardcover.sync_completed_books_disabled",
                    object_type="ReaderHardcoverSyncPreference",
                    object_id=str(preference.pk),
                    summary="Disabled personal Hardcover completed-book synchronization during disconnect.",
                )
            if preference.sync_completion_dates:
                AuditEvent.objects.create(
                    actor=request.user,
                    action="reader_hardcover.sync_completion_dates_disabled",
                    object_type="ReaderHardcoverSyncPreference",
                    object_id=str(preference.pk),
                    summary="Disabled personal Hardcover completion-date synchronization during disconnect.",
                )
            preference.sync_completed_books = False
            preference.sync_completion_dates = False
            preference.save(update_fields=["sync_completed_books", "sync_completion_dates", "updated_at"])
        connection.delete()
        if connection.connection_method == ReaderHardcoverConnection.ConnectionMethod.OAUTH:
            application = HardcoverOAuthApplication.objects.first()
            if application:
                try:
                    access_token = decrypt_token(connection.encrypted_token)
                    refresh_token = decrypt_token(connection.encrypted_refresh_token) if connection.encrypted_refresh_token else ""
                except TokenDecryptionError:
                    access_token = refresh_token = ""
                revoke_oauth_token(application=application, token=refresh_token, token_type_hint="refresh_token")
                revoke_oauth_token(application=application, token=access_token, token_type_hint="access_token")
        AuditEvent.objects.create(
            actor=request.user,
            action="reader_hardcover.disconnected",
            object_type="ReaderHardcoverConnection",
            object_id=object_id,
            summary="Disconnected the personal Hardcover account.",
        )
        messages.success(request, "Your personal Hardcover account was disconnected.")
    return redirect("account")


@login_required
def reader_hardcover_sync_preferences(request):
    if request.method != "POST":
        return redirect("account")
    connection = ReaderHardcoverConnection.objects.filter(user=request.user).first()
    write_available, unavailable_reason = reader_sync_capability(connection)
    preference = ReaderHardcoverSyncPreference.objects.filter(user=request.user).first()
    preference = preference or ReaderHardcoverSyncPreference(user=request.user)
    previous_completed = preference.sync_completed_books
    previous_dates = preference.sync_completion_dates
    form = ReaderHardcoverSyncPreferenceForm(
        request.POST,
        instance=preference,
        write_available=write_available,
        unavailable_reason=unavailable_reason,
    )
    if form.is_valid():
        with transaction.atomic():
            saved = form.save()
            transitions = (
                ("sync_completed_books", previous_completed, saved.sync_completed_books),
                ("sync_completion_dates", previous_dates, saved.sync_completion_dates),
            )
            labels = {
                "sync_completed_books": "completed-book",
                "sync_completion_dates": "completion-date",
            }
            for field, before, after in transitions:
                if before == after:
                    continue
                state = "enabled" if after else "disabled"
                AuditEvent.objects.create(
                    actor=request.user,
                    action=f"reader_hardcover.{field}_{state}",
                    object_type="ReaderHardcoverSyncPreference",
                    object_id=str(saved.pk),
                    summary=f"{state.title()} personal Hardcover {labels[field]} synchronization.",
                )
        messages.success(request, "Your personal Hardcover synchronization preferences were updated.")
        return redirect("account")
    oauth_status = oauth_application_status(HardcoverOAuthApplication.objects.first(), canonical_oauth_urls())
    return render(request, "core/account.html", {
        "form": AccountProfileForm(instance=request.user),
        "reader_hardcover_form": ReaderHardcoverConnectionForm(),
        "reader_hardcover_connection": connection,
        "reader_hardcover_oauth_available": oauth_status["key"] == "configured",
        "reader_hardcover_oauth_status": oauth_status,
        "reader_hardcover_sync_form": form,
        "reader_hardcover_sync_write_available": write_available,
        "reader_hardcover_sync_unavailable_reason": unavailable_reason,
        "reader_hardcover_sync_health": reader_sync_health(request.user),
    }, status=400)


@login_required
def reader_hardcover_sync_now(request):
    if request.method != "POST":
        return redirect("account")
    count, reason = make_existing_reader_events_due(request.user)
    if reason:
        messages.error(request, reason)
    elif count:
        messages.success(request, f"Made {count} existing Hardcover synchronization event{'s' if count != 1 else ''} ready for the worker. No historical submissions were scanned or queued.")
    else:
        messages.info(request, "There is no existing eligible Hardcover synchronization work to process.")
    return redirect("account")


@login_required
def my_stats(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    group_approved_filter = Q(challenge_months__submissions__participant__user=request.user, challenge_months__submissions__status=BookSubmission.Status.APPROVED, challenge_months__submissions__is_removed=False)
    approved_submissions = BookSubmission.objects.filter(
        participant__user=request.user,
        status=BookSubmission.Status.APPROVED,
        is_removed=False,
    )
    totals = approved_submissions.aggregate(books=Count("id"))
    groups = list(ReadingGroup.objects.filter(memberships__user=request.user).distinct().annotate(
        reader_books=Count("challenge_months__submissions", filter=group_approved_filter, distinct=True),
    ).order_by("name"))

    month_ids = set(MonthEnrollment.objects.filter(participant__user=request.user).values_list("month_id", flat=True))
    month_ids.update(BookSubmission.objects.filter(participant__user=request.user, is_removed=False).values_list("month_id", flat=True))
    months = list(ChallengeMonth.objects.filter(pk__in=month_ids).select_related("group").annotate(
        reader_books=Count("submissions", filter=Q(submissions__participant__user=request.user, submissions__status=BookSubmission.Status.APPROVED, submissions__is_removed=False), distinct=True),
    ).order_by("-starts_on", "group__name"))
    membership_by_group = {
        membership.group_id: membership.pk
        for membership in Membership.objects.filter(user=request.user, group_id__in={month.group_id for month in months})
    }
    group_pages = {group.pk: 0 for group in groups}
    for month in months:
        participant_id = membership_by_group.get(month.group_id)
        month_scores = challenge_score_totals(
            month=month,
            participant_ids=[participant_id] if participant_id else [],
        )
        month.reader_pages = month_scores.get(participant_id, {}).get("total_pages", 0)
        group_pages[month.group_id] = group_pages.get(month.group_id, 0) + month.reader_pages
    for group in groups:
        group.reader_pages = group_pages.get(group.pk, 0)
    assignments = TeamAssignment.objects.filter(
        month_id__in=month_ids,
        participant__user=request.user,
        ended_at__isnull=True,
    ).select_related("team")
    team_by_month = {assignment.month_id: assignment.team for assignment in assignments}
    for month in months:
        month.reader_team = team_by_month.get(month.pk)

    submissions = BookSubmission.objects.filter(participant__user=request.user, is_removed=False).select_related(
        "month__group", "catalog_book", "catalog_edition", "scoring_catalog_edition"
    ).order_by("-completed_on", "-submitted_at")
    return render(request, "core/my_stats.html", {
        "approved_books": totals["books"] or 0,
        "approved_pages": sum(month.reader_pages for month in months),
        "group_count": len(groups),
        "month_count": len(months),
        "groups": groups,
        "months": months,
        "submissions": submissions,
        **reader_photo_history(request),
        "profile": profile,
    })


@login_required(login_url="config-login")
def config_dashboard(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    account_counts = get_user_model().objects.filter(is_superuser=False).aggregate(
        active=Count("id", filter=Q(is_active=True)),
        deactivated=Count("id", filter=Q(is_active=False)),
    )
    context = {
        "active_account_count": account_counts["active"],
        "deactivated_account_count": account_counts["deactivated"],
        "group_count": ReadingGroup.objects.count(),
        "recent_events": AuditEvent.objects.select_related("actor", "group")[:12],
        "platform_timezone": get_platform_settings().timezone,
    }
    return render(request, "core/config_dashboard.html", context)


@login_required(login_url="config-login")
def advanced_recovery(request):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    return render(request, "core/advanced_recovery.html", {
        "backup_advisory": stored_backup_advisory(),
        "platform_timezone": get_platform_settings().timezone,
    })


@login_required(login_url="config-login")
def recovery_history(request):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    operations = RecoveryOperation.objects.select_related("actor", "group", "challenge")
    page_obj = Paginator(operations, 50).get_page(request.GET.get("page"))
    return render(request, "core/recovery_history.html", {
        "operations": page_obj.object_list,
        "page_obj": page_obj,
        "platform_timezone": get_platform_settings().timezone,
    })


def _recovery_owner_denied(request):
    if not request.user.is_active or not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    return None


def _recovery_request_from_form(
    request, form, *, tier, action, target_type, target_id, target_label,
    group=None, challenge=None, impact=None, before_state=None,
):
    return RecoveryRequest(
        actor=request.user,
        tier=tier,
        action=action,
        target_type=target_type,
        target_id=str(target_id),
        target_label=target_label,
        reason=form.cleaned_data.get("reason", ""),
        required_confirmation=target_label,
        supplied_confirmation=form.cleaned_data["confirmation"],
        current_password=form.cleaned_data.get("current_password", ""),
        confirmation_method="exact target label" + (" plus current password" if tier == 3 else ""),
        group=group,
        challenge=challenge,
        impact=impact or {},
        before_state=before_state or {},
    )


def _add_recovery_error(form, error):
    if hasattr(error, "message_dict"):
        for field, messages_list in error.message_dict.items():
            target = field if field in form.fields else None
            for message in messages_list:
                form.add_error(target, message)
    else:
        for message in error.messages:
            form.add_error(None, message)


def _recovery_confirmation_page(request, *, form, title, description, cancel_url, tier, impact=None, action_label="Confirm Recovery", checkpoint=None, score_preview=None):
    request._recovery_navigation_parent = cancel_url
    request.__dict__.pop('_logical_navigation_result', None)
    return render(request, "core/recovery_confirmation.html", {
        "form": form, "title": title, "description": description,
        "cancel_url": cancel_url, "tier": tier, "impact": impact,
        "action_label": action_label,
        "backup_advisory": stored_backup_advisory() if tier == 3 else None,
        "platform_timezone": get_platform_settings().timezone,
        "recovery_checkpoint": checkpoint, "score_preview": score_preview,
    })


@login_required(login_url="config-login")
def recovery_challenge_list(request):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    challenges = ChallengeMonth.objects.select_related("group").order_by("group__name", "-starts_on", "name")
    return render(request, "core/recovery_challenge_list.html", {"challenges": challenges})


@login_required(login_url="config-login")
def recovery_challenge_detail(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=pk)
    enrollments = list(month.enrollments.select_related("participant__user__northbound_profile").order_by("participant__user__username"))
    host_ids = set(month.staff_assignments.filter(
        role=ChallengeStaffAssignment.Role.HOST, ended_at__isnull=True,
    ).values_list("membership_id", flat=True))
    for enrollment in enrollments:
        enrollment.can_restore_host_scope = (
            enrollment.participant_id in host_ids and not enrollment.is_active
            and not enrollment.host_scope_restored
        )
    return render(request, "core/recovery_challenge_detail.html", {
        "month": month,
        "impact": challenge_purge_impact(month),
        "staffing": month.staff_assignments.select_related("membership", "team").order_by("ended_at", "membership__user__username"),
        "enrollments": enrollments,
        "teams": month.teams.order_by("name"),
        "assignments": month.team_assignments.select_related("participant", "team").order_by("ended_at", "participant__user__username"),
    })


@sensitive_post_parameters("current_password")
@login_required(login_url="config-login")
def recovery_challenge_purge(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=pk)
    impact = challenge_purge_impact(month)
    form = RecoveryConfirmationForm(request.POST or None, expected_confirmation=month.name, require_password=True)
    if request.method == "POST" and form.is_valid():
        operation_request = _recovery_request_from_form(
            request, form, tier=3, action="challenge.purge", target_type="ChallengeMonth",
            target_id=month.pk, target_label=month.name, group=month.group,
            impact=impact, before_state={"name": month.name, "status": month.status},
        )
        try:
            purge_challenge(month=month, recovery_request=operation_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, f"Challenge {month.name} was permanently purged through Platform recovery.")
            return redirect("recovery-challenge-list")
    return _recovery_confirmation_page(
        request, form=form, tier=3, impact=impact,
        title=f"Permanently purge {month.name}?",
        description="This permanently removes the Challenge and its owned competition data. Shared accounts, Group memberships, catalog records, and unrelated Challenges remain.",
        cancel_url=reverse("recovery-challenge-detail", kwargs={"pk": month.pk}),
        action_label="Permanently Purge Challenge",
    )


@login_required(login_url="config-login")
def recovery_group_list(request):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    return render(request, "core/recovery_group_list.html", {"groups": ReadingGroup.objects.order_by("name")})


@login_required(login_url="config-login")
def recovery_group_detail(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    group = get_object_or_404(ReadingGroup, pk=pk)
    return render(request, "core/recovery_group_detail.html", {
        "group": group,
        "memberships": group.memberships.select_related("user__northbound_profile").order_by("user__username"),
    })


@login_required(login_url="config-login")
def recovery_group_status(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    group = get_object_or_404(ReadingGroup, pk=pk)
    active = not group.is_active
    verb = "Reactivate" if active else "Deactivate"
    form = RecoveryConfirmationForm(request.POST or None, expected_confirmation=group.name)
    if request.method == "POST" and form.is_valid():
        operation_request = _recovery_request_from_form(
            request, form, tier=2, action=f"group.{'reactivate' if active else 'deactivate'}",
            target_type="ReadingGroup", target_id=group.pk, target_label=group.name,
            group=group, before_state={"is_active": group.is_active},
        )
        try:
            set_group_active(group=group, active=active, recovery_request=operation_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, f"{group.name} was {verb.lower()}d through Platform recovery.")
            return redirect("recovery-group-detail", pk=group.pk)
    return _recovery_confirmation_page(request, form=form, tier=2, title=f"{verb} {group.name}?", description="The Group URL and all memberships, Challenges, submissions, and history remain stored.", cancel_url=reverse("recovery-group-detail", kwargs={"pk": group.pk}), action_label=verb)


@login_required(login_url="config-login")
def recovery_group_transfer_owner(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    group = get_object_or_404(ReadingGroup, pk=pk)
    form = OwnershipTransferForm(request.POST or None, group=group, expected_confirmation=group.name)
    if request.method == "POST" and form.is_valid():
        target = form.cleaned_data["target_membership"]
        operation_request = _recovery_request_from_form(
            request, form, tier=2, action="group.transfer_ownership", target_type="ReadingGroup",
            target_id=group.pk, target_label=group.name, group=group,
            before_state={"owner_membership_ids": list(group.memberships.filter(is_active=True, role=Membership.Role.OWNER).values_list("pk", flat=True))},
        )
        try:
            transfer_group_ownership(group=group, target_membership=target, recovery_request=operation_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, f"Group ownership was transferred to {target.user.username}.")
            return redirect("recovery-group-detail", pk=group.pk)
    return _recovery_confirmation_page(request, form=form, tier=2, title=f"Transfer ownership of {group.name}?", description="The selected active membership becomes the sole active Group Owner. Other current owners become Members.", cancel_url=reverse("recovery-group-detail", kwargs={"pk": group.pk}), action_label="Transfer Ownership")


@login_required(login_url="config-login")
def recovery_account_list(request):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    return render(request, "core/recovery_account_list.html", {"accounts": get_user_model().objects.order_by("username")})


@sensitive_post_parameters("current_password")
@login_required(login_url="config-login")
def recovery_account_status(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    account_user = get_object_or_404(get_user_model(), pk=pk)
    active = not account_user.is_active
    tier = 3 if account_user.is_superuser else 2
    verb = "Reactivate" if active else "Deactivate"
    form = RecoveryConfirmationForm(request.POST or None, expected_confirmation=account_user.username, require_password=tier == 3)
    if request.method == "POST" and form.is_valid():
        operation_request = _recovery_request_from_form(
            request, form, tier=tier, action=f"account.{'reactivate' if active else 'deactivate'}",
            target_type="User", target_id=account_user.pk, target_label=account_user.username,
            before_state={"is_active": account_user.is_active, "is_platform_owner": account_user.is_superuser},
        )
        try:
            set_user_active(user=account_user, active=active, recovery_request=operation_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, f"{account_user.username} was {verb.lower()}d through Platform recovery.")
            return redirect("recovery-account-list")
    return _recovery_confirmation_page(request, form=form, tier=tier, title=f"{verb} {account_user.username}?", description="The stable account identity and all historical relationships remain stored. Deactivation invalidates existing sessions.", cancel_url=reverse("recovery-account-list"), action_label=verb)


@login_required(login_url="config-login")
def recovery_membership_status(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    membership = get_object_or_404(Membership.objects.select_related("group", "user"), pk=pk)
    active = not membership.is_active
    verb = "Reactivate" if active else "Deactivate"
    form = RecoveryConfirmationForm(request.POST or None, expected_confirmation=membership.user.username)
    if request.method == "POST" and form.is_valid():
        operation_request = _recovery_request_from_form(request, form, tier=2, action=f"membership.{'reactivate' if active else 'deactivate'}", target_type="Membership", target_id=membership.pk, target_label=membership.user.username, group=membership.group, before_state={"is_active": membership.is_active, "role": membership.role})
        try:
            set_membership_active(membership=membership, active=active, recovery_request=operation_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, f"{membership.user.username}'s Membership was {verb.lower()}d.")
            return redirect("recovery-group-detail", pk=membership.group_id)
    return _recovery_confirmation_page(request, form=form, tier=2, title=f"{verb} Membership for {membership.user.username}?", description="Historical Group and Challenge relationships remain stored. Active staffing and participation must be ended first.", cancel_url=reverse("recovery-group-detail", kwargs={"pk": membership.group_id}), action_label=verb)


@login_required(login_url="config-login")
def recovery_membership_role(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    membership = get_object_or_404(Membership.objects.select_related("group"), pk=pk)
    form = MembershipRoleRecoveryForm(request.POST or None, expected_confirmation=membership.user.username)
    if request.method == "POST" and form.is_valid():
        operation_request = _recovery_request_from_form(request, form, tier=2, action="membership.correct_role", target_type="Membership", target_id=membership.pk, target_label=membership.user.username, group=membership.group, before_state={"role": membership.role})
        try:
            correct_membership_role(membership=membership, role=form.cleaned_data["role"], recovery_request=operation_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, f"{membership.user.username}'s Group role was corrected.")
            return redirect("recovery-group-detail", pk=membership.group_id)
    return _recovery_confirmation_page(request, form=form, tier=2, title=f"Correct Group role for {membership.user.username}?", description="Final active Group Owner protections remain enforced.", cancel_url=reverse("recovery-group-detail", kwargs={"pk": membership.group_id}), action_label="Correct Role")


@login_required(login_url="config-login")
def recovery_staffing_status(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    assignment = get_object_or_404(ChallengeStaffAssignment.objects.select_related("month__group", "membership", "team"), pk=pk)
    active = assignment.ended_at is not None
    verb = "Restore" if active else "End"
    label = str(assignment)
    form = RecoveryConfirmationForm(request.POST or None, expected_confirmation=label)
    if request.method == "POST" and form.is_valid():
        operation_request = _recovery_request_from_form(request, form, tier=2, action=f"staffing.{'restore' if active else 'end'}", target_type="ChallengeStaffAssignment", target_id=assignment.pk, target_label=label, group=assignment.month.group, challenge=assignment.month, before_state={"is_active": assignment.ended_at is None, "role": assignment.role, "team_id": assignment.team_id})
        try:
            set_staffing_active(assignment=assignment, active=active, recovery_request=operation_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, f"Staffing assignment was {verb.lower()}ed.")
            return redirect("recovery-challenge-detail", pk=assignment.month_id)
    return _recovery_confirmation_page(request, form=form, tier=2, title=f"{verb} {label}?", description="The historical staffing row remains stored. Restoration is allowed only when current role, participation, and Team constraints remain coherent.", cancel_url=reverse("recovery-challenge-detail", kwargs={"pk": assignment.month_id}), action_label=verb)


@login_required(login_url="config-login")
def recovery_staffing_role(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    assignment = get_object_or_404(ChallengeStaffAssignment.objects.select_related("month__group", "membership", "team"), pk=pk)
    label = str(assignment)
    form = StaffingRoleRecoveryForm(request.POST or None, month=assignment.month, expected_confirmation=label)
    if request.method == "POST" and form.is_valid():
        operation_request = _recovery_request_from_form(request, form, tier=2, action="staffing.correct_role", target_type="ChallengeStaffAssignment", target_id=assignment.pk, target_label=label, group=assignment.month.group, challenge=assignment.month, before_state={"role": assignment.role, "team_id": assignment.team_id})
        try:
            correct_staffing_role(assignment=assignment, role=form.cleaned_data["role"], team=form.cleaned_data["team"], recovery_request=operation_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, "The historical staffing assignment was ended and a corrected assignment was created.")
            return redirect("recovery-challenge-detail", pk=assignment.month_id)
    return _recovery_confirmation_page(request, form=form, tier=2, title=f"Correct staffing role for {assignment.membership.user.username}?", description="Recovery ends the current historical row and creates a coherent replacement. It never rewrites the original role.", cancel_url=reverse("recovery-challenge-detail", kwargs={"pk": assignment.month_id}), action_label="Correct Staffing Role")


@login_required(login_url="config-login")
def recovery_enrollment_status(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    enrollment = get_object_or_404(MonthEnrollment.objects.select_related("month__group", "participant"), pk=pk)
    active = not enrollment.is_active
    verb = "Reactivate" if active else "Withdraw"
    label = f"{enrollment.participant.user.username} — {enrollment.month.name}"
    form = RecoveryConfirmationForm(request.POST or None, expected_confirmation=label)
    if request.method == "POST" and form.is_valid():
        operation_request = _recovery_request_from_form(request, form, tier=2, action=f"enrollment.{'reactivate' if active else 'withdraw'}", target_type="MonthEnrollment", target_id=enrollment.pk, target_label=label, group=enrollment.month.group, challenge=enrollment.month, before_state={"is_active": enrollment.is_active, "origin": enrollment.origin, "inactive_reason": enrollment.inactive_reason})
        try:
            set_enrollment_active(enrollment=enrollment, active=active, recovery_request=operation_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, f"Enrollment was {'reactivated' if active else 'withdrawn'} through recovery.")
            return redirect("recovery-challenge-detail", pk=enrollment.month_id)
    return _recovery_confirmation_page(request, form=form, tier=2, title=f"{verb} {label}?", description="Signup answers, Personal TBR state, submissions, and Team history remain stored. Reactivation refuses to fabricate missing required registration answers.", cancel_url=reverse("recovery-challenge-detail", kwargs={"pk": enrollment.month_id}), action_label=verb)


@login_required(login_url="config-login")
def recovery_host_scope_restore(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    enrollment = get_object_or_404(
        MonthEnrollment.objects.select_related("month__group", "participant__user"),
        pk=pk, is_active=False, host_scope_restored=False,
    )
    if restricted_host_team_ids(enrollment.participant.user, enrollment.month) is None:
        raise Http404("This enrollment does not belong to a restricted Host.")
    label = f"{enrollment.participant.user.username} — {enrollment.month.name}"
    form = RecoveryConfirmationForm(request.POST or None, expected_confirmation=label)
    if request.method == "POST" and form.is_valid():
        operation = _recovery_request_from_form(
            request, form, tier=2, action="enrollment.host_scope_restored",
            target_type="MonthEnrollment", target_id=enrollment.pk, target_label=label,
            group=enrollment.month.group, challenge=enrollment.month,
            before_state={"host_scope_restored": False, "is_active": False},
        )
        try:
            restore_inactive_host_scope(enrollment=enrollment, recovery_request=operation)
        except ValidationError as exc:
            _add_recovery_error(form, exc)
        else:
            messages.success(request, "Challenge-wide Host authority restored.")
            return redirect("recovery-challenge-detail", pk=enrollment.month_id)
    return _recovery_confirmation_page(
        request, form=form, tier=2, title=f"Restore Host scope for {label}?",
        description="Restore challenge-wide Host authority while keeping Reader enrollment inactive.",
        cancel_url=reverse("recovery-challenge-detail", kwargs={"pk": enrollment.month_id}),
        action_label="Restore Challenge-wide Host Scope",
    )


@login_required(login_url="config-login")
def recovery_enrollment_origin(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    enrollment = get_object_or_404(MonthEnrollment.objects.select_related("month__group", "participant"), pk=pk)
    label = f"{enrollment.participant.user.username} — {enrollment.month.name}"
    form = EnrollmentOriginRecoveryForm(request.POST or None, expected_confirmation=label)
    if request.method == "POST" and form.is_valid():
        operation_request = _recovery_request_from_form(request, form, tier=2, action="enrollment.correct_origin", target_type="MonthEnrollment", target_id=enrollment.pk, target_label=label, group=enrollment.month.group, challenge=enrollment.month, before_state={"origin": enrollment.origin, "is_active": enrollment.is_active})
        try:
            correct_enrollment_origin(enrollment=enrollment, origin=form.cleaned_data["origin"], recovery_request=operation_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, "Enrollment origin was corrected without changing participation or registration data.")
            return redirect("recovery-challenge-detail", pk=enrollment.month_id)
    return _recovery_confirmation_page(request, form=form, tier=2, title=f"Correct enrollment origin for {label}?", description="This explicitly corrects only the stored registration origin. It does not create registration answers, participation, Team assignment, or submissions.", cancel_url=reverse("recovery-challenge-detail", kwargs={"pk": enrollment.month_id}), action_label="Correct Origin")


@login_required(login_url="config-login")
def recovery_team_status(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    team = get_object_or_404(Team.objects.select_related("month__group"), pk=pk)
    archived = not team.is_archived
    verb = "Archive" if archived else "Reactivate"
    form = RecoveryConfirmationForm(request.POST or None, expected_confirmation=team.name)
    if request.method == "POST" and form.is_valid():
        operation_request = _recovery_request_from_form(request, form, tier=2, action=f"team.{'archive' if archived else 'reactivate'}", target_type="Team", target_id=team.pk, target_label=team.name, group=team.month.group, challenge=team.month, before_state={"is_archived": team.is_archived})
        try:
            set_team_archived(team=team, archived=archived, recovery_request=operation_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, f"{team.name} was {verb.lower()}d through recovery.")
            return redirect("recovery-challenge-detail", pk=team.month_id)
    return _recovery_confirmation_page(request, form=form, tier=2, title=f"{verb} {team.name}?", description="Team assignment and staffing history remain stored.", cancel_url=reverse("recovery-challenge-detail", kwargs={"pk": team.month_id}), action_label=verb)


@login_required(login_url="config-login")
def recovery_team_delete(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    team = get_object_or_404(Team.objects.select_related("month__group"), pk=pk)
    form = SafeDeleteConfirmationForm(request.POST or None, expected_confirmation=team.name)
    if request.method == "POST" and form.is_valid():
        operation_request = _recovery_request_from_form(request, form, tier=1, action="team.delete_unused", target_type="Team", target_id=team.pk, target_label=team.name, group=team.month.group, challenge=team.month, before_state={"name": team.name, "is_archived": team.is_archived})
        try:
            delete_unused_team(team=team, recovery_request=operation_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, f"Unused Team {team.name} was deleted.")
            return redirect("recovery-challenge-detail", pk=team.month_id)
    return _recovery_confirmation_page(request, form=form, tier=1, title=f"Delete unused Team {team.name}?", description="Only a never-used Team in a Draft Challenge can be deleted. Any assignment, staffing, or reward history blocks deletion.", cancel_url=reverse("recovery-challenge-detail", kwargs={"pk": team.month_id}), action_label="Delete Unused Team")


@login_required(login_url="config-login")
def recovery_team_assignment_status(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    assignment = get_object_or_404(TeamAssignment.objects.select_related("month__group", "participant", "team"), pk=pk)
    active = assignment.ended_at is not None
    verb = "Restore" if active else "End"
    label = f"{assignment.participant.user.username} → {assignment.team.name}"
    form = RecoveryConfirmationForm(request.POST or None, expected_confirmation=label)
    if request.method == "POST" and form.is_valid():
        operation_request = _recovery_request_from_form(request, form, tier=2, action=f"team_assignment.{'restore' if active else 'end'}", target_type="TeamAssignment", target_id=assignment.pk, target_label=label, group=assignment.month.group, challenge=assignment.month, before_state={"is_active": assignment.ended_at is None, "team_id": assignment.team_id})
        try:
            set_team_assignment_active(assignment=assignment, active=active, recovery_request=operation_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, f"Team assignment was {verb.lower()}ed.")
            return redirect("recovery-challenge-detail", pk=assignment.month_id)
    return _recovery_confirmation_page(request, form=form, tier=2, title=f"{verb} Team assignment {label}?", description="Ending preserves the historical row and consistently ends any Team Leader assignment tied to it. Restoration requires coherent active participation and no competing current Team.", cancel_url=reverse("recovery-challenge-detail", kwargs={"pk": assignment.month_id}), action_label=verb)


@login_required(login_url="config-login")
def recovery_team_assignment_reassign(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    assignment = get_object_or_404(TeamAssignment.objects.select_related("month__group", "participant", "team"), pk=pk)
    label = f"{assignment.participant.user.username} → {assignment.team.name}"
    form = TeamReassignmentRecoveryForm(request.POST or None, month=assignment.month, current_team=assignment.team, expected_confirmation=label)
    if request.method == "POST" and form.is_valid():
        operation_request = _recovery_request_from_form(request, form, tier=2, action="team_assignment.reassign", target_type="TeamAssignment", target_id=assignment.pk, target_label=label, group=assignment.month.group, challenge=assignment.month, before_state={"team_id": assignment.team_id, "is_active": assignment.ended_at is None})
        try:
            reassign_team_assignment(assignment=assignment, team=form.cleaned_data["team"], recovery_request=operation_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, "The original Team assignment was ended and a new assignment was created atomically.")
            return redirect("recovery-challenge-detail", pk=assignment.month_id)
    return _recovery_confirmation_page(request, form=form, tier=2, title=f"Reassign {assignment.participant.user.username}?", description="The current historical row will be ended and a new Team assignment created. Team Leader history tied to the old Team is ended consistently.", cancel_url=reverse("recovery-challenge-detail", kwargs={"pk": assignment.month_id}), action_label="Reassign Reader")


@login_required(login_url="config-login")
def recovery_submission_list(request):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    submissions = BookSubmission.objects.select_related(
        "month__group", "participant__user",
    ).order_by("month__group__name", "-month__starts_on", "participant__user__username", "title")
    return render(request, "core/recovery_submission_list.html", {"submissions": submissions})


@login_required(login_url="config-login")
def recovery_submission_detail(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    submission = get_object_or_404(
        BookSubmission.objects.select_related(
            "month__group", "participant__user", "catalog_book", "catalog_edition",
        ), pk=pk,
    )
    score = challenge_score_totals(
        month=submission.month, participant_ids=[submission.participant_id],
    ).get(submission.participant_id, {"base_pages": 0, "modifier_pages": 0, "total_pages": 0})
    return render(request, "core/recovery_submission_detail.html", {
        "submission": submission, "score": score,
        "impact": submission_purge_impact(submission),
        "claims": submission.theme_claims.select_related("theme").order_by("theme__starts_on", "theme__name"),
        "provenance": submission.modifier_provenance.order_by("effective_date", "pk"),
        "botm_matches": submission.botm_matches.select_related("botm_book").order_by("pk"),
        "tbr_matches": submission.personal_tbr_matches.select_related("personal_tbr_book").order_by("pk"),
    })


@login_required(login_url="config-login")
def recovery_submission_status(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    submission = get_object_or_404(
        BookSubmission.objects.select_related("month__group", "participant"), pk=pk,
    )
    restore = submission.is_removed
    label = submission_recovery_label(submission)
    from django import forms
    from .recovery_scoring import preview_submission_restoration
    try:
        preview, preview_token = (preview_submission_restoration(submission=submission, actor=request.user)
                                  if restore else (None, None))
    except ValidationError:
        return HttpResponse("Restoration preview is unavailable because its credit needs further review.", status=409)
    form = RecoveryConfirmationForm(request.POST or None, expected_confirmation=label)
    if restore:
        form.fields["score_preview"] = forms.CharField(widget=forms.HiddenInput(), initial=preview_token)
    if request.method == "POST" and form.is_valid():
        operation_request = _recovery_request_from_form(
            request, form, tier=2,
            action="submission.restore" if restore else "submission.soft_remove",
            target_type="BookSubmission", target_id=submission.pk, target_label=label,
            group=submission.month.group, challenge=submission.month,
            before_state={"is_removed": submission.is_removed, "status": submission.status},
        )
        try:
            set_submission_removed(
                submission=submission, removed=not restore, recovery_request=operation_request,
                preview_token=form.cleaned_data.get("score_preview"),
            )
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, f"Submission was {'restored' if restore else 'soft removed'} through Platform recovery.")
            return redirect("recovery-submission-detail", pk=submission.pk)
    verb = "Restore" if restore else "Soft Remove"
    return _recovery_confirmation_page(
        request, form=form, tier=2, title=f"{verb} {submission.title}?",
        description="Northbound will reconcile Theme, BOTM, Personal TBR, completion, and cached submission score state through canonical services.",
        cancel_url=reverse("recovery-submission-detail", kwargs={"pk": submission.pk}),
        action_label=verb, score_preview=preview,
    )


@sensitive_post_parameters("current_password")
@login_required(login_url="config-login")
def recovery_submission_purge(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    submission = get_object_or_404(
        BookSubmission.objects.select_related("month__group", "participant"), pk=pk,
    )
    label = submission_recovery_label(submission)
    impact = submission_purge_impact(submission)
    form = RecoveryConfirmationForm(
        request.POST or None, expected_confirmation=label, require_password=True,
    )
    if request.method == "POST" and form.is_valid():
        operation_request = _recovery_request_from_form(
            request, form, tier=3, action="submission.purge",
            target_type="BookSubmission", target_id=submission.pk, target_label=label,
            group=submission.month.group, challenge=submission.month, impact=impact,
            before_state={
                "title": submission.title, "status": submission.status,
                "is_removed": submission.is_removed,
                "participant_id": submission.participant_id,
            },
        )
        try:
            purge_submission(submission=submission, recovery_request=operation_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, f"Submission {submission.title} was permanently purged through Platform recovery.")
            return redirect("recovery-submission-list")
    return _recovery_confirmation_page(
        request, form=form, tier=3, impact=impact,
        title=f"Permanently purge {submission.title}?",
        description="This removes the submission and directly linked claims, matches, and modifier records after reconciling Reader completion and score state.",
        cancel_url=reverse("recovery-submission-detail", kwargs={"pk": submission.pk}),
        action_label="Permanently Purge Submission",
    )


@login_required(login_url="config-login")
def recovery_theme_list(request):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    themes = MonthTheme.objects.select_related("month__group").annotate(
        recovery_claim_count=Count("claims"),
    ).order_by("month__group__name", "-month__starts_on", "starts_on", "name")
    return render(request, "core/recovery_theme_list.html", {"themes": themes})


@login_required(login_url="config-login")
def recovery_theme_detail(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    theme = get_object_or_404(MonthTheme.objects.select_related("month__group"), pk=pk)
    return render(request, "core/recovery_theme_detail.html", {
        "theme": theme,
        "claims": theme.claims.select_related("submission__participant", "submission__month").order_by("submission__title"),
    })


@login_required(login_url="config-login")
def recovery_theme_status(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    theme = get_object_or_404(MonthTheme.objects.select_related("month__group"), pk=pk)
    active = not theme.is_active
    label = f"Theme #{theme.pk}: {theme.name}"
    form = RecoveryConfirmationForm(request.POST or None, expected_confirmation=label)
    if request.method == "POST" and form.is_valid():
        operation_request = _recovery_request_from_form(
            request, form, tier=2, action="theme.reactivate" if active else "theme.retire",
            target_type="MonthTheme", target_id=theme.pk, target_label=label,
            group=theme.month.group, challenge=theme.month,
            before_state={"is_active": theme.is_active, "claim_count": theme.claims.count()},
        )
        try:
            set_theme_active(theme=theme, active=active, recovery_request=operation_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, f"Theme was {'reactivated' if active else 'retired'}.")
            return redirect("recovery-theme-detail", pk=theme.pk)
    verb = "Reactivate" if active else "Retire"
    return _recovery_confirmation_page(
        request, form=form, tier=2, title=f"{verb} {theme.name}?",
        description="Existing claims and historically frozen rewards remain unchanged.",
        cancel_url=reverse("recovery-theme-detail", kwargs={"pk": theme.pk}), action_label=verb,
    )


@login_required(login_url="config-login")
def recovery_theme_correct(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    theme = get_object_or_404(MonthTheme.objects.select_related("month__group"), pk=pk)
    label = f"Theme #{theme.pk}: {theme.name}"
    form = UnusedThemeRecoveryForm(
        request.POST or None, theme=theme, expected_confirmation=label,
    )
    if request.method == "POST" and form.is_valid():
        values = {
            field: form.cleaned_data[field]
            for field in (
                "name", "description", "starts_on", "ends_on",
                "allow_stacking", "prompt", "is_visible",
            )
        }
        reward_field = "bonus_percentage" if theme.bonus_rule == MonthTheme.BonusRule.PERCENTAGE else "bonus_pages"
        values[reward_field] = form.cleaned_data[reward_field]
        operation_request = _recovery_request_from_form(
            request, form, tier=2, action="theme.correct_unused",
            target_type="MonthTheme", target_id=theme.pk, target_label=label,
            group=theme.month.group, challenge=theme.month,
            before_state={"claim_count": theme.claims.count()},
        )
        try:
            correct_unused_theme(theme=theme, values=values, recovery_request=operation_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, "Unused Theme configuration was corrected.")
            return redirect("recovery-theme-detail", pk=theme.pk)
    return render(request, "core/recovery_theme_correct.html", {
        "form": form, "theme": theme,
        "cancel_url": reverse("recovery-theme-detail", kwargs={"pk": theme.pk}),
    })


@login_required(login_url="config-login")
def recovery_theme_claim(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    claim = get_object_or_404(
        ThemeClaim.objects.select_related(
            "submission__month__group", "submission__participant", "theme",
        ), pk=pk,
    )
    label = f"Theme claim #{claim.pk}: {claim.theme.name} — {claim.submission.title}"
    form = ThemeClaimRecoveryForm(
        request.POST or None, expected_confirmation=label,
        initial={"status": claim.status},
    )
    if request.method == "POST" and form.is_valid():
        operation_request = _recovery_request_from_form(
            request, form, tier=2, action="theme_claim.reconcile",
            target_type="ThemeClaim", target_id=claim.pk, target_label=label,
            group=claim.submission.month.group, challenge=claim.submission.month,
            before_state={
                "status": claim.status,
                "approved_bonus_pages": claim.approved_bonus_pages,
            },
        )
        try:
            recover_theme_claim(
                claim=claim, status=form.cleaned_data["status"],
                force_rebuild=form.cleaned_data["rebuild_provenance"],
                recovery_request=operation_request,
            )
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, "Theme claim and canonical provenance were reconciled.")
            return redirect("recovery-submission-detail", pk=claim.submission_id)
    return render(request, "core/recovery_theme_claim.html", {
        "claim": claim, "form": form,
        "cancel_url": reverse("recovery-submission-detail", kwargs={"pk": claim.submission_id}),
    })


@login_required(login_url="config-login")
def recovery_provenance_list(request):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    provenance = ModifierProvenance.objects.select_related(
        "month__group", "participant", "submission",
    ).order_by("month__group__name", "-month__starts_on", "participant__user__username", "effective_date", "pk")
    return render(request, "core/recovery_provenance_list.html", {"provenance": provenance})


@login_required(login_url="config-login")
def recovery_provenance_detail(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    provenance = get_object_or_404(
        ModifierProvenance.objects.select_related(
            "month__group", "participant", "submission", "applied_by", "voided_by",
        ), pk=pk,
    )
    return render(request, "core/recovery_provenance_detail.html", {"provenance": provenance})


def _provenance_recovery_action(request, provenance, *, action):
    label = f"Modifier #{provenance.pk}: {provenance.source_label}"
    tier = 3 if action == "purge" else 2
    form = RecoveryConfirmationForm(
        request.POST or None, expected_confirmation=label, require_password=tier == 3,
    )
    if request.method == "POST" and form.is_valid():
        operation_request = _recovery_request_from_form(
            request, form, tier=tier, action=f"provenance.{action}",
            target_type="ModifierProvenance", target_id=provenance.pk, target_label=label,
            group=provenance.month.group, challenge=provenance.month,
            before_state={
                "source_type": provenance.source_type,
                "source_reference": provenance.source_reference,
                "amount": provenance.amount,
                "is_active": provenance.is_active,
            },
        )
        try:
            if action == "void":
                void_provenance(provenance=provenance, recovery_request=operation_request)
            elif action == "rebuild":
                rebuild_provenance(provenance=provenance, recovery_request=operation_request)
            else:
                purge_malformed_provenance(provenance=provenance, recovery_request=operation_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, f"Modifier provenance {action} completed through Platform recovery.")
            if action == "purge":
                return redirect("recovery-provenance-list")
            return redirect("recovery-provenance-detail", pk=provenance.pk)
    descriptions = {
        "void": "The frozen amount is preserved, but the modifier is made inactive only when source truth does not still require it.",
        "rebuild": "The modifier is recreated or restored only from a supported canonical source. No amount can be entered manually.",
        "purge": "Only malformed orphaned Theme provenance can be permanently removed in this slice.",
    }
    return _recovery_confirmation_page(
        request, form=form, tier=tier,
        title=f"{action.title()} {provenance.source_label}?",
        description=descriptions[action],
        cancel_url=reverse("recovery-provenance-detail", kwargs={"pk": provenance.pk}),
        action_label=action.title(),
    )


@login_required(login_url="config-login")
def recovery_provenance_void(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    provenance = get_object_or_404(ModifierProvenance.objects.select_related("month__group"), pk=pk)
    return _provenance_recovery_action(request, provenance, action="void")


@login_required(login_url="config-login")
def recovery_provenance_rebuild(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    provenance = get_object_or_404(ModifierProvenance.objects.select_related("month__group"), pk=pk)
    return _provenance_recovery_action(request, provenance, action="rebuild")


@sensitive_post_parameters("current_password")
@login_required(login_url="config-login")
def recovery_provenance_purge(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    provenance = get_object_or_404(ModifierProvenance.objects.select_related("month__group"), pk=pk)
    return _provenance_recovery_action(request, provenance, action="purge")


def _recovery_book_values(cleaned_data):
    return {
        field: cleaned_data.get(field)
        for field in (
            "catalog_book", "catalog_edition", "title_snapshot", "author_snapshot",
            "page_count_snapshot", "cover_url_snapshot", "source_url_snapshot",
        )
    }


@login_required(login_url="config-login")
def recovery_botm_list(request):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    books = BotmBook.objects.select_related("month__group", "catalog_book").annotate(
        recovery_match_count=Count("matches"),
    ).order_by("month__group__name", "-month__starts_on", "position", "pk")
    matches = BotmMatch.objects.select_related(
        "month__group", "participant", "submission", "botm_book",
    ).order_by("month__group__name", "-month__starts_on", "participant__user__username", "pk")
    return render(request, "core/recovery_botm_list.html", {"books": books, "matches": matches})


@login_required(login_url="config-login")
def recovery_botm_book_detail(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    book = get_object_or_404(BotmBook.objects.select_related("month__group", "catalog_book", "catalog_edition"), pk=pk)
    return render(request, "core/recovery_botm_book_detail.html", {
        "book": book,
        "matches": book.matches.select_related("participant", "submission").order_by("participant__user__username", "pk"),
    })


@login_required(login_url="config-login")
def recovery_botm_book_status(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    book = get_object_or_404(BotmBook.objects.select_related("month__group"), pk=pk)
    retired = not book.is_retired
    label = f"BOTM book #{book.pk}: {book.title_snapshot}"
    form = RecoveryConfirmationForm(request.POST or None, expected_confirmation=label)
    if request.method == "POST" and form.is_valid():
        recovery_request = _recovery_request_from_form(
            request, form, tier=2, action="botm_book.retire" if retired else "botm_book.reactivate",
            target_type="BotmBook", target_id=book.pk, target_label=label,
            group=book.month.group, challenge=book.month,
            before_state={"is_retired": book.is_retired, "match_count": book.matches.count()},
        )
        try:
            set_botm_book_retired(book=book, retired=retired, recovery_request=recovery_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, f"BOTM book was {'retired' if retired else 'reactivated'} and matching was reconciled.")
            return redirect("recovery-botm-book-detail", pk=book.pk)
    verb = "Retire" if retired else "Reactivate"
    return _recovery_confirmation_page(
        request, form=form, tier=2, title=f"{verb} {book.title_snapshot}?",
        description="Existing match and completion history remains durable while current qualification is synchronized.",
        cancel_url=reverse("recovery-botm-book-detail", kwargs={"pk": book.pk}), action_label=verb,
    )


@sensitive_post_parameters("current_password")
@login_required(login_url="config-login")
def recovery_botm_book_correct(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    book = get_object_or_404(BotmBook.objects.select_related("month__group", "catalog_book", "catalog_edition"), pk=pk)
    used = book.matches.exists()
    tier = 3 if used else 2
    label = f"BOTM book #{book.pk}: {book.title_snapshot}"
    form = RecoveryBookIdentityForm(
        request.POST or None, expected_confirmation=label, require_password=used,
        initial={
            "catalog_book": book.catalog_book, "catalog_edition": book.catalog_edition,
            "title_snapshot": book.title_snapshot, "author_snapshot": book.author_snapshot,
            "page_count_snapshot": book.page_count_snapshot,
            "cover_url_snapshot": book.cover_url_snapshot, "source_url_snapshot": book.source_url_snapshot,
        },
    )
    form.fields["page_count_snapshot"].required = True
    if request.method == "POST" and form.is_valid():
        recovery_request = _recovery_request_from_form(
            request, form, tier=tier, action="botm_book.repair_identity",
            target_type="BotmBook", target_id=book.pk, target_label=label,
            group=book.month.group, challenge=book.month,
            before_state={"title": book.title_snapshot, "author": book.author_snapshot, "catalog_book_id": book.catalog_book_id, "match_count": book.matches.count()},
        )
        try:
            correct_botm_book(
                book=book, values=_recovery_book_values(form.cleaned_data),
                allow_used=used, recovery_request=recovery_request,
            )
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, "BOTM identity was repaired and match/reward state was reconciled.")
            return redirect("recovery-botm-book-detail", pk=book.pk)
    return render(request, "core/recovery_book_identity.html", {
        "form": form, "tier": tier, "kind": "BOTM Book", "object": book,
        "used": used, "cancel_url": reverse("recovery-botm-book-detail", kwargs={"pk": book.pk}),
        "backup_advisory": stored_backup_advisory() if tier == 3 else None,
        "platform_timezone": get_platform_settings().timezone,
    })


@login_required(login_url="config-login")
def recovery_botm_match(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    match = get_object_or_404(BotmMatch.objects.select_related("month__group", "participant", "submission", "botm_book"), pk=pk)
    label = botm_match_label(match)
    form = BotmMatchRecoveryForm(
        request.POST or None, month=match.month, expected_confirmation=label,
        initial={"target_book": match.botm_book, "decision": "pending"},
    )
    if request.method == "POST" and form.is_valid():
        recovery_request = _recovery_request_from_form(
            request, form, tier=2, action="botm_match.recover",
            target_type="BotmMatch", target_id=match.pk, target_label=label,
            group=match.month.group, challenge=match.month,
            before_state={"status": match.status, "is_qualifying": match.is_qualifying, "botm_book_id": match.botm_book_id},
        )
        try:
            recover_botm_match(
                match=match, decision=form.cleaned_data["decision"],
                target_book=form.cleaned_data["target_book"], recovery_request=recovery_request,
            )
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, "BOTM match and dependent reward/completion state were reconciled.")
            return redirect("recovery-botm-list")
    return render(request, "core/recovery_match.html", {
        "form": form, "kind": "BOTM", "match": match,
        "book_title": match.botm_book.title_snapshot,
        "cancel_url": reverse("recovery-botm-list"),
        "purge_url": reverse("recovery-botm-match-purge", kwargs={"pk": match.pk}),
    })


@sensitive_post_parameters("current_password")
@login_required(login_url="config-login")
def recovery_botm_match_purge(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    match = get_object_or_404(BotmMatch.objects.select_related("month__group", "participant", "submission", "botm_book"), pk=pk)
    label = botm_match_label(match)
    form = RecoveryConfirmationForm(request.POST or None, expected_confirmation=label, require_password=True)
    if request.method == "POST" and form.is_valid():
        recovery_request = _recovery_request_from_form(
            request, form, tier=3, action="botm_match.purge", target_type="BotmMatch",
            target_id=match.pk, target_label=label, group=match.month.group, challenge=match.month,
            before_state={"status": match.status, "is_qualifying": match.is_qualifying},
        )
        try:
            purge_botm_match(match=match, recovery_request=recovery_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, "Malformed BOTM match was purged after source reconciliation.")
            return redirect("recovery-botm-list")
    return _recovery_confirmation_page(
        request, form=form, tier=3, title=f"Purge malformed {label}?",
        description="This permanently removes only the malformed match aggregate and its per-book provenance after completion reconciliation.",
        cancel_url=reverse("recovery-botm-list"), action_label="Purge Match",
    )


@login_required(login_url="config-login")
def recovery_tbr_list(request):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    tbrs = PersonalTBR.objects.select_related(
        "enrollment__month__group", "enrollment__participant__user",
    ).filter(confirmed_at__isnull=False).annotate(
        recovery_book_count=Count("books",filter=Q(books__is_retired=False)),
    ).order_by("enrollment__month__group__name", "-enrollment__month__starts_on", "enrollment__participant__user__username")
    from .recovery_presentation import tbr_management_url
    for tbr in tbrs:tbr.ordinary_management_url=tbr_management_url(request.user,tbr)
    return render(request, "core/recovery_tbr_list.html", {"tbrs": tbrs})


@login_required(login_url="config-login")
def recovery_tbr_detail(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    tbr = get_object_or_404(PersonalTBR.objects.select_related("enrollment__month__group", "enrollment__participant"), pk=pk, confirmed_at__isnull=False)
    matches = PersonalTBRMatch.objects.filter(personal_tbr_book__personal_tbr=tbr).select_related("personal_tbr_book", "submission").order_by("personal_tbr_book__position", "pk")
    award = PersonalTBRCompletionAward.objects.filter(personal_tbr=tbr).first()
    from .recovery_presentation import tbr_management_url
    return render(request, "core/recovery_tbr_detail.html", {
        "ordinary_management_url":tbr_management_url(request.user,tbr),
        "retired_books":PersonalTBRBook.all_objects.filter(personal_tbr=tbr,is_retired=True).order_by("position","pk"),
        "tbr": tbr, "books": tbr.books.order_by("position", "pk"), "matches": matches,
        "award": award, "qualifying_match_count": matches.filter(is_qualifying=True).count(),
    })


@sensitive_post_parameters("current_password")
@login_required(login_url="config-login")
def recovery_tbr_title(request, pk):
    from .recovery_forms import RecoveryConfirmationForm, TbrTitlePreviewForm
    from .recovery_tbr_title import apply_tbr_title, confirmation_label, preview_tbr_title

    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    book = get_object_or_404(
        PersonalTBRBook.objects.select_related("personal_tbr__enrollment__month__group"),
        pk=pk, personal_tbr__confirmed_at__isnull=False,
    )
    from .recovery_presentation import equivalent_title_edit_url
    ordinary=equivalent_title_edit_url(request.user,book)
    if request.method=='GET' and not request.GET.get('repair') and ordinary:
        return redirect(ordinary)
    applying = request.method == "POST" and request.POST.get("action") == "apply"
    preview_form = TbrTitlePreviewForm(request.POST if request.method == "POST" and not applying else None)
    confirmation_form = RecoveryConfirmationForm(
        request.POST if applying else None, expected_confirmation=confirmation_label(book), require_password=True,
    )
    token = proposed = error = None
    if applying:
        if confirmation_form.is_valid():
            try:
                apply_tbr_title(
                    book=book, actor=request.user, token=request.POST.get("preview_token", ""),
                    **confirmation_form.cleaned_data,
                )
            except ValidationError as exc:
                error = " ".join(exc.messages)
            else:
                messages.success(request, "Personal TBR title corrected. Challenge credit was not changed.")
                return redirect("recovery-tbr-detail", pk=book.personal_tbr_id)
        else:
            error = "A reason, exact confirmation, and current password are required. Generate a fresh preview."
    elif request.method == "POST" and preview_form.is_valid():
        proposed = preview_form.cleaned_data["title"]
        try:
            token = preview_tbr_title(book=book, actor=request.user, title=proposed)
        except ValidationError as exc:
            _add_recovery_error(preview_form, exc)
    return render(request, "core/recovery_tbr_title.html", {
        "book": book, "preview_form": preview_form, "confirmation_form": confirmation_form,
        "preview_token": token, "proposed": proposed, "correction_error": error,
    })


@sensitive_post_parameters("current_password")
@login_required(login_url="config-login")
def recovery_tbr_entry(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    book = get_object_or_404(PersonalTBRBook.objects.select_related("personal_tbr__enrollment__month__group", "personal_tbr__enrollment__participant", "catalog_book", "catalog_edition"), pk=pk, personal_tbr__confirmed_at__isnull=False)
    tbr = book.personal_tbr
    label = f"Locked TBR entry #{book.pk}: {tbr.enrollment.participant.user.username} — position {book.position}"
    form = RecoveryBookIdentityForm(
        request.POST or None, expected_confirmation=label, require_password=True,
        initial={
            "catalog_book": book.catalog_book, "catalog_edition": book.catalog_edition,
            "title_snapshot": book.title_snapshot, "author_snapshot": book.author_snapshot,
            "page_count_snapshot": book.page_count_snapshot,
            "cover_url_snapshot": book.cover_url_snapshot, "source_url_snapshot": book.source_url_snapshot,
        },
    )
    if request.method == "POST" and form.is_valid():
        recovery_request = _recovery_request_from_form(
            request, form, tier=3, action="personal_tbr.repair_entry",
            target_type="PersonalTBRBook", target_id=book.pk, target_label=label,
            group=tbr.enrollment.month.group, challenge=tbr.enrollment.month,
            before_state={"position": book.position, "title": book.title_snapshot, "author": book.author_snapshot, "match_count": book.matches.count()},
        )
        try:
            repair_tbr_entry(book=book, values=_recovery_book_values(form.cleaned_data), recovery_request=recovery_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, "Locked TBR entry was repaired and all matching/reward state was reconciled.")
            return redirect("recovery-tbr-detail", pk=tbr.pk)
    return render(request, "core/recovery_book_identity.html", {
        "form": form, "tier": 3, "kind": "Locked Personal TBR Entry", "object": book,
        "used": True, "cancel_url": reverse("recovery-tbr-detail", kwargs={"pk": tbr.pk}),
        "backup_advisory": stored_backup_advisory(),
        "platform_timezone": get_platform_settings().timezone,
    })


@sensitive_post_parameters("current_password")
@login_required(login_url="config-login")
def recovery_tbr_rebuild(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    tbr = get_object_or_404(PersonalTBR.objects.select_related("enrollment__month__group", "enrollment__participant"), pk=pk, confirmed_at__isnull=False)
    label = tbr_label(tbr)
    initial = [{
        "include": True, "position": book.position, "catalog_book": book.catalog_book,
        "catalog_edition": book.catalog_edition, "title_snapshot": book.title_snapshot,
        "author_snapshot": book.author_snapshot, "page_count_snapshot": book.page_count_snapshot,
        "cover_url_snapshot": book.cover_url_snapshot, "source_url_snapshot": book.source_url_snapshot,
    } for book in tbr.books.order_by("position", "pk")]
    confirmation_form = RecoveryConfirmationForm(request.POST or None, expected_confirmation=label, require_password=True, prefix="confirm")
    book_formset = LockedTbrListBookFormSet(request.POST or None, initial=initial, prefix="books")
    if request.method == "POST" and confirmation_form.is_valid() and book_formset.is_valid():
        books = [{
            "position": form.cleaned_data["position"],
            **_recovery_book_values(form.cleaned_data),
        } for form in book_formset if form.cleaned_data.get("include")]
        recovery_request = RecoveryRequest(
            actor=request.user, tier=3, action="personal_tbr.rebuild_locked_list",
            target_type="PersonalTBR", target_id=str(tbr.pk), target_label=label,
            reason=confirmation_form.cleaned_data["reason"], required_confirmation=label,
            supplied_confirmation=confirmation_form.cleaned_data["confirmation"],
            current_password=confirmation_form.cleaned_data["current_password"],
            confirmation_method="exact target label plus current password",
            group=tbr.enrollment.month.group, challenge=tbr.enrollment.month,
            before_state={"locked_count": tbr.books.count(), "qualifying_match_count": PersonalTBRMatch.objects.filter(personal_tbr_book__personal_tbr=tbr, is_qualifying=True).count()},
        )
        try:
            rebuild_locked_tbr(tbr=tbr, books=books, recovery_request=recovery_request)
        except ValidationError as error:
            _add_recovery_error(confirmation_form, error)
        else:
            messages.success(request, "The locked Personal TBR was atomically rebuilt and reconciled.")
            return redirect("recovery-tbr-detail", pk=tbr.pk)
    return render(request, "core/recovery_tbr_rebuild.html", {
        "tbr": tbr, "confirmation_form": confirmation_form, "book_formset": book_formset,
        "current_count": tbr.books.count(), "current_matched_count": PersonalTBRMatch.objects.filter(personal_tbr_book__personal_tbr=tbr, is_qualifying=True).count(),
        "current_completion": PersonalTBRCompletionAward.objects.filter(personal_tbr=tbr, is_qualifying=True).exists(),
        "cancel_url": reverse("recovery-tbr-detail", kwargs={"pk": tbr.pk}),
        "backup_advisory": stored_backup_advisory(),
        "platform_timezone": get_platform_settings().timezone,
    })


@login_required(login_url="config-login")
def recovery_tbr_match(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    match = get_object_or_404(PersonalTBRMatch.objects.select_related("month__group", "participant", "submission", "personal_tbr_book__personal_tbr"), pk=pk)
    label = tbr_match_label(match)
    form = TbrMatchRecoveryForm(
        request.POST or None, personal_tbr=match.personal_tbr_book.personal_tbr,
        expected_confirmation=label,
        initial={"target_book": match.personal_tbr_book, "decision": "pending"},
    )
    if request.method == "POST" and form.is_valid():
        recovery_request = _recovery_request_from_form(
            request, form, tier=2, action="personal_tbr_match.recover",
            target_type="PersonalTBRMatch", target_id=match.pk, target_label=label,
            group=match.month.group, challenge=match.month,
            before_state={"status": match.status, "is_qualifying": match.is_qualifying, "personal_tbr_book_id": match.personal_tbr_book_id},
        )
        try:
            recover_tbr_match(match=match, decision=form.cleaned_data["decision"], target_book=form.cleaned_data["target_book"], recovery_request=recovery_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, "Personal TBR match and dependent reward/completion state were reconciled.")
            return redirect("recovery-tbr-detail", pk=match.personal_tbr_book.personal_tbr_id)
    return render(request, "core/recovery_match.html", {
        "form": form, "kind": "Personal TBR", "match": match,
        "book_title": match.personal_tbr_book.title_snapshot,
        "cancel_url": reverse("recovery-tbr-detail", kwargs={"pk": match.personal_tbr_book.personal_tbr_id}),
        "purge_url": reverse("recovery-tbr-match-purge", kwargs={"pk": match.pk}),
    })


@sensitive_post_parameters("current_password")
@login_required(login_url="config-login")
def recovery_tbr_match_purge(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    match = get_object_or_404(PersonalTBRMatch.objects.select_related("month__group", "participant", "personal_tbr_book__personal_tbr"), pk=pk)
    label = tbr_match_label(match)
    form = RecoveryConfirmationForm(request.POST or None, expected_confirmation=label, require_password=True)
    if request.method == "POST" and form.is_valid():
        recovery_request = _recovery_request_from_form(
            request, form, tier=3, action="personal_tbr_match.purge", target_type="PersonalTBRMatch",
            target_id=match.pk, target_label=label, group=match.month.group, challenge=match.month,
            before_state={"status": match.status, "is_qualifying": match.is_qualifying},
        )
        try:
            purge_tbr_match(match=match, recovery_request=recovery_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, "Malformed Personal TBR match was purged after source reconciliation.")
            return redirect("recovery-tbr-detail", pk=match.personal_tbr_book.personal_tbr_id)
    return _recovery_confirmation_page(
        request, form=form, tier=3, title=f"Purge malformed {label}?",
        description="This permanently removes only the malformed match aggregate and its per-book provenance after completion reconciliation.",
        cancel_url=reverse("recovery-tbr-detail", kwargs={"pk": match.personal_tbr_book.personal_tbr_id}), action_label="Purge Match",
    )


@login_required(login_url="config-login")
def recovery_game_list(request):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    games = Game.objects.select_related("month__group").annotate(
        recovery_application_count=Count("reward_applications"),
    ).order_by("month__group__name", "-month__starts_on", "starts_at", "name")
    applications = GameRewardApplication.objects.select_related("game__month__group").annotate(
        recovery_recipient_count=Count("recipients"),
    ).order_by("game__month__group__name", "-game__month__starts_on", "applied_at", "pk")
    return render(request, "core/recovery_game_list.html", {"games": games, "applications": applications})


@login_required(login_url="config-login")
def recovery_game_detail(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    game = get_object_or_404(Game.objects.select_related("month__group"), pk=pk)
    return render(request, "core/recovery_game_detail.html", {
        "game": game,
        "applications": game.reward_applications.prefetch_related("recipients__participant", "recipients__provenance").order_by("applied_at", "pk"),
    })


@login_required(login_url="config-login")
def recovery_game_status(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    game = get_object_or_404(Game.objects.select_related("month__group"), pk=pk)
    active = not game.is_active
    label = f"Game #{game.pk}: {game.name}"
    form = RecoveryConfirmationForm(request.POST or None, expected_confirmation=label)
    if request.method == "POST" and form.is_valid():
        recovery_request = _recovery_request_from_form(
            request, form, tier=2, action="game.reactivate" if active else "game.retire",
            target_type="Game", target_id=game.pk, target_label=label,
            group=game.month.group, challenge=game.month,
            before_state={"is_active": game.is_active, "application_count": game.reward_applications.count()},
        )
        try:
            set_game_active(game=game, active=active, recovery_request=recovery_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, f"Game was {'reactivated' if active else 'retired'} without changing frozen rewards.")
            return redirect("recovery-game-detail", pk=game.pk)
    verb = "Reactivate" if active else "Retire"
    return _recovery_confirmation_page(
        request, form=form, tier=2, title=f"{verb} {game.name}?",
        description="Frozen Game reward applications and recipients remain unchanged.",
        cancel_url=reverse("recovery-game-detail", kwargs={"pk": game.pk}), action_label=verb,
    )


@login_required(login_url="config-login")
def recovery_game_application(request, pk, mode):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    if mode not in {"void", "restore", "repair"}:
        raise Http404
    application = get_object_or_404(GameRewardApplication.objects.select_related("game__month__group"), pk=pk)
    label = game_application_label(application)
    form = RecoveryConfirmationForm(request.POST or None, expected_confirmation=label)
    if request.method == "POST" and form.is_valid():
        recovery_request = _recovery_request_from_form(
            request, form, tier=2, action=f"game_reward.{mode}",
            target_type="GameRewardApplication", target_id=application.pk, target_label=label,
            group=application.game.month.group, challenge=application.game.month,
            before_state={"is_voided": application.is_voided, "amount": application.amount, "recipient_count": application.recipients.count()},
        )
        try:
            recover_game_application(application=application, mode=mode, recovery_request=recovery_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, f"Game reward {mode} completed from its frozen application and recipient truth.")
            return redirect("recovery-game-detail", pk=application.game_id)
    return _recovery_confirmation_page(
        request, form=form, tier=2, title=f"{mode.title()} {label}?",
        description=f"Frozen amount: +{application.amount}. Frozen recipients: {application.recipients.count()}. No current roster recalculation occurs.",
        cancel_url=reverse("recovery-game-detail", kwargs={"pk": application.game_id}), action_label=mode.title(),
    )


@login_required(login_url="config-login")
def recovery_game_recreate(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    application = get_object_or_404(GameRewardApplication.objects.select_related("game__month__group"), pk=pk)
    label = game_application_label(application)
    form = GameReplacementRecoveryForm(request.POST or None, expected_confirmation=label)
    if request.method == "POST" and form.is_valid():
        recovery_request = _recovery_request_from_form(
            request, form, tier=2, action="game_reward.recreate",
            target_type="GameRewardApplication", target_id=application.pk, target_label=label,
            group=application.game.month.group, challenge=application.game.month,
            before_state={"is_voided": application.is_voided, "frozen_amount": application.amount},
        )
        try:
            recreate_game_application(application=application, amount=form.cleaned_data["amount"], recovery_request=recovery_request)
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(request, "A new canonical Game reward application was created; the original void history remains unchanged.")
            return redirect("recovery-game-detail", pk=application.game_id)
    return render(request, "core/recovery_game_recreate.html", {
        "application": application, "form": form,
        "cancel_url": reverse("recovery-game-detail", kwargs={"pk": application.game_id}),
    })


@login_required(login_url="config-login")
def recovery_checkpoint_list(request):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    checkpoints = ProgressCheckpoint.objects.select_related("month__group").annotate(
        recovery_result_count=Count("results"),
        recovery_met_count=Count(
            "results", filter=Q(results__outcome=ProgressCheckpointResult.Outcome.MET),
        ),
        recovery_below_count=Count(
            "results", filter=Q(results__outcome=ProgressCheckpointResult.Outcome.BELOW),
        ),
    ).order_by("month__group__name", "-month__starts_on", "position", "pk")
    return render(request, "core/recovery_checkpoint_list.html", {
        "checkpoints": checkpoints,
        "platform_timezone": get_platform_settings().timezone,
    })


@login_required(login_url="config-login")
def recovery_checkpoint_detail(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    checkpoint = get_object_or_404(
        ProgressCheckpoint.objects.select_related("month__group"), pk=pk,
    )
    return render(request, "core/recovery_checkpoint_detail.html", {
        "checkpoint": checkpoint,
        "summary": checkpoint_result_summary(checkpoint),
        "platform_timezone": get_platform_settings().timezone,
    })


@sensitive_post_parameters("current_password")
@login_required(login_url="config-login")
def recovery_checkpoint_reset(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    checkpoint = get_object_or_404(
        ProgressCheckpoint.objects.select_related("month__group"), pk=pk,
    )
    if checkpoint.evaluation_state != ProgressCheckpoint.EvaluationState.EVALUATED:
        messages.error(request, "Only an evaluated checkpoint is eligible for emergency reset.")
        return redirect("recovery-checkpoint-detail", pk=checkpoint.pk)
    label = checkpoint_recovery_label(checkpoint)
    impact = checkpoint_reset_impact(checkpoint)
    summary = checkpoint_result_summary(checkpoint)
    form = RecoveryConfirmationForm(
        request.POST or None, expected_confirmation=label, require_password=True,
    )
    if request.method == "POST" and form.is_valid():
        recovery_request = _recovery_request_from_form(
            request, form, tier=3, action="CHECKPOINT_EVALUATION_RESET",
            target_type="ProgressCheckpoint", target_id=checkpoint.pk,
            target_label=label, group=checkpoint.month.group,
            challenge=checkpoint.month, impact=impact,
            before_state={
                "configuration": checkpoint_configuration_snapshot(checkpoint),
                "evaluation_state": checkpoint.evaluation_state,
                "evaluated_at": checkpoint.evaluated_at.isoformat() if checkpoint.evaluated_at else None,
                **summary,
            },
        )
        try:
            reset_checkpoint_evaluation(
                checkpoint=checkpoint, recovery_request=recovery_request,
            )
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(
                request,
                "Checkpoint evaluation was reset to Pending under Recovery Hold. Automatic evaluation remains paused.",
            )
            return redirect("recovery-checkpoint-detail", pk=checkpoint.pk)
    return _recovery_confirmation_page(
        request, form=form, tier=3, impact=impact,
        title=f"Reset evaluation for checkpoint {checkpoint.position}?",
        description=(
            "All immutable Reader results from this evaluation will be removed together. "
            "Configuration remains intact, the checkpoint returns to Pending, and Recovery Hold pauses automatic processing."
        ),
        cancel_url=reverse("recovery-checkpoint-detail", kwargs={"pk": checkpoint.pk}),
        action_label="Reset Evaluation",
        checkpoint=checkpoint,
    )


@login_required(login_url="config-login")
def recovery_checkpoint_release(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    checkpoint = get_object_or_404(
        ProgressCheckpoint.objects.select_related("month__group"), pk=pk,
    )
    if not checkpoint.recovery_hold:
        messages.error(request, "This checkpoint is not under Recovery Hold.")
        return redirect("recovery-checkpoint-detail", pk=checkpoint.pk)
    label = checkpoint_recovery_label(checkpoint)
    form = RecoveryConfirmationForm(request.POST or None, expected_confirmation=label)
    if request.method == "POST" and form.is_valid():
        recovery_request = _recovery_request_from_form(
            request, form, tier=2, action="CHECKPOINT_EVALUATION_RELEASED",
            target_type="ProgressCheckpoint", target_id=checkpoint.pk,
            target_label=label, group=checkpoint.month.group,
            challenge=checkpoint.month,
            before_state={
                "configuration": checkpoint_configuration_snapshot(checkpoint),
                "evaluation_state": checkpoint.evaluation_state,
                "recovery_hold": checkpoint.recovery_hold,
            },
        )
        try:
            release_checkpoint_evaluation(
                checkpoint=checkpoint, recovery_request=recovery_request,
            )
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(
                request,
                "Recovery Hold was released. The existing scheduler is now authoritative again.",
            )
            return redirect("recovery-checkpoint-detail", pk=checkpoint.pk)
    return _recovery_confirmation_page(
        request, form=form, tier=2,
        title=f"Release checkpoint {checkpoint.position} for evaluation?",
        description=(
            "This clears only Recovery Hold. It does not evaluate the checkpoint now. "
            "A past-due checkpoint will follow the existing scheduler and Challenge lifecycle rules on the next run."
        ),
        cancel_url=reverse("recovery-checkpoint-detail", kwargs={"pk": checkpoint.pk}),
        action_label="Release for Evaluation",
        checkpoint=checkpoint,
    )


@login_required(login_url="config-login")
def recovery_hardcover_list(request):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    group_connections = list(
        HardcoverConnection.objects.select_related("group").order_by("group__name", "pk")
    )
    reader_connections = list(
        ReaderHardcoverConnection.objects.select_related("user__northbound_profile").order_by("user__username", "pk")
    )
    for connection in (*group_connections, *reader_connections):
        connection.recovery_status = sanitized_credential_status(connection)
    return render(request, "core/recovery_hardcover_list.html", {
        "group_connections": group_connections,
        "reader_connections": reader_connections,
        "platform_timezone": get_platform_settings().timezone,
    })


def _recovery_credential_clear_page(request, *, connection, owner_type):
    reader_connection = owner_type == "Reader"
    label = (
        reader_credential_label(connection)
        if reader_connection else group_credential_label(connection)
    )
    status = sanitized_credential_status(connection)
    form = RecoveryConfirmationForm(request.POST or None, expected_confirmation=label)
    if request.method == "POST" and form.is_valid():
        recovery_request = _recovery_request_from_form(
            request, form, tier=2,
            action=(
                "hardcover.reader_connection_cleared"
                if reader_connection else "hardcover.group_connection_cleared"
            ),
            target_type=connection.__class__.__name__, target_id=connection.pk,
            target_label=label,
            group=None if reader_connection else connection.group,
            before_state={
                "owner_type": owner_type,
                "owner_id": connection.user_id if reader_connection else connection.group_id,
                "connection_existed": True,
                "sanitized_status": status,
            },
        )
        try:
            if reader_connection:
                clear_reader_hardcover_connection(
                    connection=connection, recovery_request=recovery_request,
                )
            else:
                clear_group_hardcover_connection(
                    connection=connection, recovery_request=recovery_request,
                )
        except ValidationError as error:
            _add_recovery_error(form, error)
        else:
            messages.success(
                request,
                f"Broken {owner_type} Hardcover connection was cleared. Its owner may reconnect through the normal workflow.",
            )
            return redirect("recovery-hardcover-list")
    return render(request, "core/recovery_credential_clear.html", {
        "connection": connection, "owner_type": owner_type,
        "owner_label": connection.user.username if reader_connection else connection.group.name,
        "status": status, "form": form,
        "cancel_url": reverse("recovery-hardcover-list"),
        "platform_timezone": get_platform_settings().timezone,
    })


@login_required(login_url="config-login")
def recovery_reader_hardcover_clear(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    connection = get_object_or_404(
        ReaderHardcoverConnection.objects.select_related("user__northbound_profile"), pk=pk,
    )
    return _recovery_credential_clear_page(
        request, connection=connection, owner_type="Reader",
    )


@login_required(login_url="config-login")
def recovery_group_hardcover_clear(request, pk):
    denied = _recovery_owner_denied(request)
    if denied:
        return denied
    connection = get_object_or_404(
        HardcoverConnection.objects.select_related("group"), pk=pk,
    )
    return _recovery_credential_clear_page(
        request, connection=connection, owner_type="Group",
    )


def _platform_group_directory(group_slug=None):
    owner_memberships = Membership.objects.filter(
        is_active=True,
        role=Membership.Role.OWNER,
        user__is_superuser=False,
    ).select_related("user__northbound_profile")
    current_months = ChallengeMonth.objects.exclude(
        status=ChallengeMonth.Status.ARCHIVED
    ).order_by("-starts_on")
    latest_event = AuditEvent.objects.filter(group=OuterRef("pk")).order_by("-created_at")
    group_query = ReadingGroup.objects.annotate(
        participant_count=Count(
            "memberships",
            filter=Q(memberships__is_active=True, memberships__user__is_superuser=False),
            distinct=True,
        ),
        recent_activity_summary=Subquery(latest_event.values("summary")[:1]),
        recent_activity_at=Subquery(latest_event.values("created_at")[:1]),
        recent_activity_actor=Subquery(latest_event.values("actor__username")[:1]),
    )
    if group_slug is not None:
        group_query = group_query.filter(slug=group_slug)
    groups = list(
        group_query
        .prefetch_related(
            Prefetch("memberships", queryset=owner_memberships, to_attr="directory_owners"),
            Prefetch("challenge_months", queryset=current_months, to_attr="directory_months"),
        )
        .order_by("name", "pk")
    )
    for group in groups:
        group.current_challenge = next(
            (month for month in group.directory_months if month.status == ChallengeMonth.Status.ACTIVE),
            group.directory_months[0] if group.directory_months else None,
        )
    return groups


@login_required(login_url="config-login")
def config_group_list(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    return render(request, "core/config_group_list.html", {"groups": _platform_group_directory()})


@login_required(login_url="config-login")
def config_group_detail(request, group_slug):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    group = next(iter(_platform_group_directory(group_slug)), None)
    if group is None:
        raise Http404
    return render(request, "core/config_group_detail.html", {"group": group})


@login_required(login_url="config-login")
def config_group_status_toggle(request, group_slug):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    group = get_object_or_404(ReadingGroup, slug=group_slug)
    return redirect("recovery-group-status", pk=group.pk)


@login_required(login_url="config-login")
def platform_owner_list(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    owners = get_user_model().objects.filter(is_superuser=True).order_by("username")
    invitations = PlatformOwnerInvitation.objects.select_related("created_by", "redeemed_by", "revoked_by")
    return render(request, "core/platform_owner_list.html", {"owners": owners, "invitations": invitations})


@login_required(login_url="config-login")
def platform_owner_create(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    form = PlatformOwnerInvitationForm(request.POST or None, owner=request.user)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            invitation, token = PlatformOwnerInvitation.issue(request.user)
            AuditEvent.objects.create(
                actor=request.user,
                action="platform.owner_invitation_created",
                object_type="PlatformOwnerInvitation",
                object_id=str(invitation.pk),
                summary="Created a seven-day platform owner invitation.",
            )
        base_url = settings.NORTHBOUND_URL or request.build_absolute_uri("/").rstrip("/")
        invitation_url = f"{base_url}{reverse('platform-owner-accept', kwargs={'token': token})}"
        return render(request, "core/platform_owner_invitation_created.html", {
            "invitation": invitation,
            "invitation_url": invitation_url,
        })
    return render(request, "core/platform_owner_create.html", {"form": form})


def platform_owner_accept(request, token):
    invitation = PlatformOwnerInvitation.objects.filter(
        token_hash=hash_platform_owner_invitation_token(token)
    ).first()
    if not invitation or not invitation.is_valid:
        return render(request, "core/platform_owner_invitation_invalid.html", status=410)

    form = PlatformOwnerAcceptanceForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                with transaction.atomic():
                    invitation = PlatformOwnerInvitation.objects.select_for_update().get(pk=invitation.pk)
                    if not invitation.is_valid:
                        return render(request, "core/platform_owner_invitation_invalid.html", status=410)
                    owner = form.save()
                    invitation.redeemed_at = timezone.now()
                    invitation.redeemed_by = owner
                    invitation.save(update_fields=["redeemed_at", "redeemed_by"])
                    AuditEvent.objects.create(
                        actor=owner,
                        action="platform.owner_invitation_redeemed",
                        object_type="PlatformOwnerInvitation",
                        object_id=str(invitation.pk),
                        summary=f"Redeemed a platform owner invitation as {owner.username}.",
                    )
                login(request, owner)
                messages.success(request, "Your Platform Owner account is ready.")
                return redirect("config-dashboard")
        except (ValidationError, DatabaseError):
            form.add_error(None, "These sign-in identifiers could not be saved. Please review them and try again.")
    return render(request, "core/platform_owner_accept.html", {"form": form, "invitation": invitation})


@login_required(login_url="config-login")
def platform_owner_invitation_revoke(request, pk):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    invitation = get_object_or_404(PlatformOwnerInvitation, pk=pk)
    if request.method == "POST" and invitation.is_valid:
        invitation.revoked_at = timezone.now()
        invitation.revoked_by = request.user
        invitation.save(update_fields=["revoked_at", "revoked_by"])
        AuditEvent.objects.create(
            actor=request.user,
            action="platform.owner_invitation_revoked",
            object_type="PlatformOwnerInvitation",
            object_id=str(invitation.pk),
            summary="Revoked an unused platform owner invitation.",
        )
        messages.success(request, "The platform owner invitation was revoked.")
    return redirect("platform-owner-list")


@login_required(login_url="config-login")
def platform_owner_status_toggle(request, pk):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    owner = get_object_or_404(get_user_model(), pk=pk, is_superuser=True)
    return redirect("recovery-account-status", pk=owner.pk)


@login_required(login_url="config-login")
def config_user_list(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    users = get_user_model().objects.filter(is_superuser=False).annotate(
        membership_count=Count("reading_memberships", distinct=True)
    ).order_by("username")
    return render(request, "core/config_user_list.html", {"users": users})


@login_required(login_url="config-login")
def config_user_detail(request, pk):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    account_user = get_object_or_404(get_user_model(), pk=pk)
    profile, _ = UserProfile.objects.get_or_create(user=account_user)
    current_statuses = (
        ChallengeMonth.Status.UPCOMING,
        ChallengeMonth.Status.ACTIVE,
        ChallengeMonth.Status.FINALIZING,
    )
    memberships = account_user.reading_memberships.select_related("group").prefetch_related(
        Prefetch(
            "month_enrollments",
            queryset=MonthEnrollment.objects.filter(month__status__in=current_statuses, is_active=True).select_related("month"),
            to_attr="current_challenge_enrollments",
        ),
        Prefetch(
            "challenge_staff_assignments",
            queryset=ChallengeStaffAssignment.objects.filter(
                month__status__in=current_statuses,
                ended_at__isnull=True,
            ).select_related("month", "team"),
            to_attr="current_challenge_staffing",
        ),
    ).order_by("group__name")
    return render(request, "core/config_user_detail.html", {
        "account_user": account_user,
        "profile": profile,
        "memberships": memberships,
    })


@login_required(login_url="config-login")
def config_user_edit(request, pk):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    account_user = get_object_or_404(get_user_model(), pk=pk, is_superuser=False)
    original_identity = {
        "username": account_user.username,
        "first_name": account_user.first_name,
        "last_name": account_user.last_name,
        "email": account_user.email,
        "display_name": UserProfile.objects.get_or_create(user=account_user)[0].discord_username,
    }
    form = PlatformAccountIdentityForm(request.POST or None, instance=account_user)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                changes = []
                field_labels = {
                    "username": "username",
                    "first_name": "first name",
                    "last_name": "last name",
                    "email": "email address",
                    "display_name": "Display Name",
                }
                for field_name, label in field_labels.items():
                    if original_identity[field_name] != form.cleaned_data[field_name]:
                        changes.append(label)
                with transaction.atomic():
                    updated = form.save()
                    if changes:
                        AuditEvent.objects.create(
                            actor=request.user,
                            action="account.identity_updated",
                            object_type="User",
                            object_id=str(updated.pk),
                            summary=f"Updated identity fields for account {updated.username}: {', '.join(changes)}.",
                        )
                if changes:
                    messages.success(request, f"Account identity for {updated.username} was updated.")
                else:
                    messages.info(request, f"No identity changes were needed for {updated.username}.")
                return redirect("config-user-detail", pk=updated.pk)
        except (ValidationError, DatabaseError):
            form.add_error(None, "These sign-in identifiers could not be saved. Please review them and try again.")
    return render(request, "core/config_user_edit.html", {
        "account_user": account_user,
        "form": form,
    })


@login_required(login_url="config-login")
def config_user_password_reset(request, pk):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    account_user = get_object_or_404(get_user_model(), pk=pk, is_superuser=False)
    if request.method == "POST":
        temporary_password = secrets.token_urlsafe(12)
        account_user.set_password(temporary_password)
        account_user.save(update_fields=["password"])
        profile, _ = UserProfile.objects.get_or_create(user=account_user)
        profile.must_change_password = True
        profile.save(update_fields=["must_change_password"])
        AuditEvent.objects.create(
            actor=request.user,
            action="account.temporary_password_issued",
            object_type="User",
            object_id=str(account_user.pk),
            summary=f"Issued a temporary password for {account_user.username}; forced password change enabled.",
        )
        return render(request, "core/config_temporary_password.html", {"account_user": account_user, "temporary_password": temporary_password})
    return render(request, "core/confirm_remove.html", {
        "eyebrow": "Platform User Management",
        "title": f"Reset {account_user.username}'s password?",
        "description": "Northbound will generate a temporary password and require the user to replace it after signing in. Their existing password cannot be viewed or recovered.",
        "cancel_url": reverse("config-user-detail", kwargs={"pk": account_user.pk}),
        "action_label": "Generate Temporary Password",
        "hide_reason": True,
    })


@login_required(login_url="config-login")
def config_user_status_toggle(request, pk):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    account_user = get_object_or_404(get_user_model(), pk=pk, is_superuser=False)
    return redirect("recovery-account-status", pk=account_user.pk)


AUDIT_PAGE_SIZE = 50


def _audit_date_bounds(value):
    try:
        selected_date = date.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    platform_timezone = get_platform_timezone()
    start = datetime.combine(selected_date, time.min, tzinfo=platform_timezone)
    end = datetime.combine(selected_date + timedelta(days=1), time.min, tzinfo=platform_timezone)
    return start, end


def _filtered_audit_events(request):
    events = AuditEvent.objects.select_related("actor", "group")
    filters = {
        "search": request.GET.get("search", "").strip(),
        "action": request.GET.get("action", "").strip(),
        "actor": request.GET.get("actor", "").strip(),
        "group": request.GET.get("group", "").strip(),
        "date": request.GET.get("date", "").strip(),
    }
    if filters["search"]:
        events = events.filter(summary__icontains=filters["search"])
    if filters["action"]:
        events = events.filter(action=filters["action"])
    if filters["actor"] == "system":
        events = events.filter(actor__isnull=True)
    elif filters["actor"].isdigit():
        events = events.filter(actor_id=int(filters["actor"]))
    if filters["group"].isdigit():
        events = events.filter(group_id=int(filters["group"]))
    date_bounds = _audit_date_bounds(filters["date"])
    if date_bounds:
        events = events.filter(created_at__gte=date_bounds[0], created_at__lt=date_bounds[1])
    return events, filters


def _audit_filter_options():
    actions = sorted(
        (
            {"value": action, "label": audit_action_label(action)}
            for action in AuditEvent.objects.values_list("action", flat=True).distinct()
        ),
        key=lambda item: (item["label"], item["value"]),
    )
    actors = [
        {"id": actor_id, "username": username, "is_active": is_active}
        for actor_id, username, is_active in AuditEvent.objects.exclude(actor__isnull=True)
        .values_list("actor_id", "actor__username", "actor__is_active")
        .distinct()
        .order_by("actor__username")
    ]
    groups = [
        {"id": group_id, "name": name}
        for group_id, name in AuditEvent.objects.exclude(group__isnull=True)
        .values_list("group_id", "group__name")
        .distinct()
        .order_by("group__name")
    ]
    return actions, actors, groups


@login_required(login_url="config-login")
def config_audit(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    events, filters = _filtered_audit_events(request)
    paginator = Paginator(events, AUDIT_PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page"))
    query = request.GET.copy()
    query.pop("page", None)
    actions, actors, groups = _audit_filter_options()
    return render(request, "core/config_audit.html", {
        "events": page_obj.object_list,
        "page_obj": page_obj,
        "filters": filters,
        "filters_active": any(filters.values()),
        "filter_query": query.urlencode(),
        "action_options": actions,
        "actor_options": actors,
        "group_options": groups,
        "platform_timezone": get_platform_settings().timezone,
    })


def _csv_safe(value):
    text = str(value or "")
    return f"'{text}" if text.startswith(("=", "+", "-", "@")) else text


@login_required(login_url="config-login")
def config_audit_export(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    events, _ = _filtered_audit_events(request)
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    platform_timezone = get_platform_timezone()
    export_date = timezone.localdate(timezone=platform_timezone).isoformat()
    response["Content-Disposition"] = f'attachment; filename="northbound-audit-activity-{export_date}.csv"'
    writer = csv.writer(response)
    writer.writerow(["Timestamp", "Action", "Action Identifier", "Actor", "Group", "Summary"])
    for event in events.iterator():
        local_timestamp = timezone.localtime(event.created_at, platform_timezone).isoformat()
        writer.writerow([
            local_timestamp,
            _csv_safe(event.action_label),
            _csv_safe(event.action),
            _csv_safe(event.actor.username if event.actor else "System"),
            _csv_safe(event.group.name if event.group else "Platform"),
            _csv_safe(safe_audit_summary(event.summary)),
        ])
    return response


@login_required(login_url="config-login")
def platform_settings(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    return redirect("config-dashboard")


@login_required(login_url="config-login")
def platform_general_settings(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    platform_settings = get_platform_settings()
    original_values = {
        field: getattr(platform_settings, field)
        for field in (
            "display_name",
            "timezone",
            "allow_public_registration",
            "allow_user_group_creation",
            "discord_notifications_override",
        )
    }
    form = PlatformSettingsForm(request.POST or None, instance=platform_settings)
    if request.method == "POST" and form.is_valid():
        changed_fields = list(form.changed_data)
        if (original_values["discord_notifications_override"] is None
                and form.cleaned_data.get("discord_notifications_override") is not None
                and "discord_notifications_override" not in changed_fields):
            changed_fields.append("discord_notifications_override")
        form.save()
        if changed_fields:
            field_labels = {
                "discord_notifications_override": "Global Discord notifications",
                "display_name": "Platform display name",
                "timezone": "Platform timezone",
                "allow_public_registration": "Public registration",
                "allow_user_group_creation": "Normal account group creation",
            }

            def display_value(value):
                return "Inherited from environment" if value is None else "Enabled" if value is True else "Disabled" if value is False else str(value)

            changes = "; ".join(
                f"{field_labels[field]} changed from {display_value(original_values[field])} to "
                f"{display_value(form.cleaned_data[field])}"
                for field in changed_fields
            )
            AuditEvent.objects.create(
                actor=request.user,
                action="platform.general_settings_updated",
                object_type="PlatformSettings",
                object_id=str(platform_settings.pk),
                summary=f"Updated General Settings: {changes}.",
            )
            messages.success(request, "General Settings were updated.")
        else:
            messages.info(request, "General Settings were already up to date.")
        return redirect("platform-general-settings")
    from .discord_policy import delivery_policy
    from .discord_manual import FAILURES
    policy = delivery_policy()
    return render(request, "core/platform_general_settings.html", {
        "form": form, "discord_policy": policy,
        "discord_delivery_notice": FAILURES.get(policy.blocking_reason, "Delivery permitted, subject to Group preferences, consent, and available workers."),
    })


@login_required(login_url="config-login")
@sensitive_post_parameters("client_secret")
@sensitive_variables("client_secret")
def platform_hardcover_oauth(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    application = HardcoverOAuthApplication.objects.first()
    form = HardcoverOAuthApplicationForm(request.POST or None, instance=application)
    urls = canonical_oauth_urls()
    if request.method == "POST" and form.is_valid():
        client_secret = form.cleaned_data["client_secret"]
        if urls.error:
            form.add_error(None, urls.error)
        else:
            created = application is None
            application = application or HardcoverOAuthApplication()
            application, replaced_secret = save_oauth_application(
                application=application,
                client_id=form.cleaned_data["client_id"],
                client_secret=client_secret,
                enabled=form.cleaned_data["enabled"],
                urls=urls,
            )
            action = "platform.hardcover_oauth_created" if created else "platform.hardcover_oauth_updated"
            details = []
            if replaced_secret:
                details.append("client secret replaced")
            details.append("enabled" if application.enabled else "disabled")
            AuditEvent.objects.create(
                actor=request.user,
                action=action,
                object_type="HardcoverOAuthApplication",
                object_id=str(application.pk),
                summary=f"Hardcover OAuth configuration saved ({'; '.join(details)}).",
            )
            messages.success(request, "Hardcover OAuth configuration was saved locally.")
            return redirect("platform-hardcover-oauth")
    return render(request, "core/platform_hardcover_oauth.html", {
        "form": form,
        "application": application,
        "oauth_status": oauth_application_status(application, urls),
        "oauth_scopes": OAUTH_SCOPES,
        "website_url": urls.website_url,
        "redirect_uri": urls.redirect_uri,
        "url_error": urls.error,
    })


@login_required(login_url="config-login")
def platform_system_status(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    return render(request, "core/platform_system_status.html", build_system_status())


@login_required(login_url="config-login")
def platform_storage_maintenance(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    context = storage_overview()
    context.update({
        "audit_retention_years": AUDIT_RETENTION_YEARS,
        "platform_timezone": get_platform_settings().timezone,
    })
    return render(request, "core/platform_storage_maintenance.html", context)


def _maintenance_confirmation(request, **context):
    context.setdefault("error", "")
    context.setdefault("cancel_url", reverse("platform-storage-maintenance"))
    return render(request, "core/platform_maintenance_confirm.html", context)


@login_required(login_url="config-login")
def platform_cache_cleanup(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    usage = disposable_cache_usage()
    if not usage["count"]:
        messages.info(request, "There are currently no disposable cache files eligible for cleanup.")
        return redirect("platform-storage-maintenance")
    context = {
        "eyebrow": "Disposable Cache Cleanup",
        "title": "Remove Disposable Cache Files?",
        "description": (
            f"This permanently removes {usage['count']} explicitly reproducible cache file(s) "
            f"using approximately {filesizeformat(usage['size'])}. Persistent media and Stored Backups are not affected."
        ),
        "confirmation_word": "CLEANUP",
        "action_label": "Clean Disposable Cache",
    }
    if request.method == "POST":
        if request.POST.get("confirmation") != "CLEANUP":
            context["error"] = "Enter CLEANUP exactly to confirm."
        else:
            try:
                result = cleanup_disposable_cache(actor=request.user)
            except (MaintenanceBusyError, RuntimeError) as exc:
                context["error"] = str(exc)
            else:
                message = (
                    f"Removed {result['count']} disposable cache file(s) and reclaimed "
                    f"{filesizeformat(result['size'])}."
                )
                if result["failed_count"]:
                    messages.warning(
                        request,
                        f"{message} {result['failed_count']} file(s) could not be removed.",
                    )
                else:
                    messages.success(request, message)
                return redirect("platform-storage-maintenance")
    return _maintenance_confirmation(request, **context)


@login_required(login_url="config-login")
def platform_audit_prune(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    try:
        years = int(request.POST.get("years") or request.GET.get("years") or "")
        preview = audit_prune_preview(years)
    except (TypeError, ValueError):
        messages.error(request, "Choose one, two, or three years of audit history to retain.")
        return redirect("platform-storage-maintenance")
    context = {
        "eyebrow": "Audit History Pruning",
        "title": "Permanently Prune Audit History?",
        "description": (
            f"This permanently deletes {preview['affected_count']} audit event(s) older than "
            f"{years} year(s). Deleted history can be recovered only by restoring an appropriate backup."
        ),
        "confirmation_word": "PRUNE",
        "action_label": "Prune Audit History",
        "hidden_fields": {"years": years},
    }
    if request.method == "POST":
        if request.POST.get("confirmation") != "PRUNE":
            context["error"] = "Enter PRUNE exactly to confirm."
        else:
            try:
                result = prune_audit_history(years=years, actor=request.user)
            except (MaintenanceBusyError, RuntimeError) as exc:
                context["error"] = str(exc)
            else:
                messages.success(
                    request,
                    f"Pruned {result['count']} audit event(s) older than {years} year(s).",
                )
                return redirect("platform-storage-maintenance")
    return _maintenance_confirmation(request, **context)


@login_required(login_url="config-login")
def platform_sqlite_optimize(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    if connection.vendor != "sqlite":
        messages.info(request, "Northbound database optimization is available only for SQLite deployments.")
        return redirect("platform-storage-maintenance")
    overview = storage_overview()
    context = {
        "eyebrow": "SQLite Database Optimization",
        "title": "Optimize the SQLite Database?",
        "description": (
            f"The database currently uses approximately {filesizeformat(overview['database_size'] or 0)}. "
            "Optimization compacts unused pages and may briefly require exclusive database access. "
            "It does not delete live records."
        ),
        "confirmation_word": "OPTIMIZE",
        "action_label": "Optimize Database",
    }
    if request.method == "POST":
        if request.POST.get("confirmation") != "OPTIMIZE":
            context["error"] = "Enter OPTIMIZE exactly to confirm."
        else:
            try:
                result = optimize_sqlite_database(actor=request.user)
            except (MaintenanceBusyError, RuntimeError, OSError) as exc:
                context["error"] = str(exc)
            else:
                messages.success(
                    request,
                    f"SQLite optimization completed. Database size changed from "
                    f"{filesizeformat(result['before_size'])} to {filesizeformat(result['after_size'])}; "
                    f"{filesizeformat(result['reclaimed'])} reclaimed.",
                )
                return redirect("platform-storage-maintenance")
    return _maintenance_confirmation(request, **context)


def _stored_backup_or_404(filename):
    try:
        backup_path = stored_backup_path(filename)
    except ValueError:
        raise Http404
    if not backup_path.is_file():
        raise Http404
    return backup_path


@login_required(login_url="config-login")
def platform_backups(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    is_sqlite = connection.vendor == "sqlite"
    backup_settings = PlatformBackupSettings.load()
    backup_settings_form = PlatformBackupSettingsForm(request.POST or None, instance=backup_settings)
    if request.method == "POST" and backup_settings_form.is_valid():
        backup_settings_form.save()
        if is_sqlite:
            for expired_backup in list_automatic_backups()[backup_settings.retention_count:]:
                expired_backup.unlink(missing_ok=True)
        selected_days = ", ".join(dict(PlatformBackupSettings.Weekday.choices)[day] for day in backup_settings.weekdays)
        AuditEvent.objects.create(actor=request.user, action="platform.backup_settings_updated", object_type="PlatformBackupSettings", object_id=str(backup_settings.pk), summary=f"Updated automatic backups to {selected_days} at {backup_settings.backup_time}; retaining {backup_settings.retention_count}.")
        messages.success(request, "Automatic backup settings were updated.")
        return redirect("platform-backups")
    stored_paths = list_stored_backups() if is_sqlite else []
    stored_backups = [{
        "name": path.name,
        "size": path.stat().st_size,
        "modified": datetime.fromtimestamp(path.stat().st_mtime, tz=get_platform_timezone()),
        "kind": "Automatic" if path.name.startswith("northbound-automatic-") else "Manual",
    } for path in stored_paths]
    return render(request, "core/platform_backups.html", {
        "is_sqlite": is_sqlite,
        "restore_pending": pending_restore_path().exists() if is_sqlite else False,
        "web_restart_enabled": settings.NORTHBOUND_WEB_RESTART,
        "backup_settings_form": backup_settings_form,
        "stored_backups": stored_backups,
        "backup_location": str(automatic_backup_directory()) if is_sqlite else None,
        "stored_backup_size": sum(backup["size"] for backup in stored_backups),
        "next_scheduled_run": next_scheduled_backup(backup_settings) if is_sqlite else None,
        "platform_timezone": get_platform_settings().timezone,
    })


@login_required(login_url="config-login")
def platform_backup_create(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    if request.method != "POST":
        return redirect("platform-backups")
    if connection.vendor != "sqlite":
        messages.error(request, "In-app backups currently support the standard SQLite deployment. Back up PostgreSQL with its native tools.")
        return redirect("platform-backups")
    try:
        backup_path = create_stored_backup()
    except (OSError, ValueError, sqlite3.Error) as exc:
        messages.error(request, f"The backup could not be created: {exc}")
        return redirect("platform-backups")
    AuditEvent.objects.create(
        actor=request.user,
        action="platform.backup_created",
        object_type="PlatformBackup",
        object_id=backup_path.name,
        summary="Created a stored manual backup containing SQLite data and uploaded media.",
    )
    messages.success(request, "Backup created and added to Stored Backups.")
    return redirect("platform-backups")


@login_required(login_url="config-login")
def stored_backup_download(request, filename):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    backup_path = _stored_backup_or_404(filename)
    AuditEvent.objects.create(
        actor=request.user,
        action="platform.backup_downloaded",
        object_type="PlatformBackup",
        object_id=filename,
        summary=f"Downloaded stored backup {filename}.",
    )
    return FileResponse(backup_path.open("rb"), as_attachment=True, filename=filename, content_type="application/zip")


@login_required(login_url="config-login")
def stored_backup_delete(request, filename):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    backup_path = _stored_backup_or_404(filename)
    if request.method == "POST":
        backup_path.unlink()
        AuditEvent.objects.create(
            actor=request.user,
            action="platform.backup_deleted",
            object_type="PlatformBackup",
            object_id=filename,
            summary=f"Deleted stored backup {filename}.",
        )
        messages.success(request, "The stored backup was deleted.")
        return redirect("platform-backups")
    return render(request, "core/confirm_remove.html", {
        "eyebrow": "Stored Backups",
        "title": "Delete This Backup?",
        "description": f"{filename} will be permanently removed from stored backups.",
        "cancel_url": reverse("platform-backups"),
        "action_label": "Delete Backup",
        "hide_reason": True,
    })


@login_required(login_url="config-login")
def platform_backup_restore(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    if request.method != "POST" or connection.vendor != "sqlite":
        return redirect("platform-backups")
    uploaded_backup = request.FILES.get("backup")
    if not uploaded_backup:
        messages.error(request, "Choose a Northbound backup ZIP to restore.")
        return redirect("platform-backups")
    try:
        stage_restore(uploaded_backup)
    except (ValueError, zipfile.BadZipFile, json.JSONDecodeError) as exc:
        messages.error(request, f"The backup could not be staged: {exc}")
        return redirect("platform-backups")
    AuditEvent.objects.create(actor=request.user, action="platform.restore_staged", object_type="PlatformBackup", summary="Validated and staged a platform restore for the next application restart.")
    messages.success(request, "Backup validated and staged. Restart Northbound to apply it before the web server starts.")
    return redirect("platform-backups")


@require_GET
def health(request):
    return health_response()


def _restore_confirmation_error(request):
    if not request.user.check_password(request.POST.get("current_password", "")):
        return "Your current password is incorrect."
    if request.POST.get("confirmation") != "RESTORE":
        return "Enter RESTORE exactly to confirm."
    return ""


def _render_restore_restarting(request):
    AuditEvent.objects.create(
        actor=request.user,
        action="platform.restore_restart_requested",
        object_type="PlatformBackup",
        summary="Requested a graceful application restart to apply the staged restore.",
    )

    def stop_gunicorn():
        try:
            master_pid = int(Path("/tmp/northbound-gunicorn.pid").read_text().strip())
            os.kill(master_pid, signal.SIGTERM)
        except (OSError, ValueError):
            pass

    threading.Timer(2, stop_gunicorn).start()
    return render(request, "core/platform_restore_restarting.html")


@login_required(login_url="config-login")
def stored_backup_restore(request, filename):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    if connection.vendor != "sqlite":
        return redirect("platform-backups")
    backup_path = _stored_backup_or_404(filename)
    error = ""
    if request.method == "POST":
        error = _restore_confirmation_error(request)
        if not error:
            try:
                stage_stored_restore(backup_path)
            except (ValueError, zipfile.BadZipFile, json.JSONDecodeError, OSError) as exc:
                error = f"The backup could not be staged: {exc}"
            else:
                AuditEvent.objects.create(
                    actor=request.user,
                    action="platform.restore_staged",
                    object_type="PlatformBackup",
                    object_id=filename,
                    summary=f"Validated and staged stored backup {filename} for restoration.",
                )
                if settings.NORTHBOUND_WEB_RESTART:
                    return _render_restore_restarting(request)
                messages.success(
                    request,
                    "Backup validated and staged. Restart Northbound to apply it before the web server starts.",
                )
                return redirect("platform-backups")
    return render(request, "core/platform_restore_restart.html", {
        "error": error,
        "backup_name": filename,
        "form_action": reverse("stored-backup-restore", kwargs={"filename": filename}),
    })


@login_required(login_url="config-login")
def platform_restore_restart(request):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Platform owner access is required.")
    if not settings.NORTHBOUND_WEB_RESTART or connection.vendor != "sqlite" or not pending_restore_path().exists():
        messages.error(request, "A web-controlled restore restart is not available.")
        return redirect("platform-backups")
    error = ""
    if request.method == "POST":
        error = _restore_confirmation_error(request)
        if not error:
            return _render_restore_restarting(request)
    return render(request, "core/platform_restore_restart.html", {
        "error": error,
        "form_action": reverse("platform-restore-restart"),
    })


def setup(request):
    if get_user_model().objects.filter(is_superuser=True).exists():
        if request.user.is_authenticated and request.user.is_superuser:
            return redirect("config-dashboard")
        return redirect("config-login")
    form = FirstRunSetupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                with transaction.atomic():
                    if get_user_model().objects.filter(is_superuser=True).exists():
                        return redirect("config-login")
                    user = form.save()
                    AuditEvent.objects.create(
                        actor=user,
                        action="platform.initial_owner_created",
                        object_type="User",
                        object_id=str(user.pk),
                        summary="Completed first-run setup and created the initial platform owner.",
                    )
                login(request, user)
                messages.success(request, "Platform setup complete.")
                return redirect("config-dashboard")
        except (ValidationError, DatabaseError):
            form.add_error(None, "These sign-in identifiers could not be saved. Please review them and try again.")
    return render(request, "core/setup.html", {"form": form})


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    platform_settings = get_platform_settings()
    if not platform_settings.allow_public_registration:
        return render(request, "registration/registration_unavailable.html", status=403)
    form = PublicRegistrationForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                user = form.save()
                login(request, user)
                if platform_settings.allow_user_group_creation:
                    messages.success(request, "Account created. You can create a reading group or join one with its access code.")
                else:
                    messages.success(request, "Account created. Join an existing reading group with its access code.")
                return redirect("dashboard")
        except (ValidationError, DatabaseError):
            form.add_error(None, "These sign-in identifiers could not be saved. Please review them and try again.")
    return render(request, "registration/register.html", {"form": form})


@login_required
def dashboard(request):
    if request.user.is_superuser:
        return redirect("config-dashboard")
    groups = ReadingGroup.objects.filter(memberships__user=request.user, memberships__is_active=True, is_active=True).distinct()
    return render(request, "core/dashboard.html", {"groups": groups})


@login_required
@sensitive_post_parameters("hardcover_api_token")
@sensitive_variables("token")
def group_create(request):
    if not request.user.is_superuser and not get_platform_settings().allow_user_group_creation:
        return render(request, "core/group_creation_unavailable.html", status=403)
    form = GroupCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        token = form.cleaned_data.get("hardcover_api_token", "")
        if token:
            try:
                test_catalog_connection(token)
            except HardcoverConnectionError as exc:
                form.add_error("hardcover_api_token", str(exc))
                return render(request, "core/group_create.html", {"form": form})
        with transaction.atomic():
            group = form.save(request.user)
            if token:
                HardcoverConnection.objects.create(
                    group=group,
                    encrypted_token=encrypt_token(token),
                    token_hint=token[-4:],
                    tested_at=timezone.now(),
                    is_valid=True,
                )
            AuditEvent.objects.create(actor=request.user, group=group, action="group.created", object_type="ReadingGroup", object_id=str(group.pk), summary=f"Created reading group {group.name}")
        messages.success(request, f"{group.name} was created. Share its six-character access code with invited readers.")
        if request.user.is_superuser:
            return redirect("config-group-detail", group_slug=group.slug)
        return redirect("group-detail", group_slug=group.slug)
    return render(request, "core/group_create.html", {"form": form})


@login_required
@sensitive_post_parameters("api_token")
@sensitive_variables("token")
def group_edit(request, group_slug):
    group = get_object_or_404(ReadingGroup, slug=group_slug, is_active=True)
    from .permissions import can_view_group_settings
    editable = can_manage_group(request.user, group)
    if not can_view_group_settings(request.user, group) or (request.method == "POST" and not editable):
        return HttpResponseForbidden("Group settings permission is required.")
    if not editable:
        from .permissions import can_view_discord_notifications
        return render(request, "core/group_edit.html", {"group": group, "editable": False,
            "can_view_discord_notifications": can_view_discord_notifications(request.user, group)})
    previous_name = group.name
    previous_timezone = group.timezone
    connection = HardcoverConnection.objects.filter(group=group).first()
    action = request.POST.get("action", "save_group") if request.method == "POST" else None
    form = GroupEditForm(request.POST if action == "save_group" else None, instance=group)
    hardcover_form = HardcoverConnectionForm(request.POST if action == "save_hardcover" else None)
    if action == "save_group" and form.is_valid():
        updated = form.save()
        AuditEvent.objects.create(
            actor=request.user,
            group=updated,
            action="group.updated",
            object_type="ReadingGroup",
            object_id=str(updated.pk),
            summary=f"Updated group name from {previous_name} to {updated.name} and timezone from {previous_timezone} to {updated.timezone}.",
        )
        messages.success(request, "Group details updated.")
        return redirect("group-detail", group_slug=updated.slug)
    if action == "test_existing" and connection:
        try:
            token = decrypt_token(connection.encrypted_token)
            test_catalog_connection(token)
        except (TokenDecryptionError, HardcoverConnectionError) as exc:
            connection.is_valid = False
            connection.last_error = str(exc)[:300]
            messages.error(request, str(exc))
        else:
            connection.is_valid = True
            connection.last_error = ""
            messages.success(request, "Hardcover Catalog Connected. Northbound can search the Hardcover catalog for this group.")
        connection.tested_at = timezone.now()
        connection.save(update_fields=["is_valid", "last_error", "tested_at"])
        return redirect("group-edit", group_slug=group.slug)
    if action == "save_hardcover" and hardcover_form.is_valid():
        token = hardcover_form.cleaned_data["api_token"]
        try:
            test_catalog_connection(token)
        except HardcoverConnectionError as exc:
            hardcover_form.add_error("api_token", str(exc))
        else:
            connection, _ = HardcoverConnection.objects.update_or_create(
                group=group,
                defaults={"encrypted_token": encrypt_token(token), "token_hint": token[-4:], "tested_at": timezone.now(), "is_valid": True, "last_error": ""},
            )
            AuditEvent.objects.create(actor=request.user, group=group, action="hardcover.connected", object_type="HardcoverConnection", object_id=str(connection.pk), summary="Saved and tested a read-only Hardcover catalog connection.")
            messages.success(request, "Hardcover Catalog Connected. Northbound can search the Hardcover catalog for this group.")
            return redirect("group-edit", group_slug=group.slug)
    from .permissions import can_view_discord_notifications
    return render(request, "core/group_edit.html", {"form": form, "hardcover_form": hardcover_form, "group": group, "connection": connection, "editable": True, "can_view_discord_notifications": can_view_discord_notifications(request.user, group)})


@login_required
def group_join(request):
    form = GroupJoinForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        group = form.cleaned_data["group"]
        membership, created = Membership.objects.get_or_create(
            group=group,
            user=request.user,
            defaults={"role": Membership.Role.MEMBER, "display_name": Membership.compatibility_display_name(request.user), "is_active": True},
        )
        if not created and membership.is_active:
            messages.info(request, "You are already a member of that reading group.")
        else:
            if not created:
                membership.is_active = True
                membership.role = Membership.Role.MEMBER
                membership.save(update_fields=["is_active", "role"])
            AuditEvent.objects.create(actor=request.user, group=group, action="membership.joined", object_type="Membership", object_id=str(membership.pk), summary=f"{membership.user.username} joined using the group access code")
            messages.success(request, f"You joined {group.name} as a member.")
        return redirect("group-detail", group_slug=group.slug)
    return render(request, "core/form_page.html", {"form": form, "title": "Join a Reading Group", "eyebrow": "Invitation Access"})


@login_required
def group_access_code(request, group_slug):
    group = get_object_or_404(ReadingGroup, slug=group_slug)
    can_manage_access_code = can_manage_group(request.user, group)
    if not can_manage_access_code and not can_view_access_code(request.user, group):
        return HttpResponseForbidden("You do not have permission to view this group access code.")
    if request.method == "POST" and not can_manage_access_code:
        return HttpResponseForbidden("Group settings permission is required.")
    form = GroupAccessCodeForm(request.POST or None, group=group)
    if request.method == "POST" and form.is_valid():
        form.save(group)
        AuditEvent.objects.create(actor=request.user, group=group, action="group.access_code_changed", object_type="ReadingGroup", object_id=str(group.pk), summary=f"Updated the group access code and visibility ({group.access_code_visibility}).")
        messages.success(request, "The group access code settings were updated.")
        return redirect("group-detail", group_slug=group.slug)
    return render(request, "core/access_code.html", {"form": form, "group": group, "can_manage_access_code": can_manage_access_code})


@login_required
def group_hardcover_connection(request, group_slug):
    group = get_object_or_404(ReadingGroup, slug=group_slug, is_active=True)
    if not can_manage_group(request.user, group):
        return HttpResponseForbidden("Group settings permission is required.")
    return redirect("group-edit", group_slug=group.slug)


@login_required
@sensitive_post_parameters("api_token")
@sensitive_variables("token")
def hardcover_test_token(request):
    if request.method != "POST":
        return JsonResponse({"ok": False, "message": "A POST request is required."}, status=405)
    token = request.POST.get("api_token", "").strip()
    if not token:
        return JsonResponse({"ok": False, "message": "Enter a token first."}, status=400)
    try:
        test_catalog_connection(token)
    except HardcoverConnectionError as exc:
        return JsonResponse({"ok": False, "message": str(exc)}, status=400)
    return JsonResponse({"ok": True, "title": "Hardcover Catalog Connected", "message": "Northbound can search the Hardcover catalog for this group."})


@login_required
def group_hardcover_disconnect(request, group_slug):
    group = get_object_or_404(ReadingGroup, slug=group_slug, is_active=True)
    if not can_manage_group(request.user, group):
        return HttpResponseForbidden("Group settings permission is required.")
    connection = get_object_or_404(HardcoverConnection, group=group)
    if request.method == "POST":
        connection.delete()
        AuditEvent.objects.create(actor=request.user, group=group, action="hardcover.disconnected", object_type="HardcoverConnection", summary="Removed the group's Hardcover catalog connection.")
        messages.success(request, "Hardcover was disconnected.")
        return redirect("group-edit", group_slug=group.slug)
    return render(request, "core/confirm_remove.html", {
        "eyebrow": "Hardcover",
        "title": "Disconnect Hardcover?",
        "description": "Catalog search will stop for this group. Existing submissions and cached book information will be preserved.",
        "cancel_url": reverse("group-edit", kwargs={"group_slug": group.slug}),
        "action_label": "Confirm Disconnect",
        "hide_reason": True,
    })


@login_required
def group_detail(request, group_slug):
    from .permissions import can_view_discord_notifications, can_view_group_settings
    group = get_object_or_404(ReadingGroup, slug=group_slug, is_active=True)
    membership = membership_for(request.user, group)
    if not request.user.is_superuser and not membership:
        return HttpResponseForbidden("You are not a member of this reading group.")
    active_challenges = visible_challenges_for(
        request.user,
        group.challenge_months.exclude(status=ChallengeMonth.Status.ARCHIVED),
    )
    return render(request, "core/group_detail.html", {
        "group": group,
        "membership": membership,
        "can_manage_participants": can_manage_participants(request.user, group),
        "can_manage_months": can_manage_months(request.user, group),
        "can_edit_group": can_manage_group(request.user, group),
        "can_view_discord_notifications": can_view_discord_notifications(request.user, group),
        "can_access_group_settings": can_view_group_settings(request.user, group),
        "can_manage_group_announcements": can_manage_group_announcements(request.user, group),
        "can_view_access_code": can_manage_group(request.user, group) or can_view_access_code(request.user, group),
        "participant_count": group.memberships.filter(is_active=True, user__is_superuser=False).count(),
        "active_months": active_challenges,
        "active_month_count": active_challenges.count(),
    })


@login_required
def group_announcement_update(request, group_slug):
    group = get_object_or_404(ReadingGroup, slug=group_slug, is_active=True)
    if not can_manage_group_announcements(request.user, group):
        return HttpResponseForbidden("Group announcement management permission is required.")
    if request.method != "POST":
        return redirect("group-detail", group_slug=group.slug)
    if not group.announcement_enabled:
        messages.error(request, "Enable the group announcement from Edit Group before updating it here.")
        return redirect("group-detail", group_slug=group.slug)
    announcement = request.POST.get("announcement", "").strip()
    if not announcement:
        messages.error(request, "The enabled group announcement cannot be blank.")
        return redirect("group-detail", group_slug=group.slug)
    group.announcement = announcement
    group.save(update_fields=["announcement"])
    AuditEvent.objects.create(actor=request.user, group=group, action="group.announcement_updated", object_type="ReadingGroup", object_id=str(group.pk), summary="Updated the group announcement.")
    messages.success(request, "Group announcement updated.")
    return redirect("group-detail", group_slug=group.slug)


def _group_discord_username(user, viewer_membership, participant, *, directory_access):
    # Display Name is now public within the existing authorized profile surface.
    return participant.user.public_name


@login_required
def participant_list(request, group_slug):
    group = get_object_or_404(ReadingGroup, slug=group_slug, is_active=True)
    membership = membership_for(request.user, group)
    if not request.user.is_superuser and not membership:
        return HttpResponseForbidden("You are not a member of this reading group.")
    participants = list(group.memberships.filter(user__is_superuser=False).select_related("user__northbound_profile").order_by(public_name_order('user'), "pk"))
    participant_ids = group_directory_visible_member_ids(request.user, group, participants)
    planning_by_participant = historical_reader_planning_data(
        group=group,
        participant_ids=participant_ids,
    )
    for participant in participants:
        participant.planning = planning_by_participant.get(participant.pk)
        participant.visible_discord_username = _group_discord_username(
            request.user, membership, participant, directory_access=participant.pk in participant_ids,
        )
    return render(request, "core/participant_list.html", {"group": group, "participants": participants, "can_manage": can_manage_participants(request.user, group), "can_manage_permissions": can_manage_permissions(request.user, group), "can_remove": can_manage_participants(request.user, group)})


@login_required
def participant_detail(request, group_slug, pk):
    group = get_object_or_404(ReadingGroup, slug=group_slug, is_active=True)
    viewer_membership = membership_for(request.user, group)
    if not request.user.is_superuser and not viewer_membership:
        return HttpResponseForbidden("You are not a member of this reading group.")
    participant = get_object_or_404(Membership.objects.select_related("user__northbound_profile"), pk=pk, group=group, user__is_superuser=False)
    directory_access = participant.pk in group_directory_visible_member_ids(request.user, group, [participant])
    can_view_discord_username = bool(_group_discord_username(
        request.user, viewer_membership, participant, directory_access=directory_access,
    ))
    if not directory_access:
        return render(request, "core/participant_detail.html", {
            "group": group,
            "participant": participant,
            "can_view_discord_username": can_view_discord_username,
            "show_reading_totals": False,
        })
    approved_submissions = participant.submissions.filter(status=BookSubmission.Status.APPROVED, is_removed=False)
    totals = approved_submissions.aggregate(approved_books=Count("id"))
    participated_month_ids = set(participant.month_enrollments.filter(month__group=group).values_list("month_id", flat=True))
    participated_month_ids.update(participant.submissions.filter(month__group=group, is_removed=False).values_list("month_id", flat=True))
    months = list(group.challenge_months.filter(pk__in=participated_month_ids).annotate(
        participant_books=Count("submissions", filter=Q(submissions__participant=participant, submissions__status=BookSubmission.Status.APPROVED, submissions__is_removed=False), distinct=True),
    ))
    assignments = {
        assignment.month_id: assignment.team
        for assignment in TeamAssignment.objects.filter(
            month__group=group,
            participant=participant,
            ended_at__isnull=True,
        ).select_related("team")
    }
    for month in months:
        month.participant_team = assignments.get(month.pk)
        month.participant_pages = challenge_score_totals(
            month=month,
            participant_ids=[participant.pk],
        )[participant.pk]["total_pages"]
    detailed_access = request.user.is_superuser or participant.user_id == request.user.id
    return render(request, "core/participant_detail.html", {
        "group": group,
        "participant": participant,
        "show_reading_totals": True,
        "approved_books": totals["approved_books"] or 0,
        "approved_pages": sum(month.participant_pages for month in months),
        "months_participated": len(months),
        "months": months if detailed_access else [],
        "detailed_access": detailed_access,
        "can_view_discord_username": can_view_discord_username,
    })


def _can_view_challenge_participant(user, enrollment, scope, team_id=None):
    return (
        roster_read_scope_includes(scope, team_id)
        or enrollment.participant.user_id == user.pk
        or can_manage_challenge_tbr(user, enrollment)
    )


@login_required
def challenge_participant_detail(request, group_slug, month_pk, pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    if not can_view_challenge(request.user, month):
        raise Http404("Challenge not found.")
    enrollment = get_object_or_404(
        MonthEnrollment.objects.select_related(
            "participant__user", "participant__user__northbound_profile"
        ).prefetch_related("signup_answers__question"),
        month=month, participant_id=pk,
    )
    participant = enrollment.participant
    current_assignment = TeamAssignment.objects.filter(
        month=month, participant=participant, ended_at__isnull=True
    ).select_related("team").first()
    team = current_assignment.team if current_assignment else None
    scope = challenge_review_scope(request.user, month)
    is_self = participant.user_id == request.user.id
    if not _can_view_challenge_participant(request.user, enrollment, scope, team.pk if team else None):
        return HttpResponseForbidden("You may view only Readers in your Challenge review scope.")

    score_access = can_view_reader_scores(request.user, month, team=team, reader=participant)
    registration_access = (
        can_view_challenge_registration_answers(request.user, month)
        and host_scope_allows_reader(request.user, month, participant.pk)
    )
    roster_access = roster_read_scope_includes(
        challenge_roster_read_scope(request.user, month),
        team.pk if team and enrollment.is_active else None,
    )
    planning = (
        historical_reader_planning_data(month=month, participant_ids=[participant.pk])[participant.pk]
        if registration_access or roster_access else None
    )
    profile = getattr(participant.user, "northbound_profile", None)
    viewer_membership = membership_for(request.user, month.group)
    discord_access = True
    staff_roles = list(ChallengeStaffAssignment.objects.filter(
        month=month, membership=participant, ended_at__isnull=True
    ).values_list("role", flat=True))
    role_labels = dict(ChallengeStaffAssignment.Role.choices)
    challenge_role = ", ".join(role_labels[role] for role in staff_roles) if staff_roles else "Reader"
    score = challenge_score_totals(month=month, participant_ids=[participant.pk])[participant.pk] if score_access else None

    registration_rows = []
    if registration_access:
        answer_map = {answer.question_id: answer.value for answer in enrollment.signup_answers.all()}
        for question in month.signup_questions.all():
            value = answer_map.get(question.pk, "")
            registration_rows.append({
                "question": question,
                "value": ", ".join(value) if isinstance(value, list) else value,
            })

    personal_tbr = PersonalTBR.objects.filter(enrollment=enrollment, confirmed_at__isnull=False).first()
    tbr_presentation = build_personal_tbr_reader_presentation(personal_tbr=personal_tbr) if personal_tbr else None
    botm_books = list(month.botm_books.filter(is_retired=False).select_related(
        "catalog_book", "catalog_edition"
    ).order_by("position", "pk"))
    botm_presentation = build_botm_reader_presentation(month=month, participant=participant, books=botm_books)

    themes = list(month.themes.filter(is_active=True).order_by("starts_on", "name"))
    claims_by_theme = {}
    for claim in ThemeClaim.objects.filter(
        theme__in=themes, submission__month=month, submission__participant=participant,
        submission__is_removed=False,
    ).select_related("submission", "theme").order_by("theme_id", "-submission__submitted_at"):
        claims_by_theme.setdefault(claim.theme_id, claim)
    for theme in themes:
        theme.reader_claim = claims_by_theme.get(theme.pk)
    theme_completed_count = sum(
        theme.reader_claim is not None and theme.reader_claim.status == ThemeClaim.Status.APPROVED
        for theme in themes
    )
    submissions = list(BookSubmission.objects.filter(
        month=month, participant=participant, participant__group=month.group
    ).select_related("catalog_book", "catalog_edition").order_by("-completed_on", "-pk"))
    provenance = list(ModifierProvenance.objects.filter(
        month=month, participant=participant, is_active=True
    ).select_related("submission").order_by("effective_date", "pk")) if score_access else []

    _annotate_submission_edit(request.user, submissions)
    if tbr_presentation:
        _annotate_metadata_refresh(request.user, tbr_presentation["books"])
    _annotate_metadata_refresh(request.user, botm_books)
    return render(request, "core/challenge_participant_detail.html", {
        "month": month, "participant": participant, "enrollment": enrollment,
        "team": team, "challenge_role": challenge_role,
        "can_manage_tbr": month.tbr_enabled and staff_correction_window(request.user,month,planning=True)
        and can_manage_challenge_tbr(request.user, enrollment),
        "can_view_discord_username": discord_access,
        "can_view_reader_scores": score_access, "score": score,
        "can_view_registration_answers": registration_access,
        "planning": planning, "registration_rows": registration_rows,
        "personal_tbr_reader": tbr_presentation,
        "botm_reader": botm_presentation, "botm_books": botm_books,
        "themes": themes, "theme_completed_count": theme_completed_count,
        "submissions": submissions, "provenance": provenance,
    })


@login_required
def participant_role_edit(request, group_slug, pk):
    group = get_object_or_404(ReadingGroup, slug=group_slug)
    if not can_manage_permissions(request.user, group):
        return HttpResponseForbidden("Group permission management is required.")
    participant = get_object_or_404(Membership, pk=pk, group=group, user__is_superuser=False)
    if participant.user_id == request.user.id and not request.user.is_superuser:
        messages.error(request, "Group owners cannot change their own role. Another group owner or Platform Owner must do that.")
        return redirect("participant-list", group_slug=group.slug)
    form = MembershipRoleForm(request.POST or None, instance=participant)
    if request.method == "POST" and form.is_valid():
        previous_role = participant.role
        updated = form.save()
        AuditEvent.objects.create(actor=request.user, group=group, action="membership.role_changed", object_type="Membership", object_id=str(updated.pk), summary=f"Changed {updated.user.username} from {previous_role} to {updated.role}; active={updated.is_active}")
        messages.success(request, f"Updated {updated.user.public_name}'s access.")
        return redirect("participant-list", group_slug=group.slug)
    return render(request, "core/form_page.html", {"form": form, "title": f"Adjust Role: {participant.user.public_name}", "eyebrow": "Platform Owner Control"})


@login_required
def participant_permissions_edit(request, group_slug, pk):
    group = get_object_or_404(ReadingGroup, slug=group_slug)
    if not can_manage_permissions(request.user, group):
        return HttpResponseForbidden("Group owner or platform root access is required.")
    participant = get_object_or_404(Membership.objects.select_related("user__northbound_profile"), pk=pk, group=group, user__is_superuser=False)
    if participant.user_id == request.user.id and not request.user.is_superuser:
        messages.error(request, "You cannot change your own permission set.")
        return redirect("participant-list", group_slug=group.slug)
    previous_role = participant.role
    previous_overrides = participant.permission_overrides.copy()
    form = MembershipPermissionsForm(request.POST or None, membership=participant)
    if request.method == "POST" and form.is_valid():
        updated = form.save()
        AuditEvent.objects.create(
            actor=request.user,
            group=group,
            action="membership.permissions_changed",
            object_type="Membership",
            object_id=str(updated.pk),
            summary=f"Changed {updated.user.username} permissions; role {previous_role} to {updated.role}; overrides {previous_overrides} to {updated.permission_overrides}.",
        )
        messages.success(request, f"Updated {updated.user.public_name}'s permissions.")
        return redirect("participant-list", group_slug=group.slug)
    return render(request, "core/permissions_edit.html", {"form": form, "group": group, "participant": participant})


@login_required
def month_list(request, group_slug):
    from .recaps import can_view_final_wrapped
    group = get_object_or_404(ReadingGroup, slug=group_slug, is_active=True)
    membership = membership_for(request.user, group)
    if not request.user.is_superuser and not membership:
        return HttpResponseForbidden("You are not a member of this reading group.")
    viewing_archive = request.GET.get("archive") == "1"
    if viewing_archive:
        months = group.challenge_months.filter(status=ChallengeMonth.Status.ARCHIVED)
    else:
        months = group.challenge_months.exclude(status=ChallengeMonth.Status.ARCHIVED)
    months = visible_challenges_for(request.user, months)
    months = list(months)
    for month in months:
        month.can_view_card_statistics = can_view_challenge_card_statistics(request.user, month)
        month.can_view_wrapped = can_view_final_wrapped(request.user, month)
        if month.can_view_card_statistics:
            month.approved_books = month.submissions.filter(
                status=BookSubmission.Status.APPROVED, is_removed=False,
            ).aggregate(total=Count("id", distinct=True))["total"]
            month.approved_pages = sum(
                score["total_pages"] for score in challenge_score_totals(month=month).values()
            )
    return render(request, "core/month_list.html", {"group": group, "months": months, "can_manage": can_manage_months(request.user, group), "viewing_archive": viewing_archive, "archived_count": group.challenge_months.filter(status=ChallengeMonth.Status.ARCHIVED).count()})


@login_required
def team_list(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    group = month.group
    membership = membership_for(request.user, month.group)
    if not request.user.is_superuser and not membership:
        return HttpResponseForbidden("You are not a member of this reading group.")
    if not can_view_challenge(request.user, month):
        raise Http404("Challenge not found.")
    viewing_archive = request.GET.get("archive") == "1"
    leader_assignments = ChallengeStaffAssignment.objects.filter(
        role=ChallengeStaffAssignment.Role.TEAM_LEADER,
        ended_at__isnull=True,
    ).select_related("membership")
    teams = list(
        month.teams.filter(is_archived=viewing_archive).prefetch_related(
            Prefetch(
                "assignments",
                queryset=TeamAssignment.objects.filter(
                    ended_at__isnull=True,
                    participant__month_enrollments__month=month,
                    participant__month_enrollments__is_active=True,
                ).select_related("participant"),
            ),
            Prefetch("staff_assignments", queryset=leader_assignments, to_attr="current_leader_assignments"),
        )
    )
    _annotate_team_leader_rosters(teams)
    from .branding import team_branding_many
    for team in teams:
        team.month = month
    artwork = team_branding_many(request.user, teams)
    for team in teams:
        team.branding = artwork[team.pk]
    team_totals = challenge_team_totals(month=month, team_ids=[team.pk for team in teams])
    for team in teams:
        team.can_view_standings = can_view_team_standings(request.user, month, team=team)
        team.score_total = team_totals[team.pk]
    mutable = month_is_configurable(month)
    host_access = can_run_challenge_wide_operations(request.user, month)
    return render(request, "core/team_list.html", {"group": group, "month": month, "teams": teams, "can_manage": mutable and host_access, "can_remove": mutable and host_access, "can_manage_leaders": not viewing_archive and host_access, "viewing_archive": viewing_archive, "archived_count": month.teams.filter(is_archived=True).count()})


@login_required
def team_detail(request, group_slug, month_pk, pk):
    team = get_object_or_404(
        Team.objects.select_related("month__group"),
        pk=pk,
        month_id=month_pk,
        month__group__slug=group_slug,
    )
    month = team.month
    membership = membership_for(request.user, month.group)
    if not request.user.is_superuser and not membership:
        return HttpResponseForbidden("You are not a member of this reading group.")
    if not can_view_challenge(request.user, month):
        raise Http404("Challenge not found.")

    current_leaders = list(team.staff_assignments.filter(
        role=ChallengeStaffAssignment.Role.TEAM_LEADER, ended_at__isnull=True,
    ).select_related("membership").order_by(public_name_order('membership__user'), "membership_id"))
    leader_ids = {assignment.membership_id for assignment in current_leaders}
    full_roster = list(team.assignments.filter(
        ended_at__isnull=True,
        participant__month_enrollments__month=month,
        participant__month_enrollments__is_active=True,
    ).select_related("participant", "participant__user", "participant__user__northbound_profile").distinct())
    participant_ids = [assignment.participant_id for assignment in full_roster]
    roster_access = roster_read_scope_includes(challenge_roster_read_scope(request.user, month), team.pk)
    host_teams = restricted_host_team_ids(request.user, month)
    private_roster_access = host_teams is None or team.pk in host_teams
    planning_access = private_roster_access and (
        can_view_challenge_registration_answers(request.user, month) or roster_access
    )
    from .reader_rumble import can_generate_reader_rumble
    rumble_access = can_generate_reader_rumble(request.user, team)
    from .team_discord import can_configure_team_discord
    team_discord_access=can_configure_team_discord(request.user,team)
    standings_access = can_view_team_standings(request.user, month, team=team)
    score_access = can_view_reader_scores(request.user, month, team=team)
    reporting_access = score_access or standings_access
    attributed_ids = set(challenge_team_attribution(month=month, team_ids=[team.pk])) if standings_access else set()
    historical_rows = [SimpleNamespace(participant=member, participant_id=member.pk) for member in
        Membership.objects.filter(pk__in=attributed_ids - set(participant_ids)).select_related("user", "user__northbound_profile")]
    reporting_candidates = full_roster + historical_rows
    reporting_ids = set(participant_ids) | attributed_ids
    review_scope = challenge_review_scope(request.user, month)
    progress_access = bool(review_scope and (review_scope[0] == "challenge" or team.pk in review_scope[1]))
    discord_access = (
        request.user.is_superuser or roster_access or can_operate_challenge(request.user, month)
        or bool(membership and membership.role in {Membership.Role.OWNER, Membership.Role.MODERATOR})
    )

    filter_errors = []
    default_from, default_to = month.starts_on, month.ends_on
    if standings_access:
        from .models import TeamGameCredit
        from django.db.models import Min,Max
        span=TeamGameCredit.objects.filter(team=team,application__game__month=month).aggregate(first=Min('effective_date'),last=Max('effective_date'))
        if span['first'] is not None:default_from=min(default_from,span['first']) if default_from else span['first']
        if span['last'] is not None:default_to=max(default_to,span['last']) if default_to else span['last']

    def parsed_date(name, default):
        raw = request.GET.get(name, "").strip()
        if not raw:
            return default
        try:
            value = date.fromisoformat(raw)
        except ValueError:
            filter_errors.append(f"Enter a valid {name.title()} Date.")
            return default
        if default_from and value < default_from or default_to and value > default_to:
            filter_errors.append(f"{name.title()} Date must fall within this Team reporting range.")
            return default
        return value

    effective_from = parsed_date("from", default_from) if reporting_access else default_from
    effective_to = parsed_date("to", default_to) if reporting_access else default_to
    if effective_from and effective_to and effective_from > effective_to:
        filter_errors.append("From Date cannot be after To Date.")
        effective_from, effective_to = default_from, default_to
    show_bonuses = request.GET.get("bonuses", "1") != "0" if reporting_access else False

    allowed_progress = {"any", "complete", "incomplete"}
    theme_filter = request.GET.get("themes", "any") if progress_access else "any"
    tbr_filter = request.GET.get("tbr", "any") if progress_access else "any"
    botm_filter = request.GET.get("botm", "any") if progress_access else "any"
    if theme_filter not in allowed_progress: theme_filter = "any"
    if botm_filter not in allowed_progress: botm_filter = "any"
    if tbr_filter not in allowed_progress | {"none"}: tbr_filter = "any"

    discord_access = discord_access and private_roster_access
    show_discord = discord_access and request.GET.get("show_discord") == "1"
    show_average = planning_access and request.GET.get("show_average") == "1"
    show_last = planning_access and request.GET.get("show_last") == "1"
    show_completed = planning_access and request.GET.get("show_completed") == "1"
    planning_by_participant = historical_reader_planning_data(
        month=month, participant_ids=participant_ids,
    ) if planning_access else {}
    score_by_participant = challenge_score_totals(
        month=month, participant_ids=reporting_ids,
        effective_from=effective_from, effective_to=effective_to,
    ) if (score_access or standings_access) else {}

    theme_count = month.themes.filter(is_active=True).count() if progress_access else 0
    approved_theme_ids = set(ThemeClaim.objects.filter(
        submission__month=month, submission__participant_id__in=reporting_ids,
        submission__is_removed=False, status=ThemeClaim.Status.APPROVED,
        theme__is_active=True,
    ).values_list("submission__participant_id", "theme_id")) if progress_access else set()
    tbrs = {tbr.enrollment.participant_id: tbr for tbr in PersonalTBR.objects.filter(
        enrollment__month=month, enrollment__participant_id__in=reporting_ids,
        confirmed_at__isnull=False,
    ).select_related("enrollment").prefetch_related("books")} if progress_access else {}
    tbr_completed = set(PersonalTBRMatch.objects.filter(
        month=month, participant_id__in=reporting_ids,
        status=PersonalTBRMatch.Status.CONFIRMED, is_qualifying=True,
    ).values_list("participant_id", "personal_tbr_book_id")) if progress_access else set()
    botm_count = month.botm_books.filter(is_retired=False, is_optional=False).count() if progress_access else 0
    botm_completed = set(BotmMatch.objects.filter(
        month=month, participant_id__in=reporting_ids, botm_book__is_retired=False, botm_book__is_optional=False,
        status=BotmMatch.Status.CONFIRMED, is_qualifying=True,
    ).values_list("participant_id", "botm_book_id")) if progress_access else set()

    optional_botm_count = month.botm_books.filter(is_retired=False, is_optional=True).count() if progress_access else 0
    optional_botm_completed = set(BotmMatch.objects.filter(
        month=month, participant_id__in=reporting_ids, botm_book__is_retired=False, botm_book__is_optional=True,
        status=BotmMatch.Status.CONFIRMED, is_qualifying=True,
    ).values_list("participant_id", "botm_book_id")) if progress_access else set()

    for assignment in reporting_candidates:
        participant_id = assignment.participant_id
        assignment.is_team_leader = participant_id in leader_ids
        assignment.planning = planning_by_participant.get(participant_id)
        if score_access:
            scores = score_by_participant.get(participant_id, {})
            assignment.base_pages = scores.get("base_pages") or 0
            assignment.modifier_pages = scores.get("modifier_pages") or 0
            assignment.total_pages = assignment.base_pages + (assignment.modifier_pages if show_bonuses else 0)
        assignment.theme_total = theme_count
        assignment.theme_completed = len({theme_id for reader_id, theme_id in approved_theme_ids if reader_id == participant_id})
        personal_tbr = tbrs.get(participant_id)
        assignment.tbr_total = personal_tbr.books.count() if personal_tbr else None
        assignment.tbr_completed = len({book_id for reader_id, book_id in tbr_completed if reader_id == participant_id}) if personal_tbr else None
        assignment.optional_botm_total = optional_botm_count
        assignment.optional_botm_completed = len({book_id for reader_id, book_id in optional_botm_completed if reader_id == participant_id})
        assignment.botm_total = botm_count
        assignment.botm_completed = len({book_id for reader_id, book_id in botm_completed if reader_id == participant_id})

    def progress_matches(completed, total, selected, *, missing=False):
        if selected == "any": return True
        if selected == "none": return missing
        if missing or not total: return False
        return (completed == total) if selected == "complete" else (completed < total)

    def included(assignment):
        return (
            progress_matches(assignment.theme_completed, assignment.theme_total, theme_filter)
            and progress_matches(assignment.tbr_completed or 0, assignment.tbr_total or 0, tbr_filter, missing=assignment.tbr_total is None)
            and progress_matches(assignment.botm_completed, assignment.botm_total, botm_filter)
        )

    roster = [assignment for assignment in full_roster if included(assignment)]
    report_rows = [assignment for assignment in reporting_candidates
                   if assignment.participant_id in attributed_ids and included(assignment)]
    score_field = "total_pages" if show_bonuses else "base_pages"
    team_total = sum(score_by_participant[row.participant_id][score_field] for row in report_rows) if standings_access else None
    from .score_aggregation import direct_team_game_totals
    direct_team_points=direct_team_game_totals(month=month,team_ids=[team.pk],effective_from=effective_from,effective_to=effective_to).get(team.pk,0) if standings_access and show_bonuses else 0
    if team_total is not None:team_total+=direct_team_points
    # Only expose searchable per-Reader amounts when Reader scores are visible.
    # Standings-only viewers must not infer protected individual totals by search.
    team_report_data = [{
        "pages": score_by_participant[row.participant_id][score_field],
        "names": [row.participant.user.public_name] + ([getattr(getattr(row.participant.user, "northbound_profile", None), "discord_username", "") or ""] if discord_access else []),
    } for row in report_rows] if standings_access and score_access else None

    allowed_sorts = {"reader", "role"}
    if score_access:
        allowed_sorts.update({"base", "total"})
        if show_bonuses: allowed_sorts.add("modifier")
    if progress_access: allowed_sorts.update({"themes", "tbr", "botm"})
    sort_key = request.GET.get("sort", "reader")
    sort_key = sort_key if sort_key in allowed_sorts else "reader"
    direction = request.GET.get("direction", "asc") if request.GET.get("direction") in {"asc", "desc"} else "asc"

    def sort_value(assignment):
        if sort_key == "base": return assignment.base_pages
        if sort_key == "modifier": return assignment.modifier_pages
        if sort_key == "total": return assignment.total_pages
        if sort_key == "themes": return assignment.theme_completed
        if sort_key == "tbr": return assignment.tbr_completed / assignment.tbr_total if assignment.tbr_total else None
        if sort_key == "botm": return assignment.botm_completed / assignment.botm_total if assignment.botm_total else None
        return assignment.participant.user.public_name.casefold()

    def sorted_role_group(assignments):
        if sort_key == "reader":
            return sorted(assignments, key=lambda item: (item.participant.user.public_name.casefold(), item.participant_id), reverse=direction == "desc")
        available = [item for item in assignments if sort_value(item) is not None]
        unavailable = [item for item in assignments if sort_value(item) is None]
        available.sort(key=lambda item: (item.participant.user.public_name.casefold(), item.participant_id))
        available.sort(key=sort_value, reverse=direction == "desc")
        unavailable.sort(key=lambda item: (item.participant.user.public_name.casefold(), item.participant_id))
        return available + unavailable

    if sort_key in {"base", "modifier", "total", "themes", "tbr", "botm"}:
        roster = sorted_role_group(roster)
    else:
        roster = sorted_role_group([item for item in roster if item.is_team_leader]) + sorted_role_group([item for item in roster if not item.is_team_leader])
    if sort_key == "role" and direction == "desc":
        roster = [item for item in roster if not item.is_team_leader] + [item for item in roster if item.is_team_leader]
    sort_labels = {"reader": "Reader", "role": "Role", "base": "Base", "modifier": "Modifier", "total": "Total", "themes": "Themes", "tbr": "TBR", "botm": "BOTM"}
    sort_options = [{"value": key, "label": label} for key, label in sort_labels.items() if key in allowed_sorts]
    active_filters = any((
        effective_from != default_from, effective_to != default_to, reporting_access and not show_bonuses,
        theme_filter != "any", tbr_filter != "any", botm_filter != "any",
        show_discord, show_average, show_last, show_completed,
    ))
    date_range_active = effective_from != default_from or effective_to != default_to

    host_access = can_operate_challenge(request.user, month)
    mutable = month_is_configurable(month)
    books_access = can_view_team_books(request.user, team)
    manage_assignments = can_manage_team_assignments(request.user, month)
    enrollment_ids = dict(month.enrollments.filter(is_active=True, participant_id__in=participant_ids)
                          .values_list("participant_id", "pk")) if manage_assignments else {}
    for assignment in roster:
        assignment.enrollment_id = enrollment_ids.get(assignment.participant_id)
        assignment.can_edit_team = bool(assignment.enrollment_id) and (
            host_teams is None or assignment.participant.user_id != request.user.pk
        )
    from .branding import can_view_branding_settings, can_manage_team_branding, team_branding
    return render(request, "core/team_detail.html", {
        "team_art": team_branding(request.user, team),
        "team_branding_editable": can_manage_team_branding(request.user, team),
        "can_access_team_branding": can_view_branding_settings(request.user, team),
        "group": month.group,
        "month": month,
        "team": team,
        "current_leaders": current_leaders,
        "roster": roster,
        "direct_team_points":direct_team_points,
        "team_total": team_total,
        "team_total_display": f"{team_total:,}" if team_total is not None else None,
        "team_report_data": team_report_data,
        "can_filter_reporting": reporting_access,
        "can_view_team_standings": standings_access,
        "can_view_reader_scores": score_access,
        "can_view_planning_data": planning_access,
        "can_filter_progress": progress_access,
        "can_filter_discord": discord_access,
        "can_generate_reader_rumble": rumble_access,
        "full_roster_count": len(full_roster),
        "show_bonuses": show_bonuses,
        "effective_from": effective_from,
        "effective_to": effective_to,
        "filter_errors": filter_errors,
        "theme_filter": theme_filter,
        "tbr_filter": tbr_filter,
        "botm_filter": botm_filter,
        "filters_active": active_filters,
        "date_range_active": date_range_active,
        "show_discord": show_discord,
        "show_average": show_average,
        "show_last": show_last,
        "show_completed": show_completed,
        "sort_key": sort_key,
        "sort_direction": direction,
        "sort_options": sort_options,
        "can_configure_team_discord":team_discord_access,
        "can_edit_team": mutable and host_access and host_teams is None,
        "can_manage_leaders": not team.is_archived and host_access and host_teams is None,
        "can_remove_roster": manage_assignments,
        "team_books": _team_books_page(request, team) if books_access else None,
        "sort_params": [(key, value) for key, values in request.GET.lists() if key in {"from", "to", "bonuses", "show_discord", "show_average", "show_last", "show_completed", "themes", "tbr", "botm", "books_page"} for value in values],
    })


def _team_book_values(team):
    roster = TeamAssignment.objects.filter(
        month=team.month, team=team, ended_at__isnull=True, participant__is_active=True,
        participant__month_enrollments__month=team.month, participant__month_enrollments__is_active=True,
    ).values("participant_id")
    return BookSubmission.objects.filter(
        month=team.month, participant_id__in=roster, is_removed=False,
        status__in=[BookSubmission.Status.PENDING, BookSubmission.Status.APPROVED],
    ).order_by("-submitted_at", "-pk").annotate(reader_public_name=public_name_expression("participant__user")).values(
        "reader_public_name", "pk", "title", "author", "participant__user__username", "participant__user__northbound_profile__discord_username", "catalog_book__cover_url", "submitted_at", "status",
        "submitted_pages", "approved_pages", "reference_url",
    )


def _team_books_page(request, team):
    page = Paginator(_team_book_values(team), 12).get_page(request.GET.get("books_page"))
    params = request.GET.copy()
    def page_url(number):
        params["view"] = "books"
        params["books_page"] = number
        return "?" + params.urlencode() + "#team-books"
    return {
        "items": page.object_list,
        "previous": page_url(page.previous_page_number()) if page.has_previous() else "",
        "next": page_url(page.next_page_number()) if page.has_next() else "",
    }


@login_required
def team_book_detail(request, group_slug, month_pk, pk, book_pk):
    team = get_object_or_404(Team.objects.select_related("month__group"),
        pk=pk, month_id=month_pk, month__group__slug=group_slug)
    if not can_view_team_books(request.user, team):
        raise PermissionDenied
    if request.method != "GET":
        return HttpResponse("Use GET.", status=405)
    book = get_object_or_404(_team_book_values(team), pk=book_pk)
    return render(request, "core/team_book_detail.html", {"team": team, "month": team.month, "book": book})


def _annotate_team_leader_rosters(teams):
    for team in teams:
        leader_ids = {assignment.membership_id for assignment in team.current_leader_assignments}
        for roster_assignment in team.assignments.all():
            roster_assignment.is_team_leader = roster_assignment.participant_id in leader_ids


@login_required
def team_stats_settings(request, group_slug, month_pk):
    return redirect("challenge-visibility-settings", group_slug=group_slug, month_pk=month_pk)


@login_required
def challenge_visibility_settings(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    if not can_configure_competition_visibility(request.user, month):
        return HttpResponseForbidden("Challenge visibility configuration authority is required.")
    if reject_locked_month(request, month, "change its visibility"):
        return redirect("challenge-settings", group_slug=group_slug, month_pk=month.pk)
    form = CompetitionVisibilityForm(request.POST or None, instance=month)
    if request.method == "POST" and form.is_valid():
        previous = (month.team_standings_visibility, month.reader_scores_visibility)
        updated = form.save()
        AuditEvent.objects.create(
            actor=request.user,
            group=month.group,
            action="challenge.competition_visibility_changed",
            object_type="ChallengeMonth",
            object_id=str(month.pk),
            summary=(
                f"Changed competition visibility for {month.name}: team standings "
                f"{previous[0]} to {updated.team_standings_visibility}; reader scores "
                f"{previous[1]} to {updated.reader_scores_visibility}."
            ),
        )
        messages.success(request, "Competition visibility updated.")
        return redirect("challenge-settings", group_slug=group_slug, month_pk=month.pk)
    return render(request, "core/challenge_visibility_settings.html", {"form": form, "month": month})


@login_required
def participant_deactivate(request, group_slug, pk):
    group = get_object_or_404(ReadingGroup, slug=group_slug)
    if not can_manage_participants(request.user, group):
        return HttpResponseForbidden("Group membership management permission is required.")
    participant = get_object_or_404(Membership, pk=pk, group=group, user__is_superuser=False)
    if participant.user_id == request.user.id:
        messages.error(request, "You cannot remove your own group membership.")
        return redirect("participant-list", group_slug=group.slug)
    if request.method == "POST":
        reason = request.POST.get("reason", "").strip()
        participant.is_active = False
        participant.save(update_fields=["is_active"])
        AuditEvent.objects.create(actor=request.user, group=group, action="membership.deactivated", object_type="Membership", object_id=str(participant.pk), summary=f"Deactivated {participant.user.username}. Reason: {reason or 'Not provided'}")
        messages.success(request, f"{participant.user.public_name} was removed from active participation. Historical records were preserved.")
        return redirect("participant-list", group_slug=group.slug)
    return render(request, "core/confirm_remove.html", {"title": f"Remove {participant.user.public_name}?", "description": "This deactivates the participant while preserving historical teams, books, and statistics.", "cancel_url": reverse("participant-list", kwargs={"group_slug": group.slug})})


@login_required
def team_assignment_remove(request, group_slug, month_pk, pk):
    assignment = get_object_or_404(
        TeamAssignment.objects.select_related("month__group", "participant", "team"),
        pk=pk,
        month_id=month_pk,
        month__group__slug=group_slug,
        ended_at__isnull=True,
    )
    if not can_manage_team_assignments(request.user, assignment.month, assignment.participant):
        return HttpResponseForbidden("Team assignment authority is required.")
    if reject_locked_month(request, assignment.month, "change its team roster"):
        return redirect(assignment.month)
    if request.method == "POST":
        reason = request.POST.get("reason", "").strip()
        group = assignment.month.group
        month = assignment.month
        end_team_assignment(
            assignment=assignment,
            actor=request.user,
            reason=reason or "staff removed the current team assignment",
            ordinary_staff_change=True,
        )
        messages.success(request, "Participant removed from the team. Their reading history was not deleted.")
        return redirect("team-list", group_slug=group.slug, month_pk=month.pk)
    return render(request, "core/confirm_remove.html", {"title": f"Remove {assignment.participant.user.public_name} from {assignment.team.name}?", "description": "The reader remains in the participant database and can be assigned to another team.", "cancel_url": reverse("team-list", kwargs={"group_slug": group_slug, "month_pk": month_pk})})


@login_required
@transaction.atomic
def submission_remove(request, group_slug, month_pk, pk):
    submission = get_object_or_404(BookSubmission.objects.select_related("month__group", "participant"), pk=pk, month_id=month_pk, month__group__slug=group_slug, is_removed=False)
    if request.method == "POST":
        month = _lock_challenge_for_edit(submission.month)
        submission = BookSubmission.objects.select_for_update().select_related(
            "participant__user",
        ).get(pk=submission.pk)
        if submission.is_removed:
            return HttpResponse("This submission is already voided.", status=409)
        submission.month = month
        from .historical_restoration import lock_restoration_state
        lock_restoration_state(submission)
    if not can_void_submission(request.user, submission):
        return HttpResponseForbidden("Submission void permission is required.")
    if not staff_correction_window(request.user,submission.month,planning=True):
        return redirect(submission.month)
    if request.method == "POST":
        submission.is_removed = True
        submission.removed_at = timezone.now()
        submission.removed_by = request.user
        submission.removal_reason = request.POST.get("reason", "").strip()
        try:
            submission.save(update_fields=["is_removed", "removed_at", "removed_by", "removal_reason"])
        except ValidationError as exc:
            if request.GET.get('workspace')=='1':
                return render(request,'core/confirm_remove.html',{'title':f'Void Submission: {submission.title}?',
                    'action_label':'Void Submission','eyebrow':'Submission management','workspace_state_action':True,
                    'description':'The submission remains unchanged. Review the reason before trying again.',
                    'reason':request.POST.get('reason',''),'error':'Nothing was saved. '+' '.join(exc.messages),
                    'cancel_url':_workspace_url(request,submission)},status=400)
            messages.error(request, "Nothing was saved. " + " ".join(exc.messages))
            return redirect(submission.month)
        if submission.participation_period_id:
            from .historical_restoration import suspend_earned_credit
            suspend_earned_credit(submission)
        else:
            synchronize_submission(submission)
            synchronize_personal_tbr_submission(submission)
            from .scoring import refresh_submission_score
            if submission.month.status=='archived':
                from .immersive import synchronize_awards
                synchronize_awards(submission,correction_actor=request.user)
            refresh_submission_score(submission)
        AuditEvent.objects.create(actor=request.user, group=submission.month.group, action="submission.removed", object_type="BookSubmission", object_id=str(submission.pk), summary=f"Removed {submission.title} by {submission.participant.user.username}. Reason: {submission.removal_reason or 'Not provided'}")
        messages.success(request, "Submission voided and removed from active totals. Its audit record was preserved.")
        if request.GET.get("workspace")=="1":
            from .submission_workspace import state_return_url
            return redirect(state_return_url(request,submission))
        return redirect(submission.month)
    return render(request, "core/confirm_remove.html", {"title": f"Void Submission: {submission.title}?", "action_label": "Void Submission", "eyebrow": "Submission management", "description": "The entry will disappear from active totals but remain recoverable in the database audit history.", "workspace_state_action": request.GET.get("workspace")=="1", "cancel_url": _workspace_url(request,submission) if request.GET.get("workspace")=="1" else submission.month.get_absolute_url()})


@login_required
def submission_restore(request, group_slug, month_pk, pk):
    from .recovery_scoring import (
        ordinary_restore_preserves_attribution, restore_submission_as_staff, staff_restore_confirmation,
    )
    if request.method not in {"GET", "POST"}:
        return HttpResponse("Use GET or POST.", status=405)
    submission = get_object_or_404(
        BookSubmission.objects.select_related("month__group", "participant__user"),
        pk=pk, month_id=month_pk, month__group__slug=group_slug,
    )
    if not submission.is_removed:
        return HttpResponse("This submission is already restored.", status=409)
    if not can_restore_submission(request.user, submission):
        raise PermissionDenied("Submission restoration permission is required.")
    month = submission.month
    fallback = month.get_absolute_url() if can_view_challenge(request.user, month) else reverse(
        "month-list", args=[group_slug],
    )
    error = ""
    reason = request.POST.get("reason", "")
    if request.method == "POST":
        try:
            restore_submission_as_staff(
                submission=submission, actor=request.user,
                confirmation=request.POST.get("confirmation", ""), reason=reason,
            )
        except ValidationError as exc:
            error = " ".join(exc.messages)
        else:
            submission.refresh_from_db()
            messages.success(request, "Submission restored.")
            if request.GET.get("workspace")=="1":
                from .submission_workspace import state_return_url
                return redirect(state_return_url(request,submission))
            if submission_timeline(request.user, submission) is not None:
                return redirect("submission-history", group_slug=group_slug, month_pk=month_pk, pk=pk)
            return redirect(fallback)
    if request.GET.get('workspace')=='1':
        from .submission_workspace import state_return_url
        fallback=state_return_url(request,submission)
    eligible = ordinary_restore_preserves_attribution(submission)
    return render(request, "core/submission_restore.html", {
        "submission": submission, "cancel_url": fallback, "eligible": eligible,
        "confirmation": staff_restore_confirmation(submission, request.user),
        "reason": reason, "error": error, "workspace_state_action":request.GET.get("workspace")=="1",
    }, status=400 if error else 200)


@login_required
def month_create(request, group_slug):
    group = get_object_or_404(ReadingGroup, slug=group_slug)
    if not can_manage_months(request.user, group):
        return HttpResponseForbidden("Month management permission is required.")
    form = ChallengeCreateForm(request.POST or None, group=group)
    if request.method == "POST" and form.is_valid():
        month, assignments = form.save(created_by=request.user)
        AuditEvent.objects.create(
            actor=request.user,
            group=group,
            action="month.created",
            object_type="ChallengeMonth",
            object_id=str(month.pk),
            summary=f"Created {month.name} in Draft and assigned {len(assignments)} Host(s).",
        )
        for assignment in assignments:
            AuditEvent.objects.create(
                actor=request.user,
                group=group,
                action="challenge.host_assigned",
                object_type="ChallengeStaffAssignment",
                object_id=str(assignment.pk),
                summary=f"Assigned {assignment.membership.user.username} as a Host for {month.name}.",
            )
        messages.success(request, f"{month.name} was created in Draft and handed off to its selected Host(s).")
        return redirect("challenge-settings", group_slug=group.slug, month_pk=month.pk)
    return render(request, "core/challenge_create.html", {
        "form": form,
        "title": "Create Challenge",
        "eyebrow": group.name,
        "form_note": "Create the Draft and assign the Hosts who will configure and operate it.",
        "eligible_hosts": form.fields["hosts"].queryset,
    })


def _atomic_challenge_edit(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if request.method == "POST":
            with transaction.atomic():
                return view(request, *args, **kwargs)
        return view(request, *args, **kwargs)
    return wrapped


def _lock_challenge_for_edit(month):
    # Serialize ordinary settings and staffing writes with lifecycle transitions.
    return ChallengeMonth.objects.select_for_update().get(pk=month.pk)


@observe_challenge
def _save_challenge_schedule(request, form, month):
    from .scheduling import prepare_schedule_save, reconcile_saved_registration

    now = timezone.now()
    changed = set(form.changed_data)
    previous_status = month.status
    previous_registration = month.registration_is_open
    previous_holds = month.held_schedule_milestones
    registration_changed, target = prepare_schedule_save(month, changed, now)
    if target == month.Status.COMPLETED:
        salt = "challenge-schedule-finalization"
        payload = {
            "challenge": month.pk, "actor": request.user.pk, "status": previous_status,
            "values": {key: str(value) for key, value in form.cleaned_data.items()},
            "initial": {key: str(value) for key, value in form.initial.items()},
            "changed": sorted(changed), "holds": previous_holds,
        }
        try:
            confirmed = signing.loads(request.POST.get("confirm_schedule", ""), salt=salt, max_age=900)
        except signing.BadSignature:
            confirmed = None
        if confirmed != payload:
            return signing.dumps(payload, salt=salt)

    elif request.POST.get("confirm_schedule"):
        form.add_error(None, "This schedule changed since confirmation. Review the dates and save again.")
        return ""
    form.save()
    if registration_changed:
        reconcile_saved_registration(month, changed, now)
    if target:
        month.transition_to(target)
    if previous_status != month.status:
        AuditEvent.objects.create(
            actor=request.user, group=month.group, action="challenge.lifecycle_changed",
            object_type="ChallengeMonth", object_id=str(month.pk),
            summary=f"Schedule save changed {month.name} from {previous_status} to {month.status}.",
        )
        messages.success(request, f"Challenge status: {LIFECYCLE_STATUS_LABELS[month.status]}.")
    if previous_registration != month.registration_is_open:
        action = "opened" if month.registration_is_open else "closed"
        AuditEvent.objects.create(
            actor=request.user, group=month.group, action=f"challenge.registration_{action}",
            object_type="ChallengeMonth", object_id=str(month.pk),
            summary=f"Schedule save {action} registration for {month.name}.",
        )
        messages.success(request, f"Registration {action}.")
    if month.held_schedule_milestones:
        labels = ", ".join(LIFECYCLE_FORWARD_ACTIONS[value][0] for value in month.held_schedule_milestones)
        messages.warning(request, f"Automatic actions paused: {labels}. Use Challenge Lifecycle to confirm each action or edit its schedule.")
    return None


def _schedule_context(month, form, confirmation=None):
    from .scheduling import REGISTRATION_STAGES

    return {
        "month": month, "form": form, "schedule_confirmation": confirmation,
        "schedule_status": LIFECYCLE_STATUS_LABELS[month.status],
        "registration_available": month.registration_is_open and month.status in REGISTRATION_STAGES,
        "held_schedule_actions": [LIFECYCLE_FORWARD_ACTIONS[value][0] for value in month.held_schedule_milestones],
    }


@login_required
@require_POST
def challenge_registration_action(request, group_slug, month_pk, action):
    from .scheduling import set_manual_registration

    month = get_object_or_404(ChallengeMonth, pk=month_pk, group__slug=group_slug)
    try:
        if set_manual_registration(month_id=month.pk, actor=request.user, action=action):
            messages.success(request, "Registration opened." if action == "open" else "Registration closed.")
    except ValidationError as exc:
        messages.error(request, " ".join(exc.messages))
    return redirect("challenge-schedule-settings", group_slug=group_slug, month_pk=month.pk)


@login_required
@_atomic_challenge_edit
def month_edit(request, group_slug, pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=pk, group__slug=group_slug)
    if not can_manage_months(request.user, month.group):
        return HttpResponseForbidden("Month management permission is required.")
    if request.method == "POST":
        month = _lock_challenge_for_edit(month)
    if challenge_history_locked(month):
        return HttpResponseForbidden("Completed and Archived Challenges are read-only.")
    with timezone.override(ZoneInfo(month.group.timezone)):
        form = ChallengeMonthForm(request.POST or None, instance=month)
        if request.method == "POST" and form.is_valid():
            confirmation = _save_challenge_schedule(request, form, month)
            if confirmation is None:
                AuditEvent.objects.create(actor=request.user, group=month.group, action="month.updated", object_type="ChallengeMonth", object_id=str(month.pk), summary=f"Updated Challenge identity and schedule for {month.name}.")
                messages.success(request, "Challenge updated.")
                return redirect(month)
        else:
            confirmation = None
        if request.method == "POST":
            month.refresh_from_db()
        return render(request, "core/month_edit.html", {
            **_schedule_context(month, form, confirmation),
            "can_delete_draft": month.status == ChallengeMonth.Status.DRAFT,
        })


@login_required
@_atomic_challenge_edit
def challenge_general_settings(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    if not (can_manage_months(request.user, month.group) or can_operate_challenge(request.user, month)):
        return HttpResponseForbidden("Challenge configuration authority is required.")
    if request.method == "POST":
        month = _lock_challenge_for_edit(month)
    if challenge_history_locked(month):
        return HttpResponseForbidden("Completed and Archived Challenges are read-only.")
    form = ChallengeGeneralSettingsForm(request.POST or None, instance=month)
    if request.method == "POST" and form.is_valid():
        updated = form.save()
        AuditEvent.objects.create(
            actor=request.user,
            group=month.group,
            action="month.updated",
            object_type="ChallengeMonth",
            object_id=str(month.pk),
            summary=f"Updated general Challenge settings for {updated.name}.",
        )
        messages.success(request, "General settings updated.")
        return redirect("challenge-settings", group_slug=group_slug, month_pk=month.pk)
    return render(request, "core/challenge_general_settings.html", {"month": month, "form": form})


@login_required
@_atomic_challenge_edit
def challenge_schedule_settings(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    if not (can_manage_months(request.user, month.group) or can_operate_challenge(request.user, month)):
        return HttpResponseForbidden("Challenge configuration authority is required.")
    if request.method == "POST":
        month = _lock_challenge_for_edit(month)
    if challenge_history_locked(month):
        return HttpResponseForbidden("Completed and Archived Challenges are read-only.")
    with timezone.override(ZoneInfo(month.group.timezone)):
        form = ChallengeScheduleForm(request.POST or None, instance=month)
        confirmation = None
        if request.method == "POST" and form.is_valid():
            confirmation = _save_challenge_schedule(request, form, month)
            if confirmation is None:
                AuditEvent.objects.create(
                    actor=request.user, group=month.group, action="month.updated",
                    object_type="ChallengeMonth", object_id=str(month.pk),
                    summary=f"Updated Challenge schedule for {month.name}.",
                )
                messages.success(request, "Schedule changes saved.")
                return redirect("challenge-settings", group_slug=group_slug, month_pk=month.pk)
        if request.method == "POST":
            month.refresh_from_db()
        return render(request, "core/challenge_schedule_settings.html", _schedule_context(month, form, confirmation))


def _lifecycle_action_description(month, target):
    if not target["backward"]:
        return LIFECYCLE_FORWARD_ACTIONS[target["value"]][1]
    if month.status == month.Status.COMPLETED:
        return (
            "This reopens a Challenge whose results were declared final. Final-result visibility may change, "
            "but registrations, staffing, teams, submissions, reviews, themes, scores, and history will be preserved."
        )
    return "This returns the Challenge to an earlier stage. Existing records are preserved."


def _lifecycle_confirmation(month, actor, target):
    from .scheduling import LIFECYCLE_MILESTONES

    payload = [month.pk, actor.pk, month.status, target, month.held_schedule_milestones]
    if target in month.held_schedule_milestones:
        toggle, timestamp, _ = LIFECYCLE_MILESTONES[target]
        payload.extend([getattr(month, toggle), str(getattr(month, timestamp))])
    return payload


@login_required
def challenge_settings(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    can_edit_general = not challenge_history_locked(month) and (
        can_manage_months(request.user, month.group) or can_operate_challenge(request.user, month)
    )
    can_configure_registration = can_configure_challenge_registration(request.user, month)
    can_configure_visibility = can_configure_competition_visibility(request.user, month)
    can_configure_announcement = month_is_configurable(month) and can_manage_challenge_announcements(request.user, month)
    can_transition_lifecycle = can_transition_challenge(request.user, month)
    can_configure_games = month_is_configurable(month) and can_operate_challenge(request.user, month)
    can_configure_botm = month_is_configurable(month) and can_run_challenge_wide_operations(request.user, month)
    can_manage_hosts = can_manage_challenge_hosts(request.user, month.group)
    can_manage_operations = month_is_configurable(month) and can_operate_challenge(request.user, month)
    if not (can_edit_general or can_configure_registration or can_configure_visibility or can_configure_announcement or can_transition_lifecycle):
        return HttpResponseForbidden("Challenge settings authority is required.")
    from .scheduling import REGISTRATION_STAGES, backward_schedule_conflict, manual_registration_action

    targets = lifecycle_transition_targets(month) if can_transition_lifecycle else []
    forward = next((target for target in targets if not target["backward"]), None)
    backward = next((target for target in targets if target["backward"]), None)
    for target in targets:
        target["description"] = _lifecycle_action_description(month, target)
        target["confirmation"] = signing.dumps(
            _lifecycle_confirmation(month, request.user, target["value"]), salt="held-challenge-transition",
        )
    registration_available = month.registration_is_open and month.status in REGISTRATION_STAGES
    return render(request, "core/challenge_settings.html", {
        "forward_action": forward,
        "backward_action": backward,
        "backward_conflict": backward_schedule_conflict(month, backward["value"], timezone.now()) if backward else "",
        "registration_available": registration_available,
        "registration_stage": month.status in REGISTRATION_STAGES,
        "registration_action": manual_registration_action(month) if can_edit_general else None,
        "month": month,
        "can_edit_general": can_edit_general,
        "can_configure_registration": can_configure_registration,
        "can_configure_checkpoints": can_configure_registration,
        "can_configure_visibility": can_configure_visibility,
        "can_configure_announcement": can_configure_announcement,
        "can_transition_lifecycle": can_transition_lifecycle,
        "can_configure_games": can_configure_games,
        "can_configure_botm": can_configure_botm,
        "can_manage_hosts": can_manage_hosts,
        "can_manage_operations": can_manage_operations,
        "schedule_status": LIFECYCLE_STATUS_LABELS[month.status],
        "signup_question_count": month.signup_questions.count(),
        "checkpoint_count": month.progress_checkpoints.count(),
    })


@login_required
def challenge_games_settings(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    if not can_operate_challenge(request.user, month):
        return HttpResponseForbidden("Only a current Host or Platform Owner may configure Challenge Games.")
    if reject_locked_month(request, month, "change Games availability"):
        return redirect("challenge-settings", group_slug=group_slug, month_pk=month.pk)
    form = ChallengeGamesSettingsForm(request.POST or None, instance=month)
    if request.method == "POST" and form.is_valid():
        changed = "games_enabled" in form.changed_data
        form.save()
        if changed:
            AuditEvent.objects.create(
                actor=request.user,
                group=month.group,
                action="challenge.games_setting_updated",
                object_type="ChallengeMonth",
                object_id=str(month.pk),
                summary=f"{'Enabled' if month.games_enabled else 'Disabled'} Games for {month.name}.",
            )
        messages.success(request, "Games setting updated.")
        return redirect("challenge-settings", group_slug=group_slug, month_pk=month.pk)
    return render(request, "core/challenge_games_settings.html", {"month": month, "form": form})


@login_required
@_atomic_challenge_edit
def challenge_botm_settings(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    if request.method == "POST":
        month = _lock_challenge_for_edit(month)
    if not can_run_challenge_wide_operations(request.user, month):
        return HttpResponseForbidden("Only a current Host or Platform Owner may configure Book of the Month.")
    if reject_locked_month(request, month, "change Book of the Month settings"):
        return redirect("challenge-settings", group_slug=group_slug, month_pk=month.pk)
    form = ChallengeBotmSettingsForm(request.POST or None, instance=month)
    if request.method == "POST" and form.is_valid():
        changed = list(form.changed_data)
        form.save()
        synchronize_challenge(month)
        if changed:
            AuditEvent.objects.create(
                actor=request.user, group=month.group, action="botm.settings_updated",
                object_type="ChallengeMonth", object_id=str(month.pk),
                summary=f"Updated BOTM settings for {month.name}: {', '.join(changed)}.",
            )
        messages.success(request, "Book of the Month settings updated.")
        return redirect("challenge-settings", group_slug=group_slug, month_pk=month.pk)
    return render(request, "core/challenge_botm_settings.html", {"month": month, "form": form})


@login_required
@_atomic_challenge_edit
def challenge_signup_settings(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    is_tbr_write = request.method == "POST" and request.POST.get("action") == "save_tbr_settings"
    if is_tbr_write:
        month = _lock_challenge_for_edit(month)
    if not can_configure_challenge_registration(request.user, month):
        return HttpResponseForbidden("Challenge registration configuration authority is required.")
    from .registration_agreements import AgreementSettingsForm, configure_agreement
    can_save_tbr_settings = restricted_host_team_ids(request.user, month) is None
    if is_tbr_write and not can_save_tbr_settings:
        return HttpResponseForbidden("Changing TBR rewards requires challenge-wide operational authority.")
    agreement_settings_form = AgreementSettingsForm(
        request.POST if request.method == 'POST' and request.POST.get('action') == 'save_agreement_settings' else None,
        instance=month, prefix='agreement')
    if request.method == 'POST' and request.POST.get('action') == 'save_agreement_settings':
        if not month_is_configurable(month):
            return HttpResponseForbidden('Registration configuration is read-only in this Challenge stage.')
        if agreement_settings_form.is_valid():
            try:
                configure_agreement(month=month, actor=request.user,
                    enabled=agreement_settings_form.cleaned_data['registration_agreement_enabled'],
                    text=agreement_settings_form.cleaned_data['registration_agreement_text'])
            except PermissionDenied:
                return HttpResponseForbidden('Registration configuration authority is no longer available.')
            except (ValidationError, DatabaseError):
                agreement_settings_form.add_error(None, 'Settings could not be saved. Reload and check the current Challenge state.')
            else:
                messages.success(request, 'Registration Agreement updated. Existing acceptances were preserved.')
                return redirect('challenge-signup-settings', group_slug=group_slug, month_pk=month.pk)
    questions = list(month.signup_questions.all())
    schema_locked = month.signup_schema_is_locked
    lifecycle_locked = not month_is_configurable(month)
    tbr_settings_form = ChallengeTbrSettingsForm(
        request.POST if request.method == "POST" and request.POST.get("action") == "save_tbr_settings" else None,
        instance=month,
        prefix="tbr",
    )
    if request.method == "POST" and request.POST.get("action") == "save_tbr_settings":
        if lifecycle_locked:
            messages.error(request, f"{month.get_status_display()} Challenges are read-only.")
            return redirect("challenge-signup-settings", group_slug=group_slug, month_pk=month.pk)
        if tbr_settings_form.is_valid():
            changed = list(tbr_settings_form.changed_data)
            tbr_settings_form.save()
            if set(changed)-{'bingo_tbr_exclusive'}:
                from .personal_tbr_rewards import synchronize_personal_tbr_book_rewards_for_challenge
                synchronize_personal_tbr_book_rewards_for_challenge(month)
                from .personal_tbr_completion import synchronize_personal_tbr_completions_for_challenge
                synchronize_personal_tbr_completions_for_challenge(month)
            if changed:
                AuditEvent.objects.create(
                    actor=request.user,
                    group=month.group,
                    action="challenge.tbr_settings_updated",
                    object_type="ChallengeMonth",
                    object_id=str(month.pk),
                    summary=f"Updated Personal TBR settings for {month.name}: {', '.join(changed)}.",
                )
            messages.success(request, "Personal TBR settings updated.")
            return redirect("challenge-signup-settings", group_slug=group_slug, month_pk=month.pk)
    if schema_locked or lifecycle_locked:
        return render(request, "core/challenge_signup_settings.html", {
            "month": month,
            "questions": questions,
            "schema_locked": schema_locked,
            "lifecycle_locked": lifecycle_locked,
            "configuration_read_only": True,
            "tbr_settings_form": tbr_settings_form,
            "can_save_tbr_settings": can_save_tbr_settings,
            "agreement_settings_form": agreement_settings_form,
        })
    initial = [
        {
            "wording": question.wording,
            "question_type": question.question_type,
            "is_required": question.is_required,
            "choices_text": "\n".join(question.choices),
            "ORDER": question.position,
        }
        for question in questions
    ]
    registration_post = request.POST if request.method == "POST" and request.POST.get("action") not in {"save_tbr_settings", "save_agreement_settings"} else None
    settings_form = ChallengeRegistrationSettingsForm(registration_post, instance=month, prefix="settings")
    question_formset = ChallengeSignupQuestionFormSet(
        registration_post,
        initial=initial,
        prefix="questions",
    )
    if request.method == "POST" and request.POST.get("action") not in {"save_tbr_settings", "save_agreement_settings"} and settings_form.is_valid() and question_formset.is_valid():
        with transaction.atomic():
            locked_month = ChallengeMonth.objects.select_for_update().get(pk=month.pk)
            if locked_month.enrollments.exists():
                messages.error(request, "Signup questions were locked because a registration now exists.")
                return redirect("challenge-signup-settings", group_slug=group_slug, month_pk=month.pk)
            locked_month.registration_answer_editing_policy = settings_form.cleaned_data["registration_answer_editing_policy"]
            locked_month.registration_answer_editing_hours = settings_form.cleaned_data["registration_answer_editing_hours"]
            locked_month.save(update_fields=["registration_answer_editing_policy", "registration_answer_editing_hours"])
            active_forms = [
                form for form in question_formset.forms
                if form.cleaned_data and not form.cleaned_data.get("DELETE")
            ]
            active_forms.sort(key=lambda form: form.cleaned_data.get("ORDER") or 0)
            locked_month.signup_questions.all().delete()
            for position, question_form in enumerate(active_forms, start=1):
                ChallengeSignupQuestion.objects.create(
                    month=locked_month,
                    wording=question_form.cleaned_data["wording"],
                    question_type=question_form.cleaned_data["question_type"],
                    is_required=question_form.cleaned_data["is_required"],
                    choices=question_form.cleaned_data["choices"],
                    position=position,
                )
            AuditEvent.objects.create(
                actor=request.user,
                group=month.group,
                action="challenge.registration_schema_updated",
                object_type="ChallengeMonth",
                object_id=str(month.pk),
                summary=f"Updated registration policy and {len(active_forms)} signup question(s) for {month.name}.",
            )
        messages.success(request, "Challenge registration settings updated.")
        return redirect("challenge-signup-settings", group_slug=group_slug, month_pk=month.pk)
    return render(request, "core/challenge_signup_settings.html", {
        "month": month,
        "settings_form": settings_form,
        "question_formset": question_formset,
        "questions": questions,
        "schema_locked": False,
        "lifecycle_locked": False,
        "configuration_read_only": False,
        "tbr_settings_form": tbr_settings_form,
        "can_save_tbr_settings": can_save_tbr_settings,
        "agreement_settings_form": agreement_settings_form,
    })


@login_required
def challenge_progress_checkpoints(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    if not can_configure_challenge_registration(request.user, month):
        return HttpResponseForbidden("Challenge configuration authority is required.")
    checkpoints = list(month.progress_checkpoints.all())
    configuration_locked = (
        not month_is_configurable(month)
        or any(checkpoint.evaluation_state != ProgressCheckpoint.EvaluationState.PENDING for checkpoint in checkpoints)
    )
    if configuration_locked:
        return render(request, "core/challenge_progress_checkpoints.html", {
            "month": month,
            "checkpoints": checkpoints,
            "configuration_locked": True,
        })
    initial = [{
        "checkpoint_id": checkpoint.pk,
        "scheduled_at": checkpoint.scheduled_at,
        "threshold_percentage": checkpoint.threshold_percentage,
        "progress_basis": checkpoint.progress_basis,
        "target_basis": checkpoint.target_basis,
        "fixed_target_pages": checkpoint.fixed_target_pages,
        "ORDER": checkpoint.position,
    } for checkpoint in checkpoints]
    with timezone.override(ZoneInfo(month.group.timezone)):
        formset = ProgressCheckpointFormSet(request.POST or None, initial=initial, prefix="checkpoints")
        if request.method == "POST" and formset.is_valid():
            with transaction.atomic():
                locked_month = ChallengeMonth.objects.select_for_update().get(pk=month.pk)
                locked_checkpoints = list(locked_month.progress_checkpoints.select_for_update().order_by("pk"))
                if locked_month.progress_checkpoints.exclude(
                    evaluation_state=ProgressCheckpoint.EvaluationState.PENDING
                ).exists():
                    messages.error(request, "Checkpoint configuration was locked because evaluation has begun.")
                    return redirect("challenge-progress-checkpoints", group_slug=group_slug, month_pk=month.pk)
                active_forms = [form for form in formset.forms if form.cleaned_data and not form.cleaned_data.get("DELETE")]
                active_forms.sort(key=lambda form: form.cleaned_data.get("ORDER") or 0)
                existing_by_id = {checkpoint.pk: checkpoint for checkpoint in locked_checkpoints}
                supplied_ids = [form.cleaned_data.get("checkpoint_id") for form in active_forms if form.cleaned_data.get("checkpoint_id")]
                if len(supplied_ids) != len(set(supplied_ids)) or any(checkpoint_id not in existing_by_id for checkpoint_id in supplied_ids):
                    messages.error(request, "Checkpoint configuration changed while this page was open. Review it and try again.")
                    return redirect("challenge-progress-checkpoints", group_slug=group_slug, month_pk=month.pk)
                omitted = [checkpoint for checkpoint in locked_checkpoints if checkpoint.pk not in supplied_ids]
                if any(checkpoint.recovery_hold for checkpoint in omitted):
                    messages.error(request, "A checkpoint under Recovery Hold must be explicitly released before it can be removed.")
                    return redirect("challenge-progress-checkpoints", group_slug=group_slug, month_pk=month.pk)
                locked_month.progress_checkpoints.update(position=F("position") + 10)
                for position, checkpoint_form in enumerate(active_forms, start=1):
                    values = {
                        "scheduled_at": checkpoint_form.cleaned_data["scheduled_at"],
                        "threshold_percentage": checkpoint_form.cleaned_data["threshold_percentage"],
                        "progress_basis": checkpoint_form.cleaned_data["progress_basis"],
                        "target_basis": checkpoint_form.cleaned_data["target_basis"],
                        "fixed_target_pages": checkpoint_form.cleaned_data["fixed_target_pages"],
                        "position": position,
                    }
                    checkpoint_id = checkpoint_form.cleaned_data.get("checkpoint_id")
                    if checkpoint_id:
                        ProgressCheckpoint.objects.filter(pk=checkpoint_id).update(**values)
                    else:
                        ProgressCheckpoint.objects.create(month=locked_month, **values)
                ProgressCheckpoint.objects.filter(pk__in=[checkpoint.pk for checkpoint in omitted]).delete()
                AuditEvent.objects.create(
                    actor=request.user,
                    group=month.group,
                    action="challenge.progress_checkpoints_updated",
                    object_type="ChallengeMonth",
                    object_id=str(month.pk),
                    summary=f"Updated {len(active_forms)} progress checkpoint(s) for {month.name}.",
                )
            messages.success(request, "Progress checkpoints updated.")
            return redirect("challenge-progress-checkpoints", group_slug=group_slug, month_pk=month.pk)
        return render(request, "core/challenge_progress_checkpoints.html", {
            "month": month,
            "checkpoints": checkpoints,
            "formset": formset,
            "configuration_locked": False,
        })


@login_required
@_atomic_challenge_edit
def challenge_lifecycle_transition(request, group_slug, pk, target_status):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=pk, group__slug=group_slug)
    if not can_transition_challenge(request.user, month):
        return HttpResponseForbidden("Challenge lifecycle authority is required.")
    from .scheduling import backward_schedule_conflict

    if request.method == "POST":
        month = _lock_challenge_for_edit(month)
        if not can_transition_challenge(request.user, month):
            return HttpResponseForbidden("Challenge lifecycle authority is required.")
    allowed_targets = {target["value"]: target for target in lifecycle_transition_targets(month)}
    target = allowed_targets.get(target_status)
    if not target:
        messages.error(request, "That lifecycle action is not available.")
        return redirect(month)
    completed_recovery = month.status == ChallengeMonth.Status.COMPLETED and target_status == ChallengeMonth.Status.FINALIZING
    if target["backward"]:
        conflict = backward_schedule_conflict(month, target_status, timezone.now())
        if conflict:
            messages.error(request, conflict)
            return redirect("challenge-settings", group_slug=group_slug, month_pk=pk)
    held = target_status in month.held_schedule_milestones
    salt = "held-challenge-transition"
    confirmation = _lifecycle_confirmation(month, request.user, target_status)
    if request.method == "POST":
        if held or "transition_confirmation" in request.POST:
            try:
                confirmed = signing.loads(request.POST.get("transition_confirmation", ""), salt=salt, max_age=900)
            except signing.BadSignature:
                confirmed = None
            if confirmed != confirmation:
                return redirect("challenge-lifecycle-transition", group_slug=group_slug, pk=pk, target_status=target_status)
        previous_status = month.status
        try:
            month.transition_to(
                target_status,
                confirm_reversal=target["backward"],
                confirm_completed_recovery=completed_recovery,
            )
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
            return redirect(month)
        if held:
            month.held_schedule_milestones.remove(target_status)
            month.save(update_fields=["held_schedule_milestones"])
        AuditEvent.objects.create(
            actor=request.user, group=month.group, action="challenge.lifecycle_changed",
            object_type="ChallengeMonth", object_id=str(month.pk),
            summary=f"Changed {month.name} lifecycle from {previous_status} to {target_status}.",
        )
        messages.success(request, f"Challenge status: {LIFECYCLE_STATUS_LABELS[month.status]}.")
        return redirect(month)
    return render(request, "core/confirm_remove.html", {
        "eyebrow": "Challenge Lifecycle",
        "title": f"{target['label']}?",
        "description": _lifecycle_action_description(month, target),
        "cancel_url": month.get_absolute_url(),
        "action_label": target["label"],
        "hide_reason": True,
        "transition_confirmation": signing.dumps(confirmation, salt=salt) if held else None,
    })


@login_required
def month_delete(request, group_slug, pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=pk, group__slug=group_slug)
    if not can_manage_months(request.user, month.group):
        return HttpResponseForbidden("Month management permission is required.")
    if month.status != ChallengeMonth.Status.DRAFT:
        messages.error(request, "Only draft months can be deleted.")
        return redirect(month)
    if request.method == "POST":
        group = month.group
        month_name = month.name
        month.delete()
        AuditEvent.objects.create(actor=request.user, group=group, action="month.deleted", object_type="ChallengeMonth", summary=f"Deleted draft month {month_name}.")
        messages.success(request, f"Draft month {month_name} was deleted.")
        return redirect("group-detail", group_slug=group.slug)
    return render(request, "core/confirm_remove.html", {"title": f"Delete draft {month.name}?", "description": "This permanently removes the draft and its prepared teams and enrollments.", "cancel_url": month.get_absolute_url(), "action_label": "Confirm Delete", "hide_reason": True})


@login_required
def member_create(request, group_slug):
    group = get_object_or_404(ReadingGroup, slug=group_slug)
    if not can_manage_participants(request.user, group):
        return HttpResponseForbidden("Group member management permission is required.")
    form = MemberCreateForm(
        request.POST or None, can_assign_roles=can_manage_permissions(request.user, group),
    )
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                membership = form.save(group)
                AuditEvent.objects.create(actor=request.user, group=group, action="membership.created", object_type="Membership", object_id=str(membership.pk), summary=f"Added {membership.user.username} as {membership.get_role_display()}")
                messages.success(request, f"{membership.user.public_name} can now sign in with the temporary password.")
                return redirect("group-detail", group_slug=group.slug)
        except (ValidationError, DatabaseError):
            form.add_error(None, "These sign-in identifiers could not be saved. Please review them and try again.")
    return render(request, "core/form_page.html", {"form": form, "title": "Add Member", "eyebrow": group.name})


def _challenge_submission_page(request, month):
    """Platform overview only; filter the authorized queryset before pagination."""
    query = request.GET.get("submission_q", "").strip()[:300]
    status = request.GET.get("submission_status", "all")
    if status not in {"all", "pending", "approved", "rejected", "voided", "withdrawn"}:
        status = "all"
    size = request.GET.get("submission_size", "25")
    size = int(size) if size in {"25", "50", "100"} else 25
    try:
        number = max(1, int(request.GET.get("submission_page", "1")))
    except ValueError:
        number = 1
    from .photo_submission_table import submission_page
    page=submission_page(month,request.user,query=query,status=status,size=size,number=number)
    _annotate_submission_edit(request.user,[row for row in page.object_list if not getattr(row,'is_photo',False)])
    # This table is Platform Owner-only. Match the profile's enrollment lookup
    # for the current page, including inactive and historical enrollments.
    enrollments = {
        enrollment.participant_id: enrollment
        for enrollment in month.enrollments.filter(
            participant_id__in={submission.participant_id for submission in page.object_list},
            participant__group_id=month.group_id,
        ).select_related("participant")
    }
    scope = challenge_review_scope(request.user, month)
    for submission in page.object_list:
        enrollment = enrollments.get(submission.participant_id)
        if enrollment and can_view_challenge(request.user, month) and _can_view_challenge_participant(
            request.user, enrollment, scope,
        ):
            submission.reader_profile_url = reverse(
                "challenge-participant-detail", args=[month.group.slug, month.pk, enrollment.participant_id],
            )
    def page_url(number):
        params = request.GET.copy()
        params.pop("submissions_fragment", None)
        for key, value in {"submission_q": query, "submission_status": status,
                           "submission_size": str(size), "submission_page": str(number)}.items():
            params[key] = value
        return "?" + params.urlencode()
    return {"submission_page": page, "submission_query": query,
            "submission_status": status, "submission_size": size,
            "submission_previous": page_url(page.previous_page_number()) if page.has_previous() else None,
            "submission_next": page_url(page.next_page_number()) if page.has_next() else None}


@login_required
def month_detail(request, group_slug, pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=pk, group__slug=group_slug)
    membership = membership_for(request.user, month.group)
    if not request.user.is_superuser and not membership:
        return HttpResponseForbidden("You are not a member of this reading group.")
    if not can_view_challenge(request.user, month):
        raise Http404("Challenge not found.")
    if request.GET.get("submissions_fragment") == "1":
        if not request.user.is_superuser or not request.user.is_active:
            return HttpResponseForbidden("Platform owner access is required.")
        response = render(request, "core/includes/challenge_submission_results.html",
                          {"month": month, **_challenge_submission_page(request, month)})
        response["Cache-Control"] = "private, no-store"
        response["X-Submission-Fragment"] = "1"
        return response
    leader_assignments = ChallengeStaffAssignment.objects.filter(
        role=ChallengeStaffAssignment.Role.TEAM_LEADER,
        ended_at__isnull=True,
    ).select_related("membership")
    teams = list(
        month.teams.filter(is_archived=False).prefetch_related(
            Prefetch(
                "assignments",
                queryset=TeamAssignment.objects.filter(
                    ended_at__isnull=True,
                    participant__month_enrollments__month=month,
                    participant__month_enrollments__is_active=True,
                ).select_related("participant"),
            ),
            Prefetch("staff_assignments", queryset=leader_assignments, to_attr="current_leader_assignments"),
        )
    )
    _annotate_team_leader_rosters(teams)
    comparison_teams = [team for team in teams if can_view_team_standings(request.user, month, team=team)]
    team_totals = challenge_team_totals(month=month, team_ids=[team.pk for team in comparison_teams])
    for team in teams:
        team.can_view_standings = team.pk in team_totals
        if team.can_view_standings:
            team.visible_approved_pages = team_totals[team.pk]
    max_team_pages = max((team.visible_approved_pages for team in comparison_teams), default=0)
    for team in comparison_teams:
        team.chart_percent = round((team.visible_approved_pages / max_team_pages) * 100, 1) if max_team_pages else 0
    theme_access = can_operate_challenge(request.user, month)
    theme_queryset = month.themes.all() if theme_access else month.themes.filter(is_active=True, is_visible=True)
    theme_preview = list(theme_queryset[:3])
    theme_more_count = max(theme_queryset.count() - len(theme_preview), 0)
    from .game_visibility import visible_games
    game_queryset=visible_games(month=month,actor=request.user)
    game_preview = list(game_queryset[:3]) if month.games_enabled else []
    game_more_count = max(game_queryset.count() - len(game_preview), 0) if month.games_enabled else 0
    botm_preview = list(month.botm_books.filter(is_retired=False).select_related(
        "catalog_book", "catalog_edition"
    ).order_by("position", "pk")) if month.botm_enabled else []
    botm_reader = build_botm_reader_presentation(
        month=month,
        participant=membership,
        books=botm_preview,
    ) if month.botm_enabled else None
    personal_tbr = PersonalTBR.objects.filter(
        enrollment__month=month,
        enrollment__participant=membership,
        confirmed_at__isnull=False,
    ).first() if membership and month.tbr_enabled else None
    has_saved_draft_tbr = bool(membership and month.tbr_enabled and not personal_tbr and PersonalTBR.objects.filter(
        enrollment__month=month, enrollment__participant=membership,
        confirmed_at__isnull=True, books__isnull=False).exists())
    personal_tbr_reader = build_personal_tbr_reader_presentation(
        personal_tbr=personal_tbr,
    ) if personal_tbr else None
    submission_context = {}
    submission_heading = "All Submissions"
    if request.user.is_superuser:
        submission_context = _challenge_submission_page(request, month)
        visible_submissions = submission_context["submission_page"].object_list
    else:
        visible_submissions = month.submissions.filter(is_removed=False, participant=membership).select_related(
            "participant__user__northbound_profile", "catalog_book", "catalog_edition"
        ).prefetch_related("theme_claims__theme")
        _annotate_submission_edit(request.user, visible_submissions)
    pending_submissions = scope_reviewable_submissions(
        request.user,
        month,
        month.submissions.filter(
            Q(status=BookSubmission.Status.PENDING) | Q(theme_claims__status=ThemeClaim.Status.PENDING) | Q(pk__in=pending_prompt_submissions(month)),
            is_removed=False,
        ),
    ).distinct()
    enrollment = MonthEnrollment.objects.filter(month=month, participant=membership).first() if membership else None
    registration_lifecycle_open = month.status in {ChallengeMonth.Status.UPCOMING, ChallengeMonth.Status.ACTIVE}
    context = {
        "month": month,
        "membership": membership,
        "book_count": month.submissions.filter(is_removed=False).count(),
        "can_manage_months": can_manage_months(request.user, month.group),
        "can_configure_registration": can_configure_challenge_registration(request.user, month),
        "can_configure_optional_features": month_is_configurable(month) and can_operate_challenge(request.user, month),
        "can_configure_checkpoints": can_configure_challenge_registration(request.user, month),
        "can_access_challenge_settings": (
            can_manage_months(request.user, month.group)
            or can_configure_challenge_registration(request.user, month)
            or can_transition_challenge(request.user, month)
        ),
        "can_transition_lifecycle": can_transition_challenge(request.user, month),
        "lifecycle_targets": lifecycle_transition_targets(month),
        "schedule_status": LIFECYCLE_STATUS_LABELS[month.status],
        "can_manage_challenge_announcements": month_is_configurable(month) and can_manage_challenge_announcements(request.user, month),
        "can_manage_teams": month_is_configurable(month) and can_operate_challenge(request.user, month),
        "can_review": month.status in REVIEWABLE_MONTH_STATUSES and can_review_challenge(request.user, month),
        "can_review_immersive": month.status in {'active', 'finalizing', 'completed'} and request.user.is_active and (
            can_review_challenge(request.user, month) or bool(membership and membership.role == Membership.Role.OWNER)),
        "can_remove_submission": any(submission.can_void for submission in visible_submissions),
        "is_enrolled": bool(enrollment and enrollment.is_active),
        "reader_enrollment": enrollment,
        "can_edit_registration": bool(enrollment and enrollment.is_active and enrollment.can_reader_edit_registration_answers()),
        "active_enrollment_count": month.enrollments.filter(is_active=True).count(),
        "can_self_register": bool(
            membership
            and not request.user.is_superuser
            and month.registration_is_open
            and registration_lifecycle_open
            and (not enrollment or enrollment.inactive_reason != MonthEnrollment.InactiveReason.REMOVED)
            and (not enrollment or not enrollment.is_active)
            and not month.staff_assignments.filter(
                membership=membership,
                role=ChallengeStaffAssignment.Role.FLOATER,
                ended_at__isnull=True,
            ).exists()
        ),
        "can_self_withdraw": bool(
            enrollment
            and enrollment.is_active
            and registration_lifecycle_open
        ),
        "pending_count": pending_submissions.count(),
        "teams": teams,
        "comparison_teams": comparison_teams,
        "theme_preview": theme_preview,
        "theme_more_count": theme_more_count,
        "game_preview": game_preview,
        "game_more_count": game_more_count,
        "botm_preview": botm_preview,
        "botm_reader": botm_reader,
        "personal_tbr": personal_tbr, "has_saved_draft_tbr": has_saved_draft_tbr,
        "reader_tbr_editable": bool(membership and (reader_enrollment := MonthEnrollment.objects.select_related('month__group','participant__user').filter(month=month,participant=membership).first()) and can_edit_reader_tbr(request.user,reader_enrollment)),
        "personal_tbr_reader": personal_tbr_reader,
        "active_team_count": month.teams.filter(is_archived=False).count(),
        "visible_submissions": visible_submissions,
        "submission_heading": submission_heading,
        "can_submit_photo": can_submit_photo(request.user, month),
        **reader_photo_history(request, month=month),
        "current_hosts": month.staff_assignments.filter(
            role=ChallengeStaffAssignment.Role.HOST,
            ended_at__isnull=True,
        ).select_related("membership"),
        "can_manage_hosts": can_manage_challenge_hosts(request.user, month.group),
        "current_floaters": month.staff_assignments.filter(
            role=ChallengeStaffAssignment.Role.FLOATER,
            ended_at__isnull=True,
        ).select_related("membership"),
        "can_manage_floaters": can_operate_challenge(request.user, month),
    }
    context.update(submission_context)
    from .prompt_progress import categories as progress_categories,reporting_scope as progress_scope
    context['prompt_progress_available']=progress_categories(month).exists()
    context['prompt_report_available']=context['prompt_progress_available'] and progress_scope(request.user,month) is not None
    return render(request, "core/month_detail.html", {**context, "can_view_staff_activity": can_view_staff_activity(request.user, month)})


@login_required
@_atomic_challenge_edit
def challenge_host_list(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    membership = membership_for(request.user, month.group)
    if not request.user.is_superuser and not membership:
        return HttpResponseForbidden("You are not a member of this reading group.")
    if not can_view_challenge(request.user, month):
        raise Http404("Challenge not found.")
    if request.method == "POST":
        month = _lock_challenge_for_edit(month)
        if challenge_history_locked(month):
            return HttpResponseForbidden("Completed and Archived Challenges are read-only.")
    can_manage = (can_manage_challenge_hosts(request.user, month.group)
                  and restricted_host_team_ids(request.user, month) is None)
    if request.method == "POST" and not can_manage:
        return HttpResponseForbidden("Month management permission is required.")
    can_manage = can_manage and not challenge_history_locked(month)
    from .forms import HostReviewAccessForm
    access_before=month.host_review_access
    access_action=request.method=='POST' and request.POST.get('action')=='host_review_access'
    access_form=HostReviewAccessForm(request.POST if access_action else None,instance=month) if can_manage else None
    if access_action and access_form.is_valid():
        before=access_before
        access_form.save()
        AuditEvent.objects.create(actor=request.user,group=month.group,action='challenge.host_review_access',object_type='ChallengeMonth',object_id=str(month.pk),summary=f'Host Review Access: {before or "legacy"} → {month.host_review_access}')
        messages.success(request,'Host Review Access saved.')
        return redirect('challenge-host-list',group_slug=group_slug,month_pk=month_pk)
    form = ChallengeHostAssignmentForm(request.POST if request.method=='POST' and not access_action else None, month=month) if can_manage else None
    if request.method == "POST" and not access_action and form.is_valid():
        assignment = form.save(assigned_by=request.user)
        AuditEvent.objects.create(
            actor=request.user,
            group=month.group,
            action="challenge.host_assigned",
            object_type="ChallengeStaffAssignment",
            object_id=str(assignment.pk),
            summary=f"Assigned {assignment.membership.user.username} as a Host for {month.name}.",
        )
        messages.success(request, f"{assignment.membership.user.public_name} is now a Host for {month.name}.")
        return redirect("challenge-host-list", group_slug=group_slug, month_pk=month_pk)
    assignments = month.staff_assignments.filter(
        role=ChallengeStaffAssignment.Role.HOST,
    ).select_related("membership", "assigned_by", "ended_by")
    return render(
        request,
        "core/challenge_host_list.html",
        {
            "month": month,
            "form": form,
            "can_manage": can_manage,
            "access_form": access_form,
            "current_hosts": assignments.filter(ended_at__isnull=True),
            "past_hosts": assignments.filter(ended_at__isnull=False).order_by("-ended_at"),
        },
    )


@login_required
@_atomic_challenge_edit
def challenge_host_end(request, group_slug, month_pk, pk):
    assignment = get_object_or_404(
        ChallengeStaffAssignment.objects.select_related("month__group", "membership"),
        pk=pk,
        month_id=month_pk,
        month__group__slug=group_slug,
        role=ChallengeStaffAssignment.Role.HOST,
        ended_at__isnull=True,
    )
    if not can_manage_challenge_hosts(request.user, assignment.month.group):
        return HttpResponseForbidden("Month management permission is required.")
    if request.method == "POST":
        assignment.month = _lock_challenge_for_edit(assignment.month)
    if restricted_host_team_ids(request.user, assignment.month) is not None:
        return HttpResponseForbidden("Team-scoped Hosts cannot change Host staffing.")
    if challenge_history_locked(assignment.month):
        return HttpResponseForbidden("Completed and Archived Challenges are read-only.")
    if request.method == "POST":
        assignment.ended_at = timezone.now()
        assignment.ended_by = request.user
        assignment.save(update_fields=["ended_at", "ended_by"])
        AuditEvent.objects.create(
            actor=request.user,
            group=assignment.month.group,
            action="challenge.host_ended",
            object_type="ChallengeStaffAssignment",
            object_id=str(assignment.pk),
            summary=f"Ended {assignment.membership.user.username}'s Host assignment for {assignment.month.name}.",
        )
        messages.success(request, f"{assignment.membership.user.public_name} is no longer a current Host for {assignment.month.name}.")
        return redirect("challenge-host-list", group_slug=group_slug, month_pk=month_pk)
    return render(
        request,
        "core/confirm_remove.html",
        {
            "eyebrow": "Challenge Host",
            "title": f"Remove {assignment.membership.user.public_name} as Host?",
            "description": "Their Host assignment will end, but its dates and attribution will remain in staffing history.",
            "cancel_url": reverse("challenge-host-list", kwargs={"group_slug": group_slug, "month_pk": month_pk}),
            "action_label": "Remove Host",
            "hide_reason": True,
        },
    )


@login_required
def host_assignment_notice_open(request, group_slug, month_pk, pk):
    assignment = get_object_or_404(
        ChallengeStaffAssignment.objects.select_related("month__group", "membership"),
        pk=pk,
        month_id=month_pk,
        month__group__slug=group_slug,
        membership__user=request.user,
        membership__is_active=True,
        role=ChallengeStaffAssignment.Role.HOST,
        ended_at__isnull=True,
    )
    if assignment.host_assignment_notice_seen_at is None:
        assignment.host_assignment_notice_seen_at = timezone.now()
        assignment.save(update_fields=["host_assignment_notice_seen_at"])
    return redirect("challenge-settings", group_slug=group_slug, month_pk=month_pk)


@login_required
@_atomic_challenge_edit
def challenge_floater_list(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    membership = membership_for(request.user, month.group)
    if not request.user.is_superuser and not membership:
        return HttpResponseForbidden("You are not a member of this reading group.")
    if not can_view_challenge(request.user, month):
        raise Http404("Challenge not found.")
    if request.method == "POST":
        month = _lock_challenge_for_edit(month)
        if challenge_history_locked(month):
            return HttpResponseForbidden("Completed and Archived Challenges are read-only.")
    can_manage = can_run_challenge_wide_operations(request.user, month)
    if request.method == "POST" and not can_manage:
        return HttpResponseForbidden("A current Host assignment is required.")
    can_manage = can_manage and not challenge_history_locked(month)
    form = ChallengeFloaterAssignmentForm(request.POST or None, month=month) if can_manage else None
    if request.method == "POST" and form.is_valid():
        assignment = form.save(assigned_by=request.user)
        AuditEvent.objects.create(
            actor=request.user,
            group=month.group,
            action="challenge.floater_assigned",
            object_type="ChallengeStaffAssignment",
            object_id=str(assignment.pk),
            summary=f"Assigned {assignment.membership.user.username} as a Floater for {month.name}.",
        )
        messages.success(request, f"{assignment.membership.user.public_name} is now a non-competing Floater for {month.name}.")
        return redirect("challenge-floater-list", group_slug=group_slug, month_pk=month_pk)
    assignments = month.staff_assignments.filter(
        role=ChallengeStaffAssignment.Role.FLOATER,
    ).select_related("membership", "assigned_by", "ended_by")
    return render(
        request,
        "core/challenge_floater_list.html",
        {
            "month": month,
            "form": form,
            "can_manage": can_manage,
            "current_floaters": assignments.filter(ended_at__isnull=True),
            "past_floaters": assignments.filter(ended_at__isnull=False).order_by("-ended_at"),
        },
    )


@login_required
@_atomic_challenge_edit
def challenge_floater_end(request, group_slug, month_pk, pk):
    assignment = get_object_or_404(
        ChallengeStaffAssignment.objects.select_related("month__group", "membership"),
        pk=pk,
        month_id=month_pk,
        month__group__slug=group_slug,
        role=ChallengeStaffAssignment.Role.FLOATER,
        ended_at__isnull=True,
    )
    if not can_run_challenge_wide_operations(request.user, assignment.month):
        return HttpResponseForbidden("A current Host assignment is required.")
    if request.method == "POST":
        assignment.month = _lock_challenge_for_edit(assignment.month)
    if challenge_history_locked(assignment.month):
        return HttpResponseForbidden("Completed and Archived Challenges are read-only.")
    if request.method == "POST":
        assignment.ended_at = timezone.now()
        assignment.ended_by = request.user
        assignment.save(update_fields=["ended_at", "ended_by"])
        AuditEvent.objects.create(
            actor=request.user,
            group=assignment.month.group,
            action="challenge.floater_ended",
            object_type="ChallengeStaffAssignment",
            object_id=str(assignment.pk),
            summary=f"Ended {assignment.membership.user.username}'s Floater assignment for {assignment.month.name}.",
        )
        messages.success(request, f"{assignment.membership.user.public_name} is no longer a current Floater for {assignment.month.name}.")
        return redirect("challenge-floater-list", group_slug=group_slug, month_pk=month_pk)
    return render(
        request,
        "core/confirm_remove.html",
        {
            "eyebrow": "Challenge Floater",
            "title": f"Remove {assignment.membership.user.public_name} as Floater?",
            "description": "Their non-competing staffing assignment will end, but its dates and attribution will remain in staffing history.",
            "cancel_url": reverse("challenge-floater-list", kwargs={"group_slug": group_slug, "month_pk": month_pk}),
            "action_label": "Remove Floater",
            "hide_reason": True,
        },
    )
@login_required
@_atomic_challenge_edit
def team_leader_list(request, group_slug, month_pk, team_pk):
    team = get_object_or_404(
        Team.objects.select_related("month__group"),
        pk=team_pk,
        month_id=month_pk,
        month__group__slug=group_slug,
    )
    membership = membership_for(request.user, team.month.group)
    if not request.user.is_superuser and not membership:
        return HttpResponseForbidden("You are not a member of this reading group.")
    if not can_view_challenge(request.user, team.month):
        raise Http404("Challenge not found.")
    if request.method == "POST":
        team.month = _lock_challenge_for_edit(team.month)
        if challenge_history_locked(team.month):
            return HttpResponseForbidden("Completed and Archived Challenges are read-only.")
    can_manage = can_run_challenge_wide_operations(request.user, team.month)
    if request.method == "POST" and not can_manage:
        return HttpResponseForbidden("A current Host assignment is required.")
    can_manage = can_manage and not challenge_history_locked(team.month)
    form = ChallengeTeamLeaderAssignmentForm(request.POST or None, team=team) if can_manage else None
    if request.method == "POST" and form.is_valid():
        assignment = form.save(assigned_by=request.user)
        AuditEvent.objects.create(
            actor=request.user,
            group=team.month.group,
            action="challenge.team_leader_assigned",
            object_type="ChallengeStaffAssignment",
            object_id=str(assignment.pk),
            summary=(
                f"Assigned {assignment.membership.user.username} as a Team Leader for {team.name} "
                f"in {team.month.name}."
            ),
        )
        messages.success(request, f"{assignment.membership.user.public_name} is now a Team Leader for {team.name}.")
        return redirect("team-leader-list", group_slug=group_slug, month_pk=month_pk, team_pk=team_pk)
    assignments = team.staff_assignments.filter(
        role=ChallengeStaffAssignment.Role.TEAM_LEADER,
    ).select_related("membership", "assigned_by", "ended_by")
    return render(
        request,
        "core/team_leader_list.html",
        {
            "month": team.month,
            "team": team,
            "form": form,
            "can_manage": can_manage,
            "current_leaders": assignments.filter(ended_at__isnull=True),
            "past_leaders": assignments.filter(ended_at__isnull=False).order_by("-ended_at"),
        },
    )


@login_required
@_atomic_challenge_edit
def team_leader_end(request, group_slug, month_pk, team_pk, pk):
    assignment = get_object_or_404(
        ChallengeStaffAssignment.objects.select_related("month__group", "membership", "team"),
        pk=pk,
        month_id=month_pk,
        month__group__slug=group_slug,
        team_id=team_pk,
        role=ChallengeStaffAssignment.Role.TEAM_LEADER,
        ended_at__isnull=True,
    )
    if not can_run_challenge_wide_operations(request.user, assignment.month):
        return HttpResponseForbidden("A current Host assignment is required.")
    if request.method == "POST":
        assignment.month = _lock_challenge_for_edit(assignment.month)
    if challenge_history_locked(assignment.month):
        return HttpResponseForbidden("Completed and Archived Challenges are read-only.")
    if request.method == "POST":
        assignment.ended_at = timezone.now()
        assignment.ended_by = request.user
        assignment.save(update_fields=["ended_at", "ended_by"])
        AuditEvent.objects.create(
            actor=request.user,
            group=assignment.month.group,
            action="challenge.team_leader_ended",
            object_type="ChallengeStaffAssignment",
            object_id=str(assignment.pk),
            summary=(
                f"Ended {assignment.membership.user.username}'s Team Leader assignment for "
                f"{assignment.team.name} in {assignment.month.name}."
            ),
        )
        messages.success(request, f"{assignment.membership.user.public_name} is no longer a Team Leader for {assignment.team.name}.")
        return redirect("team-leader-list", group_slug=group_slug, month_pk=month_pk, team_pk=team_pk)
    return render(
        request,
        "core/confirm_remove.html",
        {
            "eyebrow": "Team Leader",
            "title": f"Remove {assignment.membership.user.public_name} as Team Leader?",
            "description": "Their staffing assignment will end, but they will remain enrolled and assigned to the team.",
            "cancel_url": reverse(
                "team-leader-list",
                kwargs={"group_slug": group_slug, "month_pk": month_pk, "team_pk": team_pk},
            ),
            "action_label": "Remove Team Leader",
            "hide_reason": True,
        },
    )


@login_required
def month_announcement_update(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    if not can_manage_challenge_announcements(request.user, month):
        return HttpResponseForbidden("Challenge announcement management authority is required.")
    if reject_locked_month(request, month, "change its announcement"):
        return redirect("challenge-settings", group_slug=group_slug, month_pk=month.pk)
    form = ChallengeAnnouncementForm(request.POST or None, instance=month)
    if request.method == "POST" and form.is_valid():
        form.save()
        AuditEvent.objects.create(actor=request.user, group=month.group, action="challenge.announcement_updated", object_type="ChallengeMonth", object_id=str(month.pk), summary=f"Updated the Challenge announcement for {month.name}.")
        messages.success(request, "Challenge Announcement updated.")
        return redirect("challenge-settings", group_slug=group_slug, month_pk=month.pk)
    return render(request, "core/challenge_announcement_settings.html", {"month": month, "form": form})


@login_required
@_atomic_challenge_edit
def team_create(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth, pk=month_pk, group__slug=group_slug)
    if request.method == "POST":
        month = _lock_challenge_for_edit(month)
    if not can_run_challenge_wide_operations(request.user, month):
        return HttpResponseForbidden("A current Host assignment is required.")
    if reject_locked_month(request, month, "add a team"):
        return redirect(month)
    form = TeamForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        team = form.save(commit=False)
        team.month = month
        team.save()
        return redirect("team-list", group_slug=group_slug, month_pk=month_pk)
    return render(request, "core/form_page.html", {"form": form, "title": "Add Team", "eyebrow": month.name})


@login_required
@_atomic_challenge_edit
def team_edit(request, group_slug, month_pk, pk):
    team = get_object_or_404(Team.objects.select_related("month__group"), pk=pk, month_id=month_pk, month__group__slug=group_slug)
    if request.method == "POST":
        team.month = _lock_challenge_for_edit(team.month)
    if not can_run_challenge_wide_operations(request.user, team.month):
        return HttpResponseForbidden("A current Host assignment is required.")
    if reject_locked_month(request, team.month, "edit a team"):
        return redirect(team.month)
    form = TeamForm(request.POST or None, instance=team)
    if request.method == "POST" and form.is_valid():
        previous_name = team.name
        updated = form.save()
        AuditEvent.objects.create(actor=request.user, group=team.month.group, action="team.updated", object_type="Team", object_id=str(team.pk), summary=f"Updated team {previous_name} to {updated.name} for {team.month.name}.")
        messages.success(request, "Team updated.")
        return redirect("team-list", group_slug=group_slug, month_pk=month_pk)
    can_delete_team = can_operate_challenge(request.user, team.month) and team.month.status == ChallengeMonth.Status.DRAFT and not team.assignments.exists() and not team.credited_enrollments.exists()
    from .branding import can_manage_team_branding
    return render(request, "core/team_edit.html", {"form": form, "team": team, "can_delete_team": can_delete_team, "can_edit_team_branding": can_manage_team_branding(request.user, team)})


@login_required
@_atomic_challenge_edit
def team_archive_toggle(request, group_slug, month_pk, pk):
    team = get_object_or_404(Team.objects.select_related("month__group"), pk=pk, month_id=month_pk, month__group__slug=group_slug)
    if request.method == "POST":
        team.month = _lock_challenge_for_edit(team.month)
    if not can_run_challenge_wide_operations(request.user, team.month):
        return HttpResponseForbidden("A current Host assignment is required.")
    if reject_locked_month(request, team.month, "archive or restore a team"):
        return redirect(team.month)
    edit_url = reverse("team-edit", kwargs={"group_slug": group_slug, "month_pk": month_pk, "pk": pk})
    if request.method != "POST":
        if team.is_archived:
            return redirect(edit_url)
        return render(request, "core/confirm_remove.html", {
            "eyebrow": "Team Action",
            "title": f"Archive {team.name}?",
            "description": "This hides the team from active views and selectors while preserving its roster, submissions, and statistics.",
            "cancel_url": edit_url,
            "action_label": "Confirm Archive",
            "hide_reason": True,
        })
    team.is_archived = not team.is_archived
    team.save(update_fields=["is_archived"])
    action = "archived" if team.is_archived else "restored"
    AuditEvent.objects.create(actor=request.user, group=team.month.group, action=f"team.{action}", object_type="Team", object_id=str(team.pk), summary=f"{action.title()} {team.name} for {team.month.name}.")
    messages.success(request, f"{team.name} was {action}.")
    target = reverse("team-list", kwargs={"group_slug": group_slug, "month_pk": month_pk})
    return redirect(f"{target}?archive=1" if team.is_archived else target)


@login_required
@_atomic_challenge_edit
def team_delete(request, group_slug, month_pk, pk):
    team = get_object_or_404(Team.objects.select_related("month__group"), pk=pk, month_id=month_pk, month__group__slug=group_slug)
    if request.method == "POST":
        team.month = _lock_challenge_for_edit(team.month)
    if not can_run_challenge_wide_operations(request.user, team.month):
        return HttpResponseForbidden("A current Host assignment is required.")
    if team.month.status != ChallengeMonth.Status.DRAFT or team.assignments.exists() or team.credited_enrollments.exists():
        messages.error(request, "Only unused teams in a Draft month can be deleted. Archive this team instead.")
        return redirect("team-edit", group_slug=group_slug, month_pk=month_pk, pk=pk)
    if request.method == "POST":
        group = team.month.group
        month = team.month
        team_name = team.name
        team.delete()
        AuditEvent.objects.create(actor=request.user, group=group, action="team.deleted", object_type="Team", summary=f"Deleted unused draft team {team_name} from {month.name}.")
        messages.success(request, f"{team_name} was deleted.")
        return redirect("team-list", group_slug=group_slug, month_pk=month_pk)
    return render(request, "core/confirm_remove.html", {"title": f"Delete {team.name}?", "description": "This permanently removes the unused team from this Draft month.", "cancel_url": reverse("team-edit", kwargs={"group_slug": group_slug, "month_pk": month_pk, "pk": pk}), "action_label": "Confirm Delete", "hide_reason": True})


@login_required
def team_assignment_create(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth, pk=month_pk, group__slug=group_slug)
    if not can_manage_team_assignments(request.user, month):
        return HttpResponseForbidden("Team assignment authority is required.")
    if reject_locked_month(request, month, "change its team roster"):
        return redirect(month)
    form = TeamAssignmentForm(request.POST or None, month=month, actor=request.user)
    if request.method == "POST" and form.is_valid():
        try:
            assignment = form.save(actor=request.user)
        except ValidationError as exc:
            _add_validation_error(form, exc)
        else:
            messages.success(request, "Participant assigned to the team.")
            return redirect(month)
    return render(request, "core/form_page.html", {"form": form, "title": "Assign Participant", "eyebrow": month.name})


@login_required
def month_participant_list(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    membership = membership_for(request.user, month.group)
    if not request.user.is_superuser and not membership:
        return HttpResponseForbidden("You are not a member of this reading group.")
    if not can_view_challenge(request.user, month):
        raise Http404("Challenge not found.")
    from .participant_export import can_export_participants
    from .participant_management import snapshot
    manage_assignments=can_manage_team_assignments(request.user,month)
    roster_snapshot=snapshot(month,request.user) if manage_assignments else ''
    current_month_assignments = TeamAssignment.objects.filter(month=month, ended_at__isnull=True).select_related("team")
    enrollments = list(month.enrollments.select_related(
        "participant__user", "participant__user__northbound_profile", "inactivated_by"
    ).prefetch_related(
        Prefetch(
            "participant__team_assignments",
            queryset=current_month_assignments,
            to_attr="current_month_team_assignments",
        ),
        "signup_answers__question",
    ))
    from .permissions import can_correct_registration_answers
    mutable = month_is_configurable(month)
    host_access = can_operate_challenge(request.user, month)
    registration_access = can_view_challenge_registration_answers(request.user, month)
    host_teams = restricted_host_team_ids(request.user, month)
    roster_scope = challenge_roster_read_scope(request.user, month)
    teams=list(month.teams.filter(is_archived=False).order_by('name','pk'))
    leader_ids=set(month.staff_assignments.filter(role='team_leader',ended_at__isnull=True).values_list('membership_id',flat=True))
    floater_ids=set(month.staff_assignments.filter(role='floater',ended_at__isnull=True).values_list('membership_id',flat=True))
    checkpoint_warnings = {}
    if registration_access:
        for result in ProgressCheckpointResult.objects.filter(checkpoint__month=month,
            outcome=ProgressCheckpointResult.Outcome.BELOW).select_related('checkpoint').order_by('checkpoint__scheduled_at','pk'):
            checkpoint_warnings.setdefault(result.participant_id,[]).append(result)
    for enrollment in enrollments:
        enrollment.can_correct_registration = can_correct_registration_answers(request.user, enrollment)
        assignments=enrollment.participant.current_month_team_assignments
        current=assignments[0] if assignments else None
        team_id=current.team_id if current and enrollment.is_active else None
        enrollment.current_team_id=current.team_id if current else None
        enrollment.current_team_name=current.team.name if current else ''
        enrollment.current_team_archived=bool(current and current.team.is_archived)
        enrollment.can_view_roster_details=(registration_access and (host_teams is None or team_id in host_teams)
            or roster_read_scope_includes(roster_scope,team_id))
        enrollment.can_manage_roster=(mutable and host_access and (host_teams is None or (
            team_id in host_teams and enrollment.participant.user_id != request.user.pk)))
        enrollment.can_assign_team=(enrollment.participant.is_active and not enrollment.participant.user.is_superuser
            and enrollment.participant_id not in floater_ids)
        enrollment.can_edit_team=(enrollment.is_active and can_manage_team_assignments(request.user,month,enrollment.participant))
        enrollment.ends_leadership=enrollment.participant_id in leader_ids
        enrollment.checkpoint_warnings=checkpoint_warnings.get(enrollment.participant_id,[]) if (
            registration_access and (host_teams is None or team_id in host_teams)) else []
    sort_key=request.GET.get('sort','reader')
    if sort_key not in {'reader','team'}:sort_key='reader'
    direction=request.GET.get('direction','asc')
    if direction not in {'asc','desc'}:direction='asc'
    enrollments.sort(key=lambda row:((row.current_team_name if sort_key=='team' else row.participant.user.public_name).casefold(),
        row.participant.user.public_name.casefold(),row.pk),reverse=direction=='desc')
    sort_headers={key:{'url':f"?sort={key}&direction={'desc' if sort_key==key and direction=='asc' else 'asc'}",
        'active':sort_key==key,'direction':direction if sort_key==key else ''} for key in ('reader','team')}
    return render(request, "core/month_participant_list.html", {
        "month": month,
        "enrollments": enrollments,
        "can_correct_registration": any(row.can_correct_registration for row in enrollments),
        "can_view_registration_answers": registration_access,
        "can_manage_participants": mutable and host_access and host_teams is None,
        "can_manage_teams": manage_assignments,
        "can_export_participants":can_export_participants(request.user,month),
        "can_remove": mutable and host_access,
        "sort_headers": sort_headers,
        "teams":teams,"roster_snapshot":roster_snapshot,
        "roster_sort":sort_key,"roster_direction":direction,
    })


@login_required
def month_participant_add(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    if not can_run_challenge_wide_operations(request.user, month):
        return HttpResponseForbidden("A current Host assignment is required.")
    if reject_locked_month(request, month, "add a participant"):
        return redirect(month)
    form = MonthEnrollmentForm(request.POST or None, month=month)
    if request.method == "POST" and form.is_valid():
        try:
            enrollment = form.save(enrolled_by=request.user)
        except ValidationError as exc:
            _add_validation_error(form, exc)
        else:
            team = form.cleaned_data.get("team")
            team_message = f" and was assigned to {team.name}" if team else " without a team assignment"
            messages.success(request, f"{enrollment.participant.user.public_name} was added to {month.name}{team_message}.")
            return redirect("month-participant-list", group_slug=month.group.slug, month_pk=month.pk)
    return render(request, "core/form_page.html", {"form": form, "title": "Add Participant to Month", "eyebrow": month.name})


@login_required
def month_participant_edit(request, group_slug, month_pk, pk):
    enrollment = get_object_or_404(MonthEnrollment.objects.select_related("month__group", "participant"), pk=pk, month_id=month_pk, month__group__slug=group_slug, is_active=True)
    if not can_manage_team_assignments(request.user, enrollment.month, enrollment.participant):
        return HttpResponseForbidden("Team assignment authority is required.")
    if reject_locked_month(request, enrollment.month, "change its team roster"):
        return redirect(enrollment.month)
    form = MonthParticipantEditForm(request.POST or None, enrollment=enrollment)
    if request.method == "POST" and form.is_valid():
        try:
            form.save(actor=request.user)
        except ValidationError as exc:
            _add_validation_error(form, exc)
        else:
            messages.success(request, f"Updated {enrollment.participant.user.public_name}'s team assignment.")
            return redirect("month-participant-list", group_slug=group_slug, month_pk=month_pk)
    return render(request, "core/form_page.html", {"form": form, "title": f"Edit {enrollment.participant.user.public_name}", "eyebrow": enrollment.month.name})


@login_required
def month_participant_remove(request, group_slug, month_pk, pk):
    enrollment = get_object_or_404(MonthEnrollment.objects.select_related("month__group", "participant"), pk=pk, month_id=month_pk, month__group__slug=group_slug, is_active=True)
    if not (can_operate_challenge(request.user, enrollment.month)
            and host_scope_allows_reader(request.user, enrollment.month, enrollment.participant_id)):
        return HttpResponseForbidden("A current Host assignment is required.")
    if reject_locked_month(request, enrollment.month, "remove a participant"):
        return redirect(enrollment.month)
    if request.method == "POST":
        participant = enrollment.participant
        deactivate_participation(
            enrollment=enrollment,
            actor=request.user,
            reason=MonthEnrollment.InactiveReason.REMOVED,
            note=request.POST.get("reason", "").strip(),
            ordinary_staff_removal=True,
        )
        messages.success(request, f"{participant.user.public_name} was removed from active participation in {enrollment.month.name}.")
        return redirect("month-participant-list", group_slug=group_slug, month_pk=month_pk)
    description = "They will leave the current roster and can no longer submit. Existing submissions, approved pages, and team history will be preserved."
    if enrollment.month.staff_assignments.filter(
        membership=enrollment.participant, role=ChallengeStaffAssignment.Role.HOST, ended_at__isnull=True,
    ).exists():
        description += " Removing this Host from Reader participation restores their challenge-wide Host authority."
    return render(request, "core/confirm_remove.html", {
        "title": f"Remove {enrollment.participant.user.public_name} from {enrollment.month.name}?",
        "description": description,
        "cancel_url": reverse("month-participant-list", kwargs={"group_slug": group_slug, "month_pk": month_pk}),
    })


@login_required
def month_participant_reactivate(request, group_slug, month_pk, pk):
    enrollment = get_object_or_404(
        MonthEnrollment.objects.select_related("month__group", "participant"),
        pk=pk,
        month_id=month_pk,
        month__group__slug=group_slug,
        is_active=False,
    )
    if not (can_operate_challenge(request.user, enrollment.month)
            and host_scope_allows_reader(request.user, enrollment.month, enrollment.participant_id)):
        return HttpResponseForbidden("A current Host assignment is required.")
    if reject_locked_month(request, enrollment.month, "reactivate a participant"):
        return redirect(enrollment.month)
    if request.method == "POST":
        activate_participation(
            month=enrollment.month,
            participant=enrollment.participant,
            actor=request.user,
            origin=MonthEnrollment.Origin.STAFF,
        )
        messages.success(request, f"{enrollment.participant.user.public_name} was reactivated without a team assignment.")
        return redirect("month-participant-list", group_slug=group_slug, month_pk=month_pk)
    return render(request, "core/confirm_remove.html", {
        "eyebrow": "Challenge Participation",
        "title": f"Reactivate {enrollment.participant.user.public_name}?",
        "description": "They will return to active participation without restoring a previous team or Team Leader assignment.",
        "cancel_url": reverse("month-participant-list", kwargs={"group_slug": group_slug, "month_pk": month_pk}),
        "action_label": "Reactivate Reader",
        "hide_reason": True,
    })


@login_required
def challenge_register(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    participant = membership_for(request.user, month.group)
    if request.user.is_superuser or not participant:
        return HttpResponseForbidden("An active normal Group membership is required to register.")
    if not month.registration_is_open or month.status not in {ChallengeMonth.Status.UPCOMING, ChallengeMonth.Status.ACTIVE}:
        messages.error(request, "Registration is not currently available for this Challenge.")
        return redirect(month)
    existing = MonthEnrollment.objects.filter(month=month, participant=participant).first()
    if existing and existing.is_active:
        messages.info(request, f"You are already registered for {month.name}.")
        return redirect(month)
    if existing and not existing.is_active and existing.inactive_reason == MonthEnrollment.InactiveReason.REMOVED:
        messages.error(request, "A Host must reactivate this participation record.")
        return redirect(month)
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    answers_editable = not existing or existing.can_reader_edit_registration_answers()
    existing_tbr = getattr(existing, "personal_tbr", None) if existing else None
    locked_tbr = existing_tbr if existing_tbr and existing_tbr.confirmed_at else None
    draft_key = f"challenge-registration-draft:{request.user.pk}:{month.pk}"
    # A failed edit must not leave an older summary available for confirmation.
    if request.method == "POST":
        request.session.pop(draft_key, None)
    stored_draft = request.session.get(draft_key) if request.method == "GET" else None
    form_data = _registration_draft_querydict(stored_draft.get("registration", {})) if stored_draft else None
    form = ChallengeRegistrationForm(
        request.POST if request.method == "POST" else form_data,
        month=month,
        profile=profile,
        enrollment=existing,
        answers_editable=answers_editable,
    )
    from .registration_agreements import AgreementAcceptanceForm
    agreement_form = AgreementAcceptanceForm(request.POST if request.method == 'POST' else None,
        month=month, actor=request.user, existing=bool(existing))
    tbr_data = None
    if request.method == "POST":
        tbr_data = request.POST
    elif stored_draft and stored_draft.get("tbr_enabled") == month.tbr_enabled:
        tbr_data = _registration_draft_querydict(stored_draft.get("tbr", {}))
    tbr_formset = None
    if month.tbr_enabled and not locked_tbr and reader_tbr_window_open(month):
        tbr_formset = PersonalTbrRegistrationBookFormSet(tbr_data, prefix="tbr-books")
    forms_valid = form.is_valid() and agreement_form.is_valid() and (tbr_formset is None or tbr_formset.is_valid())
    if request.method == "POST" and forms_valid:
        request.session[draft_key] = {
            "registration": _registration_draft_values(request.POST, exclude_prefix="tbr-books-"),
            "tbr": _registration_draft_values(request.POST, include_prefix="tbr-books-") if tbr_formset else {},
            "tbr_enabled": month.tbr_enabled or bool(locked_tbr),
            "tbr_feature_enabled": month.tbr_enabled,
            "locked_tbr_id": locked_tbr.pk if locked_tbr else None,
        }
        books = tbr_formset.book_values() if tbr_formset else list(locked_tbr.books.all()) if locked_tbr else []
        if tbr_formset:
            # Unsaved draft dictionaries share the saved selections' display interface.
            for book in books:
                for name in ("title", "author", "cover_url", "page_count"):
                    book[f"effective_display_{name}"] = book[f"{name}_snapshot"]
        return render(request, "core/challenge_registration_confirm.html", {
            "month": month,
            "form": form,
            "agreement_form": agreement_form,
            "books": books,
            "locked_tbr": locked_tbr,
            "tbr_enabled": month.tbr_enabled,
            **_personal_tbr_confirmation_copy(month, len(books)),
        })
    return render(request, "core/challenge_registration.html", {
        "month": month,
        "form": form,
        "agreement_form": agreement_form,
        "tbr_formset": tbr_formset,
        "tbr_enabled": (month.tbr_enabled and reader_tbr_window_open(month)) or bool(locked_tbr),
        "tbr_feature_enabled": month.tbr_enabled,
        "locked_tbr": locked_tbr,
        "reader_hardcover_available": _reader_hardcover_is_available(request.user),
        "is_reregistration": bool(existing),
        "answers_editable": answers_editable,
    })


def _registration_draft_values(post_data, *, include_prefix=None, exclude_prefix=None):
    values = {}
    for key in post_data.keys():
        if key == "csrfmiddlewaretoken":
            continue
        if include_prefix and not key.startswith(include_prefix):
            continue
        if exclude_prefix and key.startswith(exclude_prefix):
            continue
        values[key] = post_data.getlist(key)
    return values


def _registration_draft_querydict(values):
    data = QueryDict("", mutable=True)
    for key, items in values.items():
        data.setlist(key, items)
    return data


def _reader_hardcover_is_available(user):
    try:
        get_reader_hardcover_token(user)
    except ReaderHardcoverUnavailable:
        return False
    return True


def _personal_tbr_confirmation_copy(month, count):
    warning = ""
    if month.tbr_enabled and count == 0:
        warning = "You haven't added any Personal TBR books. You can update selections until the Challenge starts; an empty list at that point cannot earn TBR bonus pages."
    elif month.tbr_enabled and count < 9:
        parts = [f"You've added {count} of 9 Personal TBR books."]
        if month.tbr_book_bonus_pages > 0:
            parts.append("You may still earn the per-book TBR bonus for qualifying books.")
        if month.tbr_completion_bonus_pages > 0:
            parts.append("A full 9-book selection is required for the completion bonus; selections remain editable until the Challenge starts.")
        warning = " ".join(parts)
    return {
        "tbr_count": count,
        "tbr_warning": warning,
        "tbr_book_bonus_copy": (
            f"Each qualifying TBR book is worth +{month.tbr_book_bonus_pages} bonus pages."
            if month.tbr_enabled and month.tbr_book_bonus_pages > 0 else ""
        ),
        "tbr_completion_bonus_copy": (
            f"Complete all 9 books for an additional +{month.tbr_completion_bonus_pages} bonus pages."
            if month.tbr_enabled and month.tbr_completion_bonus_pages > 0 else ""
        ),
    }


def _registration_confirmation_summary(form):
    rows = []
    for name, field in form.fields.items():
        value = form.cleaned_data.get(name, "")
        if isinstance(value, (list, tuple)):
            value = ", ".join(str(item) for item in value)
        rows.append({"label": field.label, "value": value or "—"})
    return rows


@login_required
def challenge_register_confirm(request, group_slug, month_pk):
    if request.method != "POST":
        return redirect("challenge-register", group_slug=group_slug, month_pk=month_pk)
    draft_key = f"challenge-registration-draft:{request.user.pk}:{month_pk}"
    draft = request.session.get(draft_key)
    if not draft:
        messages.error(request, "Your registration draft is unavailable or expired. Review the form and try again.")
        return redirect("challenge-register", group_slug=group_slug, month_pk=month_pk)
    try:
        with transaction.atomic():
            month = ChallengeMonth.objects.select_for_update().select_related("group").get(pk=month_pk, group__slug=group_slug)
            participant = membership_for(request.user, month.group)
            if request.user.is_superuser or not participant:
                raise ValidationError("An active normal Group membership is required to register.")
            if not month.registration_is_open or month.status not in {ChallengeMonth.Status.UPCOMING, ChallengeMonth.Status.ACTIVE}:
                raise ValidationError("Registration is no longer available for this Challenge.")
            existing = MonthEnrollment.objects.select_for_update().filter(month=month, participant=participant).first()
            if existing and existing.is_active:
                raise ValidationError(f"You are already registered for {month.name}.")
            if existing and existing.inactive_reason == MonthEnrollment.InactiveReason.REMOVED:
                raise ValidationError("A Host must reactivate this participation record.")
            existing_tbr = getattr(existing, "personal_tbr", None) if existing else None
            locked_tbr = existing_tbr if existing_tbr and existing_tbr.confirmed_at else None
            if draft.get("tbr_enabled") != month.tbr_enabled and not locked_tbr:
                raise ValidationError("Personal TBR settings changed while you were registering. Review your registration again.")
            profile, _ = UserProfile.objects.get_or_create(user=request.user)
            answers_editable = not existing or existing.can_reader_edit_registration_answers()
            form = ChallengeRegistrationForm(
                _registration_draft_querydict(draft["registration"]),
                month=month,
                profile=profile,
                enrollment=existing,
                answers_editable=answers_editable,
            )
            if not form.is_valid():
                raise ValidationError("Registration questions changed or are no longer valid. Review your registration again.")
            from .registration_agreements import AgreementAcceptanceForm
            agreement_form = AgreementAcceptanceForm(_registration_draft_querydict(draft['registration']),
                month=month, actor=request.user, existing=bool(existing))
            if not agreement_form.is_valid():
                raise ValidationError('The agreement changed or acceptance is missing. Review the current agreement and check the box again.')
            tbr_formset = None
            if month.tbr_enabled and not locked_tbr and draft.get('tbr') and not reader_tbr_window_open(month):
                raise ValidationError("The Challenge started while this form was open. Review registration without changing TBR selections.")
            if month.tbr_enabled and not locked_tbr and reader_tbr_window_open(month):
                tbr_formset = PersonalTbrRegistrationBookFormSet(
                    _registration_draft_querydict(draft.get("tbr", {})), prefix="tbr-books"
                )
                if not tbr_formset.is_valid():
                    raise ValidationError("Your Personal TBR is no longer valid. Review it and try again.")
            form.save_profile_discord_username()
            enrollment, created, reactivated = activate_participation(
                month=month,
                participant=participant,
                actor=request.user,
                origin=MonthEnrollment.Origin.SELF,
                agreement_accepted=agreement_form.cleaned_data.get('agreement_accepted', False),
                agreement_version=agreement_form.cleaned_data.get('agreement_version', ''),
            )
            form.save_answers(enrollment)
            if tbr_formset is not None:
                replace_draft_personal_tbr(enrollment=enrollment, books=tbr_formset.book_values())
                confirm_personal_tbr(enrollment=enrollment)
    except (ChallengeMonth.DoesNotExist, ValidationError) as exc:
        message = "This Challenge is no longer available." if isinstance(exc, ChallengeMonth.DoesNotExist) else "; ".join(exc.messages)
        messages.error(request, message)
        return redirect("challenge-register", group_slug=group_slug, month_pk=month_pk)
    request.session.pop(draft_key, None)
    if created:
        messages.success(request, f"You are registered for {month.name}.")
    elif reactivated:
        messages.success(request, f"You are registered again for {month.name}.")
    return redirect(month)


def _smart_catalog_lookup(token, value):
    """Shared routing only; each caller supplies its own authorized credential."""
    value = value.strip()
    if "://" in value or "hardcover.app" in value.casefold():
        result, cached = lookup_hardcover_url(token, value)
        return {"lookup_type": "book" if result.get("edition_required") else "edition", "result": result, "cached": cached}
    results, cached = search_books(token, value)
    return {"lookup_type": "search", "results": results, "cached": cached}


@login_required
@sensitive_variables("token")
def personal_tbr_catalog(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    participant = membership_for(request.user, month.group)
    if request.user.is_superuser or not participant:
        return JsonResponse({"ok": False, "message": "Registration membership is required."}, status=403)
    existing = MonthEnrollment.objects.select_related('month__group','participant__user').filter(month=month, participant=participant).first()
    available=can_edit_reader_tbr(request.user,existing) if existing and existing.is_active else (
        month.tbr_enabled and month.registration_is_open and reader_tbr_window_open(month)
        and (not existing or existing.inactive_reason != MonthEnrollment.InactiveReason.REMOVED))
    if not available:
        return JsonResponse({"ok": False, "message": "Reader TBR editing is unavailable or the Challenge has started."}, status=409)
    if request.method != "POST":
        return JsonResponse({"ok": False, "message": "A POST request is required."}, status=405)
    try:
        token = get_reader_hardcover_token(request.user)
    except ReaderHardcoverUnavailable as exc:
        return JsonResponse({"ok": False, "message": str(exc)}, status=503)
    except (HardcoverConnectionError, HardcoverLinkError, TokenDecryptionError, TypeError, ValueError) as exc:
        return JsonResponse({"ok": False, "message": str(exc)}, status=400)
    return _personal_tbr_catalog_response(request, token)


@sensitive_variables("token")
def _personal_tbr_catalog_response(request, token):
    try:
        action = request.POST.get("action")
        if action == "smart":
            payload = _smart_catalog_lookup(token, request.POST.get("input", ""))
            if payload["lookup_type"] == "edition":
                prepared = _prepare_personal_tbr_edition(token, payload["result"])
                if prepared.get("manual_required"):
                    return JsonResponse({"ok": True, **prepared})
                payload["result"] = prepared["result"]
            return JsonResponse({"ok": True, **payload})
        if action == "search":
            results, cached = search_books(token, request.POST.get("query", ""))
            return JsonResponse({"ok": True, "results": results, "cached": cached})
        if action == "editions":
            return JsonResponse({"ok": True, "editions": list_book_editions(token, request.POST.get("book_id", ""))})
        if action == "edition":
            selected, cached = lookup_edition(token, request.POST.get("edition_id", ""))
            prepared = _prepare_personal_tbr_edition(token, selected)
            return JsonResponse({"ok": True, **prepared, "cached": cached})
        return JsonResponse({"ok": False, "message": "Unknown catalog action."}, status=400)
    except ReaderHardcoverUnavailable as exc:
        return JsonResponse({"ok": False, "message": str(exc)}, status=503)
    except (HardcoverConnectionError, HardcoverLinkError, TokenDecryptionError, TypeError, ValueError) as exc:
        return JsonResponse({"ok": False, "message": str(exc)}, status=400)


def _prepare_personal_tbr_edition(token, selected):
    # TBR needs the selected edition's artwork, not a work-level cache that
    # another edition (including an audiobook's scoring edition) can overwrite.
    selected, _cached = lookup_edition(token, selected["edition_id"], refresh=True)
    cover_url = selected.get("cover_url") or ""
    scoring, _method = resolve_scoring_edition(token, selected)
    if not scoring:
        return {"manual_required": True, "message": "Hardcover does not have a usable page count for this edition. Continue with manual entry."}
    selected_record = CatalogEdition.objects.get(provider="hardcover", provider_edition_id=selected["edition_id"])
    scoring_record = CatalogEdition.objects.get(provider="hardcover", provider_edition_id=scoring["edition_id"])
    selected["pages"] = scoring["pages"]
    selected["catalog_selection"] = signing.dumps(
        {"selected": selected_record.pk, "scoring": scoring_record.pk, "cover_url": cover_url},
        salt="northbound.personal-tbr-selection",
    )
    return {"result": selected}


@login_required
def challenge_registration_edit(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    participant = membership_for(request.user, month.group)
    if request.user.is_superuser or not participant:
        return HttpResponseForbidden("An active normal Group membership is required.")
    enrollment = get_object_or_404(MonthEnrollment.objects.select_related("month"), month=month, participant=participant, is_active=True)
    if not enrollment.can_reader_edit_registration_answers():
        messages.info(request, "Your registration responses are locked.")
        return redirect(month)
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    form = ChallengeRegistrationForm(request.POST if request.method == "POST" else None, month=month, profile=profile, enrollment=enrollment)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            form.save_profile_discord_username()
            form.save_answers(enrollment)
        messages.success(request, "Your registration responses were updated.")
        return redirect(month)
    return render(request, "core/challenge_registration.html", {
        "month": month,
        "form": form,
        "editing": True,
        "answers_editable": True,
    })


@login_required
def challenge_registration_detail(request, group_slug, month_pk, enrollment_pk):
    from .permissions import can_correct_registration_answers
    from .registration_answers import RegistrationAnswerCorrectionForm, correct_registration_answers
    if request.method not in {"GET", "POST"}:
        return HttpResponse("Use GET or POST.", status=405)
    enrollment = get_object_or_404(
        MonthEnrollment.objects.select_related("month__group", "participant__user", "participant__user__northbound_profile"),
        pk=enrollment_pk,
        month_id=month_pk,
        month__group__slug=group_slug,
    )
    month = enrollment.month
    can_correct = can_correct_registration_answers(request.user, enrollment)
    if request.method == "POST" and not can_correct:
        return HttpResponseForbidden("Registration correction permission is required in an editable Challenge.")
    if not (can_correct or (can_view_challenge_registration_answers(request.user, month)
            and host_scope_allows_reader(request.user, month, enrollment.participant_id))):
        return HttpResponseForbidden("Challenge registration-planning visibility is required.")
    questions = list(month.signup_questions.all())
    answer_map = {answer.question_id: answer.value for answer in enrollment.signup_answers.all()}
    rows = []
    for question in questions:
        value = answer_map.get(question.pk, "")
        display_value = ", ".join(value) if isinstance(value, list) else value
        rows.append({"question": question, "value": display_value})
    correction_form = None
    if can_correct:
        correction_form = RegistrationAnswerCorrectionForm(enrollment=enrollment, actor=request.user)
        if request.method == "POST":
            correction_form, changed = correct_registration_answers(
                enrollment=enrollment, actor=request.user, data=request.POST,
            )
            if not correction_form.errors:
                if changed:
                    messages.success(request, "Registration answers corrected.")
                else:
                    messages.info(request, "No registration answers changed.")
                return redirect("challenge-registration-detail", group_slug=group_slug, month_pk=month.pk, enrollment_pk=enrollment.pk)
    return render(request, "core/challenge_registration_detail.html", {
        "month": month,
        "enrollment": enrollment,
        "rows": rows,
        "correction_form": correction_form,
        "agreement_acceptance": enrollment.month.agreement_acceptances.filter(enrollment=enrollment).first(),
    })


@login_required
def challenge_withdraw(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    participant = membership_for(request.user, month.group)
    if request.user.is_superuser or not participant:
        return HttpResponseForbidden("An active normal Group membership is required to withdraw.")
    enrollment = get_object_or_404(MonthEnrollment, month=month, participant=participant, is_active=True)
    if month.status not in {ChallengeMonth.Status.UPCOMING, ChallengeMonth.Status.ACTIVE}:
        messages.error(request, "Self-withdrawal is no longer available. Contact a Host for a roster correction.")
        return redirect(month)
    if request.method == "POST":
        deactivate_participation(
            enrollment=enrollment,
            actor=request.user,
            reason=MonthEnrollment.InactiveReason.WITHDRAWN,
        )
        messages.success(request, f"You withdrew from {month.name}. Your Challenge history was preserved.")
        return redirect(month)
    return render(request, "core/confirm_remove.html", {
        "eyebrow": "Challenge Participation",
        "title": f"Withdraw from {month.name}?",
        "description": "You will leave the current roster. Existing submissions, pages, staffing history, and team history will be preserved.",
        "cancel_url": month.get_absolute_url(),
        "action_label": "Withdraw",
        "hide_reason": True,
    })


@login_required
def submission_create(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth, pk=month_pk, group__slug=group_slug)
    participant = membership_for(request.user, month.group)
    if not participant and not request.user.is_superuser:
        return HttpResponseForbidden("You are not a member of this reading group.")
    if month.status != ChallengeMonth.Status.ACTIVE:
        messages.error(request, "This Challenge is not Active for submissions.")
        return redirect(month)
    if request.user.is_superuser and not participant:
        raise Http404("A Platform Owner must also have a group membership to submit books.")
    if is_active_floater(month, participant.pk):
        return HttpResponseForbidden("Active Floaters cannot submit books.")
    if not MonthEnrollment.objects.filter(month=month, participant=participant, is_active=True, awaiting_scoring_team=False).exists():
        messages.error(request, "You need an eligible enrollment to submit. If you recently rejoined, ask a Host to assign you to a team.")
        return redirect(month)
    from .forms import ImmersiveSubmissionForm
    from .matching_intent import ReaderIntentForm
    from .reader_book_selection import picker_groups, preview_selection
    instance = BookSubmission(month=month, participant=participant)
    form = ImmersiveSubmissionForm(request.POST or None, month=month, instance=instance)
    intent_form = ReaderIntentForm(request.POST or None, submission=instance, actor=request.user)
    if request.method == "POST":
        book_valid = form.is_valid()
        intent_valid = intent_form.is_valid()
    qualification_feedback = []
    if request.method == "POST" and intent_valid:
        try:
            qualification_feedback = preview_selection(data=request.POST, month=month, participant=participant, actor=request.user)
        except ValidationError as exc:
            intent_form.add_error(None, exc)
            intent_valid = False
    if request.method == "POST" and request.POST.get("action") != "qualification-preview" and "qualification-preview" not in request.GET and book_valid and intent_valid:
        with transaction.atomic():
            month = _lock_challenge_for_edit(month)
            enrollment = MonthEnrollment.objects.select_for_update().filter(
                month=month, participant=participant, is_active=True, awaiting_scoring_team=False,
            ).first()
            if (month.status != ChallengeMonth.Status.ACTIVE or enrollment is None
                    or is_active_floater(month, participant.pk)):
                return HttpResponseForbidden("Current Reader eligibility is required to submit.")
            submission = form.save(commit=False)
            submission.month = month
            submission.participant = participant
            if submission.verification_method != BookSubmission.VerificationMethod.MANUAL:
                submission.status = BookSubmission.Status.APPROVED
                submission.approved_pages = submission.metadata_pages
                submission.reviewed_at = timezone.now()
            try:
                submission.full_clean()
            except ValidationError as exc:
                _add_validation_error(form, exc)
            else:
                def create_book():
                    from .submission_acceptance import record_acceptance
                    record_acceptance(
                        submission, enrollment=enrollment, themes=form.cleaned_data["themes"],
                        immersive_requested=form.cleaned_data["immersive_request"],
                    )
                    from .prompt_reservations import save_new_submission, form_selections
                    save_new_submission(submission=submission, actor=request.user, selections=form_selections(form))
                    form.save_theme_claims(submission)
                    submission.recalculate_score()
                    synchronize_submission(submission)
                    synchronize_personal_tbr_submission(submission)
                    AuditEvent.objects.create(actor=request.user, group=month.group, action="submission.created", object_type="BookSubmission", object_id=str(submission.pk), summary=json.dumps({"challenge_id": month.pk, "reader_id": participant.pk, "status": submission.status}))
                    if submission.status == BookSubmission.Status.APPROVED:
                        AuditEvent.objects.create(group=month.group, action="submission.approved",
                            object_type="BookSubmission", object_id=str(submission.pk),
                            summary=json.dumps({"challenge_id": month.pk, "status": submission.status, "automatic": True}))
                    from .discord_events import record_book_created
                    record_book_created(submission)
                    return submission
                try:
                    with transaction.atomic():
                        if form.cleaned_data['immersive_request']:
                            from .immersive import create_with_immersive
                            create_with_immersive(actor=request.user, create_submission=create_book)
                        else:
                            create_book()
                except (ValidationError, PermissionDenied):
                    form.add_error(None, 'The submission or Immersive request could not be saved. Nothing was saved. Reload and check eligibility before retrying.')
                except DatabaseError:
                    form.add_error(None, 'Another update prevented saving. Nothing was saved. Reload before retrying.')
        if not form.errors:
            if submission.status == BookSubmission.Status.APPROVED:
                messages.success(request, "Book submitted and verified through Hardcover.")
            else:
                messages.success(request, "Book submitted for moderator review.")
            from .reader_book_selection import saved_feedback
            for text in saved_feedback(submission):
                messages.info(request, text)
            return redirect(month)
    connection = HardcoverConnection.objects.filter(group=month.group, is_valid=True).exists()
    return render(request, "core/submission_create.html", {
        "form": form, "month": month, "can_submit_photo": can_submit_photo(request.user, month), "hardcover_available": connection, "intent_form": intent_form,
        "qualification_feedback": qualification_feedback,
        "challenge_book_groups": picker_groups(month=month, participant=participant, actor=request.user, data=intent_form.data),
    })


@login_required
def submission_catalog(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    participant = membership_for(request.user, month.group)
    if month.status != ChallengeMonth.Status.ACTIVE:
        return JsonResponse({"ok": False, "message": "This Challenge is not Active for submissions."}, status=409)
    if not participant or not MonthEnrollment.objects.filter(month=month, participant=participant, is_active=True).exists():
        return JsonResponse({"ok": False, "message": "You are not enrolled in this challenge month."}, status=403)
    if request.method != "POST":
        return JsonResponse({"ok": False, "message": "A POST request is required."}, status=405)
    if request.POST.get("action") == "intent-preview":
        from .reader_book_selection import preview_selection
        try:
            feedback = preview_selection(data=request.POST, month=month, participant=participant, actor=request.user)
        except ValidationError as exc:
            return JsonResponse({"ok": False, "message": " ".join(exc.messages)}, status=400)
        return JsonResponse({"ok": True, "feedback": feedback})
    return _submission_catalog_action(request, month)


def _submission_catalog_action(request, month):
    """Existing catalog operations after each caller validates its workflow scope."""
    connection = HardcoverConnection.objects.filter(group=month.group, is_valid=True).first()
    if not connection:
        return JsonResponse({"ok": False, "message": "Hardcover catalog search is not connected for this group. Use manual entry."}, status=503)
    try:
        token = decrypt_token(connection.encrypted_token)
        action = request.POST.get("action")
        if action == "search":
            results, cached = search_books(token, request.POST.get("query", ""))
            return JsonResponse({"ok": True, "results": results, "cached": cached})
        if action == "link":
            result, cached = lookup_hardcover_url(token, request.POST.get("url", ""))
            return JsonResponse({"ok": True, "result": result, "cached": cached})
        if action == "editions":
            editions = list_book_editions(token, request.POST.get("book_id", ""))
            return JsonResponse({"ok": True, "editions": editions})
        if action == "edition":
            selected, cached = lookup_edition(token, request.POST.get("edition_id", ""))
            scoring, method = resolve_scoring_edition(token, selected)
            if not scoring:
                return JsonResponse({"ok": True, "manual_required": True, "message": "No suitable ebook or print equivalent could be found. Use Clear and Enter Manually, add a reference link, and submit manual pages for staff review."})
            selected_record = CatalogEdition.objects.get(provider="hardcover", provider_edition_id=selected["edition_id"])
            scoring_record = CatalogEdition.objects.get(provider="hardcover", provider_edition_id=scoring["edition_id"])
            signed_selection = signing.dumps({"selected": selected_record.pk, "scoring": scoring_record.pk, "method": method}, salt="northbound.catalog-selection")
            selected["scoring_edition"] = {key: scoring.get(key) for key in
                ("edition_id", "title", "format", "pages", "source_url")}
            selected["pages"] = scoring["pages"]
            selected["catalog_selection"] = signed_selection
            selected["scoring_format"] = scoring["format"]
            selected["scoring_source_url"] = scoring["source_url"]
            selected["verification_label"] = "Hardcover audiobook with ebook/print equivalent" if method == BookSubmission.VerificationMethod.HARDCOVER_AUDIO else "Hardcover edition"
            return JsonResponse({"ok": True, "result": selected, "cached": cached})
        return JsonResponse({"ok": False, "message": "Unknown catalog action."}, status=400)
    except (HardcoverConnectionError, HardcoverLinkError, TokenDecryptionError, TypeError, ValueError) as exc:
        return JsonResponse({"ok": False, "message": str(exc)}, status=400)


def _botm_view_context(request, month):
    membership = membership_for(request.user, month.group)
    if not request.user.is_superuser and not membership:
        return None
    if not can_view_challenge(request.user, month):
        raise Http404("Challenge not found.")
    can_manage = can_operate_challenge(request.user, month)
    if not month.botm_enabled and not can_manage:
        return None
    return {"membership": membership, "can_manage": can_manage}


def _annotate_metadata_refresh(user, books):
    from .metadata_refresh import can_refresh, cover_only, refresh_version, selection_month
    for book in books:
        book.metadata_refresh_url = ""
        if not can_refresh(user, book):
            continue
        try:
            book.metadata_refresh_version = refresh_version(book, user)
        except ValidationError:
            continue
        month = selection_month(book)
        book.metadata_refresh_cover_only = cover_only(book)
        book.metadata_refresh_url = reverse(
            "botm-metadata-refresh" if isinstance(book, BotmBook) else "tbr-metadata-refresh",
            args=[month.group.slug, month.pk, book.pk],
        )


@login_required
@sensitive_variables("token")
def selection_metadata_refresh(request, group_slug, month_pk, pk, kind):
    from .metadata_refresh import can_refresh, refresh_selection, selection_month, _identity
    from .permissions import can_refresh_challenge_metadata
    model = BotmBook if kind == "botm" else PersonalTBRBook
    scope = {"month_id": month_pk, "month__group__slug": group_slug} if kind == "botm" else {
        "personal_tbr__enrollment__month_id": month_pk,
        "personal_tbr__enrollment__month__group__slug": group_slug,
    }
    book = get_object_or_404(model, pk=pk, **scope)
    if not can_refresh(request.user, book):
        return HttpResponseForbidden("You may not refresh metadata for this selection.")
    if request.method != "POST":
        return HttpResponse("A POST request is required.", status=405)
    month = selection_month(book)
    if kind == "botm":
        destination = reverse("botm-list", args=[group_slug, month_pk])
    elif book.personal_tbr.enrollment.participant.user_id == request.user.pk and not request.user.is_superuser:
        destination = reverse("personal-tbr-detail" if book.personal_tbr.confirmed_at else "challenge-register", args=[group_slug, month_pk])
    else:
        destination = reverse("challenge-participant-detail", args=[group_slug, month_pk, book.personal_tbr.enrollment.participant_id])
    try:
        # Resolve credentials outside the write transaction, after authorization.
        _identity(book)
        token = (_staff_tbr_search_token(request.user, month.group)
                 if can_refresh_challenge_metadata(request.user, month)
                 else get_reader_hardcover_token(request.user))
        result = refresh_selection(selection=book, actor=request.user, token=token,
                                   version=request.POST.get("version", ""))
    except PermissionDenied:
        return HttpResponseForbidden("Refresh authority changed. Reload before trying again.")
    except DatabaseError:
        messages.error(request, "Metadata refresh could not be saved. The selection was preserved. Reload and try again.")
    except (ValidationError, HardcoverConnectionError, ReaderHardcoverUnavailable, TokenDecryptionError) as exc:
        message = "; ".join(exc.messages) if isinstance(exc, ValidationError) else str(exc)
        messages.error(request, message)
    else:
        if not result["changed_fields"]:
            messages.success(request, "No display metadata changed. Existing values were preserved.")
        elif result["cover_only"]:
            messages.success(request, "Cover artwork refreshed. Other metadata and scoring were preserved.")
        else:
            messages.success(request, "Display metadata refreshed. Approved pages and scoring were preserved.")
    return redirect(destination)


@login_required
def botm_list(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    access = _botm_view_context(request, month)
    if access is None:
        return HttpResponseForbidden("Book of the Month is not available for this Challenge.")
    books = list(month.botm_books.select_related("catalog_book", "catalog_edition").order_by("position", "pk"))
    active_books = [book for book in books if not book.is_retired]
    _annotate_metadata_refresh(request.user, active_books)
    botm_reader = build_botm_reader_presentation(
        month=month,
        participant=access["membership"],
        books=active_books,
    )
    return render(request, "core/botm_list.html", {
        "month": month,
        "active_books": active_books,
        "retired_books": [book for book in books if book.is_retired] if access["can_manage"] else [],
        "botm_reader": botm_reader,
        "can_change": can_run_challenge_wide_operations(request.user, month) and month_is_configurable(month),
        **access,
    })


@login_required
def personal_tbr_detail(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    membership = membership_for(request.user, month.group)
    if request.user.is_superuser or not membership:
        return HttpResponseForbidden("A Reader may view only their own Personal TBR.")
    personal_tbr = get_object_or_404(
        PersonalTBR.objects.select_related("enrollment"),
        enrollment__month=month,
        enrollment__participant=membership,
    )
    presentation = build_personal_tbr_reader_presentation(personal_tbr=personal_tbr)
    _annotate_metadata_refresh(request.user, presentation["books"])
    from .personal_tbr_covers import can_manage as can_manage_cover
    from .personal_tbr import reader_tbr_entry_block_reason
    entry_list_block=reader_tbr_entry_block_reason(personal_tbr)
    for book in presentation['books']:
        book.can_manage_cover = can_manage_cover(request.user,book)
        book.entry_block_reason=entry_list_block or reader_tbr_entry_block_reason(personal_tbr,book)
    return render(request, "core/personal_tbr_detail.html", {
        "month": month,
        "personal_tbr": personal_tbr,
        "tbr_selected_count":len(presentation["books"]),
        "show_legacy_setup":not personal_tbr.confirmed_at,
        "reader_tbr_window_open":reader_tbr_window_open(month),
        "tbr_list_block_reason":entry_list_block,
        "add_entry_reason":entry_list_block or ("All nine positions are occupied. Replace or remove an unused book to make room." if len(presentation["books"])>=9 else ""),
        "reader_tbr_editable": can_edit_reader_tbr(request.user,personal_tbr.enrollment),
        "can_add_tbr_entry": can_edit_reader_tbr(request.user,personal_tbr.enrollment) and not entry_list_block and len(presentation['books'])<9,
        "personal_tbr_reader": presentation,
        "books": presentation["books"],
    })


@login_required
def personal_tbr_edit(request, group_slug, month_pk):
    from .forms import ReaderChallengeTbrBookFormSet
    from .personal_tbr import reader_tbr_entry_block_reason
    month=get_object_or_404(ChallengeMonth.objects.select_related('group'),pk=month_pk,group__slug=group_slug)
    enrollment=MonthEnrollment.objects.select_related('participant__user').filter(month=month,participant__user=request.user).first()
    if enrollment is None:
        return HttpResponseForbidden("Eligible registered Reader participation is required.")
    enrollment.month=month
    if not can_edit_reader_tbr(request.user,enrollment):
        return HttpResponseForbidden("Reader TBR editing is unavailable or the Challenge has started.")
    tbr=PersonalTBR.objects.filter(enrollment=enrollment).first()
    presentation=build_personal_tbr_reader_presentation(personal_tbr=tbr) if tbr else {'books':[]}
    for book in presentation['books']:
        book.entry_block_reason=reader_tbr_entry_block_reason(tbr,book)
    initial=[{
        'title_snapshot':book.title_snapshot,'author_snapshot':book.author_snapshot,
        'page_count_snapshot':book.page_count_snapshot,'cover_url_snapshot':book.cover_url_snapshot,
        'ORDER':book.position,'existing_selection':signing.dumps({'book':book.pk},salt='staff-tbr-existing'),
        'display_title':book.effective_display_title,'display_cover_url':book.effective_display_cover_url,
        'catalog_cover_locked':bool(book.catalog_book_id),
    } for book in tbr.books.all()] if tbr else []
    formset=ReaderChallengeTbrBookFormSet(request.POST if request.method=='POST' else None,initial=initial,
        prefix='tbr-books',form_kwargs={'enrollment_id':enrollment.pk})
    error=''
    if request.method=='POST' and formset.is_valid():
        try:
            save_reader_challenge_tbr(enrollment=enrollment,actor=request.user,books=formset.book_values(),
                version=request.POST.get('version',''))
        except ValidationError as exc:
            error='; '.join(exc.messages)
        else:
            messages.success(request,"Personal TBR saved. Your registration confirmation is unchanged.")
            return redirect('personal-tbr-detail',group_slug=group_slug,month_pk=month_pk)
    return render(request,'core/reader_tbr_edit.html',{
        'month':month,'tbr_formset':formset,'tbr_enabled':True,'tbr_feature_enabled':True,
        'books':presentation['books'],'personal_tbr_reader':presentation,'tbr_selected_count':len(presentation['books']),
        'show_legacy_setup':not (tbr and tbr.confirmed_at) or request.method=='POST',
        'reader_tbr_window_open':reader_tbr_window_open(month),'reader_tbr_editable':True,
        'tbr_list_block_reason':reader_tbr_entry_block_reason(tbr),'personal_tbr':tbr,
        'reader_tbr_edit':True,'reader_hardcover_available':_reader_hardcover_is_available(request.user),
        'can_add_tbr_entry':not reader_tbr_entry_block_reason(tbr) and (tbr is None or tbr.books.count()<9),
        'tbr_catalog_url':reverse('personal-tbr-catalog',args=[group_slug,month_pk]),
        'version':request.POST.get('version','') if request.method=='POST' else reader_tbr_version(tbr),
        'error':error,
    })


@login_required
def personal_tbr_entry(request, group_slug, month_pk, operation='add', book_pk=None):
    from .forms import ReaderTbrEntryFormSet
    from .personal_tbr import change_reader_tbr_entry,reader_tbr_entry_block_reason
    if operation not in {'add','edit','replace','remove'}:
        raise Http404("Unknown TBR entry operation.")
    if request.method not in {'GET','POST'}:
        return HttpResponse("Use GET or POST.",status=405)
    month=get_object_or_404(ChallengeMonth.objects.select_related('group'),pk=month_pk,group__slug=group_slug)
    enrollment=MonthEnrollment.objects.select_related('participant__user').filter(month=month,participant__user=request.user).first()
    if enrollment is None:
        return HttpResponseForbidden("Eligible registered Reader participation is required.")
    enrollment.month=month
    if not can_edit_reader_tbr(request.user,enrollment):
        return HttpResponseForbidden("Reader TBR editing is unavailable or the Challenge has started.")
    tbr=PersonalTBR.objects.filter(enrollment=enrollment).first()
    return _tbr_entry_form(request,enrollment,operation,book_pk)


def _tbr_entry_form(request,enrollment,operation,book_pk,*,staff=False):
    from .forms import ReaderTbrEntryFormSet
    from .personal_tbr import change_reader_tbr_entry,change_staff_tbr_entry,reader_tbr_entry_block_reason,staff_tbr_entry_version
    month=enrollment.month;group_slug=month.group.slug;month_pk=month.pk
    tbr=PersonalTBR.objects.filter(enrollment=enrollment).first()
    manage_url=reverse('staff-challenge-tbr',args=[group_slug,month_pk,enrollment.participant_id]) if staff else (reverse('personal-tbr-detail',args=[group_slug,month_pk]) if tbr else month.get_absolute_url())
    book=get_object_or_404(PersonalTBRBook,pk=book_pk,personal_tbr=tbr) if operation!='add' else None
    if operation=='add' and book_pk is not None:
        raise Http404("Choose the Add entry route.")
    blocked=reader_tbr_entry_block_reason(tbr,book) if not staff else ""
    if not blocked and operation=='add' and tbr and tbr.books.count()>=9:
        blocked="A Personal TBR may contain at most nine books."
    if blocked:
        if staff:
            from .personal_tbr import protected_tbr_entry_books
            return render(request,'core/staff_tbr_protected.html',{
                'month':month,'participant':enrollment.participant,'entry':book,'reason':blocked,
                'submissions':protected_tbr_entry_books(request.user,book) if book else [],
                'manage_url':reverse('staff-challenge-tbr',args=[group_slug,month_pk,enrollment.participant_id]),
            },status=403 if request.method=='POST' else 200)
        return HttpResponseForbidden(blocked)
    initial=[]
    if operation=='edit':
        initial=[{
            'title_snapshot':book.effective_display_title,'author_snapshot':book.effective_display_author,
            'page_count_snapshot':book.effective_display_page_count,'cover_url_snapshot':book.cover_url_snapshot,'ORDER':1,
            'existing_selection':signing.dumps({'book':book.pk},salt='staff-tbr-existing'),
            'display_title':book.effective_display_title,'display_cover_url':book.effective_display_cover_url,
            'catalog_cover_locked':bool(book.catalog_book_id),
        }]
    formset=None if operation=='remove' else ReaderTbrEntryFormSet(
        request.POST if request.method=='POST' else None,initial=initial,prefix='tbr-books',
        form_kwargs={'enrollment_id':enrollment.pk})
    error='';impact=None;impact_token=''
    if request.method=='POST' and (formset is None or formset.is_valid()):
        try:
            books=formset.book_values() if formset else []
            if operation!='remove' and len(books)!=1:
                raise ValidationError("Enter exactly one book for this entry.")
            service=change_staff_tbr_entry if staff else change_reader_tbr_entry
            arguments=dict(enrollment=enrollment,actor=request.user,operation=operation,
                book_id=book_pk,values=books[0] if books else None,version=request.POST.get('version',''))
            if staff:
                from .staff_tbr_entries import preview
                arguments['note']=request.POST.get('note','')
                if request.POST.get('impact_token'):
                    service(**arguments,impact_token=request.POST['impact_token'])
                else:
                    impact,impact_token,consequential=preview(**arguments)
                    if not consequential:
                        service(**arguments);impact=None
            else:service(**arguments)
        except ValidationError as exc:
            error='; '.join(exc.messages)
        else:
            if impact is None:
                messages.success(request,"TBR entry saved.")
                return redirect(manage_url)
    return render(request,'core/reader_tbr_entry.html',{
        'month':month,'entry':book,'staff_tbr':staff,'impact':impact,'impact_token':impact_token,'note':request.POST.get('note',''),
        'reader_tbr_window_open':reader_tbr_window_open(month),'reader_tbr_editable':not staff,'operation':operation,'error':error,'tbr_formset':formset,
        'tbr_enabled':True,'tbr_feature_enabled':False,'reader_tbr_edit':True,'single_entry':True,
        'entry_edit_only':operation=='edit',
        'reader_hardcover_available':_reader_hardcover_is_available(request.user) or (staff and HardcoverConnection.objects.filter(group=month.group,is_valid=True).exists()),
        'tbr_catalog_url':reverse('staff-challenge-tbr-catalog',args=[group_slug,month_pk,enrollment.participant_id]) if staff else reverse('personal-tbr-catalog',args=[group_slug,month_pk]),
        'cancel_url':manage_url,
        'version':request.POST.get('version','') if request.method=='POST' else (staff_tbr_entry_version(enrollment,tbr,request.user) if staff else reader_tbr_version(tbr)),
    })


@login_required
def botm_book_create(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    if not can_run_challenge_wide_operations(request.user, month):
        return HttpResponseForbidden("Only a current Host or Platform Owner may add Book of the Month titles.")
    if reject_locked_month(request, month, "add a Book of the Month title"):
        return redirect("botm-list", group_slug=group_slug, month_pk=month.pk)
    form = BotmBookForm(request.POST or None, month=month)
    if request.method == "POST" and form.is_valid():
        try:
            book = add_botm_book(month=month, actor=request.user, values=form.service_values())
        except ValidationError as exc:
            _add_validation_error(form, exc)
        else:
            messages.success(request, f"{book.title_snapshot} was added to Book of the Month.")
            return redirect("botm-list", group_slug=group_slug, month_pk=month.pk)
    hardcover_available = HardcoverConnection.objects.filter(group=month.group, is_valid=True).exists()
    return render(request, "core/botm_book_form.html", {
        "month": month, "form": form, "title": "Add BOTM Book", "hardcover_available": hardcover_available,
    })


@login_required
def botm_catalog(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    if not can_run_challenge_wide_operations(request.user, month):
        return JsonResponse({"ok": False, "message": "BOTM configuration authority is required."}, status=403)
    if not month_is_configurable(month):
        return JsonResponse({"ok": False, "message": "This Challenge is read-only."}, status=409)
    if request.method != "POST":
        return JsonResponse({"ok": False, "message": "A POST request is required."}, status=405)
    connection = HardcoverConnection.objects.filter(group=month.group, is_valid=True).first()
    if not connection:
        return JsonResponse({"ok": False, "message": "Hardcover catalog search is not connected for this Group. Use manual entry."}, status=503)
    try:
        token = decrypt_token(connection.encrypted_token)
        action = request.POST.get("action")
        if action == "smart":
            return JsonResponse({"ok": True, **_smart_catalog_lookup(token, request.POST.get("input", ""))})
        if action == "search":
            results, cached = search_books(token, request.POST.get("query", ""))
            return JsonResponse({"ok": True, "results": results, "cached": cached})
        if action == "link":
            result, cached = lookup_hardcover_url(token, request.POST.get("url", ""))
            return JsonResponse({"ok": True, "result": result, "cached": cached})
        if action == "editions":
            return JsonResponse({"ok": True, "editions": list_book_editions(token, request.POST.get("book_id", ""))})
        if action == "edition":
            selected, cached = lookup_edition(token, request.POST.get("edition_id", ""))
            scoring, method = resolve_scoring_edition(token, selected)
            if not scoring:
                return JsonResponse({"ok": True, "manual_required": True, "message": "Hardcover does not have a usable page count for this edition. Continue with manual entry."})
            selected_record = CatalogEdition.objects.get(provider="hardcover", provider_edition_id=selected["edition_id"])
            scoring_record = CatalogEdition.objects.get(provider="hardcover", provider_edition_id=scoring["edition_id"])
            selected["pages"] = scoring["pages"]
            selected["catalog_selection"] = signing.dumps(
                {"selected": selected_record.pk, "scoring": scoring_record.pk, "method": method},
                salt="northbound.catalog-selection",
            )
            selected["scoring_format"] = scoring["format"]
            selected["verification_label"] = "Hardcover edition"
            return JsonResponse({"ok": True, "result": selected, "cached": cached})
        return JsonResponse({"ok": False, "message": "Unknown catalog action."}, status=400)
    except (HardcoverConnectionError, HardcoverLinkError, TokenDecryptionError, TypeError, ValueError) as exc:
        return JsonResponse({"ok": False, "message": str(exc)}, status=400)


@login_required
def botm_book_edit(request, group_slug, month_pk, pk):
    book = get_object_or_404(BotmBook.objects.select_related("month__group", "catalog_book"), pk=pk, month_id=month_pk, month__group__slug=group_slug)
    if not can_run_challenge_wide_operations(request.user, book.month):
        return HttpResponseForbidden("Only a current Host or Platform Owner may edit Book of the Month titles.")
    if reject_locked_month(request, book.month, "edit a Book of the Month title"):
        return redirect("botm-list", group_slug=group_slug, month_pk=month_pk)
    form = BotmBookForm(request.POST or None, instance=book, month=book.month)
    if request.method == "POST" and form.is_valid():
        try:
            update_botm_book(month=book.month, book=book, actor=request.user, values=form.service_values())
        except ValidationError as exc:
            _add_validation_error(form, exc)
        else:
            messages.success(request, "Book of the Month title updated.")
            return redirect("botm-list", group_slug=group_slug, month_pk=month_pk)
    return render(request, "core/botm_book_form.html", {"month": book.month, "book": book, "form": form, "title": "Edit BOTM Book", "hardcover_available": False})


@login_required
def botm_book_retire(request, group_slug, month_pk, pk):
    book = get_object_or_404(BotmBook.objects.select_related("month__group"), pk=pk, month_id=month_pk, month__group__slug=group_slug)
    if not can_run_challenge_wide_operations(request.user, book.month):
        return HttpResponseForbidden("Only a current Host or Platform Owner may retire Book of the Month titles.")
    if reject_locked_month(request, book.month, "retire a Book of the Month title"):
        return redirect("botm-list", group_slug=group_slug, month_pk=month_pk)
    if request.method == "POST":
        try:
            retire_botm_book(month=book.month, book=book, actor=request.user)
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
        else:
            messages.success(request, f"{book.title_snapshot} was retired.")
        return redirect("botm-list", group_slug=group_slug, month_pk=month_pk)
    return render(request, "core/confirm_remove.html", {"eyebrow": "Book of the Month", "title": f"Retire {book.title_snapshot}?", "description": "The configured snapshots will be preserved and its position will become available.", "cancel_url": reverse("botm-list", args=[group_slug, month_pk]), "action_label": "Retire", "hide_reason": True})


@login_required
def botm_book_reactivate(request, group_slug, month_pk, pk):
    book = get_object_or_404(BotmBook.objects.select_related("month__group"), pk=pk, month_id=month_pk, month__group__slug=group_slug)
    if not can_run_challenge_wide_operations(request.user, book.month):
        return HttpResponseForbidden("Only a current Host or Platform Owner may reactivate Book of the Month titles.")
    if reject_locked_month(request, book.month, "reactivate a Book of the Month title"):
        return redirect("botm-list", group_slug=group_slug, month_pk=month_pk)
    form = BotmReactivateForm(request.POST or None, initial={"position": book.position})
    if request.method == "POST" and form.is_valid():
        try:
            reactivate_botm_book(month=book.month, book=book, actor=request.user, position=form.cleaned_data["position"])
        except ValidationError as exc:
            _add_validation_error(form, exc)
        else:
            messages.success(request, f"{book.title_snapshot} was reactivated.")
            return redirect("botm-list", group_slug=group_slug, month_pk=month_pk)
    return render(request, "core/botm_reactivate.html", {"month": book.month, "book": book, "form": form})


@login_required
def botm_book_delete(request, group_slug, month_pk, pk):
    book = get_object_or_404(BotmBook.objects.select_related("month__group"), pk=pk, month_id=month_pk, month__group__slug=group_slug)
    if not can_run_challenge_wide_operations(request.user, book.month):
        return HttpResponseForbidden("Only a current Host or Platform Owner may delete unused Book of the Month titles.")
    if reject_locked_month(request, book.month, "delete a Book of the Month title"):
        return redirect("botm-list", group_slug=group_slug, month_pk=month_pk)
    if request.method == "POST":
        try:
            delete_unused_botm_book(month=book.month, book=book, actor=request.user)
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
        else:
            messages.success(request, f"{book.title_snapshot} was deleted.")
        return redirect("botm-list", group_slug=group_slug, month_pk=month_pk)
    return render(request, "core/confirm_remove.html", {"eyebrow": "Book of the Month", "title": f"Delete {book.title_snapshot}?", "description": "This removes only this unused BOTM configuration. It does not delete its catalog book or edition.", "cancel_url": reverse("botm-list", args=[group_slug, month_pk]), "action_label": "Delete", "hide_reason": True})


@login_required
def botm_match_list(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    if not can_operate_challenge(request.user, month):
        return HttpResponseForbidden("Only a current Host or Platform Owner may view BOTM match history.")
    matches = month.botm_matches.select_related(
        "botm_book", "participant", "submission", "reviewer"
    ).order_by("status", "botm_book__position", public_name_order('participant__user'), "pk")
    submissions = scope_reviewable_submissions(request.user, month, month.submissions.all())
    matches = matches.filter(submission__in=submissions)
    host_teams = restricted_host_team_ids(request.user, month)
    completion_awards = list(BotmCompletionAward.objects.filter(month=month).select_related(
        "participant"
    ).filter(
        **({"participant_id__in": submissions.values("participant_id")} if host_teams is not None else {})
    ).prefetch_related("configured_books").order_by(public_name_order('participant__user'), "-qualified_at", "pk"))
    for award in completion_awards:
        frozen_book_ids = [snapshot.botm_book_id for snapshot in award.configured_books.all()]
        award.current_completed_count = BotmMatch.objects.filter(
            month=month,
            participant=award.participant,
            botm_book_id__in=frozen_book_ids,
            status=BotmMatch.Status.CONFIRMED,
            is_qualifying=True,
        ).count()
    return render(request, "core/botm_match_list.html", {
        "month": month, "matches": matches, "completion_awards": completion_awards,
        "can_synchronize": host_teams is None and not challenge_history_locked(month),
    })


@login_required
@_atomic_challenge_edit
def botm_match_synchronize(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    if request.method == "POST":
        month = _lock_challenge_for_edit(month)
    if not can_run_challenge_wide_operations(request.user, month):
        return HttpResponseForbidden("Only a current Host or Platform Owner may synchronize BOTM matches.")
    if request.method != "POST":
        return HttpResponseForbidden("A POST request is required.")
    if challenge_history_locked(month):
        return HttpResponseForbidden("Completed and Archived Challenges are read-only.")
    try:
        synchronize_challenge(month)
    except ValidationError as exc:
        return HttpResponseForbidden("; ".join(exc.messages))
    messages.success(request, "BOTM match history synchronized.")
    return redirect("botm-match-list", group_slug=group_slug, month_pk=month_pk)


@login_required
def botm_match_review(request, group_slug, month_pk, pk, decision):
    match = get_object_or_404(
        BotmMatch.objects.select_related("month__group", "botm_book", "submission", "participant"),
        pk=pk,
        month_id=month_pk,
        month__group__slug=group_slug,
    )
    if not can_review_submission(request.user, match.submission):
        return HttpResponseForbidden("Current submission review scope is required for this BOTM match.")
    if request.method != "POST":
        return HttpResponseForbidden("A POST request is required.")
    status = {
        "confirm": BotmMatch.Status.CONFIRMED,
        "reject": BotmMatch.Status.REJECTED,
    }.get(decision)
    if status is None:
        raise Http404("Unknown BOTM match decision.")
    try:
        adjudicate_match(match=match, actor=request.user, decision=status)
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    else:
        messages.success(request, f"BOTM match {decision}ed.")
    if request.POST.get('workspace_return')=='1':
        return redirect(_workspace_url(request,match.submission,'qualifications'))
    if not can_operate_challenge(request.user, match.month):
        return redirect(_workspace_url(request,match.submission,'qualifications'))
    return redirect("botm-match-list", group_slug=group_slug, month_pk=month_pk)


@login_required
def personal_tbr_match_list(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    if not challenge_review_scope(request.user, month):
        return HttpResponseForbidden("A current Challenge review staffing assignment is required.")
    visible_submissions = scope_reviewable_submissions(request.user, month, month.submissions.all())
    matches = month.personal_tbr_matches.filter(submission__in=visible_submissions).select_related(
        "personal_tbr_book", "participant", "submission", "reviewer",
    ).order_by("status", public_name_order('participant__user'), "personal_tbr_book__position", "pk")
    return render(request, "core/personal_tbr_match_list.html", {"month": month, "matches": matches})


@login_required
def personal_tbr_match_synchronize(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    from .permissions import can_reconcile_personal_tbr
    if not can_reconcile_personal_tbr(request.user, month):
        return HttpResponseForbidden("A Host, Group Owner or Platform Owner is required for reconciliation.")
    if request.method != "POST":
        return HttpResponseForbidden("A POST request is required.")
    return HttpResponse(
        "Immediate synchronization is disabled. Use the administrative reconcile_personal_tbr command "
        "to preview and explicitly confirm this Challenge's missing-match repair.", status=409,
    )


@login_required
def personal_tbr_match_review(request, group_slug, month_pk, pk, decision):
    match = get_object_or_404(
        PersonalTBRMatch.objects.select_related("month__group", "personal_tbr_book", "submission", "participant"),
        pk=pk, month_id=month_pk, month__group__slug=group_slug,
    )
    if not can_review_submission(request.user, match.submission):
        return HttpResponseForbidden("You do not have review authority for this Personal TBR match.")
    if request.method != "POST":
        return HttpResponseForbidden("A POST request is required.")
    status = {
        "confirm": PersonalTBRMatch.Status.CONFIRMED,
        "reject": PersonalTBRMatch.Status.REJECTED,
    }.get(decision)
    if status is None:
        raise Http404("Unknown Personal TBR match decision.")
    try:
        adjudicate_personal_tbr_match(match=match, actor=request.user, decision=status)
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    else:
        messages.success(request, f"Personal TBR match {decision}ed.")
    if request.POST.get('workspace_return')=='1':
        return redirect(_workspace_url(request,match.submission,'qualifications'))
    return redirect("personal-tbr-match-list", group_slug=group_slug, month_pk=month_pk)


def _games_view_context(request, month):
    membership = membership_for(request.user, month.group)
    if not request.user.is_superuser and not membership:
        return None
    if not can_view_challenge(request.user, month):
        raise Http404("Challenge not found.")
    can_manage = can_operate_challenge(request.user, month)
    if not month.games_enabled and not can_manage:
        return None
    return {"membership": membership, "can_manage": can_manage}


@login_required
def game_list(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    access = _games_view_context(request, month)
    if access is None:
        return HttpResponseForbidden("Games are not available for this Challenge.")
    from .game_visibility import visible_games
    games = visible_games(month=month,actor=request.user).annotate(application_count=Count("reward_applications"))
    return render(request, "core/game_list.html", {
        "month": month,
        "active_games": games.filter(is_active=True),
        "retired_games": games.filter(is_active=False),
        "can_change": access["can_manage"] and month_is_configurable(month),
        **access,
    })


@login_required
def game_create(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    if not can_operate_challenge(request.user, month):
        return HttpResponseForbidden("Only a current Host or Platform Owner may add Games.")
    if reject_locked_month(request, month, "add a Game"):
        return redirect("game-list", group_slug=group_slug, month_pk=month.pk)
    with timezone.override(ZoneInfo(month.group.timezone)):
        form = GameForm(request.POST or None, month=month)
        if request.method == "POST" and form.is_valid():
            game = form.save(commit=False)
            game.month = month
            game.full_clean()
            game.save()
            AuditEvent.objects.create(
                actor=request.user, group=month.group, action="game.created",
                object_type="Game", object_id=str(game.pk), summary=f"Created Game {game.name} for {month.name}.",
            )
            messages.success(request, f"{game.name} was added.")
            return redirect("game-detail", group_slug=group_slug, month_pk=month.pk, pk=game.pk)
        return render(request, "core/game_form.html", {"month": month, "form": form, "title": "Add Game"})


@login_required
def game_detail(request, group_slug, month_pk, pk):
    game = get_object_or_404(Game.objects.select_related("month__group"), pk=pk, month_id=month_pk, month__group__slug=group_slug)
    access = _games_view_context(request, game.month)
    if access is None:
        return HttpResponseForbidden("Games are not available for this Challenge.")
    from .game_visibility import visible_games
    if not visible_games(month=game.month,actor=request.user).filter(pk=game.pk).exists():
        raise Http404("Game not found.")
    applications = []
    if access["can_manage"]:
        from .game_rewards import visible_game_reward_applications
        applications = visible_game_reward_applications(request.user, game).select_related("applied_by", "voided_by").prefetch_related(
            "recipients__participant"
        ).order_by("-applied_at", "-pk")
    from .permissions import staff_correction_window
    return render(request, "core/game_detail.html", {
        "month": game.month,
        "game": game,
        "applications": applications,
        "visible_application_count": len(applications),
        "can_void_rewards": access["can_manage"] and staff_correction_window(request.user,game.month),
        "can_change": access["can_manage"] and month_is_configurable(game.month),
        "apply_unavailable_reason": (
            game_reward_application_unavailable_reason(game) if access["can_manage"] else ""
        ),
        **access,
    })


def _add_validation_error(form, exc):
    for message in exc.messages:
        form.add_error(None, message)


@login_required
def game_reward_apply(request, group_slug, month_pk, pk):
    game = get_object_or_404(
        Game.objects.select_related("month__group"),
        pk=pk,
        month_id=month_pk,
        month__group__slug=group_slug,
    )
    if not can_operate_challenge(request.user, game.month):
        return HttpResponseForbidden("Only a current Host or Platform Owner may apply Game rewards.")
    unavailable_reason = game_reward_application_unavailable_reason(game)
    initial = {"idempotency_key": uuid4()}
    form = GameRewardApplyForm(
        request.POST or None,
        game=game,
        host_teams=restricted_host_team_ids(request.user, game.month),
        final_apply=request.method == "POST" and request.POST.get("step") == "apply",
        initial=initial,
    )
    if request.method == "POST" and form.is_valid():
        payload = {
            "game": game,
            "actor": request.user,
            "target_type": form.cleaned_data["target_type"],
            "target_participant": form.cleaned_data.get("target_participant"),
            "target_team": form.cleaned_data.get("target_team"),
        }
        if request.POST.get("step") == "apply":
            try:
                application, _ = apply_game_reward(
                    **payload,
                    amount=form.cleaned_data["amount"],
                    reason=form.cleaned_data["reason"],
                    idempotency_key=form.cleaned_data["idempotency_key"],
                )
            except ValidationError as exc:
                _add_validation_error(form, exc)
            else:
                messages.success(
                    request,
                    f"Applied {application.amount} reward pages to {application.target_label}.",
                )
                return redirect(
                    "game-detail", group_slug=group_slug, month_pk=month_pk, pk=game.pk
                )
        else:
            try:
                recipients, target_label = preview_game_reward(**payload)
            except ValidationError as exc:
                _add_validation_error(form, exc)
            else:
                return render(request, "core/game_reward_confirm.html", {
                    "month": game.month,
                    "game": game,
                    "form": form,
                    "recipients": recipients,
                    "target_label": target_label,
                    "target_type_label": dict(form.fields["target_type"].choices)[form.cleaned_data["target_type"]],
                })
    return render(request, "core/game_reward_form.html", {
        "month": game.month,
        "game": game,
        "form": form,
        "unavailable_reason": unavailable_reason,
    })


@login_required
def game_reward_void(request,group_slug,month_pk,pk,application_pk):
    from .game_reward_change_views import award_change
    return award_change(request,group_slug,month_pk,pk,application_pk,'void')


@login_required
def game_edit(request, group_slug, month_pk, pk):
    game = get_object_or_404(Game.objects.select_related("month__group"), pk=pk, month_id=month_pk, month__group__slug=group_slug)
    if not can_operate_challenge(request.user, game.month):
        return HttpResponseForbidden("Only a current Host or Platform Owner may edit Games.")
    if reject_locked_month(request, game.month, "edit a Game"):
        return redirect("game-detail", group_slug=group_slug, month_pk=month_pk, pk=game.pk)
    with timezone.override(ZoneInfo(game.month.group.timezone)):
        form = GameForm(request.POST or None, instance=game, month=game.month)
        if request.method == "POST" and form.is_valid():
            changed_fields = list(form.changed_data)
            game = form.save(commit=False)
            game.full_clean()
            game.save()
            if changed_fields:
                AuditEvent.objects.create(
                    actor=request.user, group=game.month.group, action="game.updated",
                    object_type="Game", object_id=str(game.pk),
                    summary=f"Updated Game {game.name}; changed: {', '.join(changed_fields)}.",
                )
            messages.success(request, f"{game.name} was updated.")
            return redirect("game-detail", group_slug=group_slug, month_pk=month_pk, pk=game.pk)
        return render(request, "core/game_form.html", {"month": game.month, "game": game, "form": form, "title": f"Edit {game.name}"})


@login_required
def game_active_toggle(request, group_slug, month_pk, pk):
    game = get_object_or_404(Game.objects.select_related("month__group"), pk=pk, month_id=month_pk, month__group__slug=group_slug)
    if not can_operate_challenge(request.user, game.month):
        return HttpResponseForbidden("Only a current Host or Platform Owner may change Game status.")
    if reject_locked_month(request, game.month, "change a Game's status"):
        return redirect("game-detail", group_slug=group_slug, month_pk=month_pk, pk=game.pk)
    action = "reactivated" if not game.is_active else "retired"
    if request.method == "POST":
        game.is_active = not game.is_active
        game.save(update_fields=["is_active", "updated_at"])
        AuditEvent.objects.create(
            actor=request.user, group=game.month.group, action=f"game.{action}",
            object_type="Game", object_id=str(game.pk), summary=f"{action.title()} Game {game.name}.",
        )
        messages.success(request, f"{game.name} was {action}.")
        return redirect("game-detail", group_slug=group_slug, month_pk=month_pk, pk=game.pk)
    return render(request, "core/confirm_remove.html", {
        "eyebrow": "Game Status", "title": f"{action.title()} {game.name}?",
        "description": (
            "Reactivation allows future reward application without changing historical rewards."
            if action == "reactivated" else
            "Retirement prevents future reward application but preserves all rewards, recipients, provenance, and scores."
        ),
        "cancel_url": reverse("game-detail", kwargs={"group_slug": group_slug, "month_pk": month_pk, "pk": game.pk}),
        "action_label": action.title(), "hide_reason": True,
    })


@login_required
def game_delete(request, group_slug, month_pk, pk):
    game = get_object_or_404(Game.objects.select_related("month__group"), pk=pk, month_id=month_pk, month__group__slug=group_slug)
    if not can_operate_challenge(request.user, game.month):
        return HttpResponseForbidden("Only a current Host or Platform Owner may delete unused Games.")
    if reject_locked_month(request, game.month, "delete a Game"):
        return redirect("game-detail", group_slug=group_slug, month_pk=month_pk, pk=game.pk)
    if game.reward_applications.exists():
        messages.error(request, "Games with reward history cannot be deleted. Retire this Game instead.")
        return redirect("game-detail", group_slug=group_slug, month_pk=month_pk, pk=game.pk)
    if request.method == "POST":
        month = game.month
        game_name = game.name
        try:
            game.delete()
        except ProtectedError:
            messages.error(request, "This Game now has reward history and cannot be deleted.")
            return redirect("game-detail", group_slug=group_slug, month_pk=month_pk, pk=pk)
        AuditEvent.objects.create(
            actor=request.user, group=month.group, action="game.deleted",
            object_type="Game", object_id=str(pk), summary=f"Deleted unused Game {game_name} from {month.name}.",
        )
        messages.success(request, f"Unused Game {game_name} was deleted.")
        return redirect("game-list", group_slug=group_slug, month_pk=month.pk)
    return render(request, "core/confirm_remove.html", {
        "eyebrow": "Unused Game", "title": f"Delete {game.name}?",
        "description": "This permanently deletes the unused Game. Games with reward history cannot be deleted.",
        "cancel_url": reverse("game-detail", kwargs={"group_slug": group_slug, "month_pk": month_pk, "pk": game.pk}),
        "action_label": "Confirm Delete", "hide_reason": True,
    })


@login_required
def review_queue(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth, pk=month_pk, group__slug=group_slug)
    review_scope = challenge_review_scope(request.user, month)
    member = membership_for(request.user, month.group)
    immersive_oversight = bool(request.user.is_active and member and member.role == Membership.Role.OWNER)
    if not review_scope and not immersive_oversight:
        return HttpResponseForbidden("Challenge review authority is required.")
    if month.status not in REVIEWABLE_MONTH_STATUSES and not staff_correction_window(request.user,month):
        messages.error(request, f"{month.get_status_display()} Challenges cannot be reviewed.")
        return redirect(month)
    submissions = scope_reviewable_submissions(
        request.user,
        month,
        month.submissions.filter(
            Q(status=BookSubmission.Status.PENDING) | Q(theme_claims__status=ThemeClaim.Status.PENDING) | Q(pk__in=pending_prompt_submissions(month,actor=request.user)),
            is_removed=False,
        ),
    ).select_related(
        "participant", "catalog_book", "catalog_edition"
    ).prefetch_related("theme_claims__theme").distinct()
    if month.status not in REVIEWABLE_MONTH_STATUSES:
        submissions = submissions.filter(status='approved') if staff_correction_window(request.user,month) else submissions.none()
    _annotate_submission_edit(request.user, submissions)
    from .submission_review_matching import matching_cards
    for submission in submissions:
        submission.review_matching = matching_cards(submission)
        submission.review_prompt_claims = submission.prompt_claims.filter(is_current=True,state="reserved",category__enabled=True) if pending_prompt_submissions(month,actor=request.user).filter(submission_id=submission.pk).exists() else []
    scope_name, team_ids = review_scope or ('challenge', frozenset())
    scope_label = "Entire Challenge" if scope_name == "challenge" else ", ".join(month.teams.filter(pk__in=team_ids).values_list("name", flat=True))
    from .immersive import review_queue_requests
    from .prompt_progress import categories as progress_categories,reporting_scope as progress_scope
    prompt_report_available=progress_categories(month).exists() and progress_scope(request.user,month) is not None
    from .photo_review import pending_review_photos
    photo_submissions = pending_review_photos(request.user,month).select_related('participant__user','month','accepted_team_assignment__team','prompt_claim__prompt')
    from .review_queue_presentation import grouped_queue
    immersive_requests=review_queue_requests(actor=request.user,month=month)
    from .reader_corrections import pending_for
    presentation=grouped_queue(month,submissions,immersive_requests,photo_submissions,pending_for(request.user,month))
    return render(request, "core/review_queue.html", {**presentation,"month": month, "photo_submissions": photo_submissions, "can_view_staff_activity": can_view_staff_activity(request.user, month), "submissions": submissions, "review_scope_label": scope_label,
        "immersive_requests": immersive_requests,
        "prompt_report_available": prompt_report_available, "can_review_books": bool(review_scope) and (month.status in REVIEWABLE_MONTH_STATUSES or staff_correction_window(request.user,month))})


def _workspace_render(request,template,context,section):
    from .submission_workspace import render_workspace
    return render_workspace(request,template,context,section)


def _workspace_url(request,submission,section='overview'):
    from .submission_workspace import section_url
    return section_url(request,submission,section)


def _annotate_submission_edit(user, submissions):
    from .permissions import can_edit_submission
    from .immersive_ui import _readable
    from .submission_activity import activity_scope
    from .recovery_scoring import ordinary_restore_preserves_attribution
    scopes = {}
    for submission in submissions:
        if submission.month_id not in scopes:
            scopes[submission.month_id] = activity_scope(user, submission.month, include_own_voided=True)
        submission.can_view_activity = any(scope.filter(pk=submission.pk).exists() for scope in scopes[submission.month_id])
        from .reader_submissions import owns, can_edit_reader
        submission.reader_detail_url = reverse('reader-submission', args=[submission.month.group.slug, submission.month_id, submission.pk]) if owns(user, submission) else ''
        submission.can_reader_edit = can_edit_reader(user, submission)
        submission.can_edit = can_edit_submission(user, submission)
        from .administrative_matching import can_manage_credit
        submission.can_manage_submission = submission.can_edit or can_manage_credit(user, submission)
        submission.can_void = staff_correction_window(user,submission.month,planning=True) and can_void_submission(user, submission)
        submission.can_restore = can_restore_submission(user, submission) and ordinary_restore_preserves_attribution(submission)
        submission.can_purge = bool(user.is_authenticated and user.is_active and user.is_superuser)
        submission.can_view_immersive = _readable(user, submission)


def _submission_edit_destination(user, submission):
    if can_review_submission(user, submission):
        return reverse('submission-review', args=[submission.month.group.slug, submission.month_id, submission.pk])
    return reverse('challenge-participant-detail', args=[submission.month.group.slug, submission.month_id, submission.participant_id])


@login_required
@sensitive_variables('token')
def submission_edit_catalog(request, group_slug, month_pk, pk):
    from .permissions import can_edit_submission
    submission = get_object_or_404(BookSubmission.objects.select_related('month__group', 'participant'),
                                  pk=pk, month_id=month_pk, month__group__slug=group_slug)
    if not can_edit_submission(request.user, submission):
        return HttpResponseForbidden('Submission correction permission is required.')
    if request.method != 'POST':
        return JsonResponse({'ok': False, 'message': 'Use POST.'}, status=405)
    try:
        token = _staff_tbr_search_token(request.user, submission.month.group)
        action = request.POST.get('action')
        if action == 'search':
            results, _ = search_books(token, request.POST.get('query', '')[:300])
            return JsonResponse({'ok': True, 'results': results})
        book_id = request.POST.get('book_id', '')
        if not book_id.isdecimal() or int(book_id) <= 0:
            raise ValidationError('Select a valid Hardcover work.')
        if action == 'editions':
            return JsonResponse({'ok': True, 'editions': list_book_editions(token, book_id)})
        if action == 'edition':
            selected, _ = lookup_edition(token, request.POST.get('edition_id', ''))
            if str(selected['book_id']) != book_id:
                raise ValidationError('The selected edition does not belong to that work.')
            scoring, method = resolve_scoring_edition(token, selected)
            edition = CatalogEdition.objects.get(provider='hardcover', provider_edition_id=selected['edition_id'])
            return JsonResponse({'ok': True, 'edition_pk': edition.pk, 'selected': selected,
                                 'scoring': scoring, 'method': method})
        raise ValidationError('Unknown search action.')
    except DatabaseError:
        return JsonResponse({'ok': False, 'message': 'The catalog database is busy. Please try again; no submission changes were saved.'}, status=503)
    except (HardcoverConnectionError, ReaderHardcoverUnavailable, TokenDecryptionError):
        return JsonResponse({'ok': False, 'message': 'Hardcover is unavailable. Existing values are unchanged.'}, status=503)
    except (ValidationError, ValueError, KeyError, CatalogEdition.DoesNotExist):
        return JsonResponse({'ok': False, 'message': 'Select a valid work and an edition belonging to it.'}, status=400)


@login_required
@sensitive_variables('token')
def submission_edit(request, group_slug, month_pk, pk, workflow='advanced'):
    from .forms import SubmissionCorrectionForm, FocusedSubmissionCorrectionForm
    from .submission_management import operation_label, preview_effects, preview_editions
    from .permissions import can_edit_submission
    from .submission_corrections import correction_version, correct_submission, preview_correction, apply_previewed_correction
    submission = get_object_or_404(BookSubmission.objects.select_related(
        'month__group', 'participant__user', 'catalog_book', 'catalog_edition'),
        pk=pk, month_id=month_pk, month__group__slug=group_slug)
    if not can_edit_submission(request.user, submission):
        return HttpResponseForbidden('You no longer have permission to edit this submission, or the Challenge is read-only.')
    if request.method not in {'GET', 'POST'}:
        return HttpResponse('Use GET or POST.', status=405)
    destination = _workspace_url(request,submission,'edit')
    initial = {'version': correction_version(submission, request.user)} if request.method == 'GET' else None
    # Retain a separate display object: ModelForm validation mutates its instance.
    from copy import copy
    focused = workflow in {'book', 'pages'}
    form_class = FocusedSubmissionCorrectionForm if focused else SubmissionCorrectionForm
    if workflow == 'editor':
        from .book_workspace import WorkspaceCorrectionForm
        form = WorkspaceCorrectionForm(request.POST if request.method == 'POST' else None,
            submission=copy(submission), actor=request.user, initial=initial)
    else:
        form = form_class(request.POST if request.method == 'POST' else None,
            instance=copy(submission), month=submission.month, initial=initial,
            **({'workflow': workflow} if focused else {}))
    reload_required = False
    preview = None
    operation = {'book': 'Fix Book Information', 'pages': 'Fix Pages / Themes'}.get(workflow, 'Advanced Corrections')
    if request.method == 'POST' and form.is_valid():
        try:
            changes = form.correction_changes()
            operation = operation_label(changes, workflow)
            token = None
            if 'catalog_edition_id' in changes:
                token = _staff_tbr_search_token(request.user, submission.month.group)
            needs_preview = (focused or (workflow == 'editor' and submission.status == 'approved')
                             or bool(changes.get('prompt_decisions'))
                             or (bool({'bingo_prompt_id','scavenger_prompt_id'} & changes.keys()) and submission.prompt_claims.filter(is_current=True).exclude(earning_evidence={}).exists())
                             or 'catalog_edition_id' in changes
                             or (submission.status == 'approved' and 'page_count' in changes))
            from .submission_corrections import score_neutral_changes
            if score_neutral_changes(submission,changes) is not None:
                needs_preview=False
            if form.cleaned_data.get('preview_token'):
                corrected = apply_previewed_correction(submission=submission, actor=request.user, changes=changes,
                    version=form.cleaned_data['version'], preview_token=form.cleaned_data['preview_token'],
                    confirm_approved=form.cleaned_data['confirm_approved'], confirm_work=form.cleaned_data.get('confirm_work', False),
                    hardcover_token=token)
            elif needs_preview:
                preview = preview_correction(submission=submission, actor=request.user, changes=changes,
                    version=form.cleaned_data['version'], hardcover_token=token)
                form.data = form.data.copy()
                form.data['preview_token'] = preview['token']
                form.data['confirm_approved'] = '1'
            else:
                corrected = correct_submission(submission=submission, actor=request.user, changes=changes,
                    version=form.cleaned_data['version'], hardcover_token=token)
        except PermissionDenied:
            return HttpResponseForbidden('Your correction permission changed. Nothing was saved. Reload before trying again.')
        except DatabaseError:
            form.add_error(None, 'Another update prevented saving. Nothing was saved. Reload the submission and try again.')
            reload_required = True
        except (HardcoverConnectionError, ReaderHardcoverUnavailable, TokenDecryptionError):
            form.add_error('edition' if 'edition' in form.fields else None, 'Hardcover could not verify that edition. Check the connection and select the edition again, or keep the current edition.')
        except ValidationError as exc:
            text = '; '.join(exc.messages)
            if any(word in text.lower() for word in ('provenance', 'modifier source', 'frozen', 'durable', 'concurrent personal tbr match', 'concurrent botm match')):
                form.add_error(None, 'Corrections could not be saved safely. Nothing was changed. Ask a Host to review the bonus history.')
            elif 'changed' in text.lower() or 'expired' in text.lower() or 'removed' in text.lower():
                reload_required = True
                form.add_error(None, 'The submission or its scoring evidence changed. Reload before editing again; your corrections were not saved.')
            elif hasattr(exc, 'message_dict'):
                for field, errors in exc.message_dict.items():
                    target = 'submitted_pages' if field == 'approved_pages' else field
                    form.add_error(target if target in form.fields else None, errors)
            elif 'page count' in text.lower() or 'page override' in text.lower():
                form.add_error('submitted_pages' if 'submitted_pages' in form.fields else None, text)
            elif 'no changes to save' in text.lower():
                form.add_error(None, text)
            elif 'confirm' in text.lower() or 'preview' in text.lower() or 'associate only' in text.lower():
                form.add_error(None, text)
            elif 'edition' in text.lower():
                form.add_error('edition' if 'edition' in form.fields else None, text)
            elif 'theme' in text.lower():
                form.add_error('themes' if 'themes' in form.fields else None, text)
            else:
                form.add_error(None, 'Corrections could not be saved. No changes were made. Review the fields or ask a Host for help.')
        else:
            if preview is None:
                messages.success(request, 'Submission corrections saved. Scores and applicable bonuses are up to date.'
                    if corrected.status == 'approved' else 'Submission corrections saved. The submission is pending review.')
                return redirect(_workspace_url(request,corrected,'edit'))
    if request.method == 'POST' and 'version' in form.errors:
        form.errors.pop('version')
        form.add_error(None, 'The edit session is unavailable. Reload the submission before editing again.')
        reload_required = True
    if workflow == 'editor':
        # Keep confirmation controls tied to the currently rendered preview.
        if form.is_bound and preview is None:
            form.data = form.data.copy()
            form.data['preview_token'] = ''
        association_changed = bool(form['edition'].value() and str(form['edition'].value()) != str(submission.catalog_edition_id))
        form.fields['themes'].widget.preserve_checked = True
        responses = [(field.name.removeprefix('theme_response_'), field) for field in form.visible_fields()
                     if field.name.startswith('theme_response_') and not field.field.disabled]
        errors = set(form.errors)
        return _workspace_render(request, 'core/submission_editor.html', {
            'submission': submission, 'month': submission.month, 'form': form, 'preview': preview,
            'operation': operation, 'preview_effects': preview_effects(preview) if preview else [],
            'preview_editions': preview_editions(preview) if preview else [],
            'cancel_url': _workspace_url(request,submission),
            'edit_url': _workspace_url(request,submission,'edit'), 'reload_required': reload_required,
            'association_changed': association_changed,
            'book_open': request.method == 'GET' or association_changed or bool(errors & {'title', 'author', 'edition', 'association_mode'}),
            'pages_open': request.method == 'GET' or bool(errors & {'submitted_pages', 'completed_on', 'manual_page_override'}),
            'themes_open': bool(errors & {'themes', 'confirm_theme_removal'}) or any(key.startswith('theme_response_') for key in errors),
            'theme_responses': responses, 'original_themes': sorted(form.original_theme_ids),
        }, 'edit')
    return _workspace_render(request, 'core/submission_edit.html', {
        'submission': submission, 'month': submission.month, 'form': form, 'preview': preview,
        'operation': operation, 'workflow': workflow, 'show_association': workflow != 'pages',
        'preview_effects': preview_effects(preview) if preview else [],
        'preview_editions': preview_editions(preview) if preview else [],
        'cancel_url': destination, 'reload_required': reload_required,
        'edit_url': request.get_full_path(),
        'cover_url': submission.catalog_book.cover_url if submission.catalog_book_id else '',
        'post_url': request.get_full_path(),
    }, 'edit')


@login_required
def submission_manage(request, group_slug, month_pk, pk):
    from .permissions import can_edit_submission
    submission = get_object_or_404(BookSubmission.objects.select_related('month__group', 'participant'),
        pk=pk, month_id=month_pk, month__group__slug=group_slug)
    editable = can_edit_submission(request.user, submission)
    from .administrative_matching import can_manage_credit
    administrative_credit = can_manage_credit(request.user, submission)
    if not editable and not administrative_credit and not (request.user.is_active and request.user.is_superuser):
        return HttpResponseForbidden('Submission correction permission is required.')
    if request.method != 'GET':
        return HttpResponse('Use GET.', status=405)
    from .submission_review_matching import audit_permissions
    default_section='review' if (not submission.is_removed and (any(audit_permissions(request.user,submission)) or editable or (administrative_credit and staff_correction_window(request.user,submission.month)))) else 'overview'
    section=request.GET.get('section',default_section)
    if section not in {'overview','edit','qualifications','review','history'}:
        return HttpResponse('Choose a submission management section.',status=400)
    if section=='edit' and editable:
        return submission_edit(request,group_slug,month_pk,pk,workflow='editor')
    from .submission_review_matching import audit_permissions
    if section=='review' and (any(audit_permissions(request.user, submission)) or editable or (administrative_credit and staff_correction_window(request.user,submission.month))):
        return submission_review(request,group_slug,month_pk,pk)
    _annotate_submission_edit(request.user,[submission])
    template={'overview':'core/submission_manage.html','qualifications':'core/submission_qualifications.html',
              'history':'core/submission_workspace_history.html'}.get(section,'core/submission_workspace_unavailable.html')
    return _workspace_render(request,template,{'submission':submission,'month':submission.month,
        'section_label':{'edit':'Edit Book','review':'Review & Scoring'}.get(section)},section)


@login_required
def submission_activity(request, group_slug=None, month_pk=None):
    from .submission_activity import activity_cards, activity_events

    month = get_object_or_404(ChallengeMonth, pk=month_pk, group__slug=group_slug) if month_pk is not None else None
    if not can_view_staff_activity(request.user, month):
        raise PermissionDenied
    if request.method != "GET":
        return HttpResponse("Use GET.", status=405)
    staff = BookSubmission.objects.all()
    if month is not None:
        staff = scope_reviewable_submissions(request.user, month, staff.filter(month=month))
    page = Paginator(activity_events(staff, BookSubmission.objects.none()), 25).get_page(request.GET.get("page"))
    return render(request, "core/submission_activity.html", {
        "month": month, "activity_page": page, "cards": activity_cards(page.object_list, staff),
    })


@login_required
def submission_history(request, group_slug, month_pk, pk):
    submission = get_object_or_404(BookSubmission.objects.select_related("month__group", "participant"),
        pk=pk, month_id=month_pk, month__group__slug=group_slug)
    timeline = submission_timeline(request.user, submission, request.GET.get("page"))
    if timeline is None:
        raise PermissionDenied
    if request.method != "GET":
        return HttpResponse("Use GET.", status=405)
    from .submission_workspace import can_enter
    if can_enter(request.user,submission):
        return _workspace_render(request,'core/submission_workspace_history.html',
            {'submission':submission,'month':submission.month,'timeline':timeline},'history')
    return render(request, "core/submission_activity.html", {
        "submission": submission, "month": submission.month, "timeline": timeline,
    })


@login_required
def submission_review(request, group_slug, month_pk, pk):
    submission = get_object_or_404(BookSubmission.objects.select_related(
        "month__group", "participant", "catalog_book", "catalog_edition"
    ), pk=pk, month_id=month_pk, month__group__slug=group_slug)
    from .submission_review_matching import audit_permissions
    from .forms import BookAuditReviewForm, BookAuditThemeForm
    ordinary_audit, immersive_audit = audit_permissions(request.user, submission)
    from .permissions import can_edit_submission
    correction_access = can_edit_submission(request.user, submission)
    if not (ordinary_audit or immersive_audit or correction_access or can_review_submission(request.user, submission)):
        return HttpResponseForbidden("You do not have review authority for this submission.")
    if not (ordinary_audit or immersive_audit) and not staff_correction_window(request.user,submission.month):
        messages.error(request, f"{submission.month.get_status_display()} Challenges cannot be reviewed.")
        return redirect(submission.month)
    if submission.is_removed:
        if request.method == "POST":
            return HttpResponseForbidden("This submission has been voided. Nothing was saved.")
        return render(request, "core/submission_activity.html", {
            "submission": submission,
            "month": submission.month,
            "timeline": submission_timeline(request.user, submission),
            "voided_review": True,
        })
    from .reader_corrections import workspace as correction_request_workspace
    correction_context,correction_response=correction_request_workspace(request,submission)
    if correction_response is not None:return correction_response
    from .book_workspace import protected_workspace, PendingAuditEditForm, save_pending_audit
    try:
        protected_context, protected_response = protected_workspace(request, submission)
    except PermissionDenied:
        return HttpResponseForbidden('This correction is not authorized in the current scope or lifecycle.')
    except ValidationError:
        return HttpResponse('Choose an available book workspace action.', status=400)
    if protected_response is not None:
        return protected_response
    if request.method == 'POST' and not request.POST.get('audit_action') and not request.POST.get('correction_action') and not (ordinary_audit or immersive_audit):
        return HttpResponseForbidden('Ordinary review authority is required for Save Audit.')
    audit_data = request.POST if request.method == 'POST' and not request.POST.get('audit_action') and not request.POST.get('correction_action') else None
    pending_edit = None
    if correction_access and submission.status == 'pending' and not submission.modifier_provenance.exists():
        pending_edit = PendingAuditEditForm(audit_data if audit_data and any(k.startswith('book-') for k in audit_data) else None,
                                           submission=submission, prefix='book')
    book_was_approved = submission.status == BookSubmission.Status.APPROVED
    from .submission_review_matching import matching_cards, MatchingReviewForm, apply_unified_review
    from . import reader_submissions as reader_service
    if request.method == 'POST' and request.POST.get('action') == 'reader-qualification-review':
        if not ordinary_audit:
            return HttpResponseForbidden('Ordinary qualification review authority is required.')
        try:
            reader_service.review_request(submission=submission, actor=request.user, domain=request.POST.get('domain'),
                match_id=request.POST.get('match_id'), state=request.POST.get('request_version'), decision=request.POST.get('decision'))
        except (ValidationError, PermissionDenied, DatabaseError, ValueError) as exc:
            explanation=' '.join(exc.messages) if isinstance(exc,ValidationError) else 'Reload and check identity, eligibility and frozen award evidence.'
            messages.error(request, 'The qualification request could not be decided. Nothing was saved. '+explanation)
        else:
            messages.success(request, 'Qualification decision saved. Book details and approved pages were preserved.')
        return redirect(_workspace_url(request,submission,'qualifications'))
    reader_requests = []
    for domain, (model, field) in reader_service.DOMAINS.items():
        for match in model.objects.filter(submission=submission, status='pending_review').select_related(field):
            if reader_service.request_data(match):
                reader_requests.append({'domain':domain,'label':'BOTM' if domain=='botm' else 'Personal TBR','match':match,'book':getattr(match,field)})
    cards = matching_cards(submission)
    matching_form = MatchingReviewForm(audit_data, submission=submission, actor=request.user, cards=cards)
    form = BookAuditReviewForm(audit_data, instance=submission, initial={
        'status': BookSubmission.Status.APPROVED if submission.status == BookSubmission.Status.PENDING else submission.status,
        'approved_pages': submission.approved_pages or submission.submitted_pages,
    })
    ClaimFormSet = inlineformset_factory(BookSubmission, ThemeClaim, form=BookAuditThemeForm, extra=0, can_delete=False)
    claims = submission.theme_claims.all() if ordinary_audit else submission.theme_claims.none()
    if submission.status == BookSubmission.Status.PENDING:
        from .late_approval import enrollment_for
        enrollment = enrollment_for(submission)
        if enrollment is not None and not enrollment.is_active:
            # The locked approval service records these out-of-window claims
            # as held. Their form validation must not prevent base approval.
            claims = claims.filter(theme__starts_on__lte=submission.completed_on, theme__ends_on__gte=submission.completed_on)
    claim_formset = ClaimFormSet(audit_data, instance=submission, queryset=claims, prefix="claims")
    if submission.status == BookSubmission.Status.APPROVED:
        form.fields.pop('rejection_reason',None)
        for field in ('status', 'approved_pages'):
            form.fields[field].disabled = True
        for field in list(matching_form.fields):
            if field != 'matching_version' and not field.startswith(('prompt_', 'immersive_')):
                matching_form.fields.pop(field)
    for claim_form in claim_formset.forms:
        claim_form.fields['status'].disabled = (claim_form.instance.status != ThemeClaim.Status.PENDING
            or claim_form.instance.award_finalized or bool(claim_form.instance.approved_bonus_pages)
            or ModifierProvenance.objects.filter(source_type='theme_bonus',
                source_reference=f'theme_claim:{claim_form.instance.pk}').exists())
    if not ordinary_audit:
        for field in form.fields.values():
            field.disabled = True
        for name in list(matching_form.fields):
            if name != 'matching_version' and not name.startswith('immersive_'):
                matching_form.fields.pop(name)
    claims_are_valid = claim_formset.is_valid() if claims.exists() or 'claims-TOTAL_FORMS' in request.POST else True
    if request.method == "POST" and not request.POST.get('audit_action') and not request.POST.get('correction_action'):
        form_valid = form.is_valid()
        matching_valid = matching_form.is_valid()
        if pending_edit is not None and pending_edit.is_bound and not pending_edit.is_valid():
            form_valid = False
        forbidden = [domain for domain in ('botm','tbr') if request.POST.get('confirm_'+domain)
                     and 'confirm_'+domain not in matching_form.fields]
        forbidden += [name for name in ('prompt_bingo','prompt_scavenger') if request.POST.get(name) and name not in matching_form.fields]
        forbidden += [name for name, value in request.POST.items()
                      if value and name.startswith('immersive_') and name not in matching_form.fields]
        if not ordinary_audit:
            forbidden += [name for name in ('status', 'approved_pages', 'verification_url', 'review_notes')
                          if name in request.POST and str(request.POST[name]) != str(getattr(submission, name) or '')]
            if request.POST.get('claims-TOTAL_FORMS', '0') != '0':
                forbidden.append('themes')
        if forbidden:
            matching_form.add_error(None, 'This relationship cannot be confirmed here. Nothing was saved. You can approve the book without this credit.')
            matching_valid = False
        if submission.status == BookSubmission.Status.APPROVED:
            forged = (request.POST.get('status', submission.status) not in ('', submission.status)
                or request.POST.get('approved_pages', str(submission.approved_pages)) != str(submission.approved_pages)
                or any(claim_form.fields['status'].disabled and request.POST.get(f'{claim_form.prefix}-status', claim_form.instance.status) not in ('', claim_form.instance.status) for claim_form in claim_formset.forms))
            if forged:
                form.add_error(None, 'Use Edit book & qualifications to change earned credit. Nothing was saved.')
                form_valid = False
        if form_valid and matching_valid and claims_are_valid:
            try:
                with transaction.atomic():
                    reviewed = form.save(commit=False)
                    claims = claim_formset.save(commit=False) if claim_formset.is_valid() else []
                    edit_changes = pending_edit.changes() if pending_edit is not None and pending_edit.is_bound else {}
                    audit_service = save_pending_audit if edit_changes else apply_unified_review
                    extra = {'changes': edit_changes} if edit_changes else {}
                    reviewed = audit_service(submission=reviewed, claims=claims, actor=request.user, reviewed_at=timezone.now(), **extra,
                        version=matching_form.cleaned_data['matching_version'],
                        confirmations=[d for d in ('botm','tbr') if matching_form.cleaned_data.get('confirm_'+d)],
                        prompt_decisions={kind:matching_form.cleaned_data['prompt_'+kind] for kind in ('bingo','scavenger') if matching_form.cleaned_data.get('prompt_'+kind)},
                        prompt_rejection_reasons={kind:matching_form.cleaned_data.get('prompt_reason_'+kind,'') for kind in ('bingo','scavenger')},
                        immersive_create=matching_form.cleaned_data.get('immersive_create')=='approved',
                        immersive_create_reason=matching_form.cleaned_data.get('immersive_create_reason',''),
                        immersive_decisions={row['request'].pk: matching_form.cleaned_data[row['decision_name']]
                            for row in matching_form.immersive_rows if row.get('decision_name') and matching_form.cleaned_data.get(row['decision_name'])},
                        immersive_reasons={row['request'].pk: matching_form.cleaned_data.get(row['reason_name'], '')
                            for row in matching_form.immersive_rows if row.get('reason_name')})
                    # The scoring boundary records book or Theme decisions exactly once.
            except (ValidationError, PermissionDenied, DatabaseError):
                form.add_error(None, 'This review could not be saved because the submission, matching or eligibility changed. Nothing was saved. Reload to check the current details, or approve without confirming uncertain credit.')
            else:
                messages.success(request, "Review saved. Pending Theme decisions were recorded; existing book approval and pages were preserved." if book_was_approved and getattr(reviewed, "_theme_decisions_count", 0) else "Review saved.")
                for hold in getattr(reviewed, "late_approval_holds", ()):
                    messages.warning(request, hold)
                from .submission_workspace import audit_return_url
                return redirect(audit_return_url(request, reviewed))
    for row in matching_form.immersive_rows:
        if row.get('decision_name'):
            row['decision'] = matching_form[row['decision_name']]
            row['reason'] = matching_form[row['reason_name']]
    audit_prompts = []
    if ordinary_audit and prompt_reservations_ready():
        for claim in submission.prompt_claims.filter(is_current=True).select_related('category', 'prompt'):
            name = 'prompt_' + claim.category.kind
            audit_prompts.append({'claim': claim, 'decision': matching_form[name] if name in matching_form.fields else None,
                                  'reason': matching_form['prompt_reason_' + claim.category.kind] if name in matching_form.fields else None})
    for row in audit_prompts:
        entry=protected_context.get('protected_books')
        row['can_correct']=bool(entry and row['claim'].category.kind+'_prompt' in entry['form'].fields)
    visible_cards=[card for card in cards if not (card['state']=='automatic' and any(
        entry['current'] and entry['domain']==card['domain'] and
        getattr(entry['current'],'botm_book_id' if card['domain']=='botm' else 'personal_tbr_book_id')==card['entry'].pk
        for entry in protected_context['protected_credit']))]
    _annotate_submission_edit(request.user, [submission])
    return _workspace_render(request, "core/submission_review.html", {**correction_context, **protected_context, "pending_edit": pending_edit, "can_save_audit": ordinary_audit or immersive_audit, "ordinary_audit": ordinary_audit, "audit_prompts": audit_prompts, "immersive_audit_rows": matching_form.immersive_rows, "timeline": submission_timeline(request.user, submission), "form": form, "claim_formset": claim_formset, "submission": submission, "matching_form": matching_form, "matching_cards": visible_cards, "reader_requests": reader_requests, "reader_request_version": reader_service.version(submission, request.user), "prompt_review_claims": submission.prompt_claims.filter(is_current=True,state="reserved",earning_evidence={}) if prompt_reservations_ready() else []}, 'review')


@login_required
def theme_list(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    membership = membership_for(request.user, month.group)
    if not request.user.is_superuser and not membership:
        return HttpResponseForbidden("You are not a member of this reading group.")
    if not can_view_challenge(request.user, month):
        raise Http404("Challenge not found.")
    host_access = can_operate_challenge(request.user, month)
    themes = month.themes.all() if host_access else month.themes.filter(is_active=True, is_visible=True)
    return render(request, "core/theme_list.html", {"month": month, "themes": themes, "can_manage": month_is_configurable(month) and host_access})


@login_required
def theme_create(request, group_slug, month_pk):
    month = get_object_or_404(ChallengeMonth.objects.select_related("group"), pk=month_pk, group__slug=group_slug)
    if not can_operate_challenge(request.user, month):
        return HttpResponseForbidden("A current Host assignment is required.")
    if reject_locked_month(request, month, "add a theme"):
        return redirect(month)
    form = MonthThemeForm(request.POST or None, month=month, initial={"starts_on": month.starts_on, "ends_on": month.ends_on})
    if request.method == "POST" and form.is_valid():
        theme = form.save(commit=False)
        theme.month = month
        theme.full_clean()
        theme.save()
        messages.success(request, f"{theme.name} was added.")
        return redirect("theme-list", group_slug=group_slug, month_pk=month_pk)
    return render(request, "core/form_page.html", {"form": form, "title": "Add Theme", "eyebrow": month.name})


@login_required
def theme_edit(request, group_slug, month_pk, pk):
    theme = get_object_or_404(MonthTheme.objects.select_related("month__group"), pk=pk, month_id=month_pk, month__group__slug=group_slug)
    if not can_operate_challenge(request.user, theme.month):
        return HttpResponseForbidden("A current Host assignment is required.")
    if reject_locked_month(request, theme.month, "edit a theme"):
        return redirect(theme.month)
    form = MonthThemeForm(request.POST or None, instance=theme)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"{theme.name} was updated.")
        return redirect("theme-list", group_slug=group_slug, month_pk=month_pk)
    return render(request, "core/form_page.html", {"form": form, "title": f"Edit {theme.name}", "eyebrow": theme.month.name})


@sensitive_variables("token")
def _staff_tbr_search_token(user, group):
    # Search credentials are passed only to catalog read operations.
    try:
        return get_reader_hardcover_token(user)
    except ReaderHardcoverUnavailable:
        connection = HardcoverConnection.objects.filter(group=group, is_valid=True).first()
        if connection:
            return decrypt_token(connection.encrypted_token)
        raise ReaderHardcoverUnavailable("No authorized search connection is available. Use manual entry.")


def _staff_tbr_enrollment(group_slug, month_pk, pk):
    return get_object_or_404(
        MonthEnrollment.objects.select_related("month__group", "participant__user"),
        month_id=month_pk, month__group__slug=group_slug, participant_id=pk,
    )


@login_required
@sensitive_variables("token")
def staff_challenge_tbr_catalog(request, group_slug, month_pk, pk):
    enrollment = _staff_tbr_enrollment(group_slug, month_pk, pk)
    if not can_manage_challenge_tbr(request.user, enrollment):
        return JsonResponse({"ok": False, "message": "Challenge TBR staff authority is required."}, status=403)
    if not enrollment.month.tbr_enabled:
        return JsonResponse({"ok": False, "message": "Challenge TBR is disabled."}, status=409)
    if not staff_correction_window(request.user,enrollment.month,planning=True):
        return JsonResponse({"ok": False, "message": "Completed and Archived Challenges are read-only."}, status=403)
    if request.method != "POST":
        return JsonResponse({"ok": False, "message": "A POST request is required."}, status=405)
    try:
        token = _staff_tbr_search_token(request.user, enrollment.month.group)
    except (ReaderHardcoverUnavailable, TokenDecryptionError):
        return JsonResponse({"ok": False, "message": "Search is unavailable. Use manual entry."}, status=503)
    return _personal_tbr_catalog_response(request, token)


@login_required
def staff_challenge_tbr_book_edit(request, group_slug, month_pk, pk, book_pk):
    from .forms import StaffTbrBookEditForm
    from .models import PersonalTBRBook
    from .personal_tbr import edit_staff_tbr_book, staff_tbr_book_lock_reason, staff_tbr_book_version

    enrollment = _staff_tbr_enrollment(group_slug, month_pk, pk)
    month = enrollment.month
    if not request.user.is_active or not can_manage_challenge_tbr(request.user, enrollment):
        raise PermissionDenied("Challenge TBR staff authority is required.")
    if not month.tbr_enabled or not staff_correction_window(request.user,month,planning=True):
        return HttpResponseForbidden("This Challenge TBR cannot be edited.")
    if request.method not in {"GET", "POST"}:
        return HttpResponse("Use GET or POST.", status=405)
    book = get_object_or_404(
        PersonalTBRBook.objects.select_related("personal_tbr"),
        pk=book_pk, personal_tbr__enrollment=enrollment,
    )
    cancel_url = reverse("staff-challenge-tbr", args=[group_slug, month_pk, pk])
    locked_reason = staff_tbr_book_lock_reason(book)
    form = StaffTbrBookEditForm(
        request.POST if request.method == "POST" else None,
        initial={"title": book.title_snapshot, "author": book.author_snapshot, "version": staff_tbr_book_version(book)},
    )
    if request.method == "POST" and form.is_valid() and not locked_reason:
        try:
            changed = edit_staff_tbr_book(
                enrollment=enrollment, book_id=book.pk, actor=request.user, **form.cleaned_data,
            )
        except ValidationError as exc:
            _add_recovery_error(form, exc)
        else:
            messages.success(request, "Book updated." if changed else "No changes to save.")
            return redirect(cancel_url)
    return render(request, "core/staff_tbr_book_edit.html", {
        "book": book, "form": form, "locked_reason": locked_reason, "cancel_url": cancel_url,
    })


@login_required
def staff_tbr_entry(request,group_slug,month_pk,pk,operation='add',book_pk=None):
    from .personal_tbr import can_change_staff_tbr_entry
    if operation not in {'add','edit','replace','remove'}:raise Http404("Unknown entry operation.")
    if request.method not in {'GET','POST'}:return HttpResponse("Use GET or POST.",status=405)
    enrollment=_staff_tbr_enrollment(group_slug,month_pk,pk)
    if not can_change_staff_tbr_entry(request.user,enrollment):
        return HttpResponseForbidden("Current scoped Challenge TBR staff authority is required.")
    return _tbr_entry_form(request,enrollment,operation,book_pk,staff=True)


@login_required(login_url='config-login')
def platform_tbr_management(request):
    if not request.user.is_active or not request.user.is_superuser:
        return HttpResponseForbidden("Platform Administrator access is required.")
    from django.core.paginator import Paginator
    enrollments=MonthEnrollment.objects.filter(month__tbr_enabled=True,
        month__status__in=['draft','upcoming','active','finalizing','completed','archived']).select_related('month__group','participant__user','personal_tbr').annotate(tbr_selection_count=Count('personal_tbr__books',filter=Q(personal_tbr__books__is_retired=False),distinct=True))
    query=request.GET.get('q','').strip()
    if query:
        enrollments=enrollments.filter(Q(participant__user__username__icontains=query)|
            Q(month__name__icontains=query)|Q(month__group__name__icontains=query))
    page=Paginator(enrollments.order_by('month__group__name','month__name','participant__user__username'),50).get_page(request.GET.get('page'))
    for enrollment in page:
        enrollment.reader_tbr_open=reader_tbr_window_open(enrollment.month)
    return render(request,'core/platform_tbr_management.html',{'page':page,'query':query})


@login_required
def staff_challenge_tbr(request, group_slug, month_pk, pk):
    from .personal_tbr import reader_tbr_entry_block_reason

    enrollment = _staff_tbr_enrollment(group_slug, month_pk, pk)
    if not can_manage_challenge_tbr(request.user, enrollment):
        return HttpResponseForbidden("Challenge TBR staff authority is required.")
    if not enrollment.month.tbr_enabled:
        return HttpResponseForbidden("Challenge TBR is disabled.")
    if not staff_correction_window(request.user,enrollment.month,planning=True):
        return HttpResponseForbidden("Completed and Archived Challenges are read-only.")
    tbr = PersonalTBR.objects.filter(enrollment=enrollment).first()
    initial = []
    entry_actions = []
    presentation=build_personal_tbr_reader_presentation(personal_tbr=tbr) if tbr else {'books':[]}
    if tbr:
        for book in presentation['books']:
            book.entry_block_reason=""
            entry_actions.append((book,book.entry_block_reason))
            initial.append({
                "title_snapshot": book.title_snapshot, "author_snapshot": book.author_snapshot,
                "page_count_snapshot": book.page_count_snapshot, "ORDER": book.position,
                "cover_url_snapshot": book.cover_url_snapshot,
                "display_cover_url": book.effective_display_cover_url,
                "display_title": book.effective_display_title,
                "catalog_cover_locked": bool(book.catalog_book_id),
                "existing_selection": signing.dumps({"book": book.pk}, salt="staff-tbr-existing"),
            })
    formset = StaffChallengeTbrBookFormSet(
        request.POST if request.method == "POST" else None, initial=initial,
        prefix="tbr-books", form_kwargs={"enrollment_id": enrollment.pk},
    )
    error = ""
    if request.method == "POST" and formset.is_valid():
        action = request.POST.get("action")
        try:
            if action not in {"save", "complete"}:
                raise ValidationError("Choose Save TBR or Save & Complete TBR.")
            save_staff_challenge_tbr(
                enrollment=enrollment, actor=request.user, books=formset.book_values(),
                complete=action == "complete", version=request.POST.get("version", ""),
            )
        except ValidationError as exc:
            error = "; ".join(exc.messages)
        else:
            messages.success(request, "Challenge TBR saved. Registration status is unchanged.")
            return redirect("staff-challenge-tbr", group_slug=group_slug, month_pk=month_pk, pk=pk)
    available = _reader_hardcover_is_available(request.user) or HardcoverConnection.objects.filter(
        group=enrollment.month.group, is_valid=True,
    ).exists()
    latest = AuditEvent.objects.filter(
        object_type="PersonalTBR", object_id=str(tbr.pk) if tbr else "",
        action__in=["challenge_tbr.staff_updated", "challenge_tbr.reader_updated"],
    ).select_related("actor").first()
    return render(request, "core/staff_challenge_tbr.html", {
        "entry_actions": entry_actions,
        "books":presentation["books"],"personal_tbr_reader":presentation,"tbr_selected_count":len(presentation["books"]),
        "show_legacy_setup":not (tbr and tbr.confirmed_at) or request.method=="POST",
        "can_add_entry":(tbr is None or tbr.books.count()<9),
        "reader_tbr_window_open":reader_tbr_window_open(enrollment.month),
        "tbr_list_block_reason":"",
        "add_entry_reason":("All nine positions are occupied. Replace or remove an unused book to make room." if tbr and tbr.books.count()>=9 else ""),
        "month": enrollment.month, "participant": enrollment.participant, "tbr_formset": formset,
        "staff_tbr": True, "tbr_enabled": True, "tbr_feature_enabled": True,
        "reader_hardcover_available": available, "personal_tbr": tbr, "latest_change": latest,
        "version": request.POST.get("version", "") if request.method == "POST" else staff_tbr_version(tbr),
        "error": error,
        "tbr_catalog_url": reverse("staff-challenge-tbr-catalog", args=[group_slug, month_pk, pk]),
    })


@login_required
def submission_credit(request, group_slug, month_pk, pk):
    from .administrative_matching import can_manage_credit, CreditForm, preview_credit, apply_credit
    submission = get_object_or_404(BookSubmission.objects.select_related('month__group','participant__user'),
        pk=pk,month_id=month_pk,month__group__slug=group_slug)
    if not can_manage_credit(request.user,submission):
        return HttpResponseForbidden('Administrative matching authority is required.')
    domain=request.POST.get('domain') if request.method=='POST' else None
    if domain is not None and domain not in {'botm','tbr'}:
        return HttpResponse('Choose BOTM or Personal TBR.',status=400)
    sections=[]
    for kind,label in [('botm','Book of the Month'),('tbr','Personal TBR')]:
        form=CreditForm(request.POST if domain==kind else None,submission=submission,domain=kind,prefix=kind)
        # GET-only convenience: preselect an existing scoped relationship and
        # operation. The unchanged POST service still requires preview/confirmation.
        if request.method=='GET' and request.GET.get('domain')==kind:
            entry=request.GET.get('entry','')
            operation=request.GET.get('operation','')
            if entry.isdecimal() and form.fields['entry'].queryset.filter(pk=entry).exists():
                form.initial['entry']=entry
            if operation in {'assign','reverse','restore'}:
                form.initial['operation']=operation
        impact=None
        if request.method=='POST' and domain==kind and form.is_valid():
            try:
                operation=form.operation_data(kind)
                if request.POST.get('action')=='apply':
                    if not form.cleaned_data['confirm']:
                        raise ValidationError('Confirm the preview before applying this correction.')
                    apply_credit(submission=submission,actor=request.user,token=form.cleaned_data['preview_token'],**operation)
                    messages.success(request,'Challenge credit corrected. Book identity and approved pages were preserved.')
                    return redirect(_workspace_url(request,submission,'qualifications'))
                if request.POST.get('action')!='preview':
                    raise ValidationError('Preview this correction before applying it.')
                impact,token=preview_credit(submission=submission,actor=request.user,**operation)
                data=form.data.copy();data[kind+'-preview_token']=token;data.pop(kind+'-confirm',None)
                form=CreditForm(data,submission=submission,domain=kind,prefix=kind)
            except ValidationError as exc:
                form.add_error(None,' '.join(exc.messages))
            except PermissionDenied:
                return HttpResponseForbidden('Administrative matching authority is required.')
            except DatabaseError:
                form.add_error(None,'Another update prevented saving. Nothing was saved. Generate a fresh preview.')
        matches=(submission.botm_matches.select_related('botm_book') if kind=='botm' else
                 submission.personal_tbr_matches.select_related('personal_tbr_book'))
        rows=[{'title':(m.botm_book if kind=='botm' else m.personal_tbr_book).title_snapshot,
               'status':m.get_status_display(),'qualifying':m.is_qualifying,
               'reason':m.decision_evidence.get('reason',''),
               'bonus':sum(ModifierProvenance.objects.filter(source_type='botm_book' if kind=='botm' else 'tbr_book',
                   source_reference=('botm_match:' if kind=='botm' else 'personal_tbr_match:')+str(m.pk),is_active=True).values_list('amount',flat=True))} for m in matches]
        from .administrative_matching import _summary
        sections.append({'domain':kind,'title':label,'enabled':getattr(submission.month,'botm_enabled' if kind=='botm' else 'tbr_enabled'),'form':form,'impact':impact,'matches':rows,'totals':_summary(submission)})
    return _workspace_render(request,'core/submission_credit.html',{'submission':submission,'month':submission.month,'sections':sections},'qualifications')
