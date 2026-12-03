"""G4B only: plain workspace controls over existing correction services."""
from unittest.mock import patch
from django.test import TransactionTestCase
from django.urls import reverse
from django.utils import timezone
from . import test_staff_qualification_corrections as fixture
from . import test_book_audit as audit_fixture
from .models import (BookSubmission,ThemeClaim,ImmersiveRequest,AuditEvent,ModifierProvenance,
    ReaderCorrectionRequest,ChallengeMonth,PersonalTBRMatch,MonthTheme,BotmMatch)
from .book_workspace import WorkspaceCreditForm

class StaffBookUsabilityTests(TransactionTestCase):
    setUp=fixture.StaffQualificationCorrectionTests.setUp
    admin=fixture.StaffQualificationCorrectionTests.admin
    submission=fixture.StaffQualificationCorrectionTests.submission
    setup_immersive=fixture.StaffQualificationCorrectionTests.setup_immersive
    snapshot=fixture.StaffQualificationCorrectionTests.snapshot
    def prepare(self):
        self.setup_immersive();self.client.force_login(self.actor)
        self.url=reverse('submission-review',args=[self.month.group.slug,self.month.pk,self.item.pk])
    def data(self,**values):
        form=self.client.get(self.url).context['protected_books']['form']
        result={form.add_prefix(name):form[name].value() for name in form.fields if form[name].value() is not None}
        result['audit_action']='book-preview';result.update(values);return result
    def test_management_opens_single_workspace_and_plain_actions(self):
        self.prepare()
        response=self.client.get(reverse('submission-manage',args=[self.month.group.slug,self.month.pk,self.item.pk]))
        self.assertContains(response,'Book Audit');self.assertContains(response,'Change or remove')
        self.assertNotContains(response,'Exceptional Credit Override');self.assertNotContains(response,'Preview qualification')
        self.assertContains(response,'Manage this Reader’s TBR')
        self.assertContains(response,'value="reverse"');self.assertNotContains(response,'Reverse qualification')
    def test_links_notes_save_directly_with_truthful_attribution(self):
        self.prepare();claims=list(self.item.theme_claims.values());before=list(ModifierProvenance.objects.values())
        response=self.client.post(self.url,self.data(**{'correction-reference_url':'https://example.invalid/verified','correction-review_notes':'Checked'}))
        self.assertEqual(response.status_code,302);self.item.refresh_from_db()
        self.assertEqual(self.item.reference_url,'https://example.invalid/verified')
        self.assertEqual(before,list(ModifierProvenance.objects.values()));self.assertEqual(claims,list(self.item.theme_claims.values()))
        self.assertTrue(AuditEvent.objects.filter(action='submission.corrected',actor=self.actor).exists())
    def test_proven_neutral_title_saves_without_visible_preview(self):
        self.prepare()
        # Existing identity normalization and scoring establish this case as neutral.
        response=self.client.post(self.url,self.data(**{'correction-title':self.item.title.upper()}))
        self.assertEqual(response.status_code,302);self.item.refresh_from_db()
        self.assertEqual(self.item.title,self.book.title.upper())
        self.assertTrue(self.item.personal_tbr_matches.filter(is_qualifying=True).exists())
    def test_pages_preview_is_single_confirmation_and_stale_inputs_fail_safely(self):
        self.prepare();data=self.data(**{'correction-submitted_pages':375})
        before=self.snapshot();response=self.client.post(self.url,data)
        self.assertContains(response,'Confirm changes');self.assertEqual(before,self.snapshot())
        self.assertNotContains(response,'correction-confirm_approved')
        data.update({'audit_action':'book-apply','correction-preview_token':response.context['protected_books']['form']['preview_token'].value()})
        BookSubmission.objects.filter(pk=self.item.pk).update(reference_url='https://example.invalid/concurrent')
        before=self.snapshot();response=self.client.post(self.url,data)
        self.assertEqual(response.status_code,200);self.assertEqual(before,self.snapshot())
        self.assertTrue(response.context['protected_books']['form'].non_field_errors())
    def test_remove_tbr_uses_current_entry_without_duplicate_destination_selection(self):
        self.prepare();before=self.snapshot();other=list(self.item.botm_matches.values())
        response=self.client.post(self.url,{'audit_action':'credit-preview','credit_domain':'tbr','tbr-operation':'reverse'})
        self.assertContains(response,'Confirm qualification change');self.assertEqual(before,self.snapshot())
        entry=next(row for row in response.context['protected_credit'] if row['domain']=='tbr')
        data={'audit_action':'credit-apply','credit_domain':'tbr','tbr-operation':'reverse','tbr-preview_token':entry['form']['preview_token'].value()}
        self.assertEqual(self.client.post(self.url,data).status_code,302)
        self.assertFalse(self.item.personal_tbr_matches.filter(is_qualifying=True).exists())
        self.assertEqual(other,list(self.item.botm_matches.values()))
    def test_add_reuses_restore_service_after_prior_rejection(self):
        self.prepare()
        match=PersonalTBRMatch.objects.get(submission=self.item,is_qualifying=True)
        from .administrative_matching import preview_credit,apply_credit
        values=dict(domain='tbr',entry_id=match.personal_tbr_book_id,operation='reverse',reason='')
        _,token=preview_credit(submission=self.item,actor=self.actor,**values)
        apply_credit(submission=self.item,actor=self.actor,token=token,**values)
        form=WorkspaceCreditForm({'tbr-operation':'assign','tbr-entry':match.personal_tbr_book_id},submission=self.item,domain='tbr',prefix='tbr')
        self.assertTrue(form.is_valid(),form.errors);self.assertEqual(form.operation_data('tbr')['operation'],'restore')
    def test_immersive_add_and_remove_reuse_signed_services_and_captured_rate(self):
        self.prepare();before=self.snapshot()
        data={'audit_action':'immersive-preview','ir-operation':'add'}
        response=self.client.post(self.url,data);self.assertEqual(before,self.snapshot())
        self.assertContains(response,'Confirm add')
        data.update({'audit_action':'immersive-apply','ir-preview_token':response.context['protected_immersive']['form']['preview_token'].value()})
        self.assertEqual(self.client.post(self.url,data).status_code,302)
        request=self.item.immersive_requests.get(status='approved');self.assertEqual(request.requester,self.actor)
        old=request.captured_percent
        ChallengeMonth.objects.filter(pk=self.month.pk).update(immersive_bonus_percent=99)
        data={'audit_action':'immersive-preview','ir-operation':'revoke','ir-request_id':request.pk}
        response=self.client.post(self.url,data);self.assertContains(response,'Confirm remove')
        data.update({'audit_action':'immersive-apply','ir-preview_token':response.context['protected_immersive']['form']['preview_token'].value()})
        self.assertEqual(self.client.post(self.url,data).status_code,302)
        request.refresh_from_db();self.assertEqual(request.captured_percent,old);self.assertEqual(request.status,'revoked')
    def test_lifecycle_reader_scope_and_legacy_urls_remain_restricted(self):
        self.prepare();data=self.data()
        self.client.force_login(self.reader.user)
        self.assertEqual(self.client.post(self.url,data).status_code,403)
        self.client.force_login(self.actor)
        for status in ('completed','archived'):
            ChallengeMonth.objects.filter(pk=self.month.pk).update(status=status)
            response=self.client.get(reverse('submission-manage',args=[self.month.group.slug,self.month.pk,self.item.pk]))
            self.assertEqual(response.status_code,200)
            if status=='completed':self.assertContains(response,'name="credit_domain"')
            else:self.assertNotContains(response,'name="credit_domain"')
            before=self.snapshot()
            self.assertEqual(self.client.post(self.url,data).status_code,200 if status=='completed' else 302)
            self.assertEqual(before,self.snapshot())

    def test_botm_add_change_remove_use_existing_atomic_services(self):
        self.prepare()
        from .models import BotmBook
        ChallengeMonth.objects.filter(pk=self.month.pk).update(botm_enabled=True)
        one=BotmBook.objects.create(month=self.month,position=1,title_snapshot=self.item.title,author_snapshot=self.item.author,bonus_pages=10,page_count_snapshot=100)
        two=BotmBook.objects.create(month=self.month,position=2,title_snapshot='Alternate title',author_snapshot=self.item.author,bonus_pages=10,page_count_snapshot=100)
        original_tbr=list(self.item.personal_tbr_matches.values())
        for operation,entry in [('assign',one),('reassign',two),('reverse',None)]:
            values={'audit_action':'credit-preview','credit_domain':'botm','botm-operation':operation,
                'botm-reason':'Verified this selection.'}
            if entry:values['botm-entry']=entry.pk
            current=self.item.botm_matches.filter(is_qualifying=True).first()
            if operation=='reassign':values['botm-source_entry']=current.botm_book_id
            before=self.snapshot();response=self.client.post(self.url,values)
            self.assertEqual(before,self.snapshot())
            row=next(row for row in response.context['protected_credit'] if row['domain']=='botm')
            self.assertIsNotNone(row['preview'],row['form'].errors)
            values.update({'audit_action':'credit-apply','botm-preview_token':row['form']['preview_token'].value()})
            self.assertEqual(self.client.post(self.url,values).status_code,302)
        self.assertFalse(self.item.botm_matches.filter(is_qualifying=True).exists())
        self.assertEqual(original_tbr,list(self.item.personal_tbr_matches.values()))
    def test_neutral_save_rechecks_state_after_internal_preview(self):
        self.prepare();data=self.data(**{'correction-title':self.item.title.upper()})
        from .book_workspace import preview_correction
        def concurrent(**kwargs):
            result=preview_correction(**kwargs)
            BookSubmission.objects.filter(pk=self.item.pk).update(review_notes='Concurrent note')
            return result
        with patch('core.book_workspace.preview_correction',side_effect=concurrent):
            response=self.client.post(self.url,data)
        self.assertEqual(response.status_code,200)
        self.assertTrue(response.context['protected_books']['form'].non_field_errors())
        self.item.refresh_from_db();self.assertEqual(self.item.title,self.book.title)
    def test_new_control_requires_destination_server_side(self):
        self.prepare()
        form=WorkspaceCreditForm({'tbr-operation':'reassign'},submission=self.item,domain='tbr',prefix='tbr')
        self.assertFalse(form.is_valid());self.assertIn('entry',form.errors)
        self.assertFalse(form.fields['entry'].required)


    def test_destructive_actions_remain_available_through_existing_guarded_routes(self):
        self.prepare();root=self.admin('platform');self.client.force_login(root)
        url=reverse('submission-manage',args=[self.month.group.slug,self.month.pk,self.item.pk])
        response=self.client.get(url)
        self.assertContains(response,'Remove book')
        self.assertContains(response,reverse('submission-remove',args=[self.month.group.slug,self.month.pk,self.item.pk]))
        BookSubmission.objects.filter(pk=self.item.pk).update(is_removed=True)
        response=self.client.get(url)
        self.assertTemplateUsed(response,'core/submission_manage.html')
        self.assertContains(response,'Restore Submission')


    def test_completion_date_change_retains_confirmation_for_scoring_attribution(self):
        self.prepare()
        self.item=BookSubmission.objects.create(month=self.month,participant=self.reader,title='Unmatched book',
            author='Unrelated author',book_format='ebook',status='approved',submitted_pages=100,approved_pages=100,
            completed_on=self.item.completed_on)
        self.url=reverse('submission-review',args=[self.month.group.slug,self.month.pk,self.item.pk])
        from datetime import timedelta
        date=self.item.completed_on+timedelta(days=1)
        response=self.client.post(self.url,self.data(**{'correction-completed_on':str(date)}))
        self.assertEqual(response.status_code,200);self.assertContains(response,'Confirm changes')
        self.item.refresh_from_db();self.assertNotEqual(self.item.completed_on,date)


