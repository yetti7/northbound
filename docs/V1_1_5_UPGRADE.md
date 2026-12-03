# v1.1.5 upgrade and rollback procedure

**Prepared only. No production access or change has been performed.** Execution,
image publication and deployment each require separate owner authorization. The
last owner-confirmed production baseline is v1.1.4, source revision
`f8ac2a6993cb802ff282ca50f3129838b82588d1`; verify actual runtime at deployment time.
Never substitute Dev configuration, source mounts, images, fixtures or databases.

## Compatibility and migration inventory

Upgrade from core `0090_reader_rejection_notices` through these eight migrations:

| Migration | Persisted changes | Compatibility concern |
| --- | --- | --- |
| 0091 reader_correction_requests | Durable Reader proposals, decisions, attribution/history | Reversal deletes new request/history records; v1.1.4 has no request workflow |
| 0092 tbr_entry_retention | Retirement/supersession, active-entry uniqueness, current completion evidence | Retired and replacement identities can share positions; older constraints/managers cannot represent this history safely |
| 0093 bingo_tbr_exclusivity | Challenge setting, default Exclusive | Old code cannot honor Non-exclusive or the approved earned-credit transition rules |
| 0094 scavenger_photo_evidence_policy | Required/Optional default Required; removes redundant Reader attestation constraint | Reintroducing the old constraint can reject valid new unattested rows |
| 0095 game_visibility_windows | Two disabled-by-default Game hide settings | Older Reader views cannot honor configured hiding |
| 0096 direct_team_game_credit | Team-only credit, replacement applications and target constraints | Old code cannot represent team_direct scoring; reversal loses Team credit/history or conflicts with target constraints |
| 0097 team_discord_configuration | Independent Team settings, claims, generations | Dropping records loses credentials/configuration and duplicate-delivery evidence |
| 0098 team_rumble_cleanup_metadata | Format, supersession and cleanup claims/status | Older delivery/cleanup code cannot interpret current replacement history safely |

These are forward schema additions/constraint changes, not historical scoring backfills.
No prior Game applications are converted; existing qualifications, award amounts,
team attribution and stored checkpoint results are preserved. New defaults are
Exclusive Bingo/TBR, Required photo evidence, hidden-Game flags off, Team notifications
off, Delete Previous on. Existing Community/Moderator destinations are not repurposed.

SQLite can rebuild tables for field/constraint changes. Migrations 0092–0098 include
appropriate high-water-mark preservation (0095 specifically for Games). Deleted-ID
fixtures and the complete 0090→0098 replay passed in E4, including original rows,
historical totals and IDs. This does not replace a fresh production backup. Allow
space for database copies, rebuilds, media, failed-state retention and backups.

**Rollback contract:** do not run v1.1.4 against the upgraded schema, or reverse
0091–0098 on populated data as an ordinary downgrade. Restore a verified 0090 database,
matching media/configuration/keys, and the exact prior image. Post-backup changes
will be lost; preserve them for investigation. External Discord deliveries/deletions
and Hardcover writes cannot be undone by restoring Northbound.

## Publication preconditions

Before requesting deployment, identify the approved final release commit, verify CI,
and verify the `v1.1.5` GHCR manifest/digest and both linux/amd64 and linux/arm64 entries.
Check each platform's OCI version `v1.1.5`, revision equal to the approved commit,
non-root runtime, pinned Python/Node/Canvas packages and font notices. The native E4
probe is accepted evidence, not a published final artifact or ARM64 execution claim.
Pin the verified digest for deployment; do not rely on mutable latest/stable tags.
Preserve the old immutable image/digest and configuration before pulling/recreating.

## Future production preflight

After deployment approval, inspect **only the intended Northbound production stack**:

1. Confirm the exact container (expected owner name `northbound`), Compose project,
   all effective Compose files/overrides, service, image/revision, command, mounts,
   environment and worker state. Keep full inspection output private: it contains secrets.
2. Confirm the persistent database and media paths from effective mounts and settings;
   reject any Dev mount or source bind. Do not assume a host data path from this document.
3. Confirm core migration 0090 is the v1.1.4 leaf. Stop for an unexpected baseline.
4. Retain original configuration, Django/encryption keys and existing webhook/SMTP
   settings securely. Record delivery/worker activation without exposing credentials.
