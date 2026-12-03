"""G6C: concise residual interfaces without changing permissions or domain state."""
from types import SimpleNamespace
from unittest.mock import patch
from django.test import TestCase,SimpleTestCase,override_settings
from django.template.loader import render_to_string
from django.urls import reverse
from . import test_immersive_ui as immersive
from . import test_tbr_compact_ui as tbr
from . import test_tbr_presentation as presentation
from . import test_prompt_foundations as prompts
from .models import ChallengeMonth,PersonalTBRBook,PersonalTBR,AuditEvent,ModifierProvenance

class LegacyImmersiveUsabilityTests(TestCase):
    setUp=immersive.ImmersiveInterfaceTests.setUp
    actor=immersive.ImmersiveInterfaceTests.actor
    submission=immersive.ImmersiveInterfaceTests.submission
    enable=immersive.ImmersiveInterfaceTests.enable
    request=immersive.ImmersiveInterfaceTests.request
    approve=immersive.ImmersiveInterfaceTests.approve
    source=immersive.ImmersiveInterfaceTests.source
    route=immersive.ImmersiveInterfaceTests.route
    def test_completed_initial_approval_needs_no_extra_acknowledgment(self):
        self.enable();claim=self.request();ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed')
        self.client.force_login(self.host);url=self.route('immersive-action',claim.pk,'approve')
        page=self.client.get(url);self.assertNotIn('confirm',page.context['form'].fields)
        self.assertContains(page,'Approved Pages');self.assertNotContains(page,'Confirm Approve')
        self.assertEqual(self.client.post(url,{}).status_code,302)
        claim.refresh_from_db();self.assertEqual(claim.status,'approved');self.assertEqual(claim.reviewed_by_id,self.host.pk)
    def test_historical_revocation_note_optional_confirmation_retained_and_history_attributed(self):
        self.enable();claim=self.approve(self.request());earned=(claim.reviewed_by_id,claim.reviewed_at,claim.captured_percent,claim.awarded_pages)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed');self.client.force_login(self.host)
        url=self.route('immersive-action',claim.pk,'revoke');page=self.client.get(url)
        self.assertFalse(page.context['form'].fields['reason'].required)
        self.assertIn('confirm',page.context['form'].fields)
        self.assertEqual(self.client.post(url,{}).status_code,200);self.assertTrue(self.source(claim).is_active)
        self.assertEqual(self.client.post(url,{'confirm':'on'}).status_code,302)
        claim.refresh_from_db();self.assertEqual(claim.status,'revoked');self.assertEqual(claim.revoked_by_id,self.host.pk)
        self.assertEqual(claim.revocation_reason,'');self.assertFalse(self.source(claim).is_active)
        self.assertEqual((claim.reviewed_by_id,claim.reviewed_at,claim.captured_percent,claim.awarded_pages),earned)
    def test_rejection_keeps_required_reader_explanation_without_extra_checkbox(self):
        self.enable();claim=self.request();ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed')
        self.client.force_login(self.host);url=self.route('immersive-action',claim.pk,'reject')
        page=self.client.get(url);self.assertTrue(page.context['form'].fields['reason'].required)
        self.assertNotIn('confirm',page.context['form'].fields)
        self.assertEqual(self.client.post(url,{}).status_code,200)
        claim.refresh_from_db();self.assertEqual(claim.status,'pending')
        self.assertEqual(self.client.post(url,{'reason':'The book does not meet this qualification.'}).status_code,302)
    def test_reader_cannot_use_simplified_staff_actions(self):
        self.enable();claim=self.request();self.client.force_login(self.reader.user)
        before=list(ModifierProvenance.objects.values())
        self.assertEqual(self.client.post(self.route('immersive-action',claim.pk,'approve'),{}).status_code,403)
        claim.refresh_from_db();self.assertEqual(claim.status,'pending');self.assertEqual(before,list(ModifierProvenance.objects.values()))
    def test_withdrawal_keeps_existing_confirmation_and_original_request(self):
        self.enable();claim=self.request();self.client.force_login(self.reader.user)
        url=self.route('immersive-action',claim.pk,'withdraw')
        self.assertIn('confirm',self.client.get(url).context['form'].fields)
        self.assertEqual(self.client.post(url,{}).status_code,200)
        claim.refresh_from_db();self.assertEqual(claim.status,'pending')

class ReaderTbrResidualTests(TestCase):
    setUp=tbr.ReaderCompactTests.setUp
    get=tbr.ReaderCompactTests.get
    action_url=tbr.ReaderCompactTests.action_url
    def test_full_list_shows_one_capacity_summary_with_existing_actions_and_identities(self):
        self.tbr.confirmed_at=None  # Populate the synthetic list before its rendered confirmed state.
        for n in (2,4,5,6,7,8,9):PersonalTBRBook.objects.create(personal_tbr=self.tbr,position=n,title_snapshot='Book '+str(n),author_snapshot='Writer')
        before=presentation.snapshot();identities=list(self.tbr.books.values_list('pk','position'))
        response=self.get(self.detail_url)
        self.assertContains(response,'9 / 9 selected',count=1);self.assertNotContains(response,'positions occupied')
        self.assertNotContains(response,'· Position ');self.assertNotContains(response,self.action_url('add'))
        self.assertContains(response,self.action_url('edit'));self.assertEqual(before,presentation.snapshot())
        self.assertEqual(identities,list(self.tbr.books.values_list('pk','position')))
    def test_full_list_setup_stays_collapsed_and_preserves_management_lock(self):
        PersonalTBR.objects.filter(pk=self.tbr.pk).update(confirmed_at=None)
        response=self.get(self.edit_url)
        self.assertContains(response,'Full-list setup');self.assertNotContains(response,'Legacy list setup')
        self.assertContains(response,'<details class="tbr-legacy">');self.assertContains(response,'data-tbr-registration')
        with patch('core.personal_tbr.timezone.now',return_value=self.start):response=self.client.get(self.detail_url)
        self.assertContains(response,'Reader Locked');self.assertNotContains(response,self.action_url('edit'))

