# Northbound v1.1.8 local SQLite contention correction

Status: local implementation and targeted validation only, on `codex/v1.1.8`.
Base: published v1.1.7 commit `a80865d7621c9274c6bb1f0345727554246960a0`.
Changes are uncommitted. No push, PR, GitHub Actions trigger, workflow change,
release/tag/image modification, Dev deployment or Production deployment occurred.
`VERSION` is `1.1.8-dev`; release preparation and CI/CD architecture review remain
separate, subsequent work.

## Investigation baseline

The retained v1.1.7 investigation reproduced `SQLITE_LOCKED_SHAREDCACHE` at
`BEGIN IMMEDIATE` in 4/12 shared-memory trials. Ordinary file-backed concurrency
passed 12/12; an external writer held longer than the configured 20-second timeout
produced an uncaught `SQLITE_BUSY`. Unique result links and the acknowledgement/audit
transaction prevented duplicate or orphan records in those trials, but the error
could propagate as HTTP 500.

The source investigation and evidence remain untouched at
`/private/tmp/northbound-v117-lock-investigation/`. This correction addresses the
acknowledgement actions only; it is not a general database retry framework.

## Retry limits and transaction behavior

- One monotonic **2.0-second contention deadline per service invocation**, shared
  across the entire submitted selection and every retry.
- At most **8 attempts**. Backoff is 20, 40, 60, 80, then at most 100 milliseconds,
  capped by the remaining deadline. Sleeps occur outside the rolled-back transaction.
- Each SQLite wait is capped at **250 milliseconds or the remaining budget**,
  whichever is smaller. The cap is refreshed before every statement and explicitly
  before driver-level COMMIT. This prevents repeated 20-second waits and prevents
  COMMIT from silently receiving a new full allowance.
- The connection's original `PRAGMA busy_timeout` is restored on success, denial
  and errors. Global SQLite settings remain timeout=20 and transaction_mode=IMMEDIATE.
- Retry classification requires a genuine sqlite3 OperationalError cause, SQLite
  backend, and primary result code SQLITE_BUSY or SQLITE_LOCKED (including their
  extended codes). Missing codes, unrelated SQLite errors and other database
  backends are not silently converted to contention.
- Every attempt uses a durable transaction and re-reads the active account,
  challenge, staffing and result scope. Permission changes during backoff take
  effect before another write attempt. Unauthorized selections remain rejected.
- The submitted bulk selection now commits or rolls back **as a whole**, replacing
  the previous per-result commits. This intentional change makes exhaustion and
  audit failures unambiguous: no earlier item from that request remains committed.
- Acknowledgement get-or-create retains the database-unique result link. An audit
  record is created only for a newly created acknowledgement, in the same transaction.
  Deterministic result ordering supports overlapping requests. Repeats retain the
  original actor and timestamp.
- The service returns a successful count only after transaction exit. The POST views
  explicitly opt out of ATOMIC_REQUESTS wrapping so the service owns its commit.
  An explicit production caller transaction is rejected rather than returning a
  count for uncommitted changes; retries are never attempted inside an outer caller
  transaction. Django TestCase's test-isolation transaction remains supported.

## User-facing result

Persistent acknowledgement contention returns HTTP **503**, `Retry-After: 1` and
`Cache-Control: no-store`. The page says:

> The database is busy. This request did not acknowledge any checkpoints.

It links back to Needs Attention and asks the moderator to try again shortly.
It notes that changes by other moderators may still be visible. There is no success
message or automatic repost. The standalone error template deliberately avoids
request/context processors so it does not query the locked database while rendering.

Individual and bulk POSTs enter the bounded service without preliminary challenge
queries in the view. GET confirmation, CSRF protection, authentication, challenge
scope and existing role capabilities remain intact. Reading progress, scoring,
reward eligibility, checkpoint outcomes and Discord behavior are unchanged.
No models, schema or database migrations changed.

## Targeted validation

The original `ConcurrentCheckpointAcknowledgementTests` and its assertions are
unchanged byte-for-byte from v1.1.7.

Final selection: `core.test_checkpoint_contention` and
`core.test_checkpoint_acknowledgements`, run with both:

1. Default Django shared-cache in-memory SQLite.
2. A private file-backed SQLite test database retaining the real settings:
   timeout=20, transaction_mode=IMMEDIATE, normal DELETE journaling.

Both final runs passed **33/33 tests**, with no failures or skips: 10.120 seconds
for shared memory and 13.497 seconds for the private file database.

The original concurrency test additionally passed a bounded **12/12 repetitions
per mode** during implementation. Every repetition left one acknowledgement, one
audit record and unchanged hashes for all other core domain rows.

Coverage includes real brief writer contention, real exhausted-lock individual and
bulk HTTP 503 responses, restoration of the connection timeout, attempt/deadline
bounds, remaining budget at COMMIT, unrelated error propagation, audit and COMMIT
failure rollback, whole-bulk rollback on both retryable and unrelated errors,
repeated/overlapping bulk selections, unchanged actor/timestamps, account/Host/team/
challenge authorization revocation during retries, ATOMIC_REQUESTS protection and
explicit caller-transaction rejection. Existing tests also verify counts, shared
visibility, original checkpoint identity, domain/statistics preservation, reward
eligibility and unchanged Discord review counts.

The exhausted-lock HTTP tests assert completion within 2.75 seconds, allowing
ordinary scheduling/rendering overhead around the 2-second contention budget.
The file-backed tests start with a 20-second connection timeout and verify its
restoration, so passing results do not rely on globally reducing that setting.

Small validation logs and the local file/repetition settings are retained at
`/private/tmp/northbound-v118-contention/` for the pending approval and review.
The disposable virtual environment, intermediate failed/debug runs and synthetic
databases were removed. Original investigation evidence was retained unchanged.

No full local regression suite, unrelated navigation tests or remote CI were run.
Django system checks and whitespace checks passed. CI workflows, global database
settings, models and the original concurrency test remain unchanged.

## Limitations and follow-up

The deadline bounds acknowledgement lock waiting/backoff, not arbitrary CPU, disk
I/O or all middleware time. Under sustained load, a legitimate request may receive
503 and require a manual retry. Increasing global timeouts or masking unrelated
OperationalErrors is not part of this change.

Existing authentication/account-provisioning middleware can access or create data
before this view runs and retains its existing database-error behavior. HTTP
contention fixtures establish the normal moderator profile before taking the test
lock. This correction intentionally does not change unrelated middleware or
promise site-wide lock resilience.

Local validation uses Python 3.13.2, Django 5.2.17 and SQLite 3.53.3; the investigation
observed SQLite 3.46.1 in Production. These are local tests using matching connection
options, not a Production load test. Later release validation and the separately
planned CI/CD review remain pending authorization. The published v1.1.7 tag and
versioned image must remain unchanged.

## Changed files

- `VERSION`
- `core/checkpoint_acknowledgements.py`
- `core/checkpoint_acknowledgement_views.py`
- `core/test_checkpoint_contention.py`
- `templates/core/checkpoint_acknowledge_busy.html`
- `docs/V1_1_8_SQLITE_CONTENTION.md`
