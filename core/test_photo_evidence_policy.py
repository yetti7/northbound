"""G6B: configured evidence, truthful submission records and preserved history."""
from unittest.mock import patch
from django.test import TransactionTestCase,override_settings
from django.core.exceptions import ValidationError,PermissionDenied
from django.urls import reverse
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from . import test_scavenger_photo_foundation as fixture
from .models import (ChallengeMonth,ScavengerPhotoSubmission,PromptClaim,ModifierProvenance,
    PromptCompletion,AuditEvent,BookSubmission)
from .photo_submissions import create_photo_submission,edit_pending_photo
from .photo_review import review_photo_submission,photo_review_version
from .photo_actions import correct_photo,management_version,change_photo_credit,correction_preview
from .prompt_configuration import configuration_token,save_category,CategoryConfigurationForm

LINK='https://discord.com/channels/123/456/789'
@override_settings(NORTHBOUND_PROMPT_RESERVATIONS_READY=True,NORTHBOUND_HARDCOVER_WRITEBACK_ENABLED=False)
class PhotoEvidencePolicyTests(TransactionTestCase):
    token=fixture.PhotoFoundationTests.token
    prompt=fixture.PhotoFoundationTests.prompt
    settings=fixture.PhotoFoundationTests.settings
    def setUp(self):
        fixture.PhotoFoundationTests.setUp(self)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(scavenger_photo_evidence_required=True)
        self.month.refresh_from_db()
    def mode(self, required):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(scavenger_photo_evidence_required=required)
        self.month.refresh_from_db()
    def create(self,url=LINK,**values):
        return create_photo_submission(month_id=self.month.pk,actor=self.reader.user,
            prompt_id=self.photo_prompt.pk,discord_message_url=url,**values)
    def review(self,photo,decision='approved',actor=None,version=None):
        actor=actor or self.actor
        return review_photo_submission(photo_id=photo.pk,actor=actor,decision=decision,
            version=version or photo_review_version(photo,actor),reviewer_verified=decision=='approved',
            rejection_reason='The submission does not meet this prompt.' if decision=='rejected' else '')
    def snapshot(self):
        return {model.__name__:list(model.objects.order_by('pk').values()) for model in
            (ScavengerPhotoSubmission,PromptClaim,ModifierProvenance,PromptCompletion,BookSubmission)}
    def url(self,name,photo=None):
        return reverse(name,args=[self.group.slug,self.month.pk]+([photo.pk] if photo else []))
    def configure(self,required,actor=None,version=None):
        actor=actor or self.actor
        return save_category(month_id=self.month.pk,kind='scavenger',actor=actor,
            version=version or configuration_token(self.month,'scavenger',actor),values={
                'enabled':True,'completion_bonus':0,'exclude_automation':False,'photo_evidence_required':str(required)})
    def test_required_default_and_missing_evidence_is_rejected_atomically(self):
        self.assertTrue(ChallengeMonth._meta.get_field('scavenger_photo_evidence_required').default)
        before=self.snapshot()
        with self.assertRaises(ValidationError):self.create('')
        self.assertEqual(before,self.snapshot())
    def test_required_accepts_link_without_attestation_and_preserves_truthful_provenance(self):
        photo=self.create();self.assertFalse(photo.reader_confirmed)
        self.assertIs(photo.acceptance_evidence['reader_confirmed'],False)
        self.assertEqual(photo.participant,self.reader);self.assertEqual(photo.status,'pending')
        self.assertFalse(ModifierProvenance.objects.exists())
    def test_optional_allows_blank_and_approval_awards_only_once(self):
        self.mode(False);photo=self.create('');photo=self.review(photo)
        claim=PromptClaim.objects.get(photo_submission=photo);receipt=claim.earning_evidence
        self.assertEqual(claim.state,'qualified');self.assertEqual(receipt['amount'],25)
        before=self.snapshot();self.review(photo);self.assertEqual(before,self.snapshot())
        self.assertEqual(ModifierProvenance.objects.filter(source_type='scavenger_prompt').count(),1)
    def test_required_approval_with_link_keeps_existing_reviewer_verification(self):
        photo=self.create()
        with self.assertRaises(ValidationError):review_photo_submission(photo_id=photo.pk,actor=self.actor,
            version=photo_review_version(photo,self.actor),decision='approved')
        photo=self.review(photo);self.assertTrue(photo.reviewer_verified);self.assertEqual(photo.reviewed_by_id,self.actor.pk)
    def test_supplied_urls_validated_in_both_modes(self):
        for required in (True,False):
            self.mode(required)
            for url in ('https://example.com/photo','http://discord.com/channels/1/2/3','https://discord.com/channels/1/2/3?secret=1'):
                with self.subTest(required=required,url=url),self.assertRaises(ValidationError):self.create(url)
        self.assertFalse(ScavengerPhotoSubmission.objects.exists())
    def test_reader_forms_have_conditional_requirement_and_no_attestation(self):
        self.client.force_login(self.reader.user)
        for required in (True,False):
            self.mode(required);response=self.client.get(self.url('photo-create'))
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.context['form'].fields['discord_message_url'].required,required)
            self.assertNotContains(response,'name="reader_confirmed"');self.assertNotContains(response,'Required confirmation')
    def test_reader_http_submission_without_attestation(self):
        self.client.force_login(self.reader.user)
        response=self.client.post(self.url('photo-create'),{'prompt':self.photo_prompt.pk,'discord_message_url':LINK})
        self.assertEqual(response.status_code,302);photo=ScavengerPhotoSubmission.objects.get()
        self.assertFalse(photo.reader_confirmed)
        self.assertNotContains(self.client.get(self.url('photo-detail',photo)),'You confirmed:')
    def test_reader_http_required_empty_rejected_and_optional_empty_accepted(self):
        self.client.force_login(self.reader.user);payload={'prompt':self.photo_prompt.pk,'discord_message_url':''}
        self.assertEqual(self.client.post(self.url('photo-create'),payload).status_code,200)
        self.assertFalse(ScavengerPhotoSubmission.objects.exists());self.mode(False)
        self.assertEqual(self.client.post(self.url('photo-create'),payload).status_code,302)
    def test_pending_edit_rechecks_current_policy_for_stale_form(self):
        self.mode(False);photo=self.create('');self.mode(True);before=self.snapshot()
        with self.assertRaises(ValidationError):edit_pending_photo(photo_id=photo.pk,actor=self.reader.user,
            version=photo.version,prompt_id=self.photo_prompt.pk,discord_message_url='')
        self.assertEqual(before,self.snapshot())
        photo=edit_pending_photo(photo_id=photo.pk,actor=self.reader.user,version=photo.version,
            prompt_id=self.photo_prompt.pk,discord_message_url=LINK)
        self.assertEqual(photo.discord_message_url,LINK)
    def test_pending_approval_after_required_transition_requires_evidence_without_mutation(self):
        self.mode(False);photo=self.create('');self.mode(True);before=self.snapshot()
        with self.assertRaises(ValidationError):self.review(photo)
        self.assertEqual(before,self.snapshot());photo.refresh_from_db();self.assertEqual(photo.status,'pending')
    def test_pending_rejection_does_not_require_missing_evidence(self):
        self.mode(False);photo=self.create('');self.mode(True)
        photo=self.review(photo,'rejected');self.assertEqual(photo.status,'rejected')
        self.assertFalse(ModifierProvenance.objects.exists())
    def test_setting_only_save_preserves_all_records_and_earned_credit(self):
        self.mode(False);photo=self.review(self.create(''));before=self.snapshot()
        category=list(self.month.prompt_categories.values());self.configure(True)
        self.assertEqual(before,self.snapshot());self.assertEqual(category,list(self.month.prompt_categories.values()))
        self.month.refresh_from_db();self.assertTrue(self.month.scavenger_photo_evidence_required)
    def test_setting_change_invalidates_review_and_correction_signatures(self):
        self.mode(False);photo=self.create('');version=photo_review_version(photo,self.actor)
        correction=management_version(photo,self.actor,'correct');self.mode(True);before=self.snapshot()
        with self.assertRaises(ValidationError):self.review(photo,version=version)
        with self.assertRaises(ValidationError):correct_photo(photo_id=photo.pk,actor=self.actor,
            version=correction,prompt_id=self.photo_prompt.pk,discord_message_url=LINK)
        self.assertEqual(before,self.snapshot())
    def test_staff_can_add_required_evidence_then_approve(self):
        self.mode(False);photo=self.create('');self.mode(True)
        photo=correct_photo(photo_id=photo.pk,actor=self.actor,version=management_version(photo,self.actor,'correct'),
            prompt_id=self.photo_prompt.pk,discord_message_url=LINK)
        photo=self.review(photo);self.assertEqual(photo.status,'approved')
    def test_approved_link_correction_optional_preserves_credit_and_earning_evidence(self):
        photo=self.review(self.create());claim=PromptClaim.objects.get(photo_submission=photo)
        earned=claim.earning_evidence;source=list(ModifierProvenance.objects.values());self.mode(False)
        correct_photo(photo_id=photo.pk,actor=self.actor,version=management_version(photo,self.actor,'correct'),
            prompt_id=self.photo_prompt.pk,discord_message_url='')
        claim.refresh_from_db();self.assertEqual(claim.earning_evidence,earned)
        self.assertEqual(source,list(ModifierProvenance.objects.values()))
    def test_approved_required_link_removal_and_invalid_url_correction_fail_without_mutation(self):
        photo=self.review(self.create())
        for required,url in ((True,''),(False,'https://example.com/photo')):
            self.mode(required);before=self.snapshot()
            with self.assertRaises(ValidationError):correct_photo(photo_id=photo.pk,actor=self.actor,
                version=management_version(photo,self.actor,'correct'),prompt_id=self.photo_prompt.pk,discord_message_url=url)
            self.assertEqual(before,self.snapshot())
    def test_earned_restoration_not_reinterpreted_by_evidence_setting(self):
        self.mode(False);photo=self.review(self.create(''));receipt=photo.prompt_claim.earning_evidence
        self.mode(True)
        photo=change_photo_credit(photo_id=photo.pk,actor=self.actor,version=management_version(photo,self.actor,'void'),action='void')
        photo=change_photo_credit(photo_id=photo.pk,actor=self.actor,version=management_version(photo,self.actor,'restore'),action='restore')
        self.assertEqual(photo.status,'approved');self.assertEqual(photo.prompt_claim.earning_evidence,receipt)
    def test_original_attestation_immutable_and_new_records_do_not_fabricate_it(self):
        photo=self.create(reader_confirmed=True);evidence=photo.acceptance_evidence
        photo.reader_confirmed=False
        with self.assertRaises(ValidationError):photo.save()
        photo.refresh_from_db();self.assertTrue(photo.reader_confirmed);self.assertEqual(photo.acceptance_evidence,evidence)
    def test_configuration_visible_only_for_scavenger_and_legacy_posts_preserve_value(self):
        self.mode(False);self.client.force_login(self.actor)
        scav=reverse('challenge-prompt-settings',args=[self.group.slug,self.month.pk,'scavenger'])
        bingo=reverse('challenge-prompt-settings',args=[self.group.slug,self.month.pk,'bingo'])
        self.assertContains(self.client.get(scav),'External photo evidence')
        self.assertNotContains(self.client.get(bingo),'External photo evidence')
        save_category(month_id=self.month.pk,kind='scavenger',actor=self.actor,
            version=configuration_token(self.month,'scavenger',self.actor),values={'enabled':True,'completion_bonus':0,'exclude_automation':False})
        self.month.refresh_from_db();self.assertFalse(self.month.scavenger_photo_evidence_required)
    def test_configuration_invalid_values_stale_tokens_and_reader_authority_rejected(self):
        with self.assertRaises(PermissionDenied):self.configure(False,actor=self.reader.user)
        version=configuration_token(self.month,'scavenger',self.actor);self.configure(False)
        with self.assertRaises(ValidationError):self.configure(True,version=version)
        with self.assertRaises(ValidationError):self.configure('invalid')
    def test_historical_configuration_remains_locked_and_archived_correction_authority_unchanged(self):
        photo=self.review(self.create());self.mode(False)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='archived');photo.refresh_from_db()
        with self.assertRaises(PermissionDenied):self.configure(True)
        with self.assertRaises(PermissionDenied):correct_photo(photo_id=photo.pk,actor=self.actor,
            version=management_version(photo,self.actor,'correct'),prompt_id=self.photo_prompt.pk,discord_message_url='')
        photo=correct_photo(photo_id=photo.pk,actor=self.users['root'],version=management_version(photo,self.users['root'],'correct'),
            prompt_id=self.photo_prompt.pk,discord_message_url='')
        self.assertEqual(photo.status,'approved');self.assertEqual(photo.discord_message_url,'')
    def test_evidence_setting_can_be_saved_before_prompts_exist(self):
        from .models import PromptCategory
        month=ChallengeMonth.objects.create(group=self.group,name='New config',status='upcoming')
        save_category(month_id=month.pk,kind='scavenger',actor=self.users['root'],
            version=configuration_token(month,'scavenger',self.users['root']),values={
                'enabled':False,'completion_bonus':0,'exclude_automation':False,'photo_evidence_required':'False'})
        month.refresh_from_db();self.assertFalse(month.scavenger_photo_evidence_required)
        category=PromptCategory.objects.get(month=month,kind='scavenger')
        self.assertTrue(AuditEvent.objects.filter(action='prompt.category_updated',object_id=str(category.pk)).exists())
    def test_required_review_explains_missing_link_and_points_to_authorized_edit(self):
        self.mode(False);photo=self.create('');self.mode(True);self.client.force_login(self.actor)
        response=self.client.get(self.url('photo-review',photo))
        self.assertContains(response,'A Discord link is required before approval.')
        self.assertContains(response,self.url('photo-correct',photo))
        self.assertNotContains(response,'Reader confirmation:')

    def test_optional_approved_prompt_correction_preview_is_ephemeral_and_config_change_stales_it(self):
        destination=self.prompt(3,kind='scavenger',submission_type='photo',points=40)
        self.mode(False);photo=self.review(self.create(''));before=self.snapshot()
        plan=correction_preview(photo,self.actor,prompt_id=destination.pk,discord_message_url='')
        self.assertEqual(before,self.snapshot());self.assertFalse(plan['blocked'])
        self.mode(True)
        with self.assertRaises(ValidationError):correct_photo(photo_id=photo.pk,actor=self.actor,
            version=management_version(photo,self.actor,'correct'),prompt_id=destination.pk,
            discord_message_url=LINK,preview=plan['token'])
        self.assertEqual(before,self.snapshot())
    def test_optional_prompt_correction_uses_existing_transaction_and_history(self):
        destination=self.prompt(3,kind='scavenger',submission_type='photo',points=40)
        self.mode(False);photo=self.review(self.create(''));old=photo.prompt_claim.earning_evidence
        plan=correction_preview(photo,self.actor,prompt_id=destination.pk,discord_message_url='')
        photo=correct_photo(photo_id=photo.pk,actor=self.actor,version=management_version(photo,self.actor,'correct'),
            prompt_id=destination.pk,discord_message_url='',preview=plan['token'])
        claim=PromptClaim.objects.get(photo_submission=photo)
        self.assertEqual(claim.prompt_id,destination.pk);self.assertEqual(claim.earning_evidence['amount'],40)
        self.assertEqual(claim.earning_evidence['history'][0]['earning'],old)
        self.assertEqual(photo.status,'approved')
    def test_config_http_preserves_mode_if_legacy_post_omits_new_field(self):
        self.mode(False);self.client.force_login(self.actor)
        response=self.client.post(reverse('challenge-prompt-settings',args=[self.group.slug,self.month.pk,'scavenger']),{
            'action':'category','category-enabled':'on','category-completion_bonus':0,
            'category-version':configuration_token(self.month,'scavenger',self.actor)})
        self.assertEqual(response.status_code,302)
        self.month.refresh_from_db();self.assertFalse(self.month.scavenger_photo_evidence_required)

    def test_migration_preserves_historical_photo_receipts_and_defaults_required(self):
        photo=self.review(self.create(reader_confirmed=True));pk=photo.pk
        executor=MigrationExecutor(connection);old=[('core','0093_bingo_tbr_exclusivity')];new=[('core','0094_scavenger_photo_evidence_policy')]
        try:
            executor.migrate(old);apps=executor.loader.project_state(old).apps
            Photo=apps.get_model('core','ScavengerPhotoSubmission');Photo.objects.filter(pk=pk).update(discord_message_url='')
            before=Photo.objects.values().get(pk=pk)
            claim=list(apps.get_model('core','PromptClaim').objects.values())
            source=list(apps.get_model('core','ModifierProvenance').objects.values())
            tables=set(connection.introspection.table_names());executor=MigrationExecutor(connection);executor.migrate(new)
            apps=executor.loader.project_state(new).apps
            self.assertEqual(before,apps.get_model('core','ScavengerPhotoSubmission').objects.values().get(pk=pk))
            self.assertEqual(claim,list(apps.get_model('core','PromptClaim').objects.values()))
            self.assertEqual(source,list(apps.get_model('core','ModifierProvenance').objects.values()))
            self.assertTrue(apps.get_model('core','ChallengeMonth').objects.get(pk=self.month.pk).scavenger_photo_evidence_required)
            self.assertEqual(tables,set(connection.introspection.table_names()))
            with connection.cursor() as cursor:constraints=connection.introspection.get_constraints(cursor,'core_scavengerphotosubmission')
            self.assertNotIn('photo_reader_attested',constraints);self.assertIn('photo_approval_verified',constraints)
        finally:
            executor=MigrationExecutor(connection);executor.migrate(executor.loader.graph.leaf_nodes())

    def test_contextual_guidance_and_errors_across_reader_edit_and_staff_forms(self):
        from .photo_forms import PhotoSubmissionForm, PhotoStaffCorrectionForm, PHOTO_LINK_INSTRUCTIONS
        photo = self.create()
        for required in (True, False):
            self.mode(required); photo.month = self.month
            forms = [PhotoSubmissionForm(month=self.month, member=self.reader),
                     PhotoSubmissionForm(month=self.month, member=self.reader, photo=photo),
                     PhotoStaffCorrectionForm(photo=photo)]
            help_text = ('This Challenge requires a Discord message link. Photos stay in Discord.' if required
                         else 'A Discord message link is optional. Photos stay in Discord.')
            for form in forms:
                with self.subTest(required=required, form=type(form).__name__):
                    field = form.fields['discord_message_url']
                    self.assertEqual(field.required, required)
                    self.assertIn(help_text, str(field.help_text))
                    self.assertIn(PHOTO_LINK_INSTRUCTIONS, str(field.help_text))
                    self.assertEqual(field.error_messages['required'], 'Add a Discord message link for this Challenge.')
                    self.assertEqual(field.error_messages['invalid'], 'Enter an HTTPS Discord message link.')
                    payload = {'prompt': self.photo_prompt.pk, 'version': '1', 'discord_message_url': ''}
                    form.data = payload; form.is_bound = True
                    self.assertEqual('discord_message_url' in form.errors, required)
                    if required:
                        self.assertEqual(form.errors['discord_message_url'], ['Add a Discord message link for this Challenge.'])
                    for url, message in [
                        ('not a url', 'Enter an HTTPS Discord message link.'),
                        ('https://example.com/channels/1/2/3', 'Enter an HTTPS Discord message link.'),
                        ('https://cdn.discordapp.com/attachments/1/2/photo.png?ex=123',
                         'This links to the image attachment rather than the Discord message. Copy the message link containing your photo instead.'),
                    ]:
                        form._errors = None; form.data = {**payload, 'discord_message_url': url}
                        self.assertEqual(form.errors['discord_message_url'], [message])

    def test_photo_link_instructions_render_beneath_input_in_all_workflows(self):
        self.prompt(number=3, kind='scavenger', submission_type='photo')
        photo = self.create()
        for required in (True, False):
            self.mode(required)
            for route, actor in [('photo-create', self.reader.user), ('photo-edit', self.reader.user),
                                 ('photo-correct', self.actor)]:
                self.client.force_login(actor)
                response = self.client.get(self.url(route, None if route == 'photo-create' else photo))
                self.assertEqual(response.status_code, 200)
                html = response.content.decode()
                self.assertLess(html.index('name="discord_message_url"'), html.index('Right-click or press and hold'))
                self.assertIn('aria-describedby="id_discord_message_url_helptext"', html)
