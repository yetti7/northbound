"""G3B additive migration preserves existing book/history rows."""
from datetime import date
from django.test import TransactionTestCase
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.operations.models import CreateModel

class ReaderCorrectionMigrationTests(TransactionTestCase):
    def test_0091_is_additive_and_preserves_0090_records(self):
        old=[('core','0090_reader_rejection_notices')]
        new=[('core','0091_reader_correction_requests')]
        executor=MigrationExecutor(connection)
        try:
            executor.migrate(old)
            apps=executor.loader.project_state(old).apps
            User=apps.get_model('auth','User');Group=apps.get_model('core','ReadingGroup')
            Membership=apps.get_model('core','Membership');Month=apps.get_model('core','ChallengeMonth')
            Book=apps.get_model('core','BookSubmission')
            user=User.objects.create(username='migration-reader')
            group=Group.objects.create(name='Migration',slug='migration')
            member=Membership.objects.create(group=group,user=user,display_name='Reader')
            month=Month.objects.create(group=group,name='November',status='active',starts_on=date(2026,11,1),ends_on=date(2026,11,30))
            book=Book.objects.create(month=month,participant=member,title='Preserved',author='Author',book_format='ebook',completed_on=date(2026,11,3),submitted_pages=350,approved_pages=350,final_scored_pages=350,status='approved')
            before=Book.objects.values().get(pk=book.pk)
            operations=executor.loader.disk_migrations[new[0]].operations
            self.assertEqual(len(operations),1);self.assertIsInstance(operations[0],CreateModel)
            old_tables=set(connection.introspection.table_names())
            executor=MigrationExecutor(connection);executor.migrate(new)
            apps=executor.loader.project_state(new).apps
            Request=apps.get_model('core','ReaderCorrectionRequest')
            self.assertEqual(before,apps.get_model('core','BookSubmission').objects.values().get(pk=book.pk))
            self.assertEqual(set(connection.introspection.table_names())-old_tables,{'core_readercorrectionrequest'})
            self.assertEqual(Request.objects.count(),0)
            with connection.cursor() as cursor:
                constraints=connection.introspection.get_constraints(cursor,'core_readercorrectionrequest')
            self.assertTrue(constraints['one_pending_book_correction']['unique'])
        finally:
            executor=MigrationExecutor(connection)
            executor.migrate(executor.loader.graph.leaf_nodes())
