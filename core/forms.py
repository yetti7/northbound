from django import forms
from django.core.exceptions import ValidationError
from django.forms import BaseFormSet, formset_factory
from django.core import signing
from django.core.validators import URLValidator
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.db import transaction
from django.utils.text import slugify
from django.conf import settings
from zoneinfo import available_timezones

from .models import BookSubmission, BotmBook, CatalogEdition, ChallengeMonth, ChallengeSignupAnswer, ChallengeSignupQuestion, ChallengeStaffAssignment, Game, GameRewardApplication, HardcoverOAuthApplication, Membership, MonthEnrollment, MonthTheme, PlatformBackupSettings, PlatformSettings, ProgressCheckpoint, ReaderHardcoverSyncPreference, ReadingGroup, Team, TeamAssignment, ThemeClaim, UserProfile, normalize_book_identity
from .identity import IdentifierValidationMixin, resolve_identifier, public_name_order, lock_identifier_writes, validate_identifiers
from .permissions import DELEGABLE_CAPABILITIES
from .widgets import MidnightDateTimeInput


def avatar_choices():
    avatar_dir = settings.BASE_DIR / "static" / "avatars"
    files = sorted(path.name for path in avatar_dir.glob("*.png")) if avatar_dir.exists() else []
    return [("", "Use My Initials")] + [
        (filename, filename.rsplit(".", 1)[0].replace("_", " ").title())
        for filename in files
    ]


class AvatarFieldsMixin(forms.Form):
    profile_picture = forms.ImageField(
        label="Upload Your Own",
        required=False,
        widget=forms.ClearableFileInput(attrs={"accept": "image/*"}),
        help_text="Optional. A custom upload overrides a built-in avatar.",
    )
    selected_avatar = forms.ChoiceField(
        label="Built-In Avatar",
        required=False,
        widget=forms.RadioSelect,
    )

    def setup_avatar_fields(self, user=None):
        self.fields["selected_avatar"].choices = avatar_choices()
        if user and user.pk:
            profile, _ = UserProfile.objects.get_or_create(user=user)
            self.fields["profile_picture"].initial = profile.profile_picture
            self.fields["selected_avatar"].initial = profile.selected_avatar

    def clean_profile_picture(self):
        uploaded_picture = self.cleaned_data.get("profile_picture")
        if uploaded_picture and uploaded_picture.size > settings.NORTHBOUND_MAX_PROFILE_PICTURE_BYTES:
            maximum_mb = settings.NORTHBOUND_MAX_PROFILE_PICTURE_BYTES / (1024 * 1024)
            raise forms.ValidationError(f"Profile pictures must be {maximum_mb:g} MB or smaller.")
        return uploaded_picture

    def save_avatar(self, user):
        profile, _ = UserProfile.objects.get_or_create(user=user)
        uploaded_picture = self.cleaned_data.get("profile_picture")
        selected_avatar = self.cleaned_data.get("selected_avatar", "")
        clear_upload = self.data.get("profile_picture-clear") == "on"
        if uploaded_picture:
            old_picture = profile.profile_picture
            profile.profile_picture = uploaded_picture
            profile.selected_avatar = ""
            profile.save(update_fields=["profile_picture", "selected_avatar"])
            if old_picture and old_picture.name != profile.profile_picture.name:
                old_picture.delete(save=False)
        elif clear_upload or "selected_avatar" in self.changed_data:
            old_picture = profile.profile_picture
            profile.profile_picture = None
            profile.selected_avatar = selected_avatar
            profile.save(update_fields=["profile_picture", "selected_avatar"])
            if old_picture:
                old_picture.delete(save=False)
        return profile


class IdentifierAuthenticationForm(AuthenticationForm):
    username = forms.CharField(label="Username or Email", max_length=254)

    def clean(self):
        identifier = self.cleaned_data.get("username")
        password = self.cleaned_data.get("password")
        if identifier and password:
            user_id = resolve_identifier(identifier)
            candidate = get_user_model().objects.filter(pk=user_id).first() if user_id else None
            if candidate is None:
                # Match Django's unknown-user password hashing work.
                get_user_model()().set_password(password)
                raise self.get_invalid_login_error()
            self.user_cache = authenticate(self.request, username=candidate.username, password=password)
            if self.user_cache is None:
                raise self.get_invalid_login_error()
            self.confirm_login_allowed(self.user_cache)
        return self.cleaned_data


class RootAuthenticationForm(IdentifierAuthenticationForm):
    error_messages = {
        **AuthenticationForm.error_messages,
        "not_root": "The credentials entered are not authorized for platform owner access.",
    }

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_superuser:
            raise self.get_invalid_login_error()


class RegularAuthenticationForm(IdentifierAuthenticationForm):
    error_messages = {
        **AuthenticationForm.error_messages,
        "root_account": "Platform owner accounts must use the separate owner sign-in.",
    }

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.is_superuser:
            raise self.get_invalid_login_error()