5. Record read-only pre-upgrade business counts, SQLite sequences, checkpoint/award
   identities and authoritative current Reader/Team totals, especially the active
   December Challenge. Coordinate the snapshot after quiescing writes. Do not invoke
   synchronizers, reconcile commands, bulk repair, metadata refresh or historical backfills.
6. Arrange a maintenance window and restrict public writes/reset requests. Confirm no
   second web/scheduler/Hardcover process targets this database. Do not stop Dev.

The following is a **template**, not an executable deployment script. Replace and
verify placeholders locally in the protected production session. Include every actual
Compose override in the array; the example has one file. Never run bare broad Compose
commands from an ambiguous directory.

```bash
NB_CONTAINER=northbound
NB_PROJECT=northbound
NB_SERVICE=web
NB_STACK=/verified/production/stack
NB_COMPOSE=/verified/production/compose-file
NB_DATA=/verified/production/data-bind
NB_BACKUP=/protected/off-volume/northbound-pre-v115-TIMESTAMP
NB_NEW_IMAGE=ghcr.io/yetti7/northbound@sha256:VERIFIED_V115_MANIFEST
NB_DC=(docker compose --project-directory "$NB_STACK" -p "$NB_PROJECT" -f "$NB_COMPOSE")
umask 077
mkdir -m 700 "$NB_BACKUP"
docker inspect "$NB_CONTAINER" > "$NB_BACKUP/container-before.json"
"${NB_DC[@]}" config --quiet
# Preserve the original Compose files, .env and keys privately, outside Git.
# Confirm mounts, project, service and the saved old image before proceeding.
"${NB_DC[@]}" stop "$NB_SERVICE"
```

If production uses a named volume, map the equivalent offline backup procedure to
that verified volume; do not guess a Docker storage path. For PostgreSQL, use native
consistent backup/restore and matching media; do not apply SQLite file operations.

## Fresh consistent SQLite and media backup

With all production writers stopped, use SQLite's backup API. A copy of only a live
SQLite file is not sufficient. The example uses the default filename; substitute
the verified `NORTHBOUND_SQLITE_PATH` if it differs. The host needs Python's sqlite3 support; otherwise use
a verified offline maintenance environment with the same strictly scoped mounts.

```bash
python3 - "$NB_DATA/northbound.sqlite3" "$NB_BACKUP/northbound.sqlite3" <<'PY'
import sqlite3,sys
from pathlib import Path
source=sqlite3.connect(Path(sys.argv[1]).resolve().as_uri()+'?mode=ro',uri=True)
backup=sqlite3.connect(sys.argv[2]);source.backup(backup)
assert backup.execute('pragma integrity_check').fetchone()==('ok',)
assert not backup.execute('pragma foreign_key_check').fetchall()
assert backup.execute("select count(*) from django_migrations where app='core' and name='0090_reader_rejection_notices'").fetchone()==(1,)
backup.close();source.close()
PY
# Data files include media and restore markers; the verified API copy above is authoritative.
# NB_BACKUP must be outside NB_DATA. Preserve permissions/ownership and copy off-host.
tar -cpf "$NB_BACKUP/data-files.tar" -C "$NB_DATA" .
sha256sum "$NB_BACKUP/northbound.sqlite3" "$NB_BACKUP/data-files.tar" > "$NB_BACKUP/SHA256SUMS"
tar -tf "$NB_BACKUP/data-files.tar" > "$NB_BACKUP/data-files.list"
```

Verify the archive includes expected media, record count/ID/sequence baselines, hashes,
old image availability and recovery instructions before migration. Do not overwrite an
existing backup. Preserve the original application UID/GID and all configuration/key
material separately. Test restore only against isolated data, never by overwriting live
state as a rehearsal. The accepted isolated upgrade evidence is already available.

## Apply the candidate in a controlled window

1. Prepare a separate protected image override selecting the verified new digest; retain
   the old file untouched. Confirm only the intended service changes and all persistent
   mounts/keys remain identical. Validate the effective Compose configuration.
2. Hold automatic external work using existing supported environment controls in a
   temporary maintenance override: Discord notifications/events/scheduler off, Hardcover
   writeback off, Challenge scheduler off and backup scheduler off. Keep original values
   recorded. Do not import Dev settings or change saved destinations/global preferences.
   Keep public access restricted; EMAIL_BACKEND alone does not isolate Northbound's
   explicitly constructed SMTP backend. Do not send test emails/webhooks during validation.
