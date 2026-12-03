"""G5A only: completion activity may change, original earning evidence may not."""
from unittest.mock import patch
from django.test import TestCase
from django.core.exceptions import ValidationError,PermissionDenied
from . import test_personal_tbr_completion as tbr_fixture
from . import test_botm_completion as botm_fixture
from . import test_prompt_foundations as prompt_fixture
from .models import (PersonalTBRCompletionAward,BotmCompletionAward,ModifierProvenance,
    PersonalTBRMatch,BotmMatch,ChallengeMonth,BookSubmission,AuditEvent,PromptCompletion)
from .administrative_matching import preview_credit,apply_credit
from .completion_reconciliation import totals


def frozen(award):
    award.refresh_from_db()
    row=type(award).objects.values().get(pk=award.pk)
    for key in ('is_qualifying','is_active','inactivated_at','last_qualified_at','updated_at'):row.pop(key,None)
    if hasattr(award,'configured_books'):row['books']=list(award.configured_books.order_by('pk').values())
    return row

def sources():
    return {r['id']:{k:v for k,v in r.items() if k!='is_active'} for r in ModifierProvenance.objects.order_by('pk').values()}

class TbrCompletionCorrectionTests(TestCase):
    setUp=tbr_fixture.PersonalTbrCompletionRewardTests.setUp
    locked_tbr=tbr_fixture.PersonalTbrCompletionRewardTests.locked_tbr
    submit_for=tbr_fixture.PersonalTbrCompletionRewardTests.submit_for
    qualify=tbr_fixture.PersonalTbrCompletionRewardTests.qualify
    def prepare(self):
        self.tbr,self.books,self.submissions=self.qualify()
        self.item=self.submissions[0];self.award=PersonalTBRCompletionAward.objects.get(personal_tbr=self.tbr)
        self.match=PersonalTBRMatch.objects.get(submission=self.item,is_qualifying=True)
    def values(self,operation):return {'domain':'tbr','entry_id':self.books[0].pk,'operation':operation,'reason':''}
    def apply(self,operation):
        values=self.values(operation);impact,token=preview_credit(submission=self.item,actor=self.host_user,**values)
        apply_credit(submission=self.item,actor=self.host_user,token=token,**values)
        return impact
    def test_reverse_restore_original_amount_attribution_and_receipts(self):
        self.prepare();original=frozen(self.award);old_sources=sources()
        impact=self.apply('reverse')
        self.award.refresh_from_db();self.assertFalse(self.award.is_qualifying)
        self.assertEqual((impact['before']['tbr_completion_bonus'],impact['after']['tbr_completion_bonus']),(1000,0))
        self.assertEqual(impact['after']['reader_total_pages']-impact['before']['reader_total_pages'],-1050)
        self.assertEqual(original,frozen(self.award));self.assertEqual(old_sources,sources())
        ChallengeMonth.objects.filter(pk=self.month.pk).update(tbr_completion_bonus_pages=2500)
        self.month.refresh_from_db()
        restored=self.apply('restore')
        self.award.refresh_from_db();self.assertTrue(self.award.is_qualifying)
        self.assertEqual(self.award.bonus_amount_snapshot,1000)
        self.assertEqual(original,frozen(self.award));self.assertEqual(old_sources,sources())
        self.assertEqual(restored['after']['tbr_completion_bonus'],1000)
        receipts=AuditEvent.objects.filter(object_type='CompletionAward',action__in=['completion.revoked','completion.restored'])
        self.assertEqual(receipts.count(),2);self.assertTrue(all(e.actor_id==self.host_user.pk for e in receipts))
        self.assertEqual(PersonalTBRCompletionAward.objects.count(),1)
    def test_preview_no_mutation_and_failure_rolls_back_award_and_match(self):
        self.prepare();before={m.__name__:list(m.objects.order_by('pk').values()) for m in (PersonalTBRCompletionAward,PersonalTBRMatch,ModifierProvenance,AuditEvent)}
        impact,token=preview_credit(submission=self.item,actor=self.host_user,**self.values('reverse'))
        self.assertEqual(before,{m.__name__:list(m.objects.order_by('pk').values()) for m in (PersonalTBRCompletionAward,PersonalTBRMatch,ModifierProvenance,AuditEvent)})
        with patch('core.completion_reconciliation._receipts',side_effect=ValidationError('Receipt failed')):
            with self.assertRaises(ValidationError):apply_credit(submission=self.item,actor=self.host_user,token=token,**self.values('reverse'))
        self.assertEqual(before,{m.__name__:list(m.objects.order_by('pk').values()) for m in (PersonalTBRCompletionAward,PersonalTBRMatch,ModifierProvenance,AuditEvent)})
    def test_zero_amount_award_restores_zero_after_configuration_increase(self):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(tbr_completion_bonus_pages=0)
        self.month.refresh_from_db();self.prepare();original=frozen(self.award)
        self.apply('reverse');ChallengeMonth.objects.filter(pk=self.month.pk).update(tbr_completion_bonus_pages=2000)
        self.apply('restore');self.assertEqual(original,frozen(self.award))
        self.assertEqual(self.award.bonus_amount_snapshot,0)
        self.assertFalse(ModifierProvenance.objects.filter(source_type='tbr_completion').exists())
    def test_genuinely_new_award_uses_current_configured_amount(self):
        tbr,books=self.locked_tbr();items=[self.submit_for(b) for b in books[:-1]]
        self.assertFalse(PersonalTBRCompletionAward.objects.exists())
        ChallengeMonth.objects.filter(pk=self.month.pk).update(tbr_completion_bonus_pages=1700)
        last=BookSubmission.objects.create(month=self.month,participant=self.reader,title=books[-1].title_snapshot,author=books[-1].author_snapshot,book_format='ebook',completed_on=self.month.starts_on,submitted_pages=100,approved_pages=100,status='approved')
        values={'domain':'tbr','entry_id':books[-1].pk,'operation':'assign','reason':''}
        impact,token=preview_credit(submission=last,actor=self.host_user,**values)
        self.assertFalse(PersonalTBRCompletionAward.objects.exists())
        apply_credit(submission=last,actor=self.host_user,token=token,**values)
        award=PersonalTBRCompletionAward.objects.get();self.assertEqual(award.bonus_amount_snapshot,1700)
        self.assertEqual(impact['after']['tbr_completion_bonus'],1700)
        self.assertEqual(ModifierProvenance.objects.filter(source_type='tbr_completion').count(),1)
    def test_stale_and_duplicate_actions_do_not_duplicate_awards(self):
        self.prepare();_,token=preview_credit(submission=self.item,actor=self.host_user,**self.values('reverse'))
        ChallengeMonth.objects.filter(pk=self.month.pk).update(tbr_completion_bonus_pages=2000)
        with self.assertRaises(ValidationError):apply_credit(submission=self.item,actor=self.host_user,token=token,**self.values('reverse'))
        self.apply('reverse');self.apply('restore')
        with self.assertRaises(ValidationError):self.apply('restore')
        self.assertEqual(PersonalTBRCompletionAward.objects.count(),1)
        self.assertEqual(ModifierProvenance.objects.filter(source_type='tbr_completion').count(),1)
    def test_missing_voided_and_inconsistent_sources_are_not_repaired(self):
        self.prepare();source=ModifierProvenance.objects.get(source_type='tbr_completion')
        ModifierProvenance.objects.filter(pk=source.pk).update(amount=999)
        with self.assertRaises(ValidationError):self.apply('reverse')
        self.match.refresh_from_db();self.assertTrue(self.match.is_qualifying)
        ModifierProvenance.objects.filter(pk=source.pk).update(amount=1000)
        self.apply('reverse')
        from django.utils import timezone
        ModifierProvenance.objects.filter(pk=source.pk).update(voided_at=timezone.now(),void_reason='Explicit historical void')
        with self.assertRaises(ValidationError):self.apply('restore')
        self.award.refresh_from_db();self.assertFalse(self.award.is_qualifying)
    def test_authority_and_completed_lifecycle_remain_unchanged(self):
        self.prepare()
        with self.assertRaises(PermissionDenied):preview_credit(submission=self.item,actor=self.reader_user,**self.values('reverse'))
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed')
        self.apply('reverse')
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='archived')
        with self.assertRaises((PermissionDenied,ValidationError)):self.apply('restore')

    def test_configuration_change_alone_does_not_reprice_or_add_receipts(self):
        from .personal_tbr_completion import synchronize_personal_tbr_completion_for_reader
        self.prepare();original=frozen(self.award);old_sources=sources()
        receipts=list(AuditEvent.objects.filter(object_type='CompletionAward').values())
        ChallengeMonth.objects.filter(pk=self.month.pk).update(tbr_completion_bonus_pages=9000)
        synchronize_personal_tbr_completion_for_reader(month=self.month,participant=self.reader)
        self.assertEqual(original,frozen(self.award));self.assertEqual(old_sources,sources())
        self.assertEqual(receipts,list(AuditEvent.objects.filter(object_type='CompletionAward').values()))
    def test_missing_completion_source_is_not_silently_rebuilt(self):
        self.prepare();ModifierProvenance.objects.filter(source_type='tbr_completion').delete()
        with self.assertRaisesMessage(ValidationError,'missing'):self.apply('reverse')
        self.match.refresh_from_db();self.assertTrue(self.match.is_qualifying)
        self.assertFalse(ModifierProvenance.objects.filter(source_type='tbr_completion').exists())
    def test_unrelated_credits_awards_and_original_receipts_are_unchanged(self):
        self.prepare()
        other=ModifierProvenance.objects.create(month=self.month,participant=self.reader,source_type='legacy_modifier',source_reference='g5a:unrelated',source_label='Unrelated reward',amount=77,effective_date=self.month.starts_on,applied_by=self.host_user)
        original=ModifierProvenance.objects.values().get(pk=other.pk)
        old_receipts=list(AuditEvent.objects.filter(object_type='CompletionAward').values())
        self.apply('reverse');self.apply('restore')
        self.assertEqual(original,ModifierProvenance.objects.values().get(pk=other.pk))
        for row in old_receipts:self.assertEqual(row,AuditEvent.objects.values().get(pk=row['id']))
    def test_g3b_request_confirmation_includes_completion_and_reader_total(self):
        from . import reader_corrections as requests,reader_submissions
        from django.urls import reverse
        self.prepare()
        item=requests.create(submission=self.item,actor=self.reader_user,domain='tbr',data={'version':reader_submissions.version(self.item,self.reader_user),'operation':'remove','target':self.books[0].pk})
        self.client.force_login(self.host_user)
        url=reverse('submission-review',args=[self.group.slug,self.month.pk,self.item.pk])
        response=self.client.get(url)
        self.assertContains(response,'Personal TBR completion bonus')
        self.assertContains(response,'1000 → 0')
        self.assertContains(response,'2350 → 1300')
        row=response.context['correction_reviews'][0]
        response=self.client.post(url,{'correction_action':'approve','request_id':item.pk,'identity':row['identity'],'token':row['form']['token'].value(),'note':''})
        self.assertEqual(response.status_code,302)
        self.award.refresh_from_db();self.assertFalse(self.award.is_qualifying)
        item.refresh_from_db();self.assertEqual(item.status,'approved')
    def test_book_correction_signed_impact_includes_completion_revocation(self):
        from .submission_corrections import correction_version,preview_correction,apply_previewed_correction
        self.prepare();values={'title':'Changed identity'}
        version=correction_version(self.item,self.host_user)
        plan=preview_correction(submission=self.item,actor=self.host_user,changes=values,version=version,_request_transaction=True)
        self.assertEqual(plan['completion_before']['tbr_completion_bonus'],1000)
        self.assertEqual(plan['completion_after']['tbr_completion_bonus'],0)
        apply_previewed_correction(submission=self.item,actor=self.host_user,changes=values,version=version,preview_token=plan['token'],confirm_approved=True,_request_transaction=True)
        self.award.refresh_from_db();self.assertFalse(self.award.is_qualifying)

    def test_missing_award_with_existing_credit_is_not_treated_as_new_earning(self):
        self.prepare();source=ModifierProvenance.objects.get(source_type='tbr_completion')
        PersonalTBRCompletionAward.objects.filter(pk=self.award.pk).delete()
        with self.assertRaisesMessage(ValidationError,'earning records are missing'):self.apply('reverse')
        self.assertFalse(PersonalTBRCompletionAward.objects.exists())
        self.match.refresh_from_db();self.assertTrue(self.match.is_qualifying)
        source.refresh_from_db();self.assertTrue(source.is_active)

    def test_new_award_date_change_invalidates_request_approval_impact(self):
        from datetime import datetime,timedelta,timezone as utc
        from . import reader_corrections as requests,reader_submissions
        tbr,books=self.locked_tbr();[self.submit_for(book) for book in books[:-1]]
        book=BookSubmission.objects.create(month=self.month,participant=self.reader,title=books[-1].title_snapshot,author=books[-1].author_snapshot,book_format='ebook',completed_on=self.month.starts_on,submitted_pages=100,approved_pages=100,status='approved')
        item=requests.create(submission=book,actor=self.reader_user,domain='tbr',data={'version':reader_submissions.version(book,self.reader_user),'operation':'add','target':books[-1].pk})
        options={'note':'','approved_pages':None};day=datetime(2026,12,1,18,tzinfo=utc.utc)
        with patch('core.personal_tbr_completion.timezone.now',return_value=day):
            _,token=requests.preview(item=item,actor=self.host_user,options=options)
        with patch('core.personal_tbr_completion.timezone.now',return_value=day+timedelta(days=1)):
            with self.assertRaises(ValidationError):requests.decide(item=item,actor=self.host_user,decision='approve',token=token,options=options,identity=requests.review_identity(item,self.host_user))
        self.assertFalse(PersonalTBRCompletionAward.objects.exists());item.refresh_from_db();self.assertEqual(item.status,'pending')

