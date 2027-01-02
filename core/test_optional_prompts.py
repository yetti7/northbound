"""Optional prompts preserve required history across real scoring/recovery paths."""
import json
from django.test import TestCase, override_settings
from django.core.exceptions import ValidationError, PermissionDenied
from django.urls import reverse
from . import test_prompt_scoring as books
from . import test_scavenger_photo_review as photos
from .models import ChallengeMonth, ChallengePrompt, PromptCategory, PromptClaim, PromptCompletion, ModifierProvenance, AuditEvent
from .prompt_recovery import preview_prompt_recovery, apply_prompt_recovery
from .prompt_progress import progress_rows
from .models import MonthEnrollment
from .score_aggregation import challenge_team_totals


@override_settings(NORTHBOUND_PROMPT_RESERVATIONS_READY=True,NORTHBOUND_HARDCOVER_WRITEBACK_ENABLED=False)
class OptionalBookTests(TestCase):
    setUp=books.PromptScoringTests.setUp
    setUp_fixture=books.PromptScoringTests.setUp_fixture
    token=books.PromptScoringTests.token
    prompt=books.PromptScoringTests.prompt
    settings=books.PromptScoringTests.settings
    pending=books.PromptScoringTests.pending
    reserve=books.PromptScoringTests.reserve
    approve=books.PromptScoringTests.approve
    review=books.PromptScoringTests.review
    total=books.PromptScoringTests.total
    tbr=books.PromptScoringTests.tbr

    def classify(self,prompts):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='upcoming')
        for prompt in prompts:prompt.is_optional=True;prompt.save()
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='active')

    def qualify(self,prompt):
        book=self.approve(self.pending());self.reserve(book,**{prompt.category.kind:prompt.pk})
        self.review(book,**{prompt.category.kind:'qualified'});return book

    def test_optional_before_and_after_required_award_preserves_identity_and_team_credit(self):
        self.classify(self.bingo[1:]);self.settings(enabled=True,completion_bonus=100)
        self.qualify(self.bingo[1]);self.assertFalse(PromptCompletion.objects.exists())
        self.qualify(self.bingo[0]);award=PromptCompletion.objects.get();frozen=award.evidence.copy()
        self.qualify(self.bingo[2]);award.refresh_from_db()
        self.assertTrue(award.is_active);self.assertEqual(award.evidence,frozen)
        self.assertEqual(PromptCompletion.objects.count(),1)
        self.assertEqual(ModifierProvenance.objects.filter(source_type='bingo_completion').count(),1)
        self.assertEqual(self.total(),4*368+75+100)
        totals=challenge_team_totals(month=self.month,team_ids=[self.team.pk])
        self.assertEqual(totals[self.team.pk],4*368+75+100)
        claim=PromptClaim.objects.get(prompt=self.bingo[1]);self.assertTrue(claim.selection_evidence['is_optional'])
        with self.assertRaises(ValidationError):self.reserve(self.pending(),bingo=self.bingo[1].pk)

    def test_optional_only_has_points_no_award_and_independent_progress(self):
        self.classify(self.bingo);self.qualify(self.bingo[0])
        category=PromptCategory.objects.get(kind='bingo')
        self.assertIsNotNone(category.structure_frozen_at);self.assertEqual(category.frozen_prompt_set,[])
        self.assertFalse(PromptCompletion.objects.exists());self.assertEqual(self.total(),2*368+25)
        row=progress_rows(self.month,MonthEnrollment.objects.filter(participant=self.reader),[category])[0]
        self.assertEqual((row['total'],row['optional_total'],row['optional_completed']),(0,3,1))
        self.assertFalse(row['complete'])
        self.client.force_login(self.reader.user)
        url=reverse('prompt-progress',args=[self.group.slug,self.month.pk])
        response=self.client.get(url,{'category':'bingo','completion':'complete'})
        self.assertEqual(response.context['rows'],[])
        response=self.client.get(url,{'category':'bingo','completion':'incomplete'})
        self.assertEqual(len(response.context['rows']),1)
        self.assertContains(response,'No required prompts')

    def test_active_additions_shared_limits_and_classification_lock(self):
        self.reserve(bingo=self.bingo[0].pk);category=PromptCategory.objects.get(kind='bingo');frozen=category.frozen_prompt_set
        optional=self.prompt(number=30,is_optional=True)
        category.refresh_from_db();self.assertEqual(category.frozen_prompt_set,frozen)
        for values in ({'number':30,'is_optional':True},{'number':31,'is_optional':True},{'number':4}):
            with self.assertRaises(ValidationError):self.prompt(**values)
        optional.is_optional=False
        with self.assertRaises(ValidationError):optional.save()
        self.bingo[0].is_optional=True
        with self.assertRaises(ValidationError):self.bingo[0].save()

    def test_optional_bingo_retains_tbr_exclusivity(self):
        self.classify([self.bingo[0]]);self.tbr()
        ChallengeMonth.objects.filter(pk=self.month.pk).update(bingo_tbr_exclusive=True)
        # Existing automatic TBR matching holds the same book identity boundary.
        from .bingo_tbr import tbr_allowed
        self.reserve(bingo=self.bingo[0].pk)
        self.assertFalse(tbr_allowed(self.book))

    def recovery(self,ids,reason='Restore optional activities'):
        return dict(month_id=self.month.pk,kind='bingo',actor=self.actor,prompt_ids=ids,reason=reason)

    def test_january_recovery_preserves_eight_required_set_and_award(self):
        self.settings(enabled=True,completion_bonus=1000)
        for prompt in self.bingo:prompt.points=0;prompt.save()
        for i in range(4,13):self.prompt(number=i,is_active=i<=8,points=0 if i<=8 else 50)
        for prompt in ChallengePrompt.objects.filter(category__kind='bingo',is_active=True):self.qualify(prompt)
        category=PromptCategory.objects.get(kind='bingo');before=(category.frozen_prompt_set,category.structure_frozen_at)
        award=PromptCompletion.objects.get();self.assertEqual(award.bonus_amount_snapshot,1000);award_before=PromptCompletion.objects.values().get(pk=award.pk)
        ids=list(category.prompts.filter(number__gte=9).values_list('pk',flat=True));args=self.recovery(ids)
        plan=preview_prompt_recovery(**args);self.assertFalse(category.prompts.filter(pk__in=ids,is_active=True).exists())
        apply_prompt_recovery(**args,preview_token=plan['token'])
        category.refresh_from_db();self.assertEqual((category.frozen_prompt_set,category.structure_frozen_at),before)
        self.assertEqual(PromptCompletion.objects.values().get(pk=award.pk),award_before)
        self.assertEqual(category.prompts.filter(pk__in=ids,is_active=True,is_optional=True,points=50).count(),4)
        event=AuditEvent.objects.get(action='prompt.optional_recovered');self.assertEqual(event.actor,self.actor)
        self.assertEqual(json.loads(event.summary)['reason'],args['reason'])
        for prompt in category.prompts.filter(pk__in=ids):self.qualify(prompt)
        award.refresh_from_db();self.assertTrue(award.is_active)
        self.assertEqual(ModifierProvenance.objects.filter(source_type='bingo_prompt',amount=50,is_active=True).count(),4)

    def test_recovery_rejects_dependencies_stale_identity_permission_and_replay(self):
        retired=self.prompt(4,is_active=False);args=self.recovery([retired.pk]);plan=preview_prompt_recovery(**args)
        retired.points=55;retired.save()
        with self.assertRaises(ValidationError):apply_prompt_recovery(**args,preview_token=plan['token'])
        with self.assertRaises(PermissionDenied):preview_prompt_recovery(**{**args,'actor':self.reader.user})
        with self.assertRaises(ValidationError):preview_prompt_recovery(**{**args,'prompt_ids':[self.bingo[0].pk]})
        with self.assertRaises(ValidationError):preview_prompt_recovery(**{**args,'reason':''})
        with self.assertRaises(ValidationError):preview_prompt_recovery(**{**args,'prompt_ids':[retired.pk,retired.pk]})
        plan=preview_prompt_recovery(**args)
        self.reserve(bingo=self.bingo[0].pk)
        with self.assertRaises(ValidationError):apply_prompt_recovery(**args,preview_token=plan['token'])
        plan=preview_prompt_recovery(**args);apply_prompt_recovery(**args,preview_token=plan['token'])
        with self.assertRaises(ValidationError):apply_prompt_recovery(**args,preview_token=plan['token'])
        with self.assertRaises(ValidationError):retired.refresh_from_db();retired.is_optional=False;retired.save()

    def test_settings_preview_and_confirmation_are_separate_posts(self):
        retired=self.prompt(4,is_active=False);self.client.force_login(self.actor)
        url=reverse('challenge-prompt-settings',args=[self.group.slug,self.month.pk,'bingo'])
        response=self.client.get(url)
        self.assertContains(response,f'ID {retired.pk} · Prompt {retired.number}: {retired.description} · {retired.points} points')
        data={'action':'recovery_preview','recovery-prompt_ids':[retired.pk],'recovery-reason':'Correct configuration'}
        response=self.client.post(url,data);self.assertEqual(response.status_code,200)
        self.assertContains(response,'Confirm Optional Recovery');retired.refresh_from_db();self.assertFalse(retired.is_active)
        content=response.content.decode()
        self.assertEqual(content.split('<title>',1)[1].split('</title>',1)[0],f'Bingo Settings · {self.month.name}')
        self.assertEqual(content.count('<h2>Restore Retired Prompts as Optional</h2>'),1)
        token=response.context['recovery_preview']['token']
        response=self.client.post(url,{**data,'action':'recovery_apply','recovery-preview_token':token})
        self.assertEqual(response.status_code,302);retired.refresh_from_db();self.assertTrue(retired.is_optional)


    def test_recovery_rejects_claim_and_completion_dependencies(self):
        optional=self.prompt(4,is_optional=True)
        self.reserve(bingo=optional.pk)
        claim=PromptClaim.objects.get(prompt=optional);claim.state='released';claim.save()
        # Representative retained legacy history; never an application recovery path.
        ChallengePrompt.objects.filter(pk=optional.pk).update(is_active=False)
        with self.assertRaises(ValidationError):preview_prompt_recovery(**self.recovery([optional.pk]))
        retired=self.prompt(5,is_active=False,is_optional=True)
        PromptCompletion.objects.create(category=retired.category,participant=self.reader,
            frozen_prompt_set=PromptCategory.objects.get(kind='bingo').frozen_prompt_set,
            evidence={'claims':[{'prompt_id':retired.pk}]})
        with self.assertRaises(ValidationError):preview_prompt_recovery(**self.recovery([retired.pk]))

    def test_optional_book_void_preserves_required_award(self):
        self.classify(self.bingo[1:]);self.settings(enabled=True,completion_bonus=100)
        self.qualify(self.bingo[0]);optional_book=self.qualify(self.bingo[1])
        award=PromptCompletion.objects.get();before=award.evidence.copy()
        books.PromptScoringTests.void(self,optional_book)
        award.refresh_from_db();self.assertTrue(award.is_active);self.assertEqual(award.evidence,before)

    def test_optional_scavenger_book_scores_without_substituting_for_required(self):
        self.classify(self.scavenger[1:]);self.settings(kind='scavenger',enabled=True,completion_bonus=100)
        self.qualify(self.scavenger[1]);self.assertFalse(PromptCompletion.objects.exists())
        self.qualify(self.scavenger[0]);award=PromptCompletion.objects.get();self.assertTrue(award.is_active)
        self.assertEqual(len(award.frozen_prompt_set),1)


