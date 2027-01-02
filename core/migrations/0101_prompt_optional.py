from django.db import migrations, models


from contextlib import contextmanager


@contextmanager
def preserve_sqlite_sequences(schema_editor):
    """A table rebuild must retain issued IDs, including IDs of deleted rows."""
    connection = schema_editor.connection
    if connection.vendor != 'sqlite' or schema_editor.collect_sql:
        yield
        return
    with connection.cursor() as cursor:
        cursor.execute('SELECT name, seq FROM sqlite_sequence')
        previous = list(cursor.fetchall())
    yield
    with connection.cursor() as cursor:
        for name, sequence in previous:
            cursor.execute(
                'UPDATE sqlite_sequence SET seq = MAX(seq, %s) WHERE name = %s',
                [sequence, name],
            )
            if cursor.rowcount == 0:
                # Recreate a missing sequence row only for a table still present.
                cursor.execute(
                    'INSERT INTO sqlite_sequence (name, seq) '
                    'SELECT %s, %s WHERE EXISTS '
                    "(SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = %s)",
                    [name, sequence, name],
                )


class SequenceSafeAddField(migrations.AddField):
    def database_forwards(self, app_label, schema_editor, from_state, to_state):
        with preserve_sqlite_sequences(schema_editor):
            super().database_forwards(app_label, schema_editor, from_state, to_state)

    def database_backwards(self, app_label, schema_editor, from_state, to_state):
        with preserve_sqlite_sequences(schema_editor):
            super().database_backwards(app_label, schema_editor, from_state, to_state)


class Migration(migrations.Migration):
    dependencies = [('core', '0100_botm_optional_entries')]
    operations = [SequenceSafeAddField(model_name='challengeprompt', name='is_optional',
                                     field=models.BooleanField(default=False))]