class StaffTbrResidualTests(TestCase):
    setUp=tbr.StaffCompactTests.setUp
    entry_url=tbr.StaffCompactTests.entry_url
    def test_staff_list_actions_and_summary_keep_existing_authority(self):
        self.tbr.confirmed_at=None  # Populate the synthetic list before its rendered confirmed state.
        for n in (2,4,5,6,7,8,9):PersonalTBRBook.objects.create(personal_tbr=self.tbr,position=n,title_snapshot='Book '+str(n),author_snapshot='Writer')
        before=presentation.snapshot();response=self.client.get(self.url)
        self.assertContains(response,'9 / 9 selected',count=1);self.assertNotContains(response,'positions occupied')
        for action in ('edit','replace','remove'):self.assertContains(response,self.entry_url(action))
        self.assertEqual(before,presentation.snapshot())
    def test_staff_setup_keeps_confirmation_and_collapsed_panel(self):
        PersonalTBR.objects.filter(pk=self.tbr.pk).update(confirmed_at=None)
        response=self.client.get(self.url);self.assertContains(response,'Full-list setup and confirmation')
        self.assertContains(response,'<details class="tbr-legacy">');self.assertContains(response,'Confirm 9-book list')

@override_settings(NORTHBOUND_PROMPT_RESERVATIONS_READY=True)
class ConfigurationCopyTests(TestCase):
    setUp=prompts.PromptFoundationTests.setUp
    token=prompts.PromptFoundationTests.token
    prompt=prompts.PromptFoundationTests.prompt
    settings=prompts.PromptFoundationTests.settings
    def test_live_prompt_configuration_removes_obsolete_phase_notice_and_keeps_frozen_rules(self):
        prompt=self.prompt();self.settings(enabled=True)
        from .prompt_reservations import replace_selections
        replace_selections(submission=self.book,actor=self.actor,selections={'bingo':prompt.pk})
        before=list(self.book.prompt_claims.values());self.client.force_login(self.actor)
        response=self.client.get(reverse('challenge-prompt-settings',args=[self.group.slug,self.month.pk,'bingo']))
        self.assertNotContains(response,'Phase 1:');self.assertContains(response,'Prompt numbers, types and the required set are fixed.')
        self.assertContains(response,'Save Category Settings');self.assertEqual(before,list(self.book.prompt_claims.values()))
    def test_group_guidance_retains_catalog_security_scope(self):
        self.client.force_login(self.users['owner']);response=self.client.get(reverse('group-edit',args=[self.group.slug]))
        self.assertEqual(response.status_code,200)
        self.assertContains(response,'Readers connect their own libraries in My Account.')
        self.assertContains(response,'read:catalog:data');self.assertContains(response,'Do not grant unrestricted')
    def test_registration_configuration_retains_agreement_controls_and_readonly_rules(self):
        self.client.force_login(self.actor);url=reverse('challenge-signup-settings',args=[self.group.slug,self.month.pk])
        response=self.client.get(url);self.assertContains(response,'Changes apply to future registrations; previous acceptances are preserved.')
        self.assertContains(response,'Save Registration Agreement')
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed')
        response=self.client.get(url);self.assertContains(response,'Registration configuration locked')
        self.assertNotContains(response,'Save Registration Agreement')
    def test_reader_bonus_history_uses_concise_heading_with_scope_unchanged(self):
        self.client.force_login(self.users['root'])
        response=self.client.get(reverse('challenge-participant-detail',args=[self.group.slug,self.month.pk,self.members['reader'].pk]))
        self.assertEqual(response.status_code,200);self.assertContains(response,'Bonus Pages')
        self.assertNotContains(response,'Modifiers / Rewards')

class MetadataActionCopyTests(SimpleTestCase):
    def test_compact_tbr_refresh_keeps_version_and_cover_only_boundary(self):
        book=SimpleNamespace(metadata_refresh_url='/refresh/',metadata_refresh_version='signed-state',metadata_refresh_cover_only=True)
        html=render_to_string('core/includes/metadata_refresh_action.html',{'book':book,'compact_refresh':True})
        self.assertIn('method="post"',html);self.assertIn('signed-state',html);self.assertIn('Refresh cover',html)
        self.assertNotIn('<p',html)
    def test_other_refresh_entry_points_retain_existing_explanation(self):
        book=SimpleNamespace(metadata_refresh_url='/refresh/',metadata_refresh_version='signed-state',metadata_refresh_cover_only=False)
        html=render_to_string('core/includes/metadata_refresh_action.html',{'book':book})
        self.assertIn('Refresh Metadata',html);self.assertIn('approved pages stay unchanged',html)