class BotmCompletionCorrectionTests(TestCase):
    setUp=botm_fixture.BotmCompletionRewardTests.setUp
    books=botm_fixture.BotmCompletionRewardTests.books
    submit_for=botm_fixture.BotmCompletionRewardTests.submit_for
    qualify=botm_fixture.BotmCompletionRewardTests.qualify
    def test_reverse_restore_preserves_original_botm_award(self):
        books,items=self.qualify(2)
        award=BotmCompletionAward.objects.get();original=frozen(award);original_sources=sources()
        values={'domain':'botm','entry_id':books[0].pk,'operation':'reverse','reason':''}
        impact,token=preview_credit(submission=items[0],actor=self.host_user,**values)
        apply_credit(submission=items[0],actor=self.host_user,token=token,**values)
        self.assertEqual((impact['before']['botm_completion_bonus'],impact['after']['botm_completion_bonus']),(200,0))
        ChallengeMonth.objects.filter(pk=self.month.pk).update(botm_completion_bonus_pages=800)
        values['operation']='restore';_,token=preview_credit(submission=items[0],actor=self.host_user,**values)
        apply_credit(submission=items[0],actor=self.host_user,token=token,**values)
        self.assertEqual(original,frozen(award));self.assertEqual(original_sources,sources())
        self.assertEqual(BotmCompletionAward.objects.count(),1)