@override_settings(NORTHBOUND_PROMPT_RESERVATIONS_READY=True)
class OptionalPhotoTests(TestCase):
    setUp=photos.PhotoReviewTests.setUp
    token=photos.PhotoReviewTests.token
    prompt=photos.PhotoReviewTests.prompt
    settings=photos.PhotoReviewTests.settings
    create=photos.PhotoReviewTests.create
    protected=photos.PhotoReviewTests.protected
    review=photos.PhotoReviewTests.review
    score=photos.PhotoReviewTests.score

    def optional(self,number=3):return self.prompt(number=number,kind='scavenger',submission_type='photo',is_optional=True,points=50)
    def create_for(self,prompt):
        from .photo_submissions import create_photo_submission
        return create_photo_submission(month_id=self.month.pk,actor=self.reader.user,prompt_id=prompt.pk,reader_confirmed=True)

    def test_mixed_book_photo_completion_and_optional_void_restore_correction(self):
        from .prompt_reservations import replace_selections
        from .prompt_scoring import review_prompts
        from .photo_actions import change_photo_credit,management_version,correction_preview,correct_photo
        optional=self.optional();destination=self.optional(4)
        photo=self.review(self.create_for(optional));self.assertFalse(PromptCompletion.objects.exists())
        required=self.review(self.create())
        replace_selections(submission=self.book,actor=self.actor,selections={'scavenger':self.book_prompt.pk})
        review_prompts(self.book,self.actor,{'scavenger':'qualified'})
        award=PromptCompletion.objects.get();frozen=award.evidence.copy()
        # Existing owner-only approved correction permission remains authoritative.
        actor=self.users['owner']
        plan=correction_preview(photo,actor,prompt_id=destination.pk,discord_message_url='')
        self.assertFalse(plan['blocked']);self.assertEqual(plan['bonus_delta'],0)
        photo=correct_photo(photo_id=photo.pk,actor=actor,version=management_version(photo,actor,'correct'),
            prompt_id=destination.pk,discord_message_url='',preview=plan['token'])
        for action in ['void','restore']:
            photo=change_photo_credit(photo_id=photo.pk,actor=actor,version=management_version(photo,actor,action),action=action,reason='Verified correction')
            award.refresh_from_db();self.assertTrue(award.is_active);self.assertEqual(award.evidence,frozen)
        self.assertTrue(photo.prompt_claim.selection_evidence['is_optional'])
        self.assertEqual(PromptCompletion.objects.count(),1)

    def test_optional_photo_reject_replace_and_pending_selection_edit(self):
        from .photo_submissions import edit_pending_photo
        optional=self.optional();other=self.optional(4)
        rejected=self.review(self.create_for(optional),decision='rejected',verified=False)
        replacement=self.create_for(optional)
        replacement=edit_pending_photo(photo_id=replacement.pk,actor=self.reader.user,version=replacement.version,
            prompt_id=other.pk,discord_message_url='')
        self.review(replacement)
        self.assertFalse(PromptCompletion.objects.exists())
        self.assertEqual(self.score()['modifier_pages'],50)

    def test_optional_late_photo_approval_uses_captured_bonus(self):
        from .participation import deactivate_participation
        optional=self.optional();photo=self.create_for(optional)
        enrollment=MonthEnrollment.objects.get(month=self.month,participant=self.reader)
        deactivate_participation(enrollment=enrollment,actor=self.actor,reason='removed')
        optional.points=500;optional.save()
        photo.refresh_from_db();self.review(photo)
        self.assertEqual(ModifierProvenance.objects.get(source_type='scavenger_prompt').amount,50)
        self.assertFalse(PromptCompletion.objects.exists())
        self.assertEqual(challenge_team_totals(month=self.month,team_ids=[self.team.pk])[self.team.pk],418)

    def test_optional_only_photo_category_has_empty_frozen_requirement(self):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='upcoming')
        for prompt in [self.photo_prompt,self.book_prompt]:prompt.is_optional=True;prompt.save()
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='active')
        self.review(self.create())
        category=PromptCategory.objects.get(kind='scavenger')
        self.assertEqual(category.frozen_prompt_set,[]);self.assertIsNotNone(category.structure_frozen_at)
        self.assertFalse(PromptCompletion.objects.exists());self.assertEqual(self.score()['modifier_pages'],25)


    def test_required_to_optional_photo_correction_revokes_and_restores_same_award(self):
        from .prompt_reservations import replace_selections
        from .prompt_scoring import review_prompts
        from .photo_actions import correction_preview,correct_photo,management_version
        photo=self.review(self.create())
        replace_selections(submission=self.book,actor=self.actor,selections={'scavenger':self.book_prompt.pk})
        review_prompts(self.book,self.actor,{'scavenger':'qualified'})
        award=PromptCompletion.objects.get();identity=award.pk;original=award.evidence.copy()
        optional=self.optional();actor=self.users['owner']
        for destination,expected_bonus in [(optional,0),(self.photo_prompt,100)]:
            plan=correction_preview(photo,actor,prompt_id=destination.pk,discord_message_url='')
            self.assertFalse(plan['blocked']);self.assertEqual(plan['bonus_after'],expected_bonus)
            photo=correct_photo(photo_id=photo.pk,actor=actor,version=management_version(photo,actor,'correct'),
                prompt_id=destination.pk,discord_message_url='',preview=plan['token'])
            award.refresh_from_db();self.assertEqual(award.is_active,bool(expected_bonus))
            self.assertEqual(award.pk,identity);self.assertEqual(award.evidence,original)


