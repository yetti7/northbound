"""G5B-2: ordinary navigation and exceptional repair safeguards, without new powers."""
from html.parser import HTMLParser
from unittest.mock import patch
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.utils import timezone
from . import test_staff_tbr_entries as fixture
from .models import (PersonalTBRBook,BookSubmission,PersonalTBRMatch,ModifierProvenance,
    AuditEvent,RecoveryOperation,MonthTheme,ThemeClaim,CatalogBook,ChallengeMonth)
from .personal_tbr import staff_tbr_entry_version
from .recovery_presentation import equivalent_title_edit_url

class Details(HTMLParser):
    def __init__(self,html):super().__init__();self.open=[];self.count=0;self.depth=0;self.underflow=False;self.feed(html)
    def handle_starttag(self,tag,attrs):
        if tag=='details':self.count+=1;self.depth+=1;self.open.append('open' in dict(attrs))
    def handle_endtag(self,tag):
        if tag=='details':
            self.depth-=1
            if self.depth<0:self.underflow=True

class RecoveryUsabilityTests(TestCase):
    def setUp(self):
        fixture.StaffTbrEntryTests.setUp(self)
        self.root=get_user_model().objects.create_user('repair-root',is_superuser=True,password='synthetic-password')
        self.client.force_login(self.root)
    def title_url(self):return reverse('recovery-tbr-title',args=[self.first.pk])
    def book(self):
        return BookSubmission.objects.create(month=self.month,participant=self.reader,title='Reader book',author='Author',
            completed_on=self.month.starts_on,book_format='ebook',submitted_pages=100)
    def state(self):return {model.__name__:list((model.all_objects if model is PersonalTBRBook else model.objects).order_by('pk').values())
        for model in (PersonalTBRBook,BookSubmission,PersonalTBRMatch,ModifierProvenance,AuditEvent,RecoveryOperation)}
    def test_home_prefers_ordinary_management_and_collapses_diagnostics(self):
        with patch('core.views.stored_backup_advisory',return_value={'exists':False,'is_recent':False}):
            response=self.client.get(reverse('advanced-recovery'))
        self.assertContains(response,reverse('platform-tbr-management'))
        self.assertContains(response,reverse('platform-submission-activity'))
        self.assertContains(response,'Repair tools');self.assertNotContains(response,'No generic recovery CRUD')
        details=Details(response.content.decode());self.assertGreaterEqual(details.count,2);self.assertFalse(any(details.open))
        for route in ('recovery-challenge-list','recovery-group-list','recovery-account-list','recovery-submission-list',
            'recovery-theme-list','recovery-provenance-list','recovery-botm-list','recovery-tbr-list','recovery-game-list',
            'recovery-checkpoint-list','recovery-hardcover-list'):
            self.assertContains(response,reverse(route))
    def test_equivalent_unused_title_route_has_no_recovery_confirmation(self):
        url=equivalent_title_edit_url(self.root,self.first)
        self.assertTrue(url);self.assertRedirects(self.client.get(self.title_url()),url)
        kept=PersonalTBRBook.objects.values().get(pk=self.kept.pk)
        enrollment=type(self.enrollment).objects.values().get(pk=self.enrollment.pk)
        payload={'version':staff_tbr_entry_version(self.enrollment,self.tbr,self.root),
            'tbr-books-TOTAL_FORMS':'1','tbr-books-INITIAL_FORMS':'0','tbr-books-MAX_NUM_FORMS':'1',
            'tbr-books-0-title_snapshot':'Corrected title','tbr-books-0-author_snapshot':self.first.author_snapshot,
            'tbr-books-0-ORDER':'1'}
        response=self.client.post(url,payload);self.assertEqual(response.status_code,302)
        self.first.refresh_from_db();self.assertEqual(self.first.title_snapshot,'Corrected title')
        self.assertEqual(kept,PersonalTBRBook.objects.values().get(pk=self.kept.pk))
        self.assertEqual(enrollment,type(self.enrollment).objects.values().get(pk=self.enrollment.pk))
        self.assertFalse(RecoveryOperation.objects.exists())
        self.assertTrue(AuditEvent.objects.filter(action='challenge_tbr.staff_updated',actor=self.root).exists())
    def test_explicit_exceptional_title_path_and_post_guards_remain(self):
        response=self.client.get(self.title_url()+'?repair=1');self.assertEqual(response.status_code,200)
        self.assertContains(response,'Preview Title Correction')
        response=self.client.post(self.title_url(),{'action':'preview','title':'Repaired title'})
        token=response.context['preview_token'];self.assertTrue(token)
        before=PersonalTBRBook.objects.values().get(pk=self.first.pk)
        response=self.client.post(self.title_url(),{'action':'apply','preview_token':token,'reason':'Exceptional repair',
            'confirmation':'Incorrect target','current_password':'wrong'})
        self.assertEqual(response.status_code,200);self.assertEqual(before,PersonalTBRBook.objects.values().get(pk=self.first.pk))
    def test_no_redirect_for_non_equivalent_catalogue_or_display_or_disabled_state(self):
        catalog=CatalogBook.objects.create(provider='hardcover',provider_book_id='repair-fixture',title='Original',author='Author')
        for values in ({'catalog_book':catalog},{'source_url_snapshot':'https://example.invalid/source'},
                       {'display_author':'Different display author'},{'display_cover_url':'https://example.invalid/cover'}):
            original=PersonalTBRBook.objects.values().get(pk=self.first.pk)
            PersonalTBRBook.objects.filter(pk=self.first.pk).update(**values);self.first.refresh_from_db()
            self.assertIsNone(equivalent_title_edit_url(self.root,self.first))
            self.assertEqual(self.client.get(self.title_url()).status_code,200)
            PersonalTBRBook.objects.filter(pk=self.first.pk).update(**{k:v for k,v in original.items() if k!='id'})
        ChallengeMonth.objects.filter(pk=self.month.pk).update(tbr_enabled=False)
        self.first=PersonalTBRBook.objects.select_related('personal_tbr__enrollment__month').get(pk=self.first.pk)
        self.assertIsNone(equivalent_title_edit_url(self.root,self.first))
        self.assertEqual(self.client.get(self.title_url()).status_code,200)
    def test_references_preserve_exceptional_path_and_are_not_rewritten(self):
        from .matching_intent import entry_evidence
        item=self.book();BookSubmission.objects.filter(pk=item.pk).update(selected_tbr_book=self.first,reader_intent={'tbr':entry_evidence(self.first)})
        self.assertIsNone(equivalent_title_edit_url(self.root,self.first));before=self.state()
        self.assertEqual(self.client.get(self.title_url()).status_code,200)
        self.assertEqual(before,self.state())
    def test_tbr_management_link_and_retired_diagnostics_preserve_all_entries(self):
        PersonalTBRBook.all_objects.filter(pk=self.kept.pk).update(is_retired=True,retired_at=timezone.now(),retired_by=self.root)
        before=self.state()
        response=self.client.get(reverse('recovery-tbr-detail',args=[self.tbr.pk]))
        self.assertContains(response,reverse('staff-challenge-tbr',args=[self.group.slug,self.month.pk,self.reader.pk]))
        self.assertContains(response,'Retained entries');self.assertContains(response,self.kept.title_snapshot)
        for route in ('recovery-tbr-rebuild','recovery-tbr-entry'):
            self.assertContains(response,reverse(route,args=[self.tbr.pk if route.endswith('rebuild') else self.first.pk]))
        self.assertFalse(any(Details(response.content.decode()).open));self.assertEqual(before,self.state())
        response=self.client.get(reverse('recovery-tbr-list'));tbr=list(response.context['tbrs'])[0]
        self.assertEqual(tbr.recovery_book_count,1)
    def test_book_repair_removal_and_purge_remain_but_management_is_primary(self):
        book=self.book();before=self.state()
        response=self.client.get(reverse('recovery-submission-detail',args=[book.pk]))
        self.assertContains(response,reverse('submission-manage',args=[self.group.slug,self.month.pk,book.pk]))
        self.assertContains(response,reverse('recovery-submission-status',args=[book.pk]))
        self.assertContains(response,reverse('recovery-submission-purge',args=[book.pk]))
        self.assertFalse(any(Details(response.content.decode()).open));self.assertEqual(before,self.state())
    def test_claim_repair_is_retained_collapsed_and_invalid_posts_show_errors(self):
        book=self.book();theme=MonthTheme.objects.create(month=self.month,name='Theme',starts_on=self.month.starts_on,ends_on=self.month.ends_on)
        claim=ThemeClaim.objects.create(submission=book,theme=theme,status='pending')
        url=reverse('recovery-theme-claim',args=[claim.pk]);response=self.client.get(url)
        self.assertContains(response,'Manage book qualifications');self.assertFalse(any(Details(response.content.decode()).open))
        before=self.state();response=self.client.post(url,{'status':'approved'})
        self.assertEqual(response.status_code,200);self.assertTrue(any(Details(response.content.decode()).open))
        self.assertTrue(response.context['form'].errors);self.assertEqual(before,self.state())
    def test_destructive_repair_reason_typed_confirmation_and_password_are_retained(self):
        book=self.book();url=reverse('recovery-submission-purge',args=[book.pk])
        with patch('core.views.stored_backup_advisory',return_value={'exists':False,'is_recent':False}):
            response=self.client.get(url)
            fields=response.context['form'].fields
            self.assertTrue(fields['reason'].required);self.assertTrue(fields['confirmation'].required)
            self.assertIn('current_password',fields)
            before=BookSubmission.objects.values().get(pk=book.pk)
            response=self.client.post(url,{'reason':'Repair malformed record','confirmation':book.title,'current_password':'wrong'})
        self.assertEqual(response.status_code,200);self.assertEqual(before,BookSubmission.objects.values().get(pk=book.pk))
    def test_non_platform_staff_cannot_enter_recovery_or_use_redirect_as_bypass(self):
        self.client.force_login(self.staff_user)
        self.assertIn(self.client.get(reverse('advanced-recovery')).status_code,(302,403))
        self.assertIn(self.client.get(self.title_url()).status_code,(302,403))
        self.client.force_login(self.reader_user)
        self.assertIn(self.client.get(reverse('recovery-tbr-detail',args=[self.tbr.pk])).status_code,(302,403))

    def test_details_are_balanced_and_history_links_open_ordinary_management(self):
        book=self.book();theme=MonthTheme.objects.create(month=self.month,name='Theme details',starts_on=self.month.starts_on,ends_on=self.month.ends_on)
        claim=ThemeClaim.objects.create(submission=book,theme=theme,status='pending')
        from .models import BotmBook,ModifierProvenance
        from .botm_matching import _pending_candidate
        botm=BotmBook.objects.create(month=self.month,position=1,title_snapshot='BOTM',author_snapshot='Writer',page_count_snapshot=100)
        match=_pending_candidate(botm,book,'Repair diagnostic fixture')
        source=ModifierProvenance.objects.create(month=self.month,participant=self.reader,submission=book,
            source_type='theme_bonus',source_reference=f'theme_claim:{claim.pk}',source_label='Theme',amount=10,effective_date=self.month.starts_on)
        routes=[('advanced-recovery',[]),('recovery-submission-detail',[book.pk]),('recovery-tbr-detail',[self.tbr.pk]),
            ('recovery-theme-claim',[claim.pk]),('recovery-theme-detail',[theme.pk]),('recovery-botm-book-detail',[botm.pk]),
            ('recovery-botm-match',[match.pk]),('recovery-provenance-detail',[source.pk]),('recovery-challenge-detail',[self.month.pk])]
        for name,args in routes:
            with patch('core.views.stored_backup_advisory',return_value={'exists':False,'is_recent':False}):response=self.client.get(reverse(name,args=args))
            self.assertEqual(response.status_code,200,name)
            parsed=Details(response.content.decode());self.assertEqual(parsed.depth,0,name);self.assertFalse(parsed.underflow,name)
            self.assertFalse(any(parsed.open),name)
            if name in ('recovery-theme-detail','recovery-botm-book-detail'):
                self.assertContains(response,reverse('submission-manage',args=[self.group.slug,self.month.pk,book.pk]))
    def test_explicit_title_repair_still_applies_with_its_existing_security_checks(self):
        from .recovery_tbr_title import confirmation_label
        response=self.client.post(self.title_url(),{'action':'preview','title':'Exceptional corrected title'})
        token=response.context['preview_token'];self.assertTrue(token)
        response=self.client.post(self.title_url(),{'action':'apply','preview_token':token,'reason':'Exceptional snapshot repair',
            'confirmation':confirmation_label(self.first),'current_password':'synthetic-password'})
        self.assertEqual(response.status_code,302)
        self.first.refresh_from_db();self.assertEqual(self.first.title_snapshot,'Exceptional corrected title')
        self.assertTrue(RecoveryOperation.objects.filter(action='personal_tbr.correct_title',actor=self.root).exists())
    def test_catalogue_edition_and_malformed_author_do_not_redirect_to_non_equivalent_edit(self):
        from .models import CatalogEdition
        catalog=CatalogBook.objects.create(provider='hardcover',provider_book_id='edition-repair-fixture',title='Original',author='Author')
        edition=CatalogEdition.objects.create(provider='hardcover',provider_edition_id='repair-edition',book=catalog,page_count=100)
        PersonalTBRBook.objects.filter(pk=self.first.pk).update(catalog_edition=edition)
        self.first.refresh_from_db();self.assertIsNone(equivalent_title_edit_url(self.root,self.first))
        PersonalTBRBook.objects.filter(pk=self.first.pk).update(catalog_edition=None,normalized_author='inconsistent')
        self.first.refresh_from_db();self.assertIsNone(equivalent_title_edit_url(self.root,self.first))

    def test_completion_evidence_keeps_direct_repair_available(self):
        # Orphaned earning evidence is precisely why ordinary management may be unavailable.
        ModifierProvenance.objects.create(month=self.month,participant=self.reader,source_type='tbr_completion',
            source_reference='personal_tbr_completion:999',source_label='Legacy completion',amount=10,effective_date=self.month.starts_on)
        before=self.state()
        self.assertIsNone(equivalent_title_edit_url(self.root,self.first))
        self.assertEqual(self.client.get(self.title_url()).status_code,200)
        self.assertEqual(before,self.state())
