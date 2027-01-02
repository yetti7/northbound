"""SQLite upgrade identity safeguards use actual deleted high-ID fixtures."""
from datetime import date, timedelta
from importlib import import_module
import hashlib
from types import SimpleNamespace
from unittest.mock import patch, Mock
from unittest import skipUnless
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase, SimpleTestCase
from django.db import migrations
from django.db.migrations.loader import MigrationLoader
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
            category = M('PromptCategory').objects.create(month=month, kind='bingo')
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
                M('BotmBook').objects.create(pk=50006, month=month, position=1,
                    title_snapshot='Deleted BOTM', author_snapshot='Author', page_count_snapshot=100,
                    normalized_title='deleted botm', normalized_author='author'),
                M('ChallengePrompt').objects.create(pk=50007, category=category, number=1,
                    description='Deleted prompt', points=50),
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


OPTIONAL_MIGRATIONS = ('0100_botm_optional_entries', '0101_prompt_optional')


@skipUnless(connection.vendor == 'sqlite', 'SQLite AUTOINCREMENT rebuild regression')
class OptionalFieldSequenceTests(TransactionTestCase):
    baseline = [('core', '0099_checkpoint_acknowledgement')]
    high = 50001
    tables = ('core_botmbook', 'core_challengeprompt')

    def setUp(self):
        executor = MigrationExecutor(connection)
        executor.migrate(self.baseline)
        self.apps = executor.loader.project_state(self.baseline).apps
        self.M = lambda name: self.apps.get_model('core', name)
        user = self.apps.get_model('auth', 'User').objects.create(username='optional-sequence-reader')
        self.group = self.M('ReadingGroup').objects.create(name='Sequence upgrade', slug='optional-sequence')
        self.reader = self.M('Membership').objects.create(group=self.group, user=user, display_name='Reader')
        self.month = self.M('ChallengeMonth').objects.create(group=self.group, name='Historical', status='completed',
            starts_on=date(2027,1,1), ends_on=date(2027,1,31))
        self.category = self.M('PromptCategory').objects.create(month=self.month, kind='bingo', enabled=True, completion_bonus=1000)
        self.M('MonthEnrollment').objects.create(month=self.month, participant=self.reader)
        team = self.M('Team').objects.create(month=self.month, name='Preserved Team')
        self.M('TeamAssignment').objects.create(month=self.month, participant=self.reader, team=team)

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())
        super().tearDown()

    def create_entry(self, model, pk, number):
        if model == 'BotmBook':
            return self.M(model).objects.create(pk=pk, month_id=self.month.pk, position=number,
                title_snapshot='Selection '+str(number), author_snapshot='Author', page_count_snapshot=100,
                normalized_title='selection '+str(number), normalized_author='author')
        return self.M(model).objects.create(pk=pk, category_id=self.category.pk, number=number,
            description='Prompt '+str(number), points=0)

    def seed_history(self, populated):
        if populated:
            retained = self.create_entry('BotmBook', 10, 1)
            prompts = [self.create_entry('ChallengePrompt', 10+i, i) for i in range(1,9)]
            self.category.frozen_prompt_set = [{'id':p.pk,'number':p.number} for p in prompts]
            self.category.structure_frozen_at = timezone.now(); self.category.save()
            now = timezone.now()
            award = self.M('BotmCompletionAward').objects.create(month=self.month, participant=self.reader,
                completion_set_fingerprint=hashlib.sha256(str(retained.pk).encode()).hexdigest(),
                configured_book_count=1, bonus_amount_snapshot=200, qualified_at=now,
                last_qualified_at=now, effective_date=date(2027,1,2))
            self.M('BotmCompletionAwardBook').objects.create(award=award, botm_book=retained,
                position_snapshot=1, title_snapshot=retained.title_snapshot, author_snapshot='Author')
            prompt_award = self.M('PromptCompletion').objects.create(category=self.category, participant=self.reader,
                frozen_prompt_set=self.category.frozen_prompt_set, bonus_amount_snapshot=1000,
                qualified_at=now, effective_date=date(2027,1,2), is_active=True, evidence={'original':True})
            for kind, reference, amount in [('botm_completion', f'botm_completion:{award.pk}',200),
                                          ('bingo_completion', f'prompt_completion:{prompt_award.pk}',1000)]:
                self.M('ModifierProvenance').objects.create(month=self.month, participant=self.reader,
                    source_type=kind, source_reference=reference, source_label='Frozen completion',
                    amount=amount, effective_date=date(2027,1,2), is_system_generated=True)
            for prompt in prompts:
                book = self.M('BookSubmission').objects.create(month=self.month, participant=self.reader,
                    title='Book '+str(prompt.number), author='Author', book_format='ebook',
                    completed_on=date(2027,1,2), submitted_pages=100, approved_pages=100,
                    final_scored_pages=100, status='approved')
                self.M('PromptClaim').objects.create(category=self.category, prompt=prompt, participant=self.reader,
                    submission=book, state='qualified', selection_evidence={'prompt_id':prompt.pk,'original':True},
                    earning_evidence={'amount':0,'original':True})
                if prompt.number == 1:
                    self.M('BotmMatch').objects.create(month=self.month, participant=self.reader,
                        submission=book, botm_book=retained, status='confirmed', is_qualifying=True,
                        method='normalized_title_author', botm_title_snapshot=retained.title_snapshot,
                        botm_author_snapshot='Author', submission_title_snapshot=book.title,
                        submission_author_snapshot='Author')
        else:
            # Both a low issued ID and a deleted high-water ID must remain reserved.
            for model in ('BotmBook','ChallengePrompt'):
                self.create_entry(model, 1, 1).delete()
        for model, number in [('BotmBook',2),('ChallengePrompt',9)]:
            self.create_entry(model,self.high,number).delete()
            self.M('AuditEvent').objects.create(group=self.group, action='sequence.fixture',
                object_type=model, object_id=str(self.high), summary='Retain deleted-identifier audit reference')

    def sequences(self):
        with connection.cursor() as cursor:
            return dict(cursor.execute('SELECT name,seq FROM sqlite_sequence'))

    def snapshot(self):
        with connection.cursor() as cursor:
            tables = [row[0] for row in cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name!='django_migrations'")]
            return {table:([row[1] for row in cursor.execute('PRAGMA table_info("'+table+'")')],
                list(cursor.execute('SELECT * FROM "'+table+'"'))) for table in tables}

    def assert_preserved(self, before):
        with connection.cursor() as cursor:
            for table,(columns,rows) in before.items():
                query='SELECT '+','.join('"'+name+'"' for name in columns)+' FROM "'+table+'"'
                self.assertEqual(sorted(map(repr,cursor.execute(query))),sorted(map(repr,rows)),table)
            self.assertEqual(cursor.execute('PRAGMA integrity_check').fetchone(),('ok',))
            self.assertEqual(cursor.execute('PRAGMA foreign_key_check').fetchall(),[])

    def upgrade(self):
        executor = MigrationExecutor(connection)
        executor.migrate([('core',OPTIONAL_MIGRATIONS[-1])])
        self.apps = executor.loader.project_state([('core',OPTIONAL_MIGRATIONS[-1])]).apps

    def assert_next_ids(self):
        for model in ('BotmBook','ChallengePrompt'):
            row=self.create_entry(model,None,3 if model=='BotmBook' else 10)
            self.assertGreater(row.pk,self.high)

    def test_v118_empty_tables_keep_issued_ids_through_each_migration(self):
        self.seed_history(False); before=self.snapshot()
        for migration in OPTIONAL_MIGRATIONS:
            MigrationExecutor(connection).migrate([('core',migration)])
            for table in self.tables:self.assertGreaterEqual(self.sequences()[table],self.high)
            self.assert_preserved(before)
        self.upgrade();self.assert_next_ids()

    def test_v118_populated_tables_keep_rows_foreign_keys_audits_and_frozen_credit(self):
        self.seed_history(True);before=self.snapshot();self.upgrade()
        for table in self.tables:self.assertGreaterEqual(self.sequences()[table],self.high)
        self.assert_preserved(before)
        for model in ('BotmBook','ChallengePrompt'):
            self.assertFalse(self.M(model).objects.filter(is_optional=True).exists())
        self.assert_next_ids()
        from .models import ChallengeMonth
        from .score_aggregation import challenge_score_totals
        totals=challenge_score_totals(month=ChallengeMonth.objects.get(pk=self.month.pk),participant_ids=[self.reader.pk])
        self.assertEqual(totals[self.reader.pk]['total_pages'],2000)

    def test_backward_and_forward_operations_never_lower_sequences(self):
        self.seed_history(True);before=self.snapshot();self.upgrade()
        for target in ['0100_botm_optional_entries','0099_checkpoint_acknowledgement','0101_prompt_optional']:
            MigrationExecutor(connection).migrate([('core',target)])
            for table in self.tables:self.assertGreaterEqual(self.sequences()[table],self.high)
            self.assert_preserved(before)
        self.upgrade();self.assert_next_ids()

    def test_guard_restores_missing_sequence_rows_and_keeps_larger_values(self):
        for name in OPTIONAL_MIGRATIONS:
            module=import_module('core.migrations.'+name)
            editor=SimpleNamespace(connection=connection,collect_sql=False)
            with connection.cursor() as cursor:
                cursor.execute('CREATE TABLE optional_sequence_probe (id INTEGER PRIMARY KEY AUTOINCREMENT)')
                try:
                    cursor.execute('INSERT INTO optional_sequence_probe(id) VALUES(100)')
                    cursor.execute('DELETE FROM optional_sequence_probe')
                    with module.preserve_sqlite_sequences(editor):
                        cursor.execute("DELETE FROM sqlite_sequence WHERE name='optional_sequence_probe'")
                    self.assertEqual(self.sequences()['optional_sequence_probe'],100)
                    with module.preserve_sqlite_sequences(editor):
                        cursor.execute('INSERT INTO optional_sequence_probe(id) VALUES(500)')
                    self.assertEqual(self.sequences()['optional_sequence_probe'],500)
                    with module.preserve_sqlite_sequences(editor):
                        cursor.execute('DROP TABLE optional_sequence_probe')
                    self.assertNotIn('optional_sequence_probe',self.sequences())
                finally:
                    cursor.execute('DROP TABLE IF EXISTS optional_sequence_probe')


class OptionalMigrationBackendContractTests(SimpleTestCase):
    def test_non_sqlite_and_sql_collection_only_delegate_to_django(self):
        for name in OPTIONAL_MIGRATIONS:
            module=import_module('core.migrations.'+name);operation=module.Migration.operations[0]
            for vendor,collect in [('postgresql',False),('sqlite',True)]:
                connection=Mock(vendor=vendor);editor=SimpleNamespace(connection=connection,collect_sql=collect)
                for direction in ['database_forwards','database_backwards']:
                    with patch.object(migrations.AddField,direction) as parent:
                        getattr(operation,direction)('core',editor,'before','after')
                    parent.assert_called_once_with('core',editor,'before','after')
                    connection.cursor.assert_not_called()

    def test_postgresql_ddl_and_parameters_match_plain_add_field_without_connecting(self):
        from django.db.backends.postgresql.base import DatabaseWrapper
        loader=MigrationLoader(None)
        for index,name in enumerate(OPTIONAL_MIGRATIONS):
            module=import_module('core.migrations.'+name);operation=module.Migration.operations[0]
            target='0099_checkpoint_acknowledgement' if index==0 else OPTIONAL_MIGRATIONS[0]
            before=loader.project_state([('core',target)]);after=before.clone();operation.state_forwards('core',after)
            plain=migrations.AddField(operation.model_name,operation.name,operation.field.clone())
            sql=[]
            for candidate in [plain,operation]:
                pg=DatabaseWrapper({'NAME':'offline-contract','ENGINE':'django.db.backends.postgresql','OPTIONS':{}},alias='default')
                pg.__dict__['pg_version']=170000
                with patch.object(pg,'ensure_connection',side_effect=AssertionError('Offline SQL rendering must not connect')):
                    statements=[]
                    with pg.schema_editor(collect_sql=True,atomic=False) as editor:
                        # Capture PostgreSQL DDL and bound values before driver mogrification,
                        # which requires a live server even in collect_sql mode.
                        with patch.object(editor,'execute',side_effect=lambda query,params=():statements.append((str(query),tuple(params or ())))):
                            candidate.database_forwards('core',editor,before,after)
                    sql.append(statements)
            self.assertEqual(sql[0],sql[1]);self.assertTrue(sql[1])
            self.assertTrue(any('ADD COLUMN' in statement[0] for statement in sql[1]))
            self.assertFalse(any('sqlite_sequence' in statement[0] for statement in sql[1]))