class QualificationWorkspaceTests(TransactionTestCase):
    setUp=audit_fixture.BookAuditTests.setUp
    token=audit_fixture.BookAuditTests.token
    prompt=audit_fixture.BookAuditTests.prompt
    settings=audit_fixture.BookAuditTests.settings
    pending=audit_fixture.BookAuditTests.pending
    audit=audit_fixture.BookAuditTests.audit
    prepare_pending=audit_fixture.BookAuditTests.prepare_pending
    payload=audit_fixture.BookAuditTests.payload
    audit_url=audit_fixture.BookAuditTests.audit_url
    def data(self):
        self.client.force_login(self.actor)
        form=self.client.get(self.audit_url()).context['protected_books']['form']
        return {form.add_prefix(name):form[name].value() for name in form.fields if form[name].value() is not None}|{'audit_action':'book-preview'}
    def test_all_pending_decisions_and_reader_requests_survive_direct_edit(self):
        self.client.force_login(self.actor)
        request=ReaderCorrectionRequest.objects.create(submission=self.book,requested_by=self.reader.user,domain='pages',
            proposed={'value':410},original={'submitted_pages':368,'approved_pages':368},baseline='0'*64)
        before={model.__name__:list(model.objects.values()) for model in (ReaderCorrectionRequest,ThemeClaim,ImmersiveRequest)}
        data=self.data();data['correction-reference_url']='https://example.invalid/reference'
        response=self.client.post(self.audit_url(),data);self.assertEqual(response.status_code,302)
        self.assertEqual(before,{model.__name__:list(model.objects.values()) for model in (ReaderCorrectionRequest,ThemeClaim,ImmersiveRequest)})
        self.assertEqual(set(self.book.prompt_claims.values_list('state',flat=True)),{'reserved'})
    def test_prompt_choices_are_book_only_and_finalized_controls_are_plain(self):
        self.audit(prompt_decisions={'bingo':'qualified','scavenger':'qualified'})
        self.client.force_login(self.actor);response=self.client.get(self.audit_url())
        form=response.context['protected_books']['form']
        self.assertNotIn(self.photo_prompt.pk,list(form.fields['scavenger_prompt'].queryset.values_list('pk',flat=True)))
        self.assertContains(response,'Book prompts · Add, change or remove')
        self.assertEqual(form.fields['prompt_decision_bingo'].choices[0],('','Leave unchanged'))
        self.assertNotContains(response,'Scavenger Hunt photo')
    def test_theme_add_requires_single_impact_confirmation_and_preserves_other_decisions(self):
        self.client.force_login(self.actor)
        theme=MonthTheme.objects.create(month=self.month,name='Added Theme',starts_on=self.month.starts_on,ends_on=self.month.ends_on,bonus_pages=20)
        data=self.data();data['correction-themes']=list(self.book.theme_claims.values_list('theme_id',flat=True))+[theme.pk]
        original=list(self.book.theme_claims.values())
        response=self.client.post(self.audit_url(),data);self.assertContains(response,'Confirm changes')
        self.assertEqual(original,list(self.book.theme_claims.values()))
        data.update({'audit_action':'book-apply','correction-preview_token':response.context['protected_books']['form']['preview_token'].value()})
        self.assertEqual(self.client.post(self.audit_url(),data).status_code,302)
        self.assertEqual(self.book.theme_claims.filter(status='pending').count(),2)
        self.assertTrue(self.book.theme_claims.filter(theme=theme,status='approved').exists())
    def test_initial_review_defaults_stay_unchanged(self):
        self.prepare_pending();self.client.force_login(self.actor)
        response=self.client.get(self.audit_url())
        self.assertEqual(response.context['form']['status'].value(),'')
        self.assertTrue(all(form['status'].value()=='' for form in response.context['claim_formset'].forms))
        self.assertTrue(self.photo.pk)

    def test_prompt_remove_restore_and_completion_impact_stay_in_workspace(self):
        self.audit(prompt_decisions={'bingo':'qualified','scavenger':'qualified'})
        self.client.force_login(self.actor)
        original_photo=type(self.photo).objects.values().get(pk=self.photo.pk)
        for decision in ('rejected','qualified'):
            data=self.data();data['correction-prompt_decision_bingo']=decision
            data['correction-prompt_rejection_reason_bingo']='Selected the wrong prompt.' if decision=='rejected' else ''
            response=self.client.post(self.audit_url(),data)
            self.assertContains(response,'Confirm changes')
            self.assertIsNotNone(response.context['protected_books']['preview'])
            data.update({'audit_action':'book-apply','correction-preview_token':response.context['protected_books']['form']['preview_token'].value()})
            self.assertEqual(self.client.post(self.audit_url(),data).status_code,302)
            self.assertTrue(self.book.prompt_claims.filter(category__kind='bingo',is_current=True,state=decision).exists())
        self.assertEqual(original_photo,type(self.photo).objects.values().get(pk=self.photo.pk))
        self.assertEqual(self.book.theme_claims.filter(status='pending').count(),2)