3. With the old service stopped, use the **candidate** effective Compose array (including
   image and maintenance overrides), here named `NB_NEW_DC`, for one-off commands:

   ```bash
   "${NB_NEW_DC[@]}" run --rm --no-deps --entrypoint python "$NB_SERVICE" manage.py migrate --plan
   "${NB_NEW_DC[@]}" run --rm --no-deps --entrypoint python "$NB_SERVICE" manage.py migrate --noinput
   "${NB_NEW_DC[@]}" run --rm --no-deps --entrypoint python "$NB_SERVICE" manage.py check
   ```

   These maintenance processes are sequential and exit; they start no web/scheduler
   workers and create no additional persistent service. Stop on any migration/check failure.
   Normal startup also runs migrations before supervision; never overlap old/new writers.
4. Start only the candidate web service: `"${NB_NEW_DC[@]}" up -d --no-deps "$NB_SERVICE"`.
   Keep the temporary holds/access restriction until verification succeeds.
5. Verify health 200, version/revision, migration leaf 0098/empty plan, data/media
   preservation, integrity/foreign keys and SQLite sequence high-water marks. Compare
   unchanged existing Reader/Team totals and original awards/checkpoints with the frozen
   pre-upgrade baseline. Existing records must not silently change scoring.
6. Confirm defaults/new controls and signed scoped management using read-only checks.
   Preserve existing production destinations and inspect new Team notification enablement
   (off by default). Verify renderer/dependency inventory from the published artifact;
   do not create synthetic business records or perform real deliveries as a smoke test.
7. Only after owner-approved verification, restore the original authorized worker/global
   environment values deliberately, recreate only this service if environment changed,
   verify one healthy web/supervisor and one instance of each intended worker, then reopen
   public access. Do not enable new Team schedules as an incidental deployment step.

If expected baseline/scoring/health differs, stop and preserve evidence; do not repair
production ad hoc. Choose an explicit fix-forward or compatible rollback with the owner.

## Rollback after partial or complete migration

1. Keep maintenance access restrictions; stop the candidate web service and every writer
   targeting this database. Retain its current database/media/logs/configuration/image
   as a separate failed-state snapshot, using a consistent SQLite backup where possible.
2. Verify the pre-upgrade backup hashes, 0090 migration state, media archive, original
   keys/configuration and old immutable v1.1.4 image. Confirm the restore target again.
3. Restore the pre-upgrade SQLite backup and matching media/data files while offline.
   Preserve replaced files and any WAL/SHM/journal sidecars in the failed-state snapshot;
   do not reuse sidecars from a different database. Restore original ownership/mode.
   Do not merge upgraded media blindly or delete backup/rollback assets.
4. Review staged `restore.pending.zip` and restore markers deliberately; an old pending
   restore must not replace the chosen database at the next startup. Pin the **old image**
   and original mounts/keys, retaining outbound maintenance holds and restricted access.
5. Using the compatible old-image maintenance configuration, run the existing mandatory
   external-restore safeguard before any ordinary workers:

   ```bash
   "${NB_OLD_DC[@]}" run --rm --no-deps --entrypoint python "$NB_SERVICE" manage.py safeguard_restored_hardcover_sync --force
   ```

   The v1.1.4 source includes this safeguard. It quarantines ambiguous unfinished
   Hardcover writes and invalidates restored OAuth refresh authorization. It does not
   disable Discord or SMTP. Restored credentials/preferences may re-enable delivery;
   review them independently. Do not clear quarantine/claims with bulk SQL.
6. Confirm old-compatible migration state, database integrity, business records/scores,
   media and ownership. Start only the old service with holds; verify health and one
   supervisor, then restore only explicitly approved external behavior/access.
7. Reconcile external reality deliberately: old backups lack later Team delivery claims
   and cannot restore deleted Discord messages or undo Hardcover writes. Retain the
   upgraded snapshot and delivery evidence; do not blindly replay or clean up messages.

Rollback restores local state to the backup time, not to the failure instant. If later
writes must be retained, stop and agree a separate reviewed recovery plan. Do not use
reverse migrations, generic scoring recalculation or Recovery list rebuild as a shortcut.
