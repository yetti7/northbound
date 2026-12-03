"""SQLite upgrade identity safeguards use actual deleted high-ID fixtures."""
from datetime import date, timedelta
from unittest import skipUnless
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase
from django.utils import timezone


@skipUnless(connection.vendor == 'sqlite', 'SQLite AUTOINCREMENT rebuild regression')
class ReleaseUpgradeSequenceTests(TransactionTestCase):
    def test_v114_upgrade_retains_deleted_ids_records_and_frozen_credit(self):
        executor = MigrationExecutor(connection)
        leaves = executor.loader.graph.leaf_nodes()
        baseline = [('core', '0090_reader_rejection_notices')]
        try:
            executor.migrate(baseline)
            apps = executor.loader.project_state(baseline).apps
            M = lambda name: apps.get_model('core', name)
            user = apps.get_model('auth', 'User').objects.create(username='sequence-reader')
            group = M('ReadingGroup').objects.create(name='Sequence fixture', slug='sequence-fixture')
            member = M('Membership').objects.create(group=group, user=user, display_name='Reader')
            month = M('ChallengeMonth').objects.create(group=group, name='Historical', status='completed',
                starts_on=date(2026, 11, 1), ends_on=date(2026, 11, 30))
            enrollment = M('MonthEnrollment').objects.create(month=month, participant=member)
            tbr = M('PersonalTBR').objects.create(enrollment=enrollment)
            now = timezone.now()
            period = M('ParticipationPeriod').objects.create(enrollment=enrollment,
                started_at=now-timedelta(days=1), start_reason='enrollment')
            book = M('BookSubmission').objects.create(month=month, participant=member,
                title='Original', author='Author', book_format='ebook', completed_on=date(2026,11,3),
                submitted_pages=220, approved_pages=200, status='approved', final_scored_pages=270)
            M('ModifierProvenance').objects.create(month=month, participant=member, submission=book,
                source_type='theme_bonus', source_reference='original', source_label='Frozen',
                amount=70, effective_date=book.completed_on)
            # Deleted rows leave legitimate high-water marks above surviving IDs.
            sentinels = [
                M('PersonalTBRBook').objects.create(pk=50001, personal_tbr=tbr, position=1,
                    title_snapshot='Deleted', author_snapshot='Author', normalized_title='deleted', normalized_author='author'),
                M('PersonalTBRCompletionAward').objects.create(pk=50002, personal_tbr=tbr, month=month,
                    participant=member, completion_set_fingerprint='f'*64, bonus_amount_snapshot=100,
                    qualified_at=now, last_qualified_at=now, effective_date=book.completed_on),
                M('ChallengeMonth').objects.create(pk=50003, group=group, name='Deleted'),
                M('ScavengerPhotoSubmission').objects.create(pk=50004, month=month, participant=member,
                    participation_period=period, reader_confirmed=True,
                    discord_message_url='https://discord.com/channels/1/2/3', acceptance_evidence={'fixture':True}),
                M('Game').objects.create(pk=50005, month=month, name='Deleted',
                    starts_at=now, ends_at=now+timedelta(hours=1), advertised_bonus_pages=1),
            ]
            ids = {row._meta.db_table: row.pk for row in sentinels}
            for row in sentinels: row.delete()
            M('PersonalTBRBook').objects.create(personal_tbr=tbr, position=1,
                title_snapshot='Retained', author_snapshot='Author', normalized_title='retained', normalized_author='author')
            def snapshot():
                with connection.cursor() as cursor:
                    tables = [x[0] for x in cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")]
                    return {name: ([x[1] for x in cursor.execute('PRAGMA table_info("'+name+'")')],
                        list(cursor.execute('SELECT * FROM "'+name+'"'))) for name in tables}
            before = snapshot()
            sequence = dict(before['sqlite_sequence'][1])
            # Check every intermediate migration, not merely the final state.
            plan = MigrationExecutor(connection).migration_plan(leaves)
            for migration, backwards in plan:
                self.assertFalse(backwards)
                MigrationExecutor(connection).migrate([(migration.app_label, migration.name)])
                actual = dict(connection.cursor().execute('SELECT name,seq FROM sqlite_sequence'))
                for table, value in sequence.items():
                    self.assertGreaterEqual(actual[table], value, (migration.name, table))
                sequence = actual
            after = snapshot()
            for table, (columns, rows) in before.items():
                if table in {'sqlite_sequence','django_migrations'}: continue
                new_columns, new_rows = after[table]
                projected = [tuple(row[new_columns.index(col)] for col in columns) for row in new_rows]
                self.assertEqual(sorted(map(repr, projected)), sorted(map(repr, rows)), table)
            for table, value in ids.items(): self.assertGreaterEqual(sequence[table], value)
            from .models import ChallengeMonth, BookSubmission
            from .score_aggregation import challenge_score_totals
            current = BookSubmission.objects.get(pk=book.pk)
            self.assertEqual((current.status,current.submitted_pages,current.approved_pages),('approved',220,200))
            totals = challenge_score_totals(month=ChallengeMonth.objects.get(pk=month.pk), participant_ids=[member.pk])
            self.assertEqual(totals[member.pk]['total_pages'],270)
            self.assertEqual(connection.cursor().execute('PRAGMA integrity_check').fetchone(),('ok',))
            self.assertEqual(connection.cursor().execute('PRAGMA foreign_key_check').fetchall(),[])
        finally:
            MigrationExecutor(connection).migrate(leaves)
