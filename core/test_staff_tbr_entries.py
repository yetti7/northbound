"""D3: scoped staff/Platform entry actions and existing protected corrections."""
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied,ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from . import test_staff_challenge_tbr as fixture
from .models import (PersonalTBR,PersonalTBRBook,PersonalTBRMatch,PersonalTBRCompletionAward,
    BookSubmission,ModifierProvenance,MonthEnrollment,Membership,ChallengeStaffAssignment,ChallengeMonth,
    Team,TeamAssignment,AuditEvent,DiscordEventDelivery,CatalogBook,CatalogEdition)
from .personal_tbr import change_staff_tbr_entry,staff_tbr_entry_version

class StaffTbrEntryTests(TestCase):
    def setUp(self):
        fixture.StaffChallengeTbrTests.setUp(self)
        self.tbr=PersonalTBR.objects.create(enrollment=self.enrollment)
        self.first=PersonalTBRBook.objects.create(personal_tbr=self.tbr,position=1,title_snapshot='Original',author_snapshot='Author')
        self.kept=PersonalTBRBook.objects.create(personal_tbr=self.tbr,position=3,title_snapshot='Alternative',author_snapshot='Author')
        self.tbr.confirmed_at=timezone.now();self.tbr.save(update_fields=['confirmed_at'])

    def entry_url(self,operation,book=None):
        args=[self.group.slug,self.month.pk,self.reader.pk]
        return reverse('staff-tbr-entry-add',args=args) if operation=='add' else reverse('staff-tbr-entry',args=args+[(book or self.first).pk,operation])

    def values(self,title='Updated'):
        return {'title_snapshot':title,'author_snapshot':'Author','page_count_snapshot':150}

    def change(self,operation,*,book=None,values=None,actor=None,version=None):
        actor=actor or self.staff_user
        return change_staff_tbr_entry(enrollment=self.enrollment,actor=actor,operation=operation,
            book_id=None if operation=='add' else (book or self.first).pk,values=values or self.values(),
            version=version or staff_tbr_entry_version(self.enrollment,self.tbr,actor))

    def state(self):
        return {m.__name__:list(m.objects.order_by('pk').values()) for m in
            (PersonalTBR,PersonalTBRBook,PersonalTBRMatch,PersonalTBRCompletionAward,BookSubmission,
             ModifierProvenance,MonthEnrollment,AuditEvent,DiscordEventDelivery)}

    def payload(self,title='Updated'):
        return {'version':staff_tbr_entry_version(self.enrollment,self.tbr,self.staff_user),
            'tbr-books-TOTAL_FORMS':'1','tbr-books-INITIAL_FORMS':'0',
            'tbr-books-MAX_NUM_FORMS':'1','tbr-books-MIN_NUM_FORMS':'0',
            'tbr-books-0-title_snapshot':title,'tbr-books-0-author_snapshot':'Author',
            'tbr-books-0-page_count_snapshot':'150','tbr-books-0-ORDER':'1'}

    def test_staff_uses_shared_engine_preserving_entries_positions_confirmation_and_registration(self):
        kept=PersonalTBRBook.objects.values().get(pk=self.kept.pk)
        enrollment=MonthEnrollment.objects.values().get(pk=self.enrollment.pk)
        confirmed=self.tbr.confirmed_at
        with patch('core.personal_tbr._replace_selection',side_effect=AssertionError('No rebuild')):
            new=self.change('add',values=self.values('Added'));self.assertEqual(new.position,2)
            edited=self.change('edit');self.assertEqual(edited.pk,self.first.pk)
            replacement=self.change('replace',values=self.values('Replacement'))
            self.assertNotEqual(replacement.pk,self.first.pk);self.assertEqual(replacement.position,1)
            self.change('remove',book=new)
        self.assertEqual(kept,PersonalTBRBook.objects.values().get(pk=self.kept.pk))
        self.assertEqual(enrollment,MonthEnrollment.objects.values().get(pk=self.enrollment.pk))
        self.tbr.refresh_from_db();self.assertEqual(confirmed,self.tbr.confirmed_at)
        self.assertTrue(AuditEvent.objects.filter(action='challenge_tbr.staff_updated',actor=self.staff_user).exists())

    def test_platform_has_ordinary_directory_and_all_four_operations(self):
        root=get_user_model().objects.create_user('d3-root',is_superuser=True)
        self.client.force_login(root)
        self.assertContains(self.client.get(reverse('config-dashboard')),'TBR Management')
        self.assertContains(self.client.get(reverse('platform-tbr-management')),self.url)
        self.assertContains(self.client.get(self.url),'Add Book')
        self.change('edit',actor=root)
        entry=self.change('replace',actor=root)
        self.change('remove',book=entry,actor=root)
        self.change('add',actor=root)
        self.client.force_login(self.reader_user)
        self.assertEqual(self.client.get(reverse('platform-tbr-management')).status_code,403)

    def test_owner_moderator_and_challenge_roles_preserve_existing_scope(self):
        for role in ('owner','moderator'):
            self.staff.role=role;self.staff.save()
            self.assertEqual(self.client.get(self.entry_url('edit')).status_code,200)
        self.staff.role='member';self.staff.save()
        team=Team.objects.create(month=self.month,name='Assigned')
        TeamAssignment.objects.create(month=self.month,participant=self.reader,team=team)
        for role in ('host','floater','team_leader'):
            if role=='team_leader':
                MonthEnrollment.objects.create(month=self.month,participant=self.staff)
                TeamAssignment.objects.create(month=self.month,participant=self.staff,team=team)
            assignment=ChallengeStaffAssignment.objects.create(month=self.month,membership=self.staff,role=role,
                team=team if role=='team_leader' else None)
            self.assertEqual(self.client.get(self.entry_url('edit')).status_code,200)
            assignment.delete()
        self.assertEqual(self.client.get(self.entry_url('edit')).status_code,403)

    def test_restricted_host_cannot_cross_teams_unrestricted_host_retains_access(self):
        self.staff.role='member';self.staff.save()
        one=Team.objects.create(month=self.month,name='One');two=Team.objects.create(month=self.month,name='Two')
        TeamAssignment.objects.create(month=self.month,participant=self.reader,team=one)
        MonthEnrollment.objects.create(month=self.month,participant=self.staff)
        TeamAssignment.objects.create(month=self.month,participant=self.staff,team=two)
        ChallengeStaffAssignment.objects.create(month=self.month,membership=self.staff,role='host')
        ChallengeMonth.objects.filter(pk=self.month.pk).update(host_review_access='restricted')
        self.assertEqual(self.client.get(self.entry_url('edit')).status_code,403)
        before=self.state()
        with self.assertRaises(PermissionDenied):self.change('edit')
        self.assertEqual(before,self.state())
        ChallengeMonth.objects.filter(pk=self.month.pk).update(host_review_access='unrestricted')
        self.assertEqual(self.client.get(self.entry_url('edit')).status_code,200)

    def test_historical_disabled_and_inactive_staff_deny_without_writes(self):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed')
        self.change('edit',values=self.values('Historical description'))
        for status in ('archived',):
            ChallengeMonth.objects.filter(pk=self.month.pk).update(status=status)
            before=self.state()
            with self.assertRaises(PermissionDenied):self.change('remove')
            self.assertEqual(before,self.state())
            self.assertEqual(self.client.post(self.entry_url('remove'),self.payload()).status_code,403)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='active',tbr_enabled=False)
        with self.assertRaises(PermissionDenied):self.change('add')
        ChallengeMonth.objects.filter(pk=self.month.pk).update(tbr_enabled=True)
        get_user_model().objects.filter(pk=self.staff_user.pk).update(is_active=False)
        with self.assertRaises(PermissionDenied):self.change('edit')

    def test_draft_upcoming_active_finalizing_staff_authority_is_retained(self):
        for status in ('draft','upcoming','active','finalizing'):
            ChallengeMonth.objects.filter(pk=self.month.pk).update(status=status)
            self.change('edit',values=self.values(status))
            self.assertEqual(self.client.get(self.entry_url('edit')).status_code,200)

    def test_staff_draft_list_does_not_become_confirmed_by_entry_save(self):
        other_user=get_user_model().objects.create_user('d3-other')
        other=Membership.objects.create(group=self.group,user=other_user,display_name='Other')
        enrollment=MonthEnrollment.objects.create(month=self.month,participant=other)
        entry=change_staff_tbr_entry(enrollment=enrollment,actor=self.staff_user,operation='add',
            values=self.values('Draft entry'),version=staff_tbr_entry_version(enrollment,None,self.staff_user))
        self.assertIsNone(PersonalTBR.objects.get(enrollment=enrollment).confirmed_at)

    def test_stale_actor_bound_token_and_revoked_scope_fail_safely(self):
        token=staff_tbr_entry_version(self.enrollment,self.tbr,self.staff_user)
        PersonalTBRBook.objects.filter(pk=self.kept.pk).update(title_snapshot='Concurrent change')
        before=self.state()
        with self.assertRaises(ValidationError):self.change('remove',version=token)
        self.assertEqual(before,self.state())
        root=get_user_model().objects.create_user('other-root',is_superuser=True)
        with self.assertRaises(ValidationError):self.change('remove',actor=root,version=token)
        self.staff.role='member';self.staff.save()
        with self.assertRaises(PermissionDenied):self.change('remove')

    def test_duplicate_replacement_rolls_back_original_and_frozen_awards_block_all_actions(self):
        before=self.state()
        with self.assertRaises(ValidationError):self.change('replace',values=self.values('Alternative'))
        self.assertEqual(before,self.state())
        PersonalTBRCompletionAward.objects.create(personal_tbr=self.tbr,month=self.month,participant=self.reader,
            completion_set_fingerprint='c'*64,qualified_at=timezone.now(),last_qualified_at=timezone.now(),
            effective_date=self.month.starts_on)
        for operation in ('add','edit','replace','remove'):
            before=self.state()
            with self.assertRaisesMessage(ValidationError,'earned completion set is incomplete'):self.change(operation)
            self.assertEqual(before,self.state())
        self.assertContains(self.client.post(self.entry_url('edit'),self.payload()),'earned completion set is incomplete')
        self.assertContains(self.client.get(self.url),'Add Book')

    def test_referenced_entry_guides_existing_previewed_credit_correction_without_deleting_history(self):
        from .personal_tbr_matching import synchronize_submission
        from .administrative_matching import preview_credit,apply_credit
        submission=BookSubmission.objects.create(month=self.month,participant=self.reader,title='Original',author='Author',
            book_format='ebook',submitted_pages=100,approved_pages=100,status='approved',completed_on=self.month.starts_on)
        synchronize_submission(submission)
        entries=list(self.tbr.books.order_by('pk').values())
        response=self.client.get(self.entry_url('remove'))
        self.assertContains(response,'Remove Book')
        self.assertContains(response,'name="version"')
        before=self.state()
        self.assertEqual(self.client.post(self.entry_url('remove'),self.payload()).status_code,200)
        self.assertEqual(before,self.state())
        old=PersonalTBRMatch.objects.get(submission=submission,is_qualifying=True)
        values={'domain':'tbr','operation':'reassign','source_entry_id':self.first.pk,'entry_id':self.kept.pk,
                'reason':'Verified the intended TBR qualification.','acknowledge':True}
        before=self.state()
        _,token=preview_credit(submission=submission,actor=self.staff_user,**values)
        self.assertEqual(before,self.state())
        apply_credit(submission=submission,actor=self.staff_user,token=token,**values)
        old.refresh_from_db();self.assertFalse(old.is_qualifying)
        self.assertTrue(PersonalTBRMatch.objects.filter(submission=submission,personal_tbr_book=self.kept,is_qualifying=True).exists())
        self.assertEqual(entries,list(self.tbr.books.order_by('pk').values()))
        self.change('remove')
        self.assertTrue(PersonalTBRBook.all_objects.get(pk=self.first.pk).is_retired)
        self.assertTrue(BookSubmission.objects.filter(pk=submission.pk,status='approved').exists())
        self.assertEqual(PersonalTBRMatch.objects.values_list('personal_tbr_book_id','submission_id','status').get(pk=old.pk),(self.first.pk,submission.pk,'rejected'))

    def test_pending_reader_intent_is_protected_with_operation_specific_book_authority(self):
        from .matching_intent import entry_evidence
        BookSubmission.objects.create(month=self.month,participant=self.reader,title='Intent',author='Author',
            book_format='ebook',submitted_pages=100,completed_on=self.month.starts_on,selected_tbr_book=self.first,
            reader_intent={'tbr':entry_evidence(self.first)})
        original=BookSubmission.objects.values().get(title='Intent')
        replacement=self.change('replace')
        self.assertNotEqual(replacement.pk,self.first.pk)
        self.assertTrue(PersonalTBRBook.all_objects.get(pk=self.first.pk).is_retired)
        self.assertEqual(original,BookSubmission.objects.values().get(title='Intent'))
        self.staff.role='moderator';self.staff.save()
        self.assertEqual(self.client.get(self.entry_url('edit',replacement)).status_code,200)

    def test_catalog_conflict_requires_replace_and_other_entries_are_preserved(self):
        catalog=CatalogBook.objects.create(provider='hardcover',provider_book_id='d3-catalog',title='Linked',author='Author')
        edition=CatalogEdition.objects.create(provider='hardcover',provider_edition_id='d3-edition',book=catalog,page_count=100)
        PersonalTBRBook.objects.filter(pk=self.first.pk).update(catalog_book=catalog,catalog_edition=edition,
            title_snapshot='Linked',display_title='Linked')
        before=self.state()
        with self.assertRaisesMessage(ValidationError,'Use Replace'):self.change('edit')
        self.assertEqual(before,self.state())
        self.change('replace')

    def test_gets_are_read_only_post_actions_and_legacy_urls_remain_available(self):
        for operation in ('add','edit','replace','remove'):
            before=self.state()
            self.assertEqual(self.client.get(self.entry_url(operation)).status_code,200)
            self.assertEqual(before,self.state())
        self.assertEqual(self.client.post(self.entry_url('edit'),self.payload()).status_code,302)
        self.assertEqual(self.client.post(self.entry_url('replace'),self.payload('Replacement')).status_code,302)
        entry=self.tbr.books.get(position=1)
        self.assertEqual(self.client.post(self.entry_url('remove',entry),self.payload()).status_code,302)
        self.assertEqual(self.client.post(self.entry_url('add'),self.payload('Added')).status_code,302)
        self.assertEqual(self.client.get(reverse('staff-challenge-tbr-book-edit',
            args=[self.group.slug,self.month.pk,self.reader.pk,self.kept.pk])).status_code,200)

    def test_list_limit_foreign_entry_and_shared_reader_lock_remain_enforced(self):
        self.staff.role='owner';self.staff.save()
        for n in range(7):self.change('add',values=self.values('Extra '+str(n)))
        before=self.state()
        with self.assertRaises(ValidationError):self.change('add')
        self.assertEqual(before,self.state())
        from .personal_tbr import change_reader_tbr_entry,reader_tbr_version
        with self.assertRaises(ValidationError):
            change_reader_tbr_entry(enrollment=self.enrollment,actor=self.reader_user,operation='remove',
                book_id=self.first.pk,version=reader_tbr_version(self.tbr))

    def test_foreign_entry_and_cross_challenge_access_are_denied(self):
        other_month=ChallengeMonth.objects.create(group=self.group,name='Other Challenge',status='active',tbr_enabled=True)
        other_enrollment=MonthEnrollment.objects.create(month=other_month,participant=self.reader)
        other_tbr=PersonalTBR.objects.create(enrollment=other_enrollment)
        foreign=PersonalTBRBook.objects.create(personal_tbr=other_tbr,position=1,title_snapshot='Foreign',author_snapshot='Author')
        before=self.state()
        with self.assertRaises(ValidationError):self.change('remove',book=foreign)
        self.assertEqual(before,self.state())
        self.assertEqual(self.client.post(self.entry_url('remove',foreign),self.payload()).status_code,404)
        self.staff.role='member';self.staff.save()
        ChallengeStaffAssignment.objects.create(month=other_month,membership=self.staff,role='floater')
        with self.assertRaises(PermissionDenied):self.change('add')

    def test_shared_reader_controller_keeps_d1_authority_and_safe_cancellation(self):
        self.client.force_login(self.reader_user)
        reader_add=reverse('personal-tbr-entry-add',args=[self.group.slug,self.month.pk])
        self.assertEqual(self.client.get(reader_add).status_code,403)
        self.month.transition_to('upcoming',confirm_reversal=True)
        self.assertEqual(self.client.get(reader_add).status_code,200)
        new_user=get_user_model().objects.create_user('d3-new-reader')
        member=Membership.objects.create(group=self.group,user=new_user,display_name='New')
        MonthEnrollment.objects.create(month=self.month,participant=member)
        self.client.force_login(new_user)
        response=self.client.get(reader_add)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.context['cancel_url'],self.month.get_absolute_url())

    def test_entry_reference_added_after_preview_is_rechecked(self):
        token=staff_tbr_entry_version(self.enrollment,self.tbr,self.staff_user)
        from .matching_intent import entry_evidence
        BookSubmission.objects.create(month=self.month,participant=self.reader,title='New reference',author='Author',
            book_format='ebook',submitted_pages=100,completed_on=self.month.starts_on,selected_tbr_book=self.first,
            reader_intent={'tbr':entry_evidence(self.first)})
        before=self.state()
        with self.assertRaises(ValidationError):self.change('remove',version=token)
        self.assertEqual(before,self.state())

    def test_unchanged_legacy_catalog_text_does_not_block_metadata_correction(self):
        catalog=CatalogBook.objects.create(provider='hardcover',provider_book_id='d3-provider-drift',
            title='Current provider wording',author='Author')
        edition=CatalogEdition.objects.create(provider='hardcover',provider_edition_id='d3-provider-edition',
            book=catalog,page_count=100)
        PersonalTBRBook.objects.filter(pk=self.first.pk).update(catalog_book=catalog,catalog_edition=edition,
            title_snapshot='Legacy recorded wording',display_title='Legacy recorded wording',
            source_url_snapshot='https://example.invalid/retained-source')
        entry=self.change('edit',values=self.values('Legacy recorded wording'))
        self.assertEqual(entry.pk,self.first.pk)
        self.assertEqual(entry.catalog_edition_id,edition.pk)
        self.assertEqual(entry.source_url_snapshot,'https://example.invalid/retained-source')
        self.assertEqual(entry.page_count_snapshot,150)
