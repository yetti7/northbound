"""Missing Immersive qualification during an initial pending Book Audit."""
from copy import copy
from unittest.mock import patch
from django.core.exceptions import ValidationError, PermissionDenied
from django.test import TestCase, override_settings
from django.utils import timezone
from . import test_book_audit as fixture
from .models import ImmersiveRequest, ModifierProvenance, AuditEvent, MonthEnrollment, ChallengeMonth, DiscordEventDelivery
from .submission_review_matching import apply_unified_review, review_token

class PendingMissingImmersiveTests(TestCase):
    token=fixture.BookAuditTests.token
    prompt=fixture.BookAuditTests.prompt
    settings=fixture.BookAuditTests.settings
    pending=fixture.BookAuditTests.pending
    audit_url=fixture.BookAuditTests.audit_url
    payload=fixture.BookAuditTests.payload
    protected=fixture.BookAuditTests.protected

    def setUp(self):
        fixture.BookAuditTests.setUp(self)
        self.book=self.second  # Legitimate pending book with no prior Immersive history.

    def decision(self, **extra):
        data=self.payload(status='approved',immersive_create='approved',
                          immersive_create_reason='Reader confirmed the missed Immersive qualification.')
        data.update(extra)
        return data

    def test_default_unchanged_regular_approval_does_not_create_request(self):
        data=self.payload(status='approved')
        page=self.client.get(self.audit_url())
        field=page.context['matching_form']['immersive_create']
        self.assertEqual(field.value(),'')
        self.assertContains(page,'Add and approve qualification')
        self.assertEqual(self.client.post(self.audit_url(),data).status_code,302)
        self.assertFalse(ImmersiveRequest.objects.filter(submission=self.book).exists())

    def test_save_audit_creates_and_approves_with_truthful_staff_rate_and_reason(self):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(immersive_bonus_percent=20)
        data=self.decision(immersive_create_reason='')
        self.assertEqual(self.client.post(self.audit_url(),data).status_code,302)
        self.book.refresh_from_db()
        request=ImmersiveRequest.objects.get(submission=self.book)
        self.assertEqual((self.book.status,self.book.approved_pages,self.book.final_scored_pages),('approved',100,120))
        self.assertEqual((request.status,request.requester_id,request.reviewed_by_id,request.captured_percent),
                         ('approved',self.actor.pk,self.actor.pk,20))
        self.assertEqual(request.review_reason,'')
        self.assertTrue(AuditEvent.objects.filter(action='immersive.staff_created',actor=self.actor).exists())
        self.assertEqual(ModifierProvenance.objects.filter(submission=self.book,source_type='immersive').count(),1)
        before=self.protected()
        self.assertEqual(self.client.post(self.audit_url(),data).status_code,200)
        self.assertEqual(before,self.protected())

    def test_rejected_or_unchanged_book_cannot_receive_credit(self):
        for status in ('rejected',''):
            with self.subTest(status=status):
                data=self.decision(status=status,rejection_reason='This book is not eligible for the challenge.')
                before=self.protected()
                self.assertEqual(self.client.post(self.audit_url(),data).status_code,200)
                self.assertEqual(before,self.protected())

    def test_missing_reason_and_service_failure_leave_book_pending(self):
        data=self.decision(immersive_create_reason='')
        before=self.protected()
        with patch('core.immersive_corrections.review_immersive',side_effect=ValidationError('Eligibility changed.')):
            self.assertContains(self.client.post(self.audit_url(),data),'Nothing was saved')
        self.assertEqual(before,self.protected())

    def test_existing_request_hides_option_and_stale_form_cannot_duplicate_it(self):
        data=self.decision()
        ImmersiveRequest.objects.create(submission=self.book,requester=self.reader.user,captured_percent=100)
        before=self.protected()
        self.assertNotContains(self.client.get(self.audit_url()),'name="immersive_create"')
        self.assertEqual(self.client.post(self.audit_url(),data).status_code,200)
        self.assertEqual(before,self.protected())

    def test_disabled_or_ineligible_reader_cannot_bypass_hidden_control(self):
        for disabled in (True,False):
            with self.subTest(disabled=disabled):
                ChallengeMonth.objects.filter(pk=self.month.pk).update(immersive_enabled=not disabled)
                MonthEnrollment.objects.filter(month=self.month,participant=self.reader).update(is_active=disabled)
                self.client.force_login(self.actor)
                self.assertNotContains(self.client.get(self.audit_url()),'name="immersive_create"')
                current=type(self.book).objects.get(pk=self.book.pk)
                proposed=copy(current);proposed.status='approved';proposed.approved_pages=100
                before=self.protected()
                with self.assertRaises((ValidationError,PermissionDenied)):
                    apply_unified_review(proposed,[],self.actor,timezone.now(),version=review_token(current,self.actor),
                        confirmations=[],immersive_create=True,immersive_create_reason='Verified missed selection.')
                self.assertEqual(before,self.protected())

    def test_out_of_scope_leader_cannot_create_on_other_team(self):
        self.book=self.other_book
        self.client.force_login(self.users['leader'])
        before=self.protected()
        self.assertEqual(self.client.post(self.audit_url(),{'status':'approved','immersive_create':'approved',
                         'immersive_create_reason':'Verified.'}).status_code,403)
        self.assertEqual(before,self.protected())

    @override_settings(NORTHBOUND_DISCORD_EVENTS_ENABLED=True,NORTHBOUND_DISCORD_NOTIFICATIONS_ENABLED=True,
                       NORTHBOUND_DISCORD_ALLOW_DEVELOPMENT=True)
    def test_single_outer_observer_emits_only_final_book_and_immersive_approvals(self):
        from .discord_notifications import configure_notifications
        from .discord_scheduling import configure_report_schedule
        self.month.discord_moderator_opt_in=True
        self.month.save(update_fields=['discord_moderator_opt_in'])
        configure_notifications(group=self.group,actor=self.users['root'],destination='moderator',enabled=True,
            webhook_url='https://discord.com/api/webhooks/123456789012345678/synthetic_audit_test_token')
        form,_=configure_report_schedule(group=self.group,actor=self.users['root'],destination='moderator',
            data={'immediate_controls':'1','immediate_enabled':'on',
                  'immediate_categories':['approved','rejected','review_required']})
        self.assertTrue(form.is_valid(),form.errors)
        with patch('core.discord_notifications.send_webhook') as transport:
            self.assertEqual(self.client.post(self.audit_url(),self.decision()).status_code,302)
            events=list(DiscordEventDelivery.objects.values_list('source_kind','category'))
            self.assertCountEqual(events,[('book','approved'),('immersive','approved')])
            transport.assert_not_called()