class PromptCompletionCorrectionTests(TestCase):
    setUp=prompt_fixture.PromptFoundationTests.setUp
    token=prompt_fixture.PromptFoundationTests.token
    prompt=prompt_fixture.PromptFoundationTests.prompt
    settings=prompt_fixture.PromptFoundationTests.settings
    def prepare(self,kind):
        from .prompt_reservations import replace_selections
        from .prompt_scoring import review_prompts
        self.prompt_item=self.prompt(kind=kind)
        self.settings(kind=kind,enabled=True,completion_bonus=300)
        replace_selections(submission=self.book,actor=self.actor,selections={kind:self.prompt_item.pk})
        review_prompts(self.book,self.actor,{kind:'qualified'})
        self.award=PromptCompletion.objects.get(category__kind=kind)
    def change(self,kind,decision):
        from .submission_corrections import preview_correction,apply_previewed_correction,correction_version
        values={'prompt_decisions':{kind:decision},'prompt_rejection_reasons':{kind:'Reader requested a qualification correction.'}}
        version=correction_version(self.book,self.actor)
        preview=preview_correction(submission=self.book,actor=self.actor,changes=values,version=version,_request_transaction=True)
        apply_previewed_correction(submission=self.book,actor=self.actor,changes=values,version=version,preview_token=preview['token'],confirm_approved=True,_request_transaction=True)
        return preview
    def test_bingo_reverse_restore_preserves_original_bonus_and_receipt(self):
        self.prepare('bingo');original=frozen(self.award);old_sources=sources()
        preview=self.change('bingo','rejected')
        self.assertEqual((preview['completion_before']['bingo_completion_bonus'],preview['completion_after']['bingo_completion_bonus']),(300,0))
        self.settings(kind='bingo',enabled=True,completion_bonus=900)
        self.change('bingo','qualified')
        self.assertEqual(original,frozen(self.award));self.assertEqual(old_sources,sources())
        self.assertEqual(PromptCompletion.objects.count(),1)
    def test_scavenger_reverse_restore_preserves_original_bonus(self):
        self.prepare('scavenger');original=frozen(self.award)
        self.change('scavenger','rejected');self.settings(kind='scavenger',enabled=True,completion_bonus=900)
        self.change('scavenger','qualified');self.assertEqual(original,frozen(self.award))
        self.award.refresh_from_db();self.assertTrue(self.award.is_active)
    def test_preview_and_repeated_sync_do_not_create_extra_receipts(self):
        self.prepare('bingo');before=list(AuditEvent.objects.filter(object_type='CompletionAward').values())
        from .prompt_scoring import _completion
        from .models import PromptCategory
        _completion(PromptCategory.objects.get(pk=self.prompt_item.category_id),self.book.participant_id,self.actor,self.book)
        self.assertEqual(before,list(AuditEvent.objects.filter(object_type='CompletionAward').values()))
        self.assertEqual(totals(self.book)['bingo_completion_bonus'],300)


