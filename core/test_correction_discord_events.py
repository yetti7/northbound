"""Discord policy for B/C corrections: existing events only, never transport."""
from unittest.mock import patch
from django.core.exceptions import ValidationError
from django.test import TransactionTestCase, override_settings
from . import test_staff_qualification_corrections as fixture
from .models import (ChallengeMonth, ImmersiveRequest, DiscordEventDelivery,
                     PersonalTBRBook, PersonalTBRMatch, BotmBook, BotmMatch)
from .immersive_corrections import preview_immersive_correction, apply_immersive_correction
from .administrative_matching import preview_credit, apply_credit


@override_settings(NORTHBOUND_DISCORD_EVENTS_ENABLED=True,
                   NORTHBOUND_DISCORD_NOTIFICATIONS_ENABLED=True,
                   NORTHBOUND_DISCORD_ALLOW_DEVELOPMENT=True)
class CorrectionDiscordEventTests(TransactionTestCase):
    setUp = fixture.StaffQualificationCorrectionTests.setUp
    admin = fixture.StaffQualificationCorrectionTests.admin
    submission = fixture.StaffQualificationCorrectionTests.submission
    setup_immersive = fixture.StaffQualificationCorrectionTests.setup_immersive
    snapshot = fixture.StaffQualificationCorrectionTests.snapshot

    def activate_events(self):
        from .discord_notifications import configure_notifications
        from .discord_scheduling import configure_report_schedule
        self.setup_immersive()
        self.month.refresh_from_db()
        self.month.discord_moderator_opt_in = True
        self.month.save(update_fields=['discord_moderator_opt_in'])
        root = self.admin('platform')
        configure_notifications(group=self.month.group, actor=root, destination='moderator',
            enabled=True, webhook_url='https://discord.com/api/webhooks/123456789012345678/synthetic_audit_test_token')
        form, _ = configure_report_schedule(group=self.month.group, actor=root, destination='moderator',
            data={'immediate_controls':'1', 'immediate_enabled':'on',
                  'immediate_categories':['approved','rejected','review_required']})
        self.assertTrue(form.is_valid(), form.errors)
        transport = patch('core.discord_notifications.send_webhook').start()
        self.addCleanup(patch.stopall)
        self.addCleanup(transport.assert_not_called)
        self.assertFalse(DiscordEventDelivery.objects.exists())

    def test_staff_immersive_add_is_one_approval_retries_and_revoke_add_no_events(self):
        self.activate_events()
        values={'operation':'add','reason':'Reader omitted the qualification.'}
        before=self.snapshot()
        _,token=preview_immersive_correction(submission=self.item,actor=self.actor,**values)
        self.assertEqual(before,self.snapshot())
        apply_immersive_correction(submission=self.item,actor=self.actor,token=token,**values)
        request=ImmersiveRequest.objects.get(submission=self.item)
        events=list(DiscordEventDelivery.objects.values())
        self.assertEqual(len(events),1)
        self.assertEqual((events[0]['source_kind'],events[0]['source_id'],events[0]['review_category'],
                          events[0]['category']),('immersive',request.pk,'immersive','approved'))
        with self.assertRaises(ValidationError):
            apply_immersive_correction(submission=self.item,actor=self.actor,token=token,**values)
        self.assertEqual(events,list(DiscordEventDelivery.objects.values()))
        values={'operation':'revoke','request_id':request.pk,'reason':'Qualification was entered incorrectly.'}
        before=self.snapshot()
        _,token=preview_immersive_correction(submission=self.item,actor=self.actor,**values)
        self.assertEqual(before,self.snapshot())
        apply_immersive_correction(submission=self.item,actor=self.actor,token=token,**values)
        request.refresh_from_db()
        self.assertEqual(request.status,'revoked')
        # Existing policy does not publish revocation events.
        self.assertEqual(events,list(DiscordEventDelivery.objects.values()))

    def test_immersive_apply_impact_failure_rolls_back_enqueued_approval(self):
        self.activate_events()
        values={'operation':'add','reason':'Reader omitted the qualification.'}
        _,token=preview_immersive_correction(submission=self.item,actor=self.actor,**values)
        from . import immersive_corrections as service
        operate=service._operate
        observed=[]
        def changed_impact(*args,**kwargs):
            result=operate(*args,**kwargs)
            observed.append(DiscordEventDelivery.objects.count())
            result['after']['bonus_pages']+=1
            return result
        before=self.snapshot()
        with patch.object(service,'_operate',side_effect=changed_impact):
            with self.assertRaisesMessage(ValidationError,'scoring impact changed'):
                apply_immersive_correction(submission=self.item,actor=self.actor,token=token,**values)
        self.assertEqual(observed,[1])  # Proves rollback removes an actually enqueued event.
        self.assertEqual(before,self.snapshot())

    def prepare_matching(self):
        self.activate_events()
        from .botm_matching import synchronize_submission
        ChallengeMonth.objects.filter(pk=self.month.pk).update(botm_enabled=True)
        self.item.refresh_from_db()
        BotmBook.objects.create(month=self.month,position=1,title_snapshot=self.item.title,
                               author_snapshot=self.item.author,page_count_snapshot=350)
        BotmBook.objects.create(month=self.month,position=2,title_snapshot='Other BOTM',
                               author_snapshot='Other author',page_count_snapshot=350)
        synchronize_submission(self.item)

    def operation(self,domain):
        model,field,entry=(PersonalTBRMatch,'personal_tbr_book',PersonalTBRBook.objects.get(personal_tbr=self.tbr,position=2)) if domain=='tbr' else (
            BotmMatch,'botm_book',BotmBook.objects.get(month=self.month,position=2))
        old=model.objects.get(submission=self.item,is_qualifying=True)
        return {'domain':domain,'operation':'reassign','source_entry_id':getattr(old,field+'_id'),
                'entry_id':entry.pk,'reason':'Correct the selected relationship.','acknowledge':True}

    def test_tbr_and_botm_reassignments_preserve_existing_no_event_policy(self):
        self.prepare_matching()
        for domain in ('tbr','botm'):
            with self.subTest(domain=domain):
                values=self.operation(domain)
                before=self.snapshot()
                _,token=preview_credit(submission=self.item,actor=self.actor,**values)
                self.assertEqual(before,self.snapshot())
                apply_credit(submission=self.item,actor=self.actor,token=token,**values)
                self.assertFalse(DiscordEventDelivery.objects.exists())
                before=self.snapshot()
                with self.assertRaises(ValidationError):
                    apply_credit(submission=self.item,actor=self.actor,token=token,**values)
                self.assertEqual(before,self.snapshot())

    def test_reassignment_failure_rolls_back_both_domains_without_events(self):
        self.prepare_matching()
        from . import administrative_matching as service
        operate=service._operate
        def fail_destination(*args,**kwargs):
            if kwargs['operation']!='reverse':
                raise ValidationError('Destination became unavailable.')
            return operate(*args,**kwargs)
        for domain in ('tbr','botm'):
            with self.subTest(domain=domain):
                values=self.operation(domain)
                _,token=preview_credit(submission=self.item,actor=self.actor,**values)
                before=self.snapshot()
                with patch.object(service,'_operate',side_effect=fail_destination):
                    with self.assertRaises(ValidationError):
                        preview_credit(submission=self.item,actor=self.actor,**values)
                    with self.assertRaises(ValidationError):
                        apply_credit(submission=self.item,actor=self.actor,token=token,**values)
                self.assertEqual(before,self.snapshot())
