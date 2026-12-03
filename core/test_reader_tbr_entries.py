"""D2 only: targeted Reader TBR entry mutations and protections."""
from unittest.mock import patch
from django.core import signing
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from . import test_reader_tbr_locking as fixture
from .models import (PersonalTBR,PersonalTBRBook,BookSubmission,PersonalTBRMatch,PersonalTBRCompletionAward,
                     ModifierProvenance,MonthEnrollment,ChallengeMonth,AuditEvent,DiscordEventDelivery,
                     CatalogBook,CatalogEdition)
from .personal_tbr import change_reader_tbr_entry,reader_tbr_version

class ReaderTbrEntryTests(TestCase):
    setUp=fixture.ReaderTbrLockingTests.setUp

    def state(self):
        return {m.__name__:list(m.objects.order_by('pk').values()) for m in
                (PersonalTBR,PersonalTBRBook,BookSubmission,PersonalTBRMatch,PersonalTBRCompletionAward,
                 ModifierProvenance,MonthEnrollment,AuditEvent,DiscordEventDelivery)}

    def values(self,title='New book'):
        return {'title_snapshot':title,'author_snapshot':'Writer','page_count_snapshot':150}

    def change(self,operation,*,book=None,values=None,version=None,actor=None):
        with patch('core.personal_tbr.timezone.now',return_value=self.before):
            return change_reader_tbr_entry(enrollment=self.enrollment,actor=actor or self.reader_user,
                operation=operation,book_id=None if operation=='add' else (book or self.first).pk,
                values=values or self.values(),version=version or reader_tbr_version(self.tbr))

    def url(self,operation,book=None):
        return reverse('personal-tbr-entry-add',args=[self.group.slug,self.month.pk]) if operation=='add' else reverse(
            'personal-tbr-entry',args=[self.group.slug,self.month.pk,(book or self.first).pk,operation])

    def payload(self,title='New book',**extra):
        return {'version':reader_tbr_version(self.tbr),'tbr-books-TOTAL_FORMS':'1',
            'tbr-books-INITIAL_FORMS':'0','tbr-books-MIN_NUM_FORMS':'0','tbr-books-MAX_NUM_FORMS':'1',
            'tbr-books-0-title_snapshot':title,'tbr-books-0-author_snapshot':'Writer',
            'tbr-books-0-page_count_snapshot':'150','tbr-books-0-ORDER':'1',**extra}

    def test_add_uses_first_available_gap_without_touching_existing_entries(self):
        old=list(self.tbr.books.order_by('pk').values())
        confirmed=self.tbr.confirmed_at
        entry=self.change('add')
        self.assertEqual(entry.position,2)
        self.assertEqual(list(self.tbr.books.exclude(pk=entry.pk).order_by('pk').values()),old)
        self.tbr.refresh_from_db();self.assertEqual(self.tbr.confirmed_at,confirmed)

    def test_edit_preserves_entry_id_position_and_updates_its_display_only(self):
        kept=PersonalTBRBook.objects.values().get(pk=self.kept.pk)
        entry=self.change('edit',values=self.values('Corrected title'))
        self.assertEqual((entry.pk,entry.position,entry.effective_display_title),(self.first.pk,1,'Corrected title'))
        self.assertEqual(PersonalTBRBook.objects.values().get(pk=self.kept.pk),kept)
        self.assertFalse(ModifierProvenance.objects.exists())

    def test_replace_changes_only_target_identity_in_same_position(self):
        kept=PersonalTBRBook.objects.values().get(pk=self.kept.pk)
        original=self.first.pk
        entry=self.change('replace')
        self.assertNotEqual(entry.pk,original);self.assertEqual(entry.position,1)
        self.assertFalse(PersonalTBRBook.objects.filter(pk=original).exists())
        self.assertEqual(PersonalTBRBook.objects.values().get(pk=self.kept.pk),kept)

    def test_remove_keeps_gaps_and_other_ids_and_add_fills_freed_slot(self):
        kept=PersonalTBRBook.objects.values().get(pk=self.kept.pk)
        self.change('remove')
        self.assertEqual(PersonalTBRBook.objects.values().get(pk=self.kept.pk),kept)
        self.assertEqual(list(self.tbr.books.values_list('position',flat=True)),[3])
        self.assertEqual(self.change('add').position,1)

    def test_targeted_operations_never_call_bulk_replacement(self):
        with patch('core.personal_tbr._replace_selection',side_effect=AssertionError('Bulk rebuild forbidden')):
            self.change('edit')
            entry=self.change('replace',values=self.values('Different book'))
            self.change('remove',book=entry)
            self.change('add',values=self.values('Last book'))

    def test_duplicate_add_edit_and_replace_roll_back_all_writes(self):
        for operation in ('add','edit','replace'):
            before=self.state()
            with self.subTest(operation=operation),self.assertRaises(ValidationError):
                self.change(operation,values={'title_snapshot':self.kept.title_snapshot,'author_snapshot':self.kept.author_snapshot})
            self.assertEqual(before,self.state())

    def test_invalid_replacement_restores_original_entry(self):
        before=self.state()
        with self.assertRaises(ValidationError):self.change('replace',values={'title_snapshot':'','author_snapshot':''})
        self.assertEqual(before,self.state())

    def test_full_list_blocks_add_but_allows_replace(self):
        for n in (2,4,5,6,7,8,9):
            self.change('add',values=self.values('Book '+str(n)))
        before=self.state()
        with self.assertRaisesMessage(ValidationError,'nine'):self.change('add')
        self.assertEqual(before,self.state())
        self.change('replace',values=self.values('At capacity replacement'))
        self.assertEqual(self.tbr.books.count(),9)

    def test_stale_or_conflicting_state_cannot_change_another_entry(self):
        token=reader_tbr_version(self.tbr)
        self.change('edit')
        before=self.state()
        with self.assertRaises(ValidationError):self.change('remove',book=self.kept,version=token)
        self.assertEqual(before,self.state())

    def test_active_start_boundary_and_delayed_activation_lock_all_operations(self):
        for status,now in [('upcoming',self.start),('upcoming',self.start+__import__('datetime').timedelta(days=1)),
                           ('active',self.before),('finalizing',self.before),('completed',self.before),('archived',self.before)]:
            ChallengeMonth.objects.filter(pk=self.month.pk).update(status=status)
            for operation in ('add','edit','replace','remove'):
                before=self.state()
                with self.subTest(status=status,operation=operation),patch('core.personal_tbr.timezone.now',return_value=now):
                    self.assertEqual(self.client.post(self.url(operation),self.payload()).status_code,403)
                    with self.assertRaises(ValidationError):
                        change_reader_tbr_entry(enrollment=self.enrollment,actor=self.reader_user,operation=operation,
                            book_id=None if operation=='add' else self.first.pk,values=self.values(),version=reader_tbr_version(self.tbr))
                self.assertEqual(before,self.state())

    def test_cross_owner_and_foreign_entry_are_denied(self):
        before=self.state()
        with self.assertRaises(ValidationError):self.change('edit',actor=self.other_user)
        other_enrollment=MonthEnrollment.objects.create(month=self.month,participant=self.other)
        other_tbr=PersonalTBR.objects.create(enrollment=other_enrollment)
        foreign=PersonalTBRBook.objects.create(personal_tbr=other_tbr,position=1,title_snapshot='Other Reader',author_snapshot='Writer')
        before=self.state()
        with self.assertRaises(ValidationError):self.change('remove',book=foreign)
        self.assertEqual(before,self.state())
        with patch('core.personal_tbr.timezone.now',return_value=self.before):
            self.assertEqual(self.client.post(self.url('remove',foreign),self.payload()).status_code,404)

    def test_pending_and_approved_match_history_blocks_targeted_changes(self):
        for status in ('pending','approved'):
            submission=BookSubmission.objects.create(month=self.month,participant=self.reader,title=status,author='Writer',
                book_format='ebook',submitted_pages=100,approved_pages=100 if status=='approved' else None,
                status=status,completed_on=self.start.date())
            match=PersonalTBRMatch.objects.create(month=self.month,participant=self.reader,submission=submission,
                personal_tbr_book=self.first,method='normalized_title_author',
                status='confirmed' if status=='approved' else 'pending_review',is_qualifying=status=='approved',
                tbr_title_snapshot='Original',tbr_author_snapshot='Writer',submission_title_snapshot=status,submission_author_snapshot='Writer')
            before=self.state()
            for operation in ('edit','replace','remove'):
                with self.subTest(status=status,operation=operation),self.assertRaises(ValidationError):
                    self.change(operation)
                self.assertEqual(before,self.state())
            # Existing history remains in place across both pending/credited checks.

    def test_reader_intent_reference_is_protected_but_unrelated_unused_entry_can_change(self):
        from .matching_intent import entry_evidence
        self.month.transition_to('active')
        BookSubmission.objects.create(month=self.month,participant=self.reader,title='Intent',author='Writer',
            book_format='ebook',submitted_pages=100,completed_on=self.start.date(),selected_tbr_book=self.kept,
            reader_intent={'tbr':entry_evidence(self.kept)})
        self.month.transition_to('upcoming',confirm_reversal=True)
        before=list(BookSubmission.objects.values())
        with self.assertRaises(ValidationError):self.change('remove',book=self.kept)
        self.change('edit')
        self.assertEqual(before,list(BookSubmission.objects.values()))

    def test_frozen_award_blocks_all_operations_without_recalculation(self):
        PersonalTBRCompletionAward.objects.create(personal_tbr=self.tbr,month=self.month,participant=self.reader,
            completion_set_fingerprint='b'*64,qualified_at=self.before,last_qualified_at=self.before,effective_date=self.start.date())
        for operation in ('add','edit','replace','remove'):
            before=self.state()
            with self.subTest(operation=operation),self.assertRaisesMessage(ValidationError,'frozen completion'):
                self.change(operation)
            self.assertEqual(before,self.state())

    def test_get_actions_are_read_only_and_post_operates_on_one_entry(self):
        for operation in ('add','edit','replace','remove'):
            with self.subTest(operation=operation),patch('core.personal_tbr.timezone.now',return_value=self.before):
                before=self.state()
                self.assertEqual(self.client.get(self.url(operation)).status_code,200)
                self.assertEqual(before,self.state())
        kept=PersonalTBRBook.objects.values().get(pk=self.kept.pk)
        with patch('core.personal_tbr.timezone.now',return_value=self.before):
            self.assertEqual(self.client.post(self.url('edit'),self.payload('Edited via entry form')).status_code,302)
            self.assertEqual(self.client.post(self.url('replace'),self.payload('Replaced via entry form')).status_code,302)
            entry=self.tbr.books.get(position=1)
            self.assertEqual(self.client.post(self.url('remove',entry),{'version':reader_tbr_version(self.tbr)}).status_code,302)
            self.assertEqual(self.client.post(self.url('add'),self.payload('Added via entry form')).status_code,302)
        self.assertEqual(PersonalTBRBook.objects.values().get(pk=self.kept.pk),kept)

    def test_catalog_add_and_saved_catalog_edit_reuse_selection_evidence(self):
        catalog=CatalogBook.objects.create(provider='hardcover',provider_book_id='d2-book',title='Catalog book',author='Writer')
        edition=CatalogEdition.objects.create(provider='hardcover',provider_edition_id='d2-edition',book=catalog,page_count=240)
        selection=signing.dumps({'selected':edition.pk,'scoring':edition.pk,'cover_url':''},salt='northbound.personal-tbr-selection')
        with patch('core.personal_tbr.timezone.now',return_value=self.before):
            self.assertEqual(self.client.post(self.url('add'),self.payload('',**{'tbr-books-0-catalog_selection':selection})).status_code,302)
            entry=self.tbr.books.get(catalog_book=catalog)
            data=self.payload('Catalog book',**{'tbr-books-0-page_count_snapshot':'240',
                'tbr-books-0-existing_selection':signing.dumps({'book':entry.pk},salt='staff-tbr-existing'),
                'tbr-books-INITIAL_FORMS':'1'})
            response=self.client.post(self.url('edit',entry),data)
            self.assertEqual(response.status_code,302, str(response.context['error'])+' '+str(response.context['tbr_formset'].errors) if response.status_code==200 else '')
        entry.refresh_from_db();self.assertEqual(entry.catalog_edition_id,edition.pk)

    def test_crossing_start_during_targeted_write_rolls_back(self):
        before=self.state()
        with patch('core.personal_tbr.can_edit_reader_tbr',side_effect=[True,False]):
            with self.assertRaises(ValidationError):self.change('replace')
        self.assertEqual(before,self.state())

    def test_first_individual_add_preserves_registration_without_bulk_save(self):
        enrollment=MonthEnrollment.objects.create(month=self.month,participant=self.other)
        before=MonthEnrollment.objects.values().get(pk=enrollment.pk)
        with patch('core.personal_tbr.timezone.now',return_value=self.before),patch(
                'core.personal_tbr._replace_selection',side_effect=AssertionError('No list rebuild')):
            entry=change_reader_tbr_entry(enrollment=enrollment,actor=self.other_user,operation='add',
                values=self.values('First single entry'),version=reader_tbr_version(None))
        self.assertEqual(entry.position,1)
        self.assertIsNotNone(PersonalTBR.objects.get(enrollment=enrollment).confirmed_at)
        self.assertEqual(before,MonthEnrollment.objects.values().get(pk=enrollment.pk))

    def test_blocked_entry_controls_are_hidden_and_stale_form_remains_locked(self):
        self.month.transition_to('active')
        from .matching_intent import entry_evidence
        BookSubmission.objects.create(month=self.month,participant=self.reader,title='Protected',author='Writer',
            book_format='ebook',submitted_pages=100,completed_on=self.start.date(),selected_tbr_book=self.first,
            reader_intent={'tbr':entry_evidence(self.first)})
        self.month.transition_to('upcoming',confirm_reversal=True)
        with patch('core.personal_tbr.timezone.now',return_value=self.before):
            response=self.client.get(self.detail_url)
            self.assertContains(response,'Reader selection history')
            self.assertNotContains(response,self.url('remove'))
            self.assertContains(response,self.url('remove',self.kept))
            token=reader_tbr_version(self.tbr)
        before=self.state()
        with patch('core.personal_tbr.timezone.now',return_value=self.start):
            self.assertEqual(self.client.post(self.url('remove',self.kept),{'version':token}).status_code,403)
        self.assertEqual(before,self.state())