from . import test_scavenger_photo_review as photo_fixture
class MixedScavengerCompletionTests(TestCase):
    setUp=photo_fixture.PhotoReviewTests.setUp
    token=photo_fixture.PhotoReviewTests.token
    prompt=photo_fixture.PhotoReviewTests.prompt
    settings=photo_fixture.PhotoReviewTests.settings
    create=photo_fixture.PhotoReviewTests.create
    review=photo_fixture.PhotoReviewTests.review
    def test_photo_credit_void_restore_reuses_mixed_completion_amount(self):
        from .prompt_reservations import replace_selections
        from .prompt_scoring import review_prompts
        from .photo_actions import change_photo_credit,management_version
        replace_selections(submission=self.book,actor=self.actor,selections={'scavenger':self.book_prompt.pk})
        photo=self.review(self.create())
        review_prompts(self.book,self.actor,{'scavenger':'qualified'})
        award=PromptCompletion.objects.get(category__kind='scavenger');original=frozen(award);old_sources=sources()
        change_photo_credit(photo_id=photo.pk,actor=self.actor,version=management_version(photo,self.actor,'void'),action='void',reason='Correct qualification')
        award.refresh_from_db();self.assertFalse(award.is_active)
        self.settings(kind='scavenger',enabled=True,completion_bonus=800)
        photo.refresh_from_db()
        change_photo_credit(photo_id=photo.pk,actor=self.actor,version=management_version(photo,self.actor,'restore'),action='restore',reason='Restore qualification')
        award.refresh_from_db();self.assertTrue(award.is_active)
        self.assertEqual(original,frozen(award));self.assertEqual(old_sources,sources())


