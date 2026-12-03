"""Phase B: independent decisions, shared transaction, scoped oversight and origins."""
from copy import copy
from unittest.mock import patch
from urllib.parse import urlencode
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from . import test_review_queue_grouping as fixture
from .models import (BookSubmission, ThemeClaim, ImmersiveRequest, PromptClaim,
                     ModifierProvenance, AuditEvent, ReaderRejectionNotice, ChallengeMonth,
                     Membership, MonthEnrollment, TeamAssignment, ChallengeStaffAssignment,
                     DiscordEventDelivery, PromptCompletion)
from .submission_review_matching import apply_unified_review, review_token
from .review_attention import challenge_attention_count
from .immersive import review_immersive
from .navigation_context import SALT as NAV_SALT

REASON = 'The supplied evidence does not satisfy this qualification.'


class BookAuditTests(TestCase):
    setUp = fixture.ReviewQueueGroupingTests.setUp
    token = fixture.ReviewQueueGroupingTests.token
    prompt = fixture.ReviewQueueGroupingTests.prompt
    settings = fixture.ReviewQueueGroupingTests.settings
    pending = fixture.ReviewQueueGroupingTests.pending

    def prepare_pending(self):
        BookSubmission.objects.filter(pk=self.book.pk).update(
            status='pending', approved_pages=None, reviewed_by=None, reviewed_at=None, final_scored_pages=None)
        self.book.refresh_from_db()

    def audit(self, **kwargs):
        current = BookSubmission.objects.get(pk=self.book.pk)
        proposed = copy(current)
        proposed.status = kwargs.pop('status', current.status)
        if proposed.status == 'approved':
            proposed.approved_pages = current.approved_pages or current.submitted_pages
        return apply_unified_review(proposed, kwargs.pop('claims', []), kwargs.pop('actor', self.actor),
            timezone.now(), version=kwargs.pop('version', review_token(current, self.actor)),
            confirmations=[], **kwargs)

    def audit_url(self, name='submission-review', book=None):
        return reverse(name, args=[self.group.slug, self.month.pk, (book or self.book).pk])

    def payload(self, actor=None, **changes):
        self.client.force_login(actor or self.actor)
        page = self.client.get(self.audit_url())
        self.assertEqual(page.status_code, 200)
        claims = list(self.book.theme_claims.order_by('pk'))
        data = {'status': '', 'approved_pages': self.book.approved_pages or self.book.submitted_pages,
                'matching_version': page.context['matching_form']['matching_version'].value(),
                'claims-TOTAL_FORMS': len(claims), 'claims-INITIAL_FORMS': len(claims)}
        for i, claim in enumerate(claims):
            data.update({f'claims-{i}-id': claim.pk, f'claims-{i}-status': ''})
        data.update(changes)
        return data

    def protected(self):
        return {model.__name__: list(model.objects.order_by('pk').values())
                for model in (BookSubmission, ThemeClaim, ImmersiveRequest, PromptClaim,
                              ModifierProvenance, AuditEvent, ReaderRejectionNotice, DiscordEventDelivery, PromptCompletion)}

    def test_pending_book_approval_leaves_every_secondary_pending_and_unattributed(self):
        self.prepare_pending()
        before = list(self.book.theme_claims.values())
        self.audit(status='approved')
        self.assertEqual(list(self.book.theme_claims.values()), before)
        self.assertTrue(self.book.immersive_requests.filter(status='pending', reviewed_by=None).exists())
        self.assertEqual(set(self.book.prompt_claims.values_list('state', flat=True)), {'reserved'})
        self.assertFalse(ModifierProvenance.objects.exists())

    def test_all_five_domains_and_mixed_decisions_in_one_transaction(self):
        self.prepare_pending()
        claim = self.book.theme_claims.first()
        claim.status = 'approved'
        request = self.book.immersive_requests.get()
        self.audit(status='approved', claims=[claim], immersive_decisions={request.pk: 'approved'},
                   prompt_decisions={'bingo': 'qualified', 'scavenger': 'rejected'},
                   prompt_rejection_reasons={'scavenger': REASON})
        self.book.refresh_from_db()
        self.assertEqual(self.book.approved_pages, 368)
        self.assertEqual(self.book.final_scored_pages, 368 + 368 + 25)
        request.refresh_from_db()
        self.assertEqual((request.status, request.captured_percent, request.awarded_pages), ('approved', 100, 368))
        self.assertEqual(self.book.theme_claims.filter(status='pending').count(), 1)
        self.assertEqual(ReaderRejectionNotice.objects.get().category, 'scavenger')

    def test_each_secondary_can_be_decided_without_deciding_others(self):
        request = self.book.immersive_requests.get()
        before = list(self.book.theme_claims.values())
        book_before = BookSubmission.objects.get(pk=self.book.pk)
        self.audit(immersive_decisions={request.pk: 'approved'})
        self.assertEqual(list(self.book.theme_claims.values()), before)
        self.book.refresh_from_db()
        self.assertEqual((self.book.reviewed_by_id, self.book.reviewed_at, self.book.approved_pages),
                         (book_before.reviewed_by_id, book_before.reviewed_at, book_before.approved_pages))
        self.assertEqual(self.book.prompt_claims.filter(state='reserved').count(), 2)

    def test_pending_unchanged_browser_submission_is_a_true_noop(self):
        self.prepare_pending()
        data = self.payload()
        before = self.protected()
        self.assertEqual(self.client.post(self.audit_url(), data).status_code, 302)
        self.assertEqual(self.protected(), before)

    def test_required_immersive_rejection_reason_and_private_notice(self):
        request = self.book.immersive_requests.get()
        before = self.protected()
        with self.assertRaises(ValidationError):
            self.audit(immersive_decisions={request.pk: 'rejected'})
        self.assertEqual(self.protected(), before)
        self.audit(immersive_decisions={request.pk: 'rejected'}, immersive_reasons={request.pk: REASON})
        notice = ReaderRejectionNotice.objects.get()
        self.assertEqual((notice.category, notice.reader_id, notice.reason), ('immersive', self.reader.user_id, REASON))

    def test_browser_rejection_reason_errors_preserve_all_state(self):
        request = self.book.immersive_requests.get()
        data = self.payload(**{f'immersive_{request.pk}': 'rejected'})
        before = self.protected()
        response = self.client.post(self.audit_url(), data)
        self.assertContains(response, 'Explain the reason')
        self.assertEqual(self.protected(), before)

    def test_explicit_theme_rejection_requires_reason(self):
        data = self.payload(**{'claims-0-status': 'rejected'})
        before = self.protected()
        self.assertContains(self.client.post(self.audit_url(), data), 'Explain the reason')
        self.assertEqual(self.protected(), before)

    def test_conflicting_base_rejection_and_secondary_approval_roll_back(self):
        self.prepare_pending()
        request = self.book.immersive_requests.get()
        before = self.protected()
        with self.assertRaises(ValidationError):
            self.audit(status='rejected', immersive_decisions={request.pk: 'approved'})
        self.assertEqual(self.protected(), before)

    def test_immersive_failure_rolls_back_prior_book_theme_prompt_changes_and_events(self):
        self.prepare_pending()
        request = self.book.immersive_requests.get()
        claim = self.book.theme_claims.first(); claim.status = 'approved'
        before = self.protected()
        with patch('core.immersive.review_immersive', side_effect=ValidationError('Eligibility changed')):
            with self.assertRaises(ValidationError):
                self.audit(status='approved', claims=[claim], prompt_decisions={'bingo': 'qualified'},
                           immersive_decisions={request.pk: 'approved'})
        self.assertEqual(self.protected(), before)

    def test_request_state_in_signed_version_and_retries_do_not_duplicate_credit(self):
        request = self.book.immersive_requests.get()
        old = review_token(self.book, self.actor)
        review_immersive(request=request, actor=self.actor, decision='approved')
        before = self.protected()
        with self.assertRaises(ValidationError):
            self.audit(version=old, immersive_decisions={request.pk: 'approved'})
        self.assertEqual(self.protected(), before)
        self.assertEqual(ModifierProvenance.objects.filter(source_type='immersive').count(), 1)

    def test_new_pending_request_invalidates_open_audit(self):
        old = review_token(self.book, self.actor)
        ImmersiveRequest.objects.filter(submission=self.book).update(status='withdrawn')
        from .immersive import request_immersive
        request_immersive(submission=self.book, actor=self.reader.user)
        before = self.protected()
        with self.assertRaises(ValidationError): self.audit(version=old)
        self.assertEqual(self.protected(), before)

    def test_captured_rate_preserved_when_current_config_changes(self):
        request = self.book.immersive_requests.get()
        ChallengeMonth.objects.filter(pk=self.month.pk).update(immersive_bonus_percent=5)
        self.audit(immersive_decisions={request.pk: 'approved'})
        request.refresh_from_db()
        self.assertEqual((request.captured_percent, request.awarded_pages), (100, 368))

    def test_finalized_immersive_cannot_be_revoked_through_audit(self):
        request = self.book.immersive_requests.get()
        self.audit(immersive_decisions={request.pk: 'approved'})
        before = self.protected()
        with self.assertRaises(ValidationError): self.audit(immersive_decisions={request.pk: 'rejected'})
        self.assertEqual(self.protected(), before)
        self.client.force_login(self.actor)
        self.assertNotContains(self.client.get(self.audit_url()), f'name="immersive_{request.pk}"')

    def test_owner_immersive_only_active_and_completed(self):
        owner = self.users['owner']
        request = self.book.immersive_requests.get()
        for status in ('active', 'completed'):
            with self.subTest(status=status):
                ChallengeMonth.objects.filter(pk=self.month.pk).update(status=status)
                self.book.refresh_from_db()
                self.client.force_login(owner)
                page = self.client.get(self.audit_url())
                self.assertEqual(page.status_code, 200)
                self.assertFalse(page.context['ordinary_audit'])
                self.assertNotContains(page, 'name="approved_pages"')
                self.assertNotContains(page, 'name="prompt_bingo"')
                self.assertNotContains(page, 'name="claims-0-status"')
        current = copy(self.book)
        self.audit(actor=owner, version=review_token(current, owner), immersive_decisions={request.pk: 'approved'})
        request.refresh_from_db(); self.assertEqual(request.reviewed_by_id, owner.pk)

    def test_immersive_only_cannot_forge_book_theme_or_prompt_decisions(self):
        self.client.force_login(self.users['owner'])
        page = self.client.get(self.audit_url())
        base = {'matching_version': page.context['matching_form']['matching_version'].value(),
                'claims-TOTAL_FORMS': 0, 'claims-INITIAL_FORMS': 0}
        for changes in ({'status': 'rejected'}, {'prompt_bingo': 'qualified'}, {'claims-TOTAL_FORMS': 1}):
            with self.subTest(changes=changes):
                before = self.protected()
                self.assertEqual(self.client.post(self.audit_url(), {**base, **changes}).status_code, 200)
                self.assertEqual(self.protected(), before)

    def test_completed_reviewer_can_decide_only_immersive_and_archived_denied(self):
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='completed')
        self.book.refresh_from_db()
        before = self.protected()
        self.audit(prompt_decisions={'bingo': 'qualified'})
        self.assertEqual(self.book.prompt_claims.get(category__kind='bingo',is_current=True).state,'qualified')
        request = self.book.immersive_requests.get()
        self.audit(immersive_decisions={request.pk: 'approved'})
        ChallengeMonth.objects.filter(pk=self.month.pk).update(status='archived')
        self.client.force_login(self.actor)
        self.assertNotEqual(self.client.get(self.audit_url()).status_code, 200)

    def test_role_scope_matrix_and_self_review(self):
        request = self.book.immersive_requests.get()
        for role in ('leader', 'floater', 'participating', 'host', 'root'):
            self.client.force_login(self.users[role])
            page = self.client.get(self.audit_url())
            self.assertEqual(page.status_code, 200, role)
            self.assertContains(page, f'name="immersive_{request.pk}"')
        for role in ('reader', 'moderator', 'outsider'):
            self.client.force_login(self.users[role])
            self.assertEqual(self.client.get(self.audit_url()).status_code, 403, role)
        # Reader is made Team Leader within their existing Team: authorized self review.
        ChallengeStaffAssignment.objects.create(month=self.month, membership=self.reader, role='team_leader', team=self.team)
        self.audit(actor=self.reader.user, version=review_token(self.book, self.reader.user),
                   immersive_decisions={request.pk: 'approved'})

    def test_restricted_host_and_team_leader_cannot_review_other_team(self):
        for role in ('leader', 'participating'):
            self.client.force_login(self.users[role])
            self.assertEqual(self.client.get(self.audit_url(book=self.other_book)).status_code, 403)
        ChallengeMonth.objects.filter(pk=self.month.pk).update(host_review_access='unrestricted')
        self.client.force_login(self.users['participating'])
        self.assertEqual(self.client.get(self.audit_url(book=self.other_book)).status_code, 200)

    def test_cross_challenge_request_and_revoked_actor_fail_without_changes(self):
        request = self.book.immersive_requests.get()
        before = self.protected()
        with self.assertRaises(ValidationError):
            apply_unified_review(self.other_book, [], self.actor, timezone.now(),
                version=review_token(self.other_book, self.actor), confirmations=[],
                immersive_decisions={request.pk: 'approved'})
        self.assertEqual(self.protected(), before)
        self.actor.is_active = False; self.actor.save(update_fields=['is_active'])
        with self.assertRaises(PermissionDenied): self.audit(immersive_decisions={request.pk: 'approved'})

    def signed_origin(self, **query):
        return signing.dumps({'user': self.actor.pk, 'name': 'review-queue',
            'kwargs': {'group_slug': self.group.slug, 'month_pk': self.month.pk}, 'query': query}, salt=NAV_SALT)

    def test_queue_origin_and_filters_return_to_queue(self):
        data = self.payload(workspace_return='1')
        request = self.book.immersive_requests.get()
        data[f'immersive_{request.pk}'] = 'approved'
        response = self.client.post(self.audit_url() + '?' + urlencode({'nav': self.signed_origin(q='reader', page='2')}), data)
        queue = reverse('review-queue', args=[self.group.slug, self.month.pk])
        self.assertEqual(response['Location'], queue + '?q=reader&page=2')

    def test_management_origin_and_legacy_direct_clients(self):
        data = self.payload(workspace_return='1')
        response = self.client.post(self.audit_url(), data)
        self.assertIn('section=review', response['Location'])
        data = self.payload()
        response = self.client.post(self.audit_url() + '?next=https://example.invalid/&nav=invalid', data)
        self.assertEqual(response['Location'], reverse('review-queue', args=[self.group.slug, self.month.pk]))

    def test_remaining_tasks_counts_and_photo_workflow_preserved(self):
        queue = reverse('review-queue', args=[self.group.slug, self.month.pk])
        self.client.force_login(self.actor)
        count = self.client.get(queue).context['queue_total']
        photo_before = type(self.photo).objects.filter(pk=self.photo.pk).values().get()
        request = self.book.immersive_requests.get()
        self.audit(immersive_decisions={request.pk: 'approved'})
        response = self.client.get(queue)
        self.assertEqual(response.context['queue_total'], count - 1)
        self.assertEqual(response.context['queue_total'], challenge_attention_count(self.actor, self.month))
        self.assertContains(response, self.book.title)
        self.assertEqual(type(self.photo).objects.filter(pk=self.photo.pk).values().get(), photo_before)

    def test_legacy_immersive_endpoint_honors_signed_queue_origin(self):
        request = self.book.immersive_requests.get()
        self.client.force_login(self.actor)
        url = reverse('immersive-action', args=[self.group.slug, self.month.pk, request.pk, 'approve'])
        response = self.client.post(url + '?' + urlencode({'nav': self.signed_origin()}), {'confirm': 'on'})
        self.assertEqual(response['Location'], reverse('review-queue', args=[self.group.slug, self.month.pk]))

    def test_pending_theme_explicit_approval_leaves_other_domains_unchanged(self):
        self.prepare_pending()
        claim = self.book.theme_claims.first(); claim.status = 'approved'
        self.audit(status='approved', claims=[claim])
        self.assertEqual(self.book.theme_claims.filter(status='approved').count(), 1)
        self.assertTrue(self.book.immersive_requests.filter(status='pending').exists())
        self.assertEqual(self.book.prompt_claims.filter(state='reserved').count(), 2)

    def test_pending_book_bingo_approval_is_independent(self):
        self.prepare_pending()
        self.audit(status='approved', prompt_decisions={'bingo': 'qualified'})
        self.assertEqual(self.book.prompt_claims.get(category__kind='bingo').state, 'qualified')
        self.assertEqual(self.book.prompt_claims.get(category__kind='scavenger').state, 'reserved')
        self.assertEqual(self.book.theme_claims.filter(status='pending').count(), 2)
        self.assertTrue(self.book.immersive_requests.filter(status='pending').exists())

    def test_pending_book_scavenger_approval_is_independent(self):
        self.prepare_pending()
        self.audit(status='approved', prompt_decisions={'scavenger': 'qualified'})
        self.assertEqual(self.book.prompt_claims.get(category__kind='scavenger').state, 'qualified')
        self.assertEqual(self.book.prompt_claims.get(category__kind='bingo').state, 'reserved')

    def test_unchanged_earned_theme_prompt_and_completion_evidence_preserved(self):
        claim = self.book.theme_claims.first(); claim.status = 'approved'
        self.audit(claims=[claim], prompt_decisions={'bingo': 'qualified'})
        before = {m.__name__: list(m.objects.order_by('pk').values())
                  for m in (ThemeClaim, PromptClaim, PromptCompletion)}
        request = self.book.immersive_requests.get()
        self.audit(immersive_decisions={request.pk: 'approved'})
        self.assertEqual(before, {m.__name__: list(m.objects.order_by('pk').values())
                                 for m in (ThemeClaim, PromptClaim, PromptCompletion)})

    def test_ineligible_request_hidden_and_forged_decision_rejected(self):
        MonthEnrollment.objects.filter(month=self.month, participant=self.reader).update(awaiting_scoring_team=True)
        request = self.book.immersive_requests.get()
        data = self.payload(**{f'immersive_{request.pk}': 'approved'})
        self.assertNotContains(self.client.get(self.audit_url()), f'name="immersive_{request.pk}"')
        before = self.protected()
        self.assertEqual(self.client.post(self.audit_url(), data).status_code, 200)
        self.assertEqual(self.protected(), before)

    def test_consolidated_event_observation_is_once_and_no_transport(self):
        from django.test import override_settings
        from .discord_notifications import configure_notifications
        from .discord_scheduling import configure_report_schedule
        self.month.discord_moderator_opt_in = True
        self.month.save(update_fields=['discord_moderator_opt_in'])
        with override_settings(NORTHBOUND_DISCORD_EVENTS_ENABLED=True,
                NORTHBOUND_DISCORD_NOTIFICATIONS_ENABLED=True, NORTHBOUND_DISCORD_ALLOW_DEVELOPMENT=True):
            configure_notifications(group=self.group, actor=self.users['root'], destination='moderator',
                enabled=True, webhook_url='https://discord.com/api/webhooks/123456789012345678/synthetic_audit_test_token')
            form, _ = configure_report_schedule(group=self.group, actor=self.users['root'], destination='moderator',
                data={'immediate_controls': '1', 'immediate_enabled': 'on',
                      'immediate_categories': ['approved', 'rejected', 'review_required']})
            self.assertTrue(form.is_valid(), form.errors)
            request = self.book.immersive_requests.get()
            with patch('core.discord_notifications.send_webhook') as transport:
                self.audit(immersive_decisions={request.pk: 'approved'}, prompt_decisions={'bingo': 'qualified'})
                events = list(DiscordEventDelivery.objects.values_list('source_kind', 'source_id', 'category'))
                self.assertTrue(events)
                self.assertEqual(len(events), len(set(events)))
                self.audit()
                self.assertEqual(events, list(DiscordEventDelivery.objects.values_list('source_kind', 'source_id', 'category')))
                transport.assert_not_called()

    def test_invalid_bound_theme_form_displays_saved_status(self):
        data = self.payload(**{'claims-0-status': 'approved', 'prompt_scavenger': 'rejected'})
        response = self.client.post(self.audit_url(), data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<span class="pill">Pending</span>')
        self.assertEqual(self.book.theme_claims.filter(status='pending').count(), 2)
        self.assertEqual(response.context['claim_formset'].forms[0].original_status, 'pending')