from django.test import TransactionTestCase
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone
from datetime import date


class OptionalPromptMigrationTests(TransactionTestCase):
    def tearDown(self):
        executor=MigrationExecutor(connection);executor.migrate(executor.loader.graph.leaf_nodes())
        super().tearDown()

    def test_default_required_preserves_retired_state_and_frozen_evidence(self):
        executor=MigrationExecutor(connection);executor.migrate([('core','0100_botm_optional_entries')])
        apps=executor.loader.project_state([('core','0100_botm_optional_entries')]).apps
        group=apps.get_model('core','ReadingGroup').objects.create(name='Legacy prompts',slug='legacy-prompts')
        month=apps.get_model('core','ChallengeMonth').objects.create(group=group,name='January',status='active',starts_on=date(2027,1,1),ends_on=date(2027,1,31))
        category=apps.get_model('core','PromptCategory').objects.create(month=month,kind='bingo',enabled=True,completion_bonus=1000)
        Prompt=apps.get_model('core','ChallengePrompt')
        for number in range(1,13):Prompt.objects.create(category=category,number=number,description='Legacy '+str(number),is_active=number<=8,points=0 if number<=8 else 50)
        category.frozen_prompt_set=list(Prompt.objects.filter(is_active=True).values('id','number'));category.structure_frozen_at=timezone.now();category.save()
        user=apps.get_model('auth','User').objects.create(username='legacy-optional-reader')
        reader=apps.get_model('core','Membership').objects.create(group=group,user=user,display_name='Legacy Reader')
        for prompt in Prompt.objects.filter(is_active=True):
            book=apps.get_model('core','BookSubmission').objects.create(month=month,participant=reader,
                title='Legacy '+str(prompt.number),author='Author',book_format='ebook',completed_on=date(2027,1,1),
                submitted_pages=10,approved_pages=10,final_scored_pages=10,status='approved')
            apps.get_model('core','PromptClaim').objects.create(category=category,prompt=prompt,participant=reader,
                submission=book,state='qualified',selection_evidence={'description':'Original evidence'},earning_evidence={'amount':0})
        award=apps.get_model('core','PromptCompletion').objects.create(category=category,participant=reader,
            frozen_prompt_set=category.frozen_prompt_set,bonus_amount_snapshot=1000,is_active=True,
            qualified_at=category.structure_frozen_at,effective_date=date(2027,1,1),evidence={'legacy':True})
        apps.get_model('core','ModifierProvenance').objects.create(month=month,participant=reader,
            source_type='bingo_completion',source_reference=f'prompt_completion:{award.pk}',source_label='Legacy Bingo completion',
            amount=1000,effective_date=date(2027,1,1),is_system_generated=True,is_active=True)
        names=['PromptClaim','PromptCompletion','BookSubmission','ModifierProvenance']
        preserved={name:list(apps.get_model('core',name).objects.order_by('pk').values()) for name in names}
        before=list(Prompt.objects.order_by('pk').values());frozen=category.frozen_prompt_set;stamp=category.structure_frozen_at
        executor=MigrationExecutor(connection);executor.migrate([('core','0101_prompt_optional')])
        apps=executor.loader.project_state([('core','0101_prompt_optional')]).apps
        after=list(apps.get_model('core','ChallengePrompt').objects.order_by('pk').values())
        self.assertTrue(all(not row.pop('is_optional') for row in after));self.assertEqual(after,before)
        category=apps.get_model('core','PromptCategory').objects.get(pk=category.pk)
        self.assertEqual((category.frozen_prompt_set,category.structure_frozen_at),(frozen,stamp))
        for name in names:self.assertEqual(list(apps.get_model('core',name).objects.order_by('pk').values()),preserved[name])