from django.test import TransactionTestCase,override_settings
from . import test_correction_discord_events as event_fixture
@override_settings(NORTHBOUND_DISCORD_EVENTS_ENABLED=True,NORTHBOUND_DISCORD_NOTIFICATIONS_ENABLED=True,NORTHBOUND_DISCORD_ALLOW_DEVELOPMENT=True)
class CompletionNotificationPolicyTests(TransactionTestCase):
    setUp=event_fixture.CorrectionDiscordEventTests.setUp
    admin=event_fixture.CorrectionDiscordEventTests.admin
    submission=event_fixture.CorrectionDiscordEventTests.submission
    setup_immersive=event_fixture.CorrectionDiscordEventTests.setup_immersive
    activate_events=event_fixture.CorrectionDiscordEventTests.activate_events
    def test_completion_receipts_do_not_introduce_discord_notification_types(self):
        from .models import BotmBook,DiscordEventDelivery
        self.activate_events()
        ChallengeMonth.objects.filter(pk=self.month.pk).update(botm_enabled=True,botm_completion_bonus_pages=200)
        self.item.refresh_from_db()
        book=BotmBook.objects.create(month=self.month,position=1,title_snapshot=self.item.title,author_snapshot=self.item.author,page_count_snapshot=350,bonus_pages=20)
        values={'domain':'botm','entry_id':book.pk,'reason':''}
        for operation in ('assign','reverse','restore'):
            with self.subTest(operation=operation):
                values['operation']=operation
                _,token=preview_credit(submission=self.item,actor=self.actor,**values)
                self.assertEqual(DiscordEventDelivery.objects.count(),0)
                apply_credit(submission=self.item,actor=self.actor,token=token,**values)
                self.assertEqual(DiscordEventDelivery.objects.count(),0)
        self.assertEqual(AuditEvent.objects.filter(object_type='CompletionAward',actor=self.actor).count(),3)