class AccountProfileForm(IdentifierValidationMixin, AvatarFieldsMixin, forms.ModelForm):
    display_name = forms.CharField(label="Display Name", max_length=100)

    class Meta:
        model = get_user_model()
        fields = ("username", "first_name", "last_name", "email")
        labels = {"first_name": "First Name (Optional)", "last_name": "Last Name (Optional)"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True
        self.setup_avatar_fields(self.instance)
        profile, _ = UserProfile.objects.get_or_create(user=self.instance)
        self.fields["display_name"].initial = profile.discord_username

    @transaction.atomic
    def save(self, commit=True):
        if not commit:
            raise ValueError("Account profile updates must be committed atomically.")
        user = super().save(commit=True)
        profile = self.save_avatar(user)
        profile.discord_username = self.cleaned_data["display_name"]
        profile.save(update_fields=["discord_username"])
        return user


class PlatformAccountIdentityForm(IdentifierValidationMixin, forms.ModelForm):
    display_name = forms.CharField(label="Display Name", max_length=100)

    class Meta:
        model = get_user_model()
        fields = ("username", "first_name", "last_name", "email")
        labels = {"first_name": "First Name (Optional)", "last_name": "Last Name (Optional)"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True
        profile, _ = UserProfile.objects.get_or_create(user=self.instance)
        self.fields["display_name"].initial = profile.discord_username

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.discord_username = self.cleaned_data["display_name"]
            profile.save(update_fields=["discord_username"])
        return user


class DisplayNameConfirmationForm(forms.Form):
    display_name = forms.CharField(label="Display Name", max_length=100)

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        profile, _ = UserProfile.objects.get_or_create(user=user)
        self.fields["display_name"].initial = profile.discord_username

    @transaction.atomic
    def save(self):
        from django.utils import timezone
        profile, _ = UserProfile.objects.select_for_update().get_or_create(user=self.user)
        profile.discord_username = self.cleaned_data["display_name"]
        if profile.display_name_confirmed_at is None:
            profile.display_name_confirmed_at = timezone.now()
        profile.save(update_fields=["discord_username", "display_name_confirmed_at"])
        return profile


class NewAccountIdentityMixin(IdentifierValidationMixin, forms.Form):
    display_name = forms.CharField(label="Display Name", max_length=100)

    def save_identity(self, user):
        from django.utils import timezone
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.discord_username = self.cleaned_data["display_name"]
        profile.display_name_confirmed_at = timezone.now()
        profile.save(update_fields=["discord_username", "display_name_confirmed_at"])


class FirstRunSetupForm(NewAccountIdentityMixin, UserCreationForm):
    email = forms.EmailField()

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if get_user_model().objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.is_staff = True
        user.is_superuser = True
        if commit:
            user.save()
            self.save_identity(user)
        return user


class PlatformOwnerInvitationForm(forms.Form):
    current_password = forms.CharField(
        label="Your Current Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
        help_text="Confirm your identity before generating a full-access invitation.",
    )

    def __init__(self, *args, owner, **kwargs):
        self.owner = owner
        super().__init__(*args, **kwargs)

    def clean_current_password(self):
        password = self.cleaned_data["current_password"]
        if not self.owner.check_password(password):
            raise forms.ValidationError("Your current password is incorrect.")
        return password


class PlatformOwnerStatusForm(forms.Form):
    current_password = forms.CharField(
        label="Your Current Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
        help_text="Confirm your identity before changing another Platform Owner's access.",
    )

    def __init__(self, *args, owner, **kwargs):
        self.owner = owner
        super().__init__(*args, **kwargs)

    def clean_current_password(self):
        password = self.cleaned_data["current_password"]
        if not self.owner.check_password(password):
            raise forms.ValidationError("Your current password is incorrect.")
        return password


class PlatformOwnerAcceptanceForm(NewAccountIdentityMixin, UserCreationForm):
    email = forms.EmailField()

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if get_user_model().objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.is_staff = True
        user.is_superuser = True
        if commit:
            user.save()
            self.save_identity(user)
        return user


class PlatformBackupSettingsForm(forms.ModelForm):
    weekdays = forms.MultipleChoiceField(
        label="Backup Days",
        choices=PlatformBackupSettings.Weekday.choices,
        widget=forms.CheckboxSelectMultiple,
    )

    class Meta:
        model = PlatformBackupSettings
        fields = ("enabled", "weekdays", "backup_time", "retention_count")
        labels = {
            "enabled": "Enable Automatic Backups",
            "backup_time": "Backup Time",
            "retention_count": "Backups to Keep",
        }
        widgets = {"backup_time": forms.TimeInput(attrs={"type": "time"})}

    def clean_retention_count(self):
        count = self.cleaned_data["retention_count"]
        if not 1 <= count <= 100:
            raise forms.ValidationError("Keep between 1 and 100 automatic backups.")
        return count

    def clean_weekdays(self):
        weekdays = self.cleaned_data["weekdays"]
        if not weekdays:
            raise forms.ValidationError("Select at least one backup day.")
        return [int(day) for day in weekdays]


class PlatformSettingsForm(forms.ModelForm):
    discord_notifications_override = forms.TypedChoiceField(
        label="Global Discord Notifications", choices=(("inherit", "Inherit Environment"), ("on", "Enabled"), ("off", "Disabled")),
        coerce=lambda value: {"inherit": None, "on": True, "off": False}[value],
        help_text="Inherit the environment setting, or explicitly enable or disable Discord notifications. Individual Group settings and worker configuration remain unchanged.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        value = self.instance.discord_notifications_override
        self.initial["discord_notifications_override"] = "inherit" if value is None else "on" if value else "off"
        # A settings form opened before the upgrade must not reset the new policy.
        if self.is_bound and "discord_notifications_override" not in self.data:
            self.fields.pop("discord_notifications_override")

    timezone = forms.ChoiceField(
        label="Platform Timezone",
        choices=[(name, name) for name in sorted(available_timezones())],
        help_text="Used for backups, audit dates, System Status, and other installation-wide timestamps. Group timezones are unchanged.",
    )

    class Meta:
        model = PlatformSettings
        fields = (
            "display_name",
            "timezone",
            "allow_public_registration",
            "allow_user_group_creation",
            "discord_notifications_override",
        )
        labels = {
            "display_name": "Platform Display Name",
            "allow_public_registration": "Allow Public Registration",
            "allow_user_group_creation": "Allow Normal Accounts to Create Groups",
        }
        help_texts = {
            "display_name": "The human-readable name of this installation. Northbound remains the application name.",
            "allow_public_registration": "When disabled, existing accounts continue working but new public account creation is unavailable.",
            "allow_user_group_creation": "When disabled, normal accounts can still join existing groups. Platform Owners can still create groups.",
        }

    def clean_display_name(self):
        display_name = self.cleaned_data["display_name"].strip()
        if not display_name:
            raise forms.ValidationError("Enter a platform display name.")
        return display_name


class HardcoverOAuthApplicationForm(forms.ModelForm):
    client_secret = forms.CharField(
        label="Client Secret",
        required=False,
        strip=True,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}, render_value=False),
        help_text="Stored encrypted. Leave blank to keep the configured secret.",
    )

    class Meta:
        model = HardcoverOAuthApplication
        fields = ("enabled", "client_id")
        labels = {"enabled": "Enable Hardcover OAuth", "client_id": "Client ID"}

    def clean_client_id(self):
        return self.cleaned_data["client_id"].strip()

    def clean(self):
        cleaned = super().clean()
        has_secret = bool(self.instance and self.instance.encrypted_client_secret)
        if cleaned.get("enabled"):
            if not cleaned.get("client_id"):
                self.add_error("client_id", "Enter the Hardcover Developer App Client ID before enabling OAuth.")
            if not cleaned.get("client_secret") and not has_secret:
                self.add_error("client_secret", "Enter the Hardcover Developer App Client Secret before enabling OAuth.")
        return cleaned


class PublicRegistrationForm(NewAccountIdentityMixin, AvatarFieldsMixin, UserCreationForm):
    email = forms.EmailField()

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setup_avatar_fields()

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            self.save_identity(user)
            self.save_avatar(user)
        return user


class GroupCreateForm(forms.ModelForm):
    def clean_timezone(self):
        from .discord_scheduling import valid_zone
        value = self.cleaned_data['timezone']
        valid_zone(value)
        return value

    hardcover_api_token = forms.CharField(
        label="Hardcover API Token",
        required=False,
        strip=True,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="Optional. Use only read:catalog:data and read:catalog:search. You can also connect this later.",
    )

    class Meta:
        model = ReadingGroup
        fields = ("name", "timezone", "announcement_enabled", "announcement")
        labels = {"announcement_enabled": "Enable Group Announcement", "announcement": "Group Announcement"}
        widgets = {"announcement": forms.Textarea(attrs={"rows": 3})}

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("announcement_enabled") and not cleaned.get("announcement", "").strip():
            self.add_error("announcement", "Enter an announcement before enabling it.")
        return cleaned

    @transaction.atomic
    def save(self, creator, commit=True):
        group = super().save(commit=False)
        base_slug = slugify(group.name) or "reading-group"
        slug = base_slug
        counter = 2
        while ReadingGroup.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1
        group.slug = slug
        if commit:
            group.save()
            if not creator.is_superuser:
                Membership.objects.create(group=group, user=creator, role=Membership.Role.OWNER, display_name=Membership.compatibility_display_name(creator))
        return group


class GroupEditForm(forms.ModelForm):
    def clean_timezone(self):
        from .discord_scheduling import valid_zone
        value = self.cleaned_data['timezone']
        valid_zone(value)
        return value

    class Meta:
        model = ReadingGroup
        fields = ("name", "timezone", "announcement_enabled", "announcement")
        labels = {"announcement_enabled": "Enable Group Announcement", "announcement": "Group Announcement"}
        widgets = {"announcement": forms.Textarea(attrs={"rows": 3})}

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("announcement_enabled") and not cleaned.get("announcement", "").strip():
            self.add_error("announcement", "Enter an announcement before enabling it.")
        return cleaned


class HardcoverConnectionForm(forms.Form):
    api_token = forms.CharField(
        label="API Token",
        strip=True,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="Create a token with only read:catalog:data and read:catalog:search.",
    )


class ReaderHardcoverConnectionForm(forms.Form):
    api_token = forms.CharField(
        label="Personal Hardcover API Token",
        strip=True,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text=(
            "This token belongs to your personal Hardcover account, is stored encrypted, and should include "
            "read:catalog, read:library, and write:library. Northbound cannot inspect PAT scope metadata."
        ),
    )


class ReaderHardcoverSyncPreferenceForm(forms.ModelForm):
    class Meta:
        model = ReaderHardcoverSyncPreference
        fields = ("sync_completed_books", "sync_completion_dates")
        labels = {
            "sync_completed_books": "Sync completed books",
            "sync_completion_dates": "Sync Northbound completion dates",
        }

    def __init__(self, *args, write_available=False, unavailable_reason="", **kwargs):
        super().__init__(*args, **kwargs)
        self.write_available = write_available
        self.unavailable_reason = unavailable_reason

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("sync_completed_books"):
            cleaned["sync_completion_dates"] = False
        if cleaned.get("sync_completed_books") and not self.write_available:
            raise forms.ValidationError(
                self.unavailable_reason or "A valid personal Hardcover connection with library-write permission is required."
            )
        return cleaned


class GroupJoinForm(forms.Form):
    access_code = forms.CharField(label="Access Code", min_length=6, max_length=6, help_text="Enter the six-character code shared by the group owner.")

    def clean(self):
        cleaned = super().clean()
        code = cleaned.get("access_code")
        if not code:
            return cleaned
        code = code.strip().upper()
        group = ReadingGroup.objects.filter(join_code=code, is_active=True).first()
        if not group:
            raise forms.ValidationError("That access code is invalid.")
        cleaned["access_code"] = code
        cleaned["group"] = group
        return cleaned


class GroupAccessCodeForm(forms.Form):
    access_code_visibility = forms.ChoiceField(label="Access Code Visibility", choices=ReadingGroup.AccessCodeVisibility.choices)
    regenerate_code = forms.BooleanField(label="Regenerate Code", required=False, help_text="Generate a new code. The current code will immediately stop working.")

    def __init__(self, *args, group, **kwargs):
        super().__init__(*args, **kwargs)
        self.group = group
        self.fields["access_code_visibility"].initial = group.access_code_visibility

    def save(self, group):
        if self.cleaned_data["regenerate_code"] or not group.join_code:
            group.regenerate_access_code()
        group.access_code_visibility = self.cleaned_data["access_code_visibility"]
        group.save(update_fields=["join_code_hash", "join_code_hint", "join_code", "access_code_visibility"])
        return group


class RegistrationScheduleValidationMixin:
    def clean(self):
        cleaned = super().clean()
        for toggle, timestamp in (
            ("auto_open_registration", "registration_opens_at"),
            ("auto_close_registration", "registration_closes_at"),
        ):
            if cleaned.get(toggle) and not cleaned.get(timestamp) and timestamp not in self.errors:
                self.add_error(timestamp, "Choose a date and time for this automatic action.")
        return cleaned


class ChallengeMonthForm(RegistrationScheduleValidationMixin, forms.ModelForm):
    class Meta:
        model = ChallengeMonth
        fields = (
            "name",
            "description",
            "registration_opens_at",
            "auto_open_registration",
            "registration_closes_at",
            "auto_close_registration",
            "starts_at",
            "auto_start_challenge",
            "ends_at",
            "auto_end_challenge",
            "final_announcement_at",
            "auto_complete_challenge",
        )
        labels = {
            "name": "Challenge Title",
            "registration_opens_at": "Registration Opens",
            "auto_open_registration": "Automatically open registration",
            "registration_closes_at": "Registration Closes",
            "auto_close_registration": "Automatically close registration",
            "starts_at": "Challenge Starts",
            "auto_start_challenge": "Automatically start challenge",
            "ends_at": "Submissions Close",
            "auto_end_challenge": "Automatically end submissions",
            "final_announcement_at": "Final Results Announcement",
            "auto_complete_challenge": "Automatically finalize results",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "registration_opens_at": MidnightDateTimeInput(),
            "registration_closes_at": MidnightDateTimeInput(),
            "starts_at": MidnightDateTimeInput(),
            "ends_at": MidnightDateTimeInput(),
            "final_announcement_at": MidnightDateTimeInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        schedule_fields = (
            "registration_opens_at",
            "registration_closes_at",
            "starts_at",
            "ends_at",
            "final_announcement_at",
        )
        for field_name in schedule_fields:
            self.fields[field_name].input_formats = ["%Y-%m-%dT%H:%M"]
        if not (self.instance and self.instance.pk):
            for field_name in ("starts_at", "ends_at"):
                self.fields[field_name].required = True
        if self.instance and self.instance.pk and self.instance.status == ChallengeMonth.Status.ARCHIVED:
            for field in self.fields.values():
                field.disabled = True

class ChallengeCreateForm(forms.Form):
    name = forms.CharField(label="Challenge Title", max_length=80)
    hosts = forms.ModelMultipleChoiceField(
        label="Hosts",
        queryset=Membership.objects.none(),
        widget=forms.MultipleHiddenInput,
        help_text="Select one or more Group members to configure and operate this Challenge.",
    )

    def __init__(self, *args, group, **kwargs):
        super().__init__(*args, **kwargs)
        self.group = group
        self.fields["hosts"].queryset = group.memberships.filter(
            is_active=True,
            user__is_superuser=False,
        ).order_by(public_name_order('user'), "pk")

    def save(self, *, created_by):
        with transaction.atomic():
            month = ChallengeMonth.objects.create(
                group=self.group,
                name=self.cleaned_data["name"],
                description="",
                status=ChallengeMonth.Status.DRAFT,
                registration_is_open=False,
            )
            assignments = []
            for membership in self.cleaned_data["hosts"]:
                assignments.append(ChallengeStaffAssignment.objects.create(
                    month=month,
                    membership=membership,
                    role=ChallengeStaffAssignment.Role.HOST,
                    assigned_by=created_by,
                ))
        return month, assignments


class ChallengeGeneralSettingsForm(forms.ModelForm):
    class Meta:
        model = ChallengeMonth
        fields = ("name", "description", "discord_community_opt_in", "discord_moderator_opt_in")
        labels = {"name": "Challenge Title", "discord_community_opt_in": "Enable Community Discord Notifications",
                  "discord_moderator_opt_in": "Enable Moderator Discord Notifications"}
        help_texts = {"discord_community_opt_in": "Allow this challenge to appear in Community Discord announcements, immediate notifications, and Community reports when those notifications are enabled for the group.",
                      "discord_moderator_opt_in": "Allow this challenge to appear in Moderator Discord notifications, pending-review summaries, and Moderator reports when those notifications are enabled for the group."}
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}


class ChallengeAnnouncementForm(forms.ModelForm):
    class Meta:
        model = ChallengeMonth
        fields = ("announcement",)
        labels = {"announcement": "Challenge Announcement"}
        widgets = {"announcement": forms.Textarea(attrs={"rows": 4})}
        help_texts = {"announcement": "Leave blank when this Challenge does not need its own announcement."}

    def clean(self):
        cleaned = super().clean()
        self.instance.announcement_mode = (
            ChallengeMonth.AnnouncementMode.CUSTOM
            if cleaned.get("announcement", "").strip()
            else ChallengeMonth.AnnouncementMode.NONE
        )
        return cleaned

    def save(self, commit=True):
        challenge = super().save(commit=False)
        if commit:
            challenge.save(update_fields=["announcement", "announcement_mode"])
        return challenge


class ChallengeGamesSettingsForm(forms.ModelForm):
    class Meta:
        model = ChallengeMonth
        fields = ("games_enabled",)
        labels = {"games_enabled": "Enable Games"}
        help_texts = {
            "games_enabled": "Show Games for this Challenge. Disabling Games preserves Games, rewards, and scores.",
        }


class ChallengeBotmSettingsForm(forms.ModelForm):
    class Meta:
        model = ChallengeMonth
        fields = ("botm_enabled", "botm_completion_bonus_pages")
        labels = {
            "botm_enabled": "Enable Book of the Month",
            "botm_completion_bonus_pages": "Full BOTM Completion Bonus Pages",
        }
        help_texts = {
            "botm_enabled": "Show Book of the Month for this Challenge. Disabling it preserves configured books.",
            "botm_completion_bonus_pages": "Use 0 when there is no full-completion bonus.",
        }


class ChallengeScheduleForm(RegistrationScheduleValidationMixin, forms.ModelForm):
    class Meta:
        model = ChallengeMonth
        fields = (
            "registration_opens_at",
            "auto_open_registration",
            "registration_closes_at",
            "auto_close_registration",
            "starts_at",
            "auto_start_challenge",
            "ends_at",
            "auto_end_challenge",
            "final_announcement_at",
            "auto_complete_challenge",
        )
        labels = {
            "registration_opens_at": "Registration Opens",
            "auto_open_registration": "Automatically open registration",
            "registration_closes_at": "Registration Closes",
            "auto_close_registration": "Automatically close registration",
            "starts_at": "Challenge Starts",
            "auto_start_challenge": "Automatically start challenge",
            "ends_at": "Submissions Close",
            "auto_end_challenge": "Automatically end submissions",
            "final_announcement_at": "Final Results Announcement",
            "auto_complete_challenge": "Automatically finalize results",
        }
        widgets = {
            field_name: MidnightDateTimeInput()
            for field_name in (
                "registration_opens_at",
                "registration_closes_at",
                "starts_at",
                "ends_at",
                "final_announcement_at",
            )
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in (
            "registration_opens_at",
            "registration_closes_at",
            "starts_at",
            "ends_at",
            "final_announcement_at",
        ):
            self.fields[field_name].input_formats = ["%Y-%m-%dT%H:%M"]
        if self.instance and self.instance.pk:
            for timestamp_field in ("starts_at", "ends_at"):
                if getattr(self.instance, timestamp_field) is None:
                    self.fields[timestamp_field].required = True
        if self.instance and self.instance.pk and self.instance.status == ChallengeMonth.Status.ARCHIVED:
            for field in self.fields.values():
                field.disabled = True


class ChallengeRegistrationSettingsForm(forms.ModelForm):
    class Meta:
        model = ChallengeMonth
        fields = ("registration_answer_editing_policy", "registration_answer_editing_hours")
        labels = {
            "registration_answer_editing_policy": "Reader Answer Editing",
            "registration_answer_editing_hours": "Editing Duration (Hours)",
        }
        help_texts = {
            "registration_answer_editing_hours": "Used only when editing is allowed for a set period. Choose 1–720 hours.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        policy = self.data.get(self.add_prefix("registration_answer_editing_policy")) if self.is_bound else self.initial.get("registration_answer_editing_policy")
        if self.is_bound and policy != ChallengeMonth.RegistrationAnswerEditingPolicy.TIMED:
            # Ignore irrelevant submitted durations; retain the saved/default duration.
            self.fields["registration_answer_editing_hours"].disabled = True

    def clean(self):
        cleaned = super().clean()
        if (
            cleaned.get("registration_answer_editing_policy")
            == ChallengeMonth.RegistrationAnswerEditingPolicy.TIMED
            and not cleaned.get("registration_answer_editing_hours")
        ):
            self.add_error("registration_answer_editing_hours", "Enter the number of hours Readers may edit answers.")
        return cleaned


class ChallengeTbrSettingsForm(forms.ModelForm):
    bingo_tbr_exclusive=forms.TypedChoiceField(label='Bingo and Personal TBR',
        choices=[('True','Exclusive'),('False','Non-exclusive')],coerce=lambda value:value=='True',
        help_text='Exclusive: one qualification per book. Non-exclusive: both may qualify independently. Earned credit is preserved.')

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        if self.is_bound and self.add_prefix('bingo_tbr_exclusive') not in self.data:
            self.data=self.data.copy()
            self.data[self.add_prefix('bingo_tbr_exclusive')]=str(self.instance.bingo_tbr_exclusive)

    class Meta:
        model = ChallengeMonth
        fields = ("tbr_enabled", "tbr_book_bonus_pages", "tbr_completion_bonus_pages", "bingo_tbr_exclusive")
        labels = {
            "tbr_enabled": "Enable Personal TBR",
            "tbr_book_bonus_pages": "Per-book TBR Bonus Pages",
            "tbr_completion_bonus_pages": "Full 9-Book TBR Completion Bonus Pages",
        }
        help_texts = {
            "tbr_enabled": "Readers may optionally submit up to 9 books during Challenge registration.",
            "tbr_book_bonus_pages": "Bonus awarded for each qualifying completed book from the Reader's locked Personal TBR.",
            "tbr_completion_bonus_pages": "Additional bonus awarded only when a Reader registered exactly 9 TBR books and completes all 9.",
        }


class ChallengeSignupQuestionForm(forms.Form):
    wording = forms.CharField(label="Question", max_length=240)
    question_type = forms.ChoiceField(label="Type", choices=ChallengeSignupQuestion.QuestionType.choices)
    is_required = forms.BooleanField(label="Required", required=False)
    choices_text = forms.CharField(
        label="Choices",
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text="For Single Choice or Multiple Choice, enter one choice per line (2–20 choices).",
    )

    def clean(self):
        cleaned = super().clean()
        question_type = cleaned.get("question_type")
        choices = [line.strip() for line in cleaned.get("choices_text", "").splitlines() if line.strip()]
        if len(choices) != len(set(choices)):
            self.add_error("choices_text", "Choices must be unique.")
        if len(choices) > 20:
            self.add_error("choices_text", "A question may have at most 20 choices.")
        if any(len(choice) > 120 for choice in choices):
            self.add_error("choices_text", "Each choice must be 120 characters or fewer.")
        choice_types = {
            ChallengeSignupQuestion.QuestionType.SINGLE_CHOICE,
            ChallengeSignupQuestion.QuestionType.MULTIPLE_CHOICE,
        }
        if question_type in choice_types and len(choices) < 2:
            self.add_error("choices_text", "Single Choice and Multiple Choice questions require at least two nonblank choices.")
        if question_type and question_type not in choice_types and choices:
            self.add_error("choices_text", "Choices are available only for Single Choice and Multiple Choice questions.")
        cleaned["choices"] = choices
        return cleaned


class ProgressCheckpointForm(forms.Form):
    checkpoint_id = forms.IntegerField(required=False, widget=forms.HiddenInput)
    scheduled_at = forms.DateTimeField(
        label="Checkpoint Date and Time",
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=MidnightDateTimeInput(),
    )
    threshold_percentage = forms.IntegerField(label="Threshold Percentage", min_value=1, max_value=100, initial=25)
    progress_basis = forms.ChoiceField(label="Progress Basis", choices=ProgressCheckpoint.ProgressBasis.choices)
    target_basis = forms.ChoiceField(label="Target Basis", choices=ProgressCheckpoint.TargetBasis.choices)
    fixed_target_pages = forms.IntegerField(label="Fixed Target Pages", min_value=1, required=False)

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("target_basis") == ProgressCheckpoint.TargetBasis.FIXED:
            if not cleaned.get("fixed_target_pages"):
                self.add_error("fixed_target_pages", "Enter a positive page target for a Fixed Target checkpoint.")
        else:
            cleaned["fixed_target_pages"] = None
        return cleaned


class BaseProgressCheckpointFormSet(BaseFormSet):
    ordering_widget = forms.HiddenInput
    deletion_widget = forms.HiddenInput

    def clean(self):
        super().clean()
        active = [form for form in self.forms if form.cleaned_data and not form.cleaned_data.get("DELETE")]
        if len(active) > 5:
            raise forms.ValidationError("A Challenge may have at most five progress checkpoints.")


ProgressCheckpointFormSet = formset_factory(
    ProgressCheckpointForm,
    formset=BaseProgressCheckpointFormSet,
    extra=0,
    can_order=True,
    can_delete=True,
    max_num=5,
    validate_max=True,
)


class BaseChallengeSignupQuestionFormSet(BaseFormSet):
    ordering_widget = forms.HiddenInput
    deletion_widget = forms.HiddenInput

    def clean(self):
        super().clean()
        active_forms = [
            form for form in self.forms
            if form.cleaned_data and not form.cleaned_data.get("DELETE")
        ]
        if len(active_forms) > 10:
            raise forms.ValidationError("A Challenge may have at most ten signup questions.")


ChallengeSignupQuestionFormSet = formset_factory(
    ChallengeSignupQuestionForm,
    formset=BaseChallengeSignupQuestionFormSet,
    extra=0,
    can_delete=True,
    can_order=True,
    max_num=10,
    validate_max=True,
)


class ChallengeRegistrationForm(forms.Form):
    discord_username = forms.CharField(
        label="Display Name",
        required=False,
        max_length=100,
        help_text="Your public name throughout Northbound.",
    )

    def __init__(self, *args, month, profile, enrollment=None, include_discord=True, answers_editable=True, **kwargs):
        super().__init__(*args, **kwargs)
        self.month = month
        self.profile = profile
        self.enrollment = enrollment
        self.questions = list(month.signup_questions.all())
        if not include_discord or profile.discord_username:
            self.fields.pop("discord_username")
        existing_answers = {
            answer.question_id: answer.value
            for answer in (enrollment.signup_answers.select_related("question") if enrollment else [])
        }
        for question in self.questions:
            field_name = f"question_{question.pk}"
            common = {"label": question.wording, "required": question.is_required}
            if question.question_type == ChallengeSignupQuestion.QuestionType.SHORT_TEXT:
                field = forms.CharField(max_length=500, **common)
            elif question.question_type == ChallengeSignupQuestion.QuestionType.NUMBER:
                field = forms.DecimalField(max_digits=14, decimal_places=2, **common)
            elif question.question_type == ChallengeSignupQuestion.QuestionType.SINGLE_CHOICE:
                field = forms.ChoiceField(choices=[(choice, choice) for choice in question.choices], **common)
            else:
                field = forms.MultipleChoiceField(
                    choices=[(choice, choice) for choice in question.choices],
                    widget=forms.CheckboxSelectMultiple,
                    **common,
                )
            if question.pk in existing_answers:
                field.initial = existing_answers[question.pk]
            field.disabled = not answers_editable
            self.fields[field_name] = field

    def save_profile_discord_username(self):
        if "discord_username" not in self.fields:
            return
        value = self.cleaned_data.get("discord_username", "")
        if value:
            self.profile.discord_username = value
            self.profile.save(update_fields=["discord_username"])

    def answer_value(self, question):
        value = self.cleaned_data.get(f"question_{question.pk}", "")
        if question.question_type == ChallengeSignupQuestion.QuestionType.NUMBER:
            return format(value, "f") if value is not None else ""
        return value

    def save_answers(self, enrollment):
        for question in self.questions:
            ChallengeSignupAnswer.objects.update_or_create(
                enrollment=enrollment,
                question=question,
                defaults={"value": self.answer_value(question)},
            )


class PersonalTbrRegistrationBookForm(forms.Form):
    catalog_selection = forms.CharField(required=False, widget=forms.HiddenInput())
    title_snapshot = forms.CharField(label="Title", max_length=300, required=False)
    author_snapshot = forms.CharField(label="Author", max_length=300, required=False)
    page_count_snapshot = forms.IntegerField(label="Page Count (Optional)", min_value=1, required=False)

    cover_url_snapshot = forms.URLField(
        label="Cover URL (Optional)", max_length=1000, required=False,
        validators=[URLValidator(schemes=["http", "https"])],
        help_text="Use an http:// or https:// image URL for a manual book. No upload is needed.",
        widget=forms.URLInput(attrs={"placeholder": "https://…"}),
    )

    def clean(self):
        cleaned = super().clean()
        signed_selection = cleaned.get("catalog_selection", "")
        title = cleaned.get("title_snapshot", "").strip()
        author = cleaned.get("author_snapshot", "").strip()
        page_count = cleaned.get("page_count_snapshot")
        cover_url = cleaned.get("cover_url_snapshot", "")
        if not signed_selection and not title and not author and page_count is None and not cover_url:
            cleaned["is_empty"] = True
            return cleaned
        if signed_selection:
            try:
                selection = signing.loads(
                    signed_selection,
                    salt="northbound.personal-tbr-selection",
                    max_age=86400,
                )
                selected = CatalogEdition.objects.select_related("book").get(pk=selection["selected"])
                scoring = CatalogEdition.objects.select_related("book").get(pk=selection["scoring"])
            except (signing.BadSignature, signing.SignatureExpired, CatalogEdition.DoesNotExist, KeyError, TypeError):
                raise forms.ValidationError("The Hardcover selection is invalid or expired. Search again or use manual entry.")
            if selected.book_id != scoring.book_id or not scoring.page_count:
                raise forms.ValidationError("Select a Hardcover edition with a usable page count.")
            cover_url = selection.get("cover_url", selected.book.cover_url)
            try:
                if cover_url:
                    URLValidator(schemes=["http", "https"])(cover_url)
            except forms.ValidationError:
                raise forms.ValidationError("The Hardcover cover URL is invalid. Search again or use manual entry.")
            cleaned.update({
                "catalog_book": selected.book,
                "catalog_edition": selected,
                "title_snapshot": selected.book.title,
                "author_snapshot": selected.book.author,
                "page_count_snapshot": scoring.page_count,
                "cover_url_snapshot": cover_url,
                "source_url_snapshot": selected.source_url or selected.book.source_url,
            })
        else:
            if not title:
                self.add_error("title_snapshot", "Enter a title or remove this book.")
            if not author:
                self.add_error("author_snapshot", "Enter an author or remove this book.")
            cleaned.update({
                "catalog_book": None,
                "catalog_edition": None,
                "title_snapshot": title,
                "author_snapshot": author,
                "cover_url_snapshot": cover_url,
                "source_url_snapshot": "",
            })
        cleaned["is_empty"] = False
        return cleaned


class BasePersonalTbrRegistrationBookFormSet(BaseFormSet):
    tbr_label = "Personal TBR"
    ordering_widget = forms.HiddenInput
    # Remove toggles checked state; a hidden text input never submits that state.
    deletion_widget = forms.CheckboxInput(attrs={"hidden": True})

    def clean(self):
        super().clean()
        if any(self.errors):
            return
        active = [
            form for form in self.forms
            if form.cleaned_data and not form.cleaned_data.get("DELETE") and not form.cleaned_data.get("is_empty")
        ]
        if len(active) > 9:
            raise forms.ValidationError(f"A {self.tbr_label} may contain at most nine books.")
        identities = set()
        catalog_ids = set()
        for form in active:
            identity = (
                normalize_book_identity(form.cleaned_data["title_snapshot"]),
                normalize_book_identity(form.cleaned_data["author_snapshot"]),
            )
            if identity in identities:
                raise forms.ValidationError(f"The same title and author cannot appear twice on your {self.tbr_label}.")
            identities.add(identity)
            catalog_book = form.cleaned_data.get("catalog_book")
            if catalog_book:
                if catalog_book.pk in catalog_ids:
                    raise forms.ValidationError(f"The same Hardcover book cannot appear twice on your {self.tbr_label}.")
                catalog_ids.add(catalog_book.pk)

    def book_values(self):
        active = [
            form for form in self.forms
            if form.cleaned_data and not form.cleaned_data.get("DELETE") and not form.cleaned_data.get("is_empty")
        ]
        active.sort(key=lambda form: form.cleaned_data.get("ORDER") or self.forms.index(form) + 1)
        return [
            {
                "position": position,
                "catalog_book": form.cleaned_data.get("catalog_book"),
                "catalog_edition": form.cleaned_data.get("catalog_edition"),
                "title_snapshot": form.cleaned_data["title_snapshot"],
                "author_snapshot": form.cleaned_data["author_snapshot"],
                "page_count_snapshot": form.cleaned_data.get("page_count_snapshot"),
                "cover_url_snapshot": form.cleaned_data.get("cover_url_snapshot", ""),
                "source_url_snapshot": form.cleaned_data.get("source_url_snapshot", ""),
            }
            for position, form in enumerate(active, start=1)
        ]


PersonalTbrRegistrationBookFormSet = formset_factory(
    PersonalTbrRegistrationBookForm,
    formset=BasePersonalTbrRegistrationBookFormSet,
    extra=9,
    can_delete=True,
    can_order=True,
    max_num=9,
    validate_max=True,
)


class StaffTbrBookEditForm(forms.Form):
    title = forms.CharField(label="Book title", max_length=300)
    author = forms.CharField(label="Book author", max_length=300)
    version = forms.CharField(widget=forms.HiddenInput)


class StaffChallengeTbrBookForm(PersonalTbrRegistrationBookForm):
    allow_identity_changes = False
    existing_selection = forms.CharField(required=False, widget=forms.HiddenInput())

    def __init__(self, *args, enrollment_id, **kwargs):
        super().__init__(*args, **kwargs)
        self.enrollment_id = enrollment_id

    def clean(self):
        cleaned = super().clean()
        value = cleaned.get("existing_selection")
        if value and not cleaned.get("catalog_selection") and not cleaned.get("is_empty"):
            from .models import PersonalTBRBook
            try:
                data = signing.loads(value, salt="staff-tbr-existing")
                book = PersonalTBRBook.objects.get(pk=data["book"], personal_tbr__enrollment_id=self.enrollment_id)
            except (signing.BadSignature, KeyError, TypeError, PersonalTBRBook.DoesNotExist):
                raise forms.ValidationError("The saved selection has changed. Reload this TBR.")
            if not self.allow_identity_changes and any(cleaned.get(field) != getattr(book, field) for field in ("title_snapshot", "author_snapshot")):
                raise forms.ValidationError("Use Edit Book to correct the title or author of an existing selection.")
            if all(cleaned.get(field) == getattr(book, field) for field in (
                "title_snapshot", "author_snapshot", "page_count_snapshot",
            )):
                cleaned.update({field: getattr(book, field) for field in (
                    "catalog_book", "catalog_edition", "source_url_snapshot",
                )})
                # Catalog snapshots are not editable through the manual URL field.
                # Omitted fields from older clients also retain their saved cover.
                if book.catalog_book_id or self.add_prefix("cover_url_snapshot") not in self.data:
                    cleaned["cover_url_snapshot"] = book.cover_url_snapshot
        return cleaned


class BaseStaffChallengeTbrBookFormSet(BasePersonalTbrRegistrationBookFormSet):
    tbr_label = "Challenge TBR"


StaffChallengeTbrBookFormSet = formset_factory(
    StaffChallengeTbrBookForm, formset=BaseStaffChallengeTbrBookFormSet,
    extra=9, can_delete=True, can_order=True, max_num=9, validate_max=True,
)


class ReaderChallengeTbrBookForm(StaffChallengeTbrBookForm):
    allow_identity_changes = True


ReaderChallengeTbrBookFormSet = formset_factory(
    ReaderChallengeTbrBookForm, formset=BaseStaffChallengeTbrBookFormSet,
    extra=9, can_delete=True, can_order=True, max_num=9, validate_max=True,
)


ReaderTbrEntryFormSet = formset_factory(
    ReaderChallengeTbrBookForm, formset=BaseStaffChallengeTbrBookFormSet,
    extra=1, can_delete=True, can_order=True, max_num=1, validate_max=True,
)



class MonthThemeForm(forms.ModelForm):
    class Meta:
        model = MonthTheme
        fields = ("name", "description", "starts_on", "ends_on", "bonus_pages", "bonus_percentage", "allow_stacking", "prompt", "is_active", "is_visible")
        labels = {"starts_on": "Starts On", "ends_on": "Ends On", "bonus_pages": "Bonus Pages", "allow_stacking": "Allow Stacking", "is_active": "Active", "is_visible": "Visible to Readers"}
        widgets = {"starts_on": forms.DateInput(attrs={"type": "date"}), "ends_on": forms.DateInput(attrs={"type": "date"}), "description": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, month=None, **kwargs):
        super().__init__(*args, **kwargs)
        if month:
            self.instance.month = month
        if self.instance.bonus_rule == MonthTheme.BonusRule.PERCENTAGE:
            self.fields.pop("bonus_pages")
            self.fields["bonus_percentage"].label = "Theme Bonus (%)"
            self.fields["bonus_percentage"].help_text = (
                "Percentage of the book's Approved Pages awarded as bonus pages. "
                "Each Theme bonus is rounded separately to the nearest whole page."
            )
            if self.instance.pk and (self.instance.bonus_rate_locked or self.instance.claims.exists()):
                self.fields["bonus_percentage"].disabled = True
                self.fields["bonus_percentage"].help_text += " Locked after the first Theme claim."
        else:
            self.fields.pop("bonus_percentage")
            self.fields["bonus_pages"].label = "Theme Bonus (legacy fixed pages)"


class GameForm(forms.ModelForm):
    class Meta:
        model = Game
        fields = ("name", "starts_at", "ends_at", "advertised_bonus_pages", "hide_until_opening", "hide_after_closing")
        labels = {
            "hide_until_opening": "Hide Until Opening",
            "hide_after_closing": "Hide After Closing",
            "starts_at": "Starts At",
            "ends_at": "Ends At",
            "advertised_bonus_pages": "Maximum Bonus Pages",
        }
        widgets = {
            "starts_at": MidnightDateTimeInput(),
            "ends_at": MidnightDateTimeInput(),
        }

    def __init__(self, *args, month=None, **kwargs):
        super().__init__(*args, **kwargs)
        if month:
            self.instance.month = month
        for field_name in ("starts_at", "ends_at"):
            self.fields[field_name].input_formats = ["%Y-%m-%dT%H:%M"]


class BotmBookForm(forms.ModelForm):
    catalog_selection = forms.CharField(required=False, widget=forms.HiddenInput())
    entry_mode = forms.CharField(required=False, widget=forms.HiddenInput())

    class Meta:
        model = BotmBook
        fields = (
            "position", "title_snapshot", "author_snapshot", "page_count_snapshot",
            "cover_url_snapshot", "source_url_snapshot", "bonus_pages", "is_optional",
        )
        labels = {
            "title_snapshot": "Title", "author_snapshot": "Author",
            "page_count_snapshot": "Page Count", "cover_url_snapshot": "Cover URL",
            "source_url_snapshot": "Source URL", "bonus_pages": "Per-book Bonus Pages",
            "is_optional": "Optional — Exclude from completion bonus requirements",
        }
        help_texts = {
            "bonus_pages": "Use 0 when this book has no bonus.",
            "is_optional": "Awards its configured individual bonus but is not required for the BOTM completion bonus.",
        }

    def __init__(self, *args, month, **kwargs):
        super().__init__(*args, **kwargs)
        self.month = month
        if self.instance.pk and self.instance.classification_locked:
            self.fields["is_optional"].disabled = True
            self.fields["is_optional"].help_text += " Classification is locked for this entry."
        self.fields["position"].widget = forms.Select(choices=[(value, value) for value in range(1, 10)])
        if not self.is_bound and not self.instance.pk:
            used = set(month.botm_books.filter(is_retired=False).values_list("position", flat=True))
            self.initial["position"] = next((value for value in range(1, 10) if value not in used), 1)
        if self.instance.pk and self.instance.catalog_book_id:
            self.fields["title_snapshot"].disabled = True
            self.fields["author_snapshot"].disabled = True
            self.fields["cover_url_snapshot"].disabled = True
            self.fields["source_url_snapshot"].disabled = True

    def clean(self):
        cleaned = super().clean()
        signed_selection = cleaned.get("catalog_selection")
        entry_mode = cleaned.get("entry_mode")
        if entry_mode == "catalog" and not signed_selection:
            raise forms.ValidationError(
                "The Hardcover selection was not retained. Select the edition again before saving."
            )
        if signed_selection:
            try:
                selection = signing.loads(signed_selection, salt="northbound.catalog-selection", max_age=86400)
                selected = CatalogEdition.objects.select_related("book").get(pk=selection["selected"])
                scoring = CatalogEdition.objects.select_related("book").get(pk=selection["scoring"])
            except (signing.BadSignature, signing.SignatureExpired, CatalogEdition.DoesNotExist, KeyError, TypeError):
                raise forms.ValidationError("The Hardcover selection is invalid or expired. Select the edition again or use manual entry.")
            if selected.book_id != scoring.book_id or not scoring.page_count:
                raise forms.ValidationError("Select a Hardcover edition with a usable positive page count.")
            self.instance.catalog_book = selected.book
            self.instance.catalog_edition = selected
            cleaned.update({
                "title_snapshot": selected.book.title,
                "author_snapshot": selected.book.author,
                "page_count_snapshot": scoring.page_count,
                "cover_url_snapshot": selected.book.cover_url,
                "source_url_snapshot": selected.source_url or selected.book.source_url,
            })
        elif not self.instance.pk:
            self.instance.catalog_book = None
            self.instance.catalog_edition = None
        if self.instance.pk and not self.instance.is_retired and cleaned.get("position") != self.initial.get("position", self.instance.position):
            # The service owns atomic position swaps; avoid rejecting the
            # transient occupied target during ModelForm constraint validation.
            self.instance.is_retired = True
        return cleaned

    def service_values(self):
        values = {
            field: self.cleaned_data[field]
            for field in self.Meta.fields
        }
        if self.cleaned_data.get("catalog_selection"):
            values.update({
                "catalog_book": self.instance.catalog_book,
                "catalog_edition": self.instance.catalog_edition,
            })
        return values


class BotmReactivateForm(forms.Form):
    position = forms.TypedChoiceField(
        choices=[(value, value) for value in range(1, 10)], coerce=int, label="Active Position"
    )


class GameRewardApplyForm(forms.Form):
    amount = forms.IntegerField(min_value=1, label="Amount")
    target_type = forms.ChoiceField(
        choices=(
            (GameRewardApplication.TargetType.TEAM_DIRECT, "Assign to Team"),
            (GameRewardApplication.TargetType.READER, "Assign to Individual"),
            (GameRewardApplication.TargetType.TEAM, "Assign to Team Members"),
            (GameRewardApplication.TargetType.CHALLENGE, "Assign to Challenge Members"),
        ),
        label="Apply To",
    )
    target_participant = forms.ModelChoiceField(
        queryset=Membership.objects.none(), required=False, label="Target Reader"
    )
    target_team = forms.ModelChoiceField(
        queryset=Team.objects.none(), required=False, label="Target Team"
    )
    reason = forms.CharField(label="Reason / Note", widget=forms.Textarea(attrs={"rows": 3}))
    idempotency_key = forms.UUIDField(widget=forms.HiddenInput())

    def __init__(self, *args, game, final_apply=False, host_teams=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.game = game
        self.fields["amount"].initial = game.advertised_bonus_pages
        participants = game.month.group.memberships.filter(is_active=True, user__is_superuser=False)
        teams = game.month.teams.all()
        if not final_apply:
            from .game_rewards import eligible_game_readers
            participants = eligible_game_readers(game.month)
            teams = teams.filter(is_archived=False)
        if host_teams is not None:
            self.fields["target_type"].choices = [
                choice for choice in self.fields["target_type"].choices
                if choice[0] != GameRewardApplication.TargetType.CHALLENGE
            ]
            participants = participants.filter(pk__in=game.month.team_assignments.filter(
                team_id__in=host_teams, ended_at__isnull=True,
            ).values("participant_id"))
            teams = teams.filter(pk__in=host_teams)
        self.fields["target_participant"].queryset = participants.select_related("user__northbound_profile", "group").order_by(public_name_order('user'), "pk")
        self.fields["target_team"].queryset = teams.order_by("name", "pk")

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount > self.game.advertised_bonus_pages:
            raise forms.ValidationError(
                f"Amount cannot exceed this Game's maximum of {self.game.advertised_bonus_pages} pages."
            )
        return amount

    def clean(self):
        cleaned = super().clean()
        target_type = cleaned.get("target_type")
        participant = cleaned.get("target_participant")
        team = cleaned.get("target_team")
        if target_type == GameRewardApplication.TargetType.READER:
            if not participant:
                self.add_error("target_participant", "Select a Reader.")
            if team:
                self.add_error("target_team", "Do not select a Team for an Individual reward.")
        elif target_type in {GameRewardApplication.TargetType.TEAM,GameRewardApplication.TargetType.TEAM_DIRECT}:
            if not team:
                self.add_error("target_team", "Select a Team.")
            if participant:
                self.add_error("target_participant", "Do not select a Reader for a Team reward.")
        elif target_type == GameRewardApplication.TargetType.CHALLENGE:
            if participant or team:
                raise forms.ValidationError("Challenge-wide rewards do not use a Reader or Team target.")
        return cleaned


class GameRewardVoidForm(forms.Form):
    reason = forms.CharField(
        label="Void Reason",
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Required. To correct this reward, void it and create a new application.",
    )


class CompetitionVisibilityForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Presentation-only labels keep historical model/migration choices intact.
        for name in ('team_standings_visibility', 'reader_scores_visibility'):
            self.fields[name].choices = [
                (value, 'Hosts + Floaters + Team Leaders' if value == 'hosts_leaders' else label)
                for value, label in self.fields[name].choices
            ]

    class Meta:
        model = ChallengeMonth
        fields = ("team_standings_visibility", "reader_scores_visibility")
        labels = {
            "team_standings_visibility": "Team Standings",
            "reader_scores_visibility": "Reader Scores",
        }
        help_texts = {
            "team_standings_visibility": "Controls which Challenge roles can see team totals and team comparisons. Hosts + Floaters + Team Leaders includes current Challenge Floaters and Team Leaders for their assigned team; administrative oversight is preserved.",
            "reader_scores_visibility": "Controls which Challenge roles can see individual Reader Base, Modifier, and Total scores. Hosts + Floaters + Team Leaders includes current Challenge Floaters and Team Leaders for their assigned team; administrative oversight is preserved.",
        }


class HostReviewAccessForm(forms.ModelForm):
    host_review_access = forms.ChoiceField(label='Host Review Access', choices=ChallengeMonth._meta.get_field('host_review_access').choices)

    class Meta:
        model = ChallengeMonth
        fields = ('host_review_access',)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.host_review_access is None:
            self.initial['host_review_access']='restricted'


class ChallengeHostAssignmentForm(forms.ModelForm):
    class Meta:
        model = ChallengeStaffAssignment
        fields = ("membership",)
        labels = {"membership": "Group Member"}

    def __init__(self, *args, month, **kwargs):
        super().__init__(*args, **kwargs)
        self.month = month
        active_host_ids = month.staff_assignments.filter(
            role=ChallengeStaffAssignment.Role.HOST,
            ended_at__isnull=True,
        ).values_list("membership_id", flat=True)
        active_floater_ids = month.staff_assignments.filter(
            role=ChallengeStaffAssignment.Role.FLOATER,
            ended_at__isnull=True,
        ).values_list("membership_id", flat=True)
        self.fields["membership"].queryset = month.group.memberships.filter(
            is_active=True,
            user__is_superuser=False,
        ).exclude(pk__in=active_host_ids).exclude(pk__in=active_floater_ids)

    def save(self, assigned_by, commit=True):
        assignment = super().save(commit=False)
        assignment.month = self.month
        assignment.role = ChallengeStaffAssignment.Role.HOST
        assignment.assigned_by = assigned_by
        if commit:
            assignment.save()
        return assignment


class ChallengeTeamLeaderAssignmentForm(forms.ModelForm):
    class Meta:
        model = ChallengeStaffAssignment
        fields = ("membership",)
        labels = {"membership": "Team Member"}

    def __init__(self, *args, team, **kwargs):
        super().__init__(*args, **kwargs)
        self.team = team
        active_leader_ids = team.staff_assignments.filter(
            role=ChallengeStaffAssignment.Role.TEAM_LEADER,
            ended_at__isnull=True,
        ).values_list("membership_id", flat=True)
        active_floater_ids = team.month.staff_assignments.filter(
            role=ChallengeStaffAssignment.Role.FLOATER,
            ended_at__isnull=True,
        ).values_list("membership_id", flat=True)
        assigned_ids = team.assignments.filter(
            participant__is_active=True,
            participant__user__is_superuser=False,
            participant__month_enrollments__month=team.month,
            participant__month_enrollments__is_active=True,
            ended_at__isnull=True,
        ).values_list("participant_id", flat=True)
        self.fields["membership"].queryset = team.month.group.memberships.filter(
            pk__in=assigned_ids,
        ).exclude(pk__in=active_leader_ids).exclude(pk__in=active_floater_ids)

    def save(self, assigned_by, commit=True):
        assignment = super().save(commit=False)
        assignment.month = self.team.month
        assignment.team = self.team
        assignment.role = ChallengeStaffAssignment.Role.TEAM_LEADER
        assignment.assigned_by = assigned_by
        if commit:
            assignment.save()
        return assignment


class ChallengeFloaterAssignmentForm(forms.ModelForm):
    class Meta:
        model = ChallengeStaffAssignment
        fields = ("membership",)
        labels = {"membership": "Group Member"}

    def __init__(self, *args, month, **kwargs):
        super().__init__(*args, **kwargs)
        self.month = month
        excluded_ids = month.enrollments.filter(is_active=True).values_list("participant_id", flat=True)
        active_staff_ids = month.staff_assignments.filter(
            role__in=(ChallengeStaffAssignment.Role.HOST, ChallengeStaffAssignment.Role.TEAM_LEADER, ChallengeStaffAssignment.Role.FLOATER),
            ended_at__isnull=True,
        ).values_list("membership_id", flat=True)
        self.fields["membership"].queryset = month.group.memberships.filter(
            is_active=True,
            user__is_superuser=False,
        ).exclude(pk__in=excluded_ids).exclude(pk__in=active_staff_ids)

    def save(self, assigned_by, commit=True):
        assignment = super().save(commit=False)
        assignment.month = self.month
        assignment.team = None
        assignment.role = ChallengeStaffAssignment.Role.FLOATER
        assignment.assigned_by = assigned_by
        if commit:
            assignment.save()
        return assignment


class TeamForm(forms.ModelForm):
    class Meta:
        model = Team
        fields = ("name", "color")
        widgets = {"color": forms.TextInput(attrs={"type": "color"})}


class MemberCreateForm(IdentifierValidationMixin, forms.Form):
    display_name = forms.CharField(label="Display Name", max_length=100)
    username = forms.CharField(max_length=150)
    email = forms.EmailField()
    role = forms.ChoiceField(choices=Membership.Role.choices, initial=Membership.Role.MEMBER)
    temporary_password = forms.CharField(label="Temporary Password", widget=forms.PasswordInput, min_length=12)

    def __init__(self, *args, can_assign_roles=False, **kwargs):
        super().__init__(*args, **kwargs)
        if not can_assign_roles:
            self.fields["role"].choices = [
                choice for choice in Membership.Role.choices if choice[0] != Membership.Role.OWNER
            ]

    def clean_username(self):
        username = self.cleaned_data["username"]
        if get_user_model().objects.filter(username=username).exists():
            raise forms.ValidationError("That username is already in use.")
        return username

    @transaction.atomic
    def save(self, group):
        lock_identifier_writes()
        validate_identifiers(self.cleaned_data["username"], self.cleaned_data["email"])
        user = get_user_model().objects.create_user(
            username=self.cleaned_data["username"],
            email=self.cleaned_data["email"],
            password=self.cleaned_data["temporary_password"],
        )
        from django.utils import timezone
        UserProfile.objects.update_or_create(user=user, defaults={"discord_username": self.cleaned_data["display_name"], "display_name_confirmed_at": timezone.now()})
        return Membership.objects.create(
            group=group,
            user=user,
            display_name=Membership.compatibility_display_name(user),
            role=self.cleaned_data["role"],
        )


class MembershipPermissionsForm(forms.Form):
    role = forms.ChoiceField(choices=Membership.Role.choices, help_text="The role supplies the default permission preset.")

    OVERRIDE_CHOICES = (
        ("inherit", "Use Role Default"),
        ("allow", "Allow"),
        ("deny", "Deny"),
    )

    def __init__(self, *args, membership, **kwargs):
        super().__init__(*args, **kwargs)
        self.membership = membership
        self.fields["role"].initial = membership.role
        for capability, label in DELEGABLE_CAPABILITIES.items():
            current = membership.permission_overrides.get(capability)
            initial = "inherit" if current is None else ("allow" if current else "deny")
            self.fields[capability] = forms.ChoiceField(
                label=label,
                choices=self.OVERRIDE_CHOICES,
                initial=initial,
            )

    def save(self):
        self.membership.role = self.cleaned_data["role"]
        # Only mutate capability keys represented by this form. Legacy,
        # deferred, or backup-restored keys require an explicit data migration
        # before they may be discarded.
        overrides = dict(self.membership.permission_overrides or {})
        for capability in DELEGABLE_CAPABILITIES:
            value = self.cleaned_data[capability]
            if value == "inherit":
                overrides.pop(capability, None)
            else:
                overrides[capability] = value == "allow"
        self.membership.permission_overrides = overrides
        self.membership.save(update_fields=["role", "permission_overrides"])
        return self.membership


class TeamAssignmentForm(forms.ModelForm):
    class Meta:
        model = TeamAssignment
        fields = ("participant", "team")

    def __init__(self, *args, month, actor=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.month = month
        assigned_ids = month.team_assignments.filter(ended_at__isnull=True).values_list("participant_id", flat=True)
        self.fields["participant"].queryset = month.group.memberships.filter(is_active=True, user__is_superuser=False).filter(pk__in=month.enrollments.filter(is_active=True).values("participant_id")).exclude(pk__in=assigned_ids)
        if actor is not None:
            from .permissions import restricted_host_team_ids
            if restricted_host_team_ids(actor, month) is not None:
                self.fields["participant"].queryset = self.fields["participant"].queryset.exclude(user=actor)
        self.fields["team"].queryset = month.teams.filter(is_archived=False)

    def clean(self):
        cleaned = super().clean()
        participant = cleaned.get("participant")
        if participant and self.month.staff_assignments.filter(
            membership=participant,
            role=ChallengeStaffAssignment.Role.FLOATER,
            ended_at__isnull=True,
        ).exists():
            self.add_error("participant", "End this member's active Floater assignment before assigning them to a team.")
        if participant and self.month.registration_agreement_enabled and not self.month.enrollments.filter(participant=participant).exists():
            self.add_error('participant', 'This Reader must self-register and accept the Challenge Agreement before being added.')
        return cleaned

    def save(self, actor, commit=True):
        assignment = super().save(commit=False)
        assignment.month = self.month
        if commit:
            from .participation import assign_participant_to_team

            assignment, _, _ = assign_participant_to_team(
                month=self.month,
                participant=assignment.participant,
                team=assignment.team,
                actor=actor,
            )
        return assignment


class MonthEnrollmentForm(forms.Form):
    participant = forms.ModelChoiceField(queryset=Membership.objects.none())
    team = forms.ModelChoiceField(queryset=Team.objects.none(), required=False, help_text="Optional. The participant can be assigned to a team later.")

    def __init__(self, *args, month, **kwargs):
        super().__init__(*args, **kwargs)
        self.month = month
        enrolled_ids = month.enrollments.filter(is_active=True).values_list("participant_id", flat=True)
        self.fields["participant"].queryset = month.group.memberships.filter(is_active=True, user__is_superuser=False).exclude(pk__in=enrolled_ids)
        self.fields["team"].queryset = month.teams.all()

    def clean(self):
        cleaned = super().clean()
        participant = cleaned.get("participant")
        if participant and self.month.staff_assignments.filter(
            membership=participant,
            role=ChallengeStaffAssignment.Role.FLOATER,
            ended_at__isnull=True,
        ).exists():
            self.add_error("participant", "End this member's active Floater assignment before enrolling them as a Reader.")
        if participant and self.month.registration_agreement_enabled and not self.month.enrollments.filter(participant=participant).exists():
            self.add_error('participant', 'This Reader must self-register and accept the Challenge Agreement before being added.')
        return cleaned

    def save(self, enrolled_by=None, commit=True):
        from .participation import activate_participation, assign_participant_to_team

        participant = self.cleaned_data["participant"]
        team = self.cleaned_data.get("team")
        if team:
            _, enrollment, _ = assign_participant_to_team(
                month=self.month,
                participant=participant,
                team=team,
                actor=enrolled_by,
                allow_enrollment=True,
            )
        else:
            enrollment, _, _ = activate_participation(
                month=self.month,
                participant=participant,
                actor=enrolled_by,
                origin=MonthEnrollment.Origin.STAFF,
            )
        return enrollment


class MonthParticipantEditForm(forms.Form):
    team = forms.ModelChoiceField(queryset=Team.objects.none(), required=False, help_text="Leave blank to keep the participant enrolled without a team.")

    def __init__(self, *args, enrollment, **kwargs):
        super().__init__(*args, **kwargs)
        self.enrollment = enrollment
        self.fields["team"].queryset = enrollment.month.teams.filter(is_archived=False)
        assignment = TeamAssignment.objects.filter(
            month=enrollment.month,
            participant=enrollment.participant,
            ended_at__isnull=True,
        ).first()
        self.fields["team"].initial = assignment.team_id if assignment else None

    def save(self, actor=None):
        team = self.cleaned_data.get("team")
        from .participation import assign_participant_to_team, end_team_assignment

        assignment = TeamAssignment.objects.filter(
            month=self.enrollment.month,
            participant=self.enrollment.participant,
            ended_at__isnull=True,
        ).first()
        previous_team = assignment.team if assignment else None
        if team:
            assign_participant_to_team(
                month=self.enrollment.month,
                participant=self.enrollment.participant,
                team=team,
                actor=actor,
            )
        elif assignment:
            end_team_assignment(
                assignment=assignment,
                actor=actor,
                reason="staff left the Reader unassigned",
                ordinary_staff_change=True,
            )
        return previous_team, team


class MembershipRoleForm(forms.ModelForm):
    class Meta:
        model = Membership
        fields = ("role", "is_active")


class ThemeEligibilityWidget(forms.CheckboxSelectMultiple):
    """Hide unavailable Themes while retaining historical claim context."""
    option_template_name = 'core/widgets/theme_option.html'

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex, attrs)
        theme = getattr(value, 'instance', None)
        if theme:
            option['attrs'].update({'data-theme-start': theme.starts_on.isoformat(),
                                    'data-theme-end': theme.ends_on.isoformat()})
            option['window'] = f'{theme.starts_on:%b %d, %Y} – {theme.ends_on:%b %d, %Y}, inclusive'
            completed = getattr(self, 'completed_on', None)
            eligible = completed and theme.starts_on.isoformat() <= completed <= theme.ends_on.isoformat()
            historical = theme.pk in getattr(self, 'historical_theme_ids', set())
            if historical:
                option['attrs']['data-theme-historical'] = 'true'
            option['hidden'] = not eligible and not historical
            if not eligible:
                if not (selected and historical):
                    option['attrs']['disabled'] = True
                option['reason'] = ('Existing claim: unavailable for this completion date. Change the date or explicitly remove the claim before saving.'
                                    if historical else 'Choose a completion date first.' if not completed else 'Unavailable for this completion date.')
        return option


class BookSubmissionForm(forms.ModelForm):
    catalog_selection = forms.CharField(required=False, widget=forms.HiddenInput())
    themes = forms.ModelMultipleChoiceField(queryset=MonthTheme.objects.none(), required=False, widget=ThemeEligibilityWidget, label="Theme Claims")

    class Meta:
        model = BookSubmission
        fields = ("title", "author", "book_format", "started_on", "completed_on", "submitted_pages", "reference_url", "notes")
        labels = {"book_format": "Book Format", "started_on": "Started On", "completed_on": "Completed On", "submitted_pages": "Submitted Pages", "reference_url": "Reference Link"}
        help_texts = {"reference_url": "Optional. Link to the exact edition or another page that helps reviewers verify the page count."}
        widgets = {"started_on": forms.DateInput(attrs={"type": "date"}), "completed_on": forms.DateInput(attrs={"type": "date"}), "notes": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, month=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.month = month
        if month:
            self.instance.month = month
            completion = self.fields["completed_on"]
            if month.starts_on:
                completion.widget.attrs["min"] = month.starts_on.isoformat()
            if month.ends_on:
                completion.widget.attrs["max"] = month.ends_on.isoformat()
            if month.starts_on and month.ends_on:
                completion.help_text = (
                    f"Complete the book from {month.starts_on:%B %d, %Y} through "
                    f"{month.ends_on:%B %d, %Y}, inclusive."
                )
            else:
                completion.help_text = "The Challenge schedule must be configured before accepting submissions."
            date_value = self.data.get(self.add_prefix('completed_on')) if self.is_bound else self.initial.get('completed_on')
            self.fields['themes'].widget.completed_on = str(date_value or '')
            themes = month.themes.filter(is_active=True, is_visible=True)
            self.fields["themes"].queryset = themes
            for theme in themes.exclude(prompt=""):
                self.fields[f"theme_response_{theme.pk}"] = forms.CharField(
                    label=theme.prompt,
                    required=False,
                    widget=forms.Textarea(attrs={"rows": 2, "data-theme-response": theme.pk}),
                )

        from .prompt_reservations import configure_form
        configure_form(self)

    def clean(self):
        cleaned = super().clean()
        from .prompt_reservations import validate_form
        validate_form(self, cleaned)
        themes = list(cleaned.get("themes") or [])
        completed_on = cleaned.get("completed_on")
        if completed_on:
            if self.month and self.month.starts_on and self.month.ends_on and not (
                self.month.starts_on <= completed_on <= self.month.ends_on
            ):
                self.add_error("completed_on", "Completion date must fall inside the challenge month.")
            for theme in themes:
                if not (theme.starts_on <= completed_on <= theme.ends_on):
                    self.add_error("themes", f"{theme.name} only applies from {theme.starts_on} through {theme.ends_on}.")
                if theme.prompt and not cleaned.get(f"theme_response_{theme.pk}", "").strip():
                    self.add_error(f"theme_response_{theme.pk}", "Answer this prompt to claim the theme.")
        if len(themes) > 1 and any(not theme.allow_stacking for theme in themes):
            self.add_error("themes", "A selected theme cannot be stacked with another theme on the same book.")
        signed_selection = cleaned.get("catalog_selection")
        if not signed_selection:
            self.instance.catalog_book = None
            self.instance.catalog_edition = None
            self.instance.scoring_catalog_edition = None
            self.instance.metadata_pages = None
            self.instance.verification_method = BookSubmission.VerificationMethod.MANUAL
            return cleaned
        try:
            selection = signing.loads(signed_selection, salt="northbound.catalog-selection", max_age=86400)
            selected = CatalogEdition.objects.select_related("book").get(pk=selection["selected"])
            scoring = CatalogEdition.objects.select_related("book").get(pk=selection["scoring"])
        except (signing.BadSignature, signing.SignatureExpired, CatalogEdition.DoesNotExist, KeyError, TypeError):
            raise forms.ValidationError("The Hardcover selection is invalid or expired. Select the edition again or use manual entry.")
        if selected.book_id != scoring.book_id or not scoring.page_count:
            raise forms.ValidationError("The Hardcover scoring edition is not valid for this book.")
        method = selection.get("method")
        if method not in {BookSubmission.VerificationMethod.HARDCOVER, BookSubmission.VerificationMethod.HARDCOVER_AUDIO}:
            raise forms.ValidationError("The Hardcover verification method is invalid.")
        selected_format = selected.format_name.casefold()
        if "audio" in selected_format or selected.audio_seconds:
            book_format = BookSubmission.Format.AUDIO
        elif "paperback" in selected_format:
            book_format = BookSubmission.Format.PAPERBACK
        elif "hardcover" in selected_format or "hardback" in selected_format:
            book_format = BookSubmission.Format.HARDCOVER
        elif any(value in selected_format for value in ("ebook", "e-book", "kindle", "digital")):
            book_format = BookSubmission.Format.EBOOK
        else:
            book_format = BookSubmission.Format.OTHER
        cleaned.update({
            "title": selected.book.title,
            "author": selected.book.author,
            "book_format": book_format,
            "submitted_pages": scoring.page_count,
            "reference_url": selected.source_url,
        })
        self.instance.catalog_book = selected.book
        self.instance.catalog_edition = selected
        self.instance.scoring_catalog_edition = scoring
        self.instance.metadata_pages = scoring.page_count
        self.instance.reference_url = selected.source_url
        self.instance.verification_url = scoring.source_url
        self.instance.verification_method = method
        self.instance.status = BookSubmission.Status.APPROVED
        self.instance.approved_pages = scoring.page_count
        return cleaned

    def save_theme_claims(self, submission):
        claims = []
        for theme in self.cleaned_data.get("themes") or []:
            claim = ThemeClaim.objects.create(submission=submission, theme=theme, response=self.cleaned_data.get(f"theme_response_{theme.pk}", "").strip())
            claims.append(claim)
        return claims


class CorrectionEditionChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, edition):
        return f"{edition.book.title} — {edition.format_name or 'Edition'} (Hardcover #{edition.provider_edition_id})"


class SubmissionCorrectionForm(BookSubmissionForm):
    association_mode = forms.ChoiceField(choices=[('update', 'Associate and Update'), ('only', 'Associate Only')],
        required=False, initial='update', help_text='Associate Only preserves existing titles, pages, matching awards and scoring. It cannot be combined with other corrections.')
    preview_token = forms.CharField(required=False, widget=forms.HiddenInput())
    confirm_approved = forms.BooleanField(required=False, widget=forms.HiddenInput(), label='Confirm changes to this approved submission and its displayed scoring impact')
    confirm_work = forms.BooleanField(required=False, widget=forms.HiddenInput(), label='Confirm association with a different Hardcover work')
    confirm_theme_removal = forms.BooleanField(required=False, widget=forms.HiddenInput(),
        label='Confirm removal of existing Theme claims',
        help_text='Required only when removing an existing selection, including one cleared by a date change. Claim history is retained; applicable scores may change.')
    version = forms.CharField(widget=forms.HiddenInput())
    edition = CorrectionEditionChoiceField(queryset=CatalogEdition.objects.none(), required=False,
        empty_label="Keep current edition", label="Hardcover Edition", widget=forms.HiddenInput(),
        help_text="Choose a different saved edition to change the association. Leaving this blank keeps the current edition. A different edition supplies its current title, author and pages unless you enter corrections.")
    manual_page_override = forms.BooleanField(required=False, label="Use a manual page count (not Hardcover-verified)",
        help_text="Changing the page count is a manual override. Select this to use the entered count for a different edition, even when the number is unchanged.")

    class Meta(BookSubmissionForm.Meta):
        fields = ("title", "author", "completed_on", "submitted_pages")
        labels = {**BookSubmissionForm.Meta.labels, "submitted_pages": "Page Count"}

    def __init__(self, *args, **kwargs):
        submission = kwargs['instance']
        self.original_completion = submission.completed_on
        self.original_status = submission.status
        self.original_pages = submission.approved_pages if submission.approved_pages is not None else submission.submitted_pages
        self.original_edition_id = submission.catalog_edition_id
        self.original_text = {name: getattr(submission, name) for name in ("title", "author")}
        super().__init__(*args, **kwargs)
        self.fields.pop('catalog_selection')
        chosen = self.data.get('edition', '') if self.is_bound else self.original_edition_id
        ids = [self.original_edition_id] if self.original_edition_id else []
        if str(chosen).isdecimal(): ids.append(int(chosen))
        self.fields['edition'].queryset = CatalogEdition.objects.filter(
            pk__in=ids, provider='hardcover', book__provider='hardcover').select_related('book')
        self.initial['edition'] = self.original_edition_id
        self.initial['submitted_pages'] = self.original_pages
        self.initial['manual_page_override'] = False
        claims = {claim.theme_id: claim for claim in submission.theme_claims.select_related('theme')}
        self.fields['themes'].widget.historical_theme_ids = set(claims)
        from django.db.models import Q
        themes = self.month.themes.filter(Q(is_active=True, is_visible=True) | Q(pk__in=claims)).distinct()
        self.fields['themes'].queryset = themes
        self.original_theme_ids = {key for key, claim in claims.items() if claim.status != 'rejected'}
        self.initial['themes'] = list(self.original_theme_ids)
        for theme in themes.exclude(prompt=''):
            name = f'theme_response_{theme.pk}'
            if name not in self.fields:
                self.fields[name] = forms.CharField(label=theme.prompt, required=False,
                    widget=forms.Textarea(attrs={'rows': 2}))
            if theme.pk in claims:
                self.initial[name] = claims[theme.pk].response
                self.fields[name].disabled = True
                self.fields[name].help_text = 'The existing claim response is preserved.'
        # Validation of a pending/rejected historical Hardcover row must not
        # force automatic approval. The engine alone persists status changes.
        if self.original_status != 'approved': self.instance.verification_method = 'manual'
        self.order_fields(['version', 'title', 'author', 'edition', 'completed_on', 'submitted_pages', 'manual_page_override', 'themes', 'confirm_theme_removal'])

    def clean(self):
        cleaned = forms.ModelForm.clean(self)
        from .prompt_reservations import validate_form
        validate_form(self, cleaned)
        completed = cleaned.get('completed_on')
        if completed and self.month.starts_on and self.month.ends_on and not self.month.starts_on <= completed <= self.month.ends_on:
            self.add_error('completed_on', 'Completion date must fall inside the challenge month.')
        for theme in cleaned.get('themes') or []:
            if completed and not theme.starts_on <= completed <= theme.ends_on:
                self.add_error('themes', f'{theme.name} only applies from {theme.starts_on} through {theme.ends_on}.')
        return cleaned

    def correction_changes(self):
        edition = self.cleaned_data.get('edition')
        if self.cleaned_data.get('association_mode') == 'only' and (
                edition is None or edition.pk == self.original_edition_id):
            raise forms.ValidationError('Associate Only requires a new Hardcover edition. Search and select an edition before previewing.')
        values = {'completed_on': self.cleaned_data['completed_on']}
        for name in ('title', 'author'):
            if self.cleaned_data[name] != self.original_text[name]:
                values[name] = self.cleaned_data[name]
        values['theme_ids'] = [theme.pk for theme in self.cleaned_data['themes']]
        values['theme_responses'] = {theme.pk: self.cleaned_data.get(f'theme_response_{theme.pk}', '')
                                    for theme in self.cleaned_data['themes']}
        edition = self.cleaned_data.get('edition')
        if edition is not None and edition.pk != self.original_edition_id:
            values['catalog_edition_id'] = edition.pk
            values['association_mode'] = self.cleaned_data.get('association_mode') or 'update'
        if self.cleaned_data['manual_page_override'] or self.cleaned_data['submitted_pages'] != self.original_pages:
            values['page_count'] = self.cleaned_data['submitted_pages']
        if values.get('association_mode') == 'only':
            if self.cleaned_data['submitted_pages'] == self.original_pages:
                values.pop('page_count', None)
            if (any(name in values for name in ('title', 'author', 'page_count'))
                    or values['completed_on'] != self.original_completion
                    or set(values['theme_ids']) != self.original_theme_ids):
                raise forms.ValidationError('Associate Only cannot be combined with other corrections.')
            values = {key: values[key] for key in ('catalog_edition_id', 'association_mode')}
        from .prompt_reservations import form_selections
        values.update({kind+'_prompt_id':pk for kind,pk in form_selections(self).items()})
        decisions={kind:self.cleaned_data['prompt_decision_'+kind] for kind in ('bingo','scavenger') if self.cleaned_data.get('prompt_decision_'+kind)}
        if decisions:values['prompt_decisions']=decisions
        reasons={kind:self.cleaned_data.get('prompt_rejection_reason_'+kind,'') for kind in decisions}
        if reasons:values['prompt_rejection_reasons']=reasons
        return values

    def save(self, *args, **kwargs):
        raise TypeError('Submission corrections must be saved through the correction service.')


class FocusedSubmissionCorrectionForm(SubmissionCorrectionForm):
    """Focused presentation and strict POST/payload scope over the existing form."""

    def __init__(self, *args, workflow, **kwargs):
        self.workflow = workflow
        super().__init__(*args, **kwargs)
        common = {'version', 'preview_token', 'confirm_approved'}
        if workflow == 'book':
            allowed = common | {'title', 'author', 'edition', 'association_mode', 'confirm_work'}
            self.fields['association_mode'].choices = [
                ('', 'Choose an operation'), ('only', 'Link Only'), ('update', 'Update Book Information')]
            self.fields['association_mode'].initial = ''
            self.fields['association_mode'].help_text = (
                'Link Only preserves pages and awards. Update Book Information may replace identity, pages and credit.')
        elif workflow == 'pages':
            self.fields['themes'].widget.completed_on = self.original_completion.isoformat()
            allowed = common | {'submitted_pages', 'manual_page_override', 'themes', 'confirm_theme_removal'}
            allowed |= {name for name in self.fields if name.startswith('theme_response_')}
        else:
            raise ValueError('Unknown focused correction workflow.')
        for name in list(self.fields):
            if name not in allowed:
                self.fields.pop(name)

    def clean(self):
        cleaned = super().clean()
        if self.is_bound and set(self.data) - set(self.fields) - {'csrfmiddlewaretoken'}:
            raise forms.ValidationError('This workflow does not accept those fields. Use Advanced Corrections for combined changes.')
        edition = cleaned.get('edition')
        if (self.workflow == 'book' and edition and edition.pk != self.original_edition_id
                and not cleaned.get('association_mode')):
            self.add_error('association_mode', 'Choose Link Only or Update Book Information for the selected edition.')
        if (self.workflow == 'book' and not cleaned.get('association_mode')
                and any(cleaned.get(name, self.original_text[name]) != self.original_text[name]
                        for name in ('title', 'author'))):
            self.add_error('association_mode', 'Choose Update Book Information to apply title or author changes.')
        return cleaned

    def correction_changes(self):
        claims = list(self.instance.theme_claims.select_related('theme'))
        defaults = {
            'title': self.original_text['title'], 'author': self.original_text['author'],
            'completed_on': self.original_completion, 'submitted_pages': self.original_pages,
            'manual_page_override': False, 'themes': [c.theme for c in claims if c.status != 'rejected'],
        }
        for name, value in defaults.items():
            self.cleaned_data.setdefault(name, value)
        for claim in claims:
            self.cleaned_data.setdefault(f'theme_response_{claim.theme_id}', claim.response)
        changes = super().correction_changes()
        if self.workflow == 'book' and self.cleaned_data.get('association_mode') == 'update':
            changes['association_mode'] = 'update'
        allowed = ({'title', 'author', 'catalog_edition_id', 'association_mode'} if self.workflow == 'book'
                   else {'page_count', 'theme_ids', 'theme_responses'})
        return {key: value for key, value in changes.items() if key in allowed}


class SubmissionReviewForm(forms.ModelForm):
    rejection_reason=forms.CharField(required=False,max_length=4000,label='Reason for rejecting this book submission',help_text='Visible to the Reader. Explain what needs correction.',widget=forms.Textarea(attrs={'rows':2}))

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.original_status=self.instance.status

    def clean(self):
        data=super().clean()
        if data.get('status')=='rejected' and self.original_status!='rejected':
            from .reader_rejections import validate_reason
            try:data['rejection_reason']=validate_reason(data.get('rejection_reason',''))
            except ValidationError as exc:self.add_error('rejection_reason',exc)
        return data

    def save(self,commit=True):
        obj=super().save(commit=False);obj._rejection_reason=self.cleaned_data.get('rejection_reason','')
        if commit:obj.save()
        return obj

    class Meta:
        model = BookSubmission
        fields = ("approved_pages", "status", "verification_url", "review_notes", "rejection_reason")
        labels = {"approved_pages": "Approved Pages", "verification_url": "Verification Link", "review_notes": "Review Notes"}
        help_texts = {"verification_url": "Optional. Add the source used to verify the approved page count."}
        widgets = {"review_notes": forms.Textarea(attrs={"rows": 3})}


class ThemeClaimReviewForm(forms.ModelForm):
    rejection_reason=forms.CharField(required=False,max_length=4000,label='Reason this book does not qualify for the selected Theme',help_text='Visible to the Reader.',widget=forms.Textarea(attrs={'rows':2}))

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.original_status=self.instance.status

    def clean(self):
        data=super().clean()
        if data.get('status')=='rejected' and self.original_status!='rejected' and self.data.get('status')!='rejected':
            from .reader_rejections import validate_reason
            try:data['rejection_reason']=validate_reason(data.get('rejection_reason',''))
            except ValidationError as exc:self.add_error('rejection_reason',exc)
        return data

    def save(self,commit=True):
        obj=super().save(commit=False);obj._rejection_reason=self.cleaned_data.get('rejection_reason','')
        if commit:obj.save()
        return obj

    class Meta:
        model = ThemeClaim
        fields = ("status","rejection_reason")


class BookAuditReviewForm(SubmissionReviewForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.original_pages = self.instance.approved_pages
        self.fields['status'].widget = forms.RadioSelect()
        if self.original_status == 'pending' and self.data.get(self.add_prefix('status')) == 'pending':
            self.data = self.data.copy()
            self.data[self.add_prefix('status')] = ''
        choices = list(self.fields['status'].choices)
        self.fields['status'].choices = [('', 'Leave unchanged')] + [(v, label) for v, label in choices if v and v != self.original_status]
        self.fields['status'].required = False
        self.initial['status'] = ''

    def clean_status(self):
        return self.cleaned_data.get('status') or self.original_status


    def clean(self):
        data = super().clean()
        if data.get('status') != 'approved':
            data['approved_pages'] = self.original_pages
        return data


class BookAuditThemeForm(ThemeClaimReviewForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.original_status == 'pending' and self.data.get(self.add_prefix('status')) == 'pending':
            self.data = self.data.copy()
            self.data[self.add_prefix('status')] = ''
        self.fields['status'].widget = forms.RadioSelect()
        self.fields['status'].choices = [
            ('', 'Leave unchanged'), ('approved', 'Approve qualification'), ('rejected', 'Reject qualification')]
        self.fields['status'].required = False
        self.initial['status'] = ''

    def clean_status(self):
        return self.cleaned_data.get('status') or self.original_status

    def clean(self):
        data = super().clean()
        if data.get('status') == 'rejected' and self.original_status != 'rejected':
            from .reader_rejections import validate_reason
            try: data['rejection_reason'] = validate_reason(data.get('rejection_reason', ''))
            except ValidationError as exc: self.add_error('rejection_reason', exc)
        return data


class ImmersiveSubmissionForm(BookSubmissionForm):
    immersive_request = forms.BooleanField(required=False,
        label='I read and listened to this book (Immersive Reading)')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        field = self.fields['immersive_request']
        if self.month.immersive_enabled:
            field.help_text = f'Request an additional {self.month.immersive_bonus_percent}% of approved base pages. This bonus requires separate staff approval.'
        else:
            field.widget = forms.HiddenInput()


class ImmersiveSettingsForm(forms.ModelForm):
    class Meta:
        model = ChallengeMonth
        fields = ('immersive_enabled', 'immersive_bonus_percent')
        labels = {'immersive_enabled': 'Enable Immersive Reading', 'immersive_bonus_percent': 'Immersive Bonus Percentage'}
        widgets = {'immersive_bonus_percent': forms.NumberInput(attrs={'min': 0, 'max': 200})}