@override_settings(NORTHBOUND_PROMPT_RESERVATIONS_READY=True)
class RecoveryConcurrencyTests(TransactionTestCase):
    from .test_prompt_foundations import PromptFoundationTests as Fixture
    setUp=Fixture.setUp
    token=Fixture.token
    prompt=Fixture.prompt
    settings=Fixture.settings

    def test_same_preview_cannot_apply_twice_concurrently(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import close_old_connections
        from django.contrib.auth import get_user_model
        retired=self.prompt(is_active=False);self.prompt(2)
        self.settings(enabled=True)
        arguments=dict(month_id=self.month.pk,kind='bingo',actor=self.actor,prompt_ids=[retired.pk],reason='Concurrent recovery')
        plan=preview_prompt_recovery(**arguments);barrier=Barrier(2)
        def apply():
            close_old_connections()
            try:
                actor=get_user_model().objects.get(pk=self.actor.pk)
                barrier.wait(timeout=10)
                apply_prompt_recovery(**{**arguments,'actor':actor},preview_token=plan['token']);return 'applied'
            except ValidationError:return 'rejected'
            finally:close_old_connections()
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes=list(pool.map(lambda _:apply(),range(2)))
        self.assertEqual(sorted(outcomes),['applied','rejected'])
        self.assertEqual(AuditEvent.objects.filter(action='prompt.optional_recovered').count(),1)
