# Northbound v1.1.5 Development Tracker

Updated: 2026-12-03 (America/New_York).

## Authority and current checkpoint

**G1 policy update — December 1, 2026:** The approved philosophy is **Trust the
user. Empower the staff. Protect the data. Keep it simple.** The canonical
[Product policies](PRODUCT_POLICIES.md) record all seven approved policies and the
application-wide standards. They supersede conflicting earlier policy entries in
this tracker, including mandatory routine reasons, blanket historical correction
locks and blanket frozen-award/reference restrictions. Earlier sections remain
implementation/history evidence, not the current product-policy authority.

G1, G2, G3A, G3B, G5A and G4A are Complete / Local Only; applicable user
acceptance received. Phase D acceptance received. G4B provisionally accepted; remaining manual interface validation deferred to Phase E.
G5B-1 is Complete / Local Only; user acceptance received based on focused automated validation.
G5B-2 is Complete / Local Only; user acceptance received based on focused automated validation.
G6A is Complete / Local Only; implementation and backed-up Dev migration verified; user acceptance received based on focused automated validation. G6B is Complete / Local Only; user acceptance received based on focused automated validation. G6C is Complete / Local Only; user acceptance received. H1 accepted; H2 accepted based on focused automated validation. H3A Complete / Local Only; user acceptance received based on focused automated validation. H4A/H4B accepted following manual desktop review; mobile/integrated validation deferred to Phase E. H4C-1 accepted based on focused automated validation; H4C-2 accepted following manual interface/workbook review; populated historical-statistics manual validation deferred to Phase E. H3B-1A accepted; H3B-1B renderer runtime Complete / Local Only; user acceptance received following manual review of both updated comparison graphics. No further font/rendering refinements requested. H3B-2A authorized ranking/render integration is Complete / Local Only; publication policy approved. H3B-2A accepted based on focused automated validation. H3B-2B accepted based on focused automated validation; H3B-2C accepted based on focused automated validation; all planned H3 implementation accepted. Final H3 Discord acceptance received from the owner; original Dev safeguards restored and all temporary acceptance mechanisms/fixtures removed. E1 accepted by owner; E2 accepted; E3 accepted after the two authorized corrections passed focused validation. E4 is Complete / Local Only; owner acceptance received December 3, 2026: the separately authorized full Django run against corrected source completed a clean 2,833-test run (2,831 passed, 2 existing SQLite feature skips; zero failures/errors). Existing upgrade, packaging, JavaScript, browser and Dev synchronization evidence is retained. Phase F release preparation is Complete / Local Only; owner acceptance received. GitHub publication is authorized and In Progress after the approved two-license whitespace exemption; production remains excluded. A–D implementation is preserved.
Phase F local preparation is authorized; commit/push, tag, release/image/Wiki publication and production deployment are not performed.


This is the authoritative v1.1.5 development record. The user's approved development plan governs scope.
Phase A2 and Phases B/C accepted Complete / Local Only. Phase D1 is Complete / Local Only. Phase D2 is Complete / Local Only. D3 is Complete / Local Only. D4 is Complete / Local Only; Phase D user acceptance received. E1 and E2 accepted; E3 acceptance recorded after its two fixes passed. E4 authorized and executed, with release blockers recorded below.
B/C technical evidence retained and user acceptance received. D4 local refinements complete; Phase F preparation authorized, with publication/deployment separately gated.

| Work | Status | Evidence / next gate |
| --- | --- | --- |
| A2 local repository preservation and isolated release baseline | Complete / Local Only | Verified archive, clean release worktree and 43 passing focused tests |
| A2 remote Dev source, database and integration verification | Complete / Local Only | SSH restored; source hashes, mount paths, migration records and delivery gates verified |
| A2 overall | Complete / Local Only | Approved Dev reconciliation and all baseline/isolation checks passed; no production deployment |
| B Unified Book Audit | Complete / Local Only | User acceptance received; 241-test compatibility run and final 70-test affected run passed; browser and Dev sync verified |
| C Staff Edit Book | Complete / Local Only | User acceptance received; Coordinated B/C authorized; internal checkpoints below |
| D TBR Management | Complete / Local Only | User acceptance received; Phase E still requires separate authorization |
| G1 Approved policies and documentation | Complete / Local Only | Canonical Product policies and revised roadmap recorded; no functionality changed |
| G2 Bounded correction friction pass | Complete / Local Only | User acceptance received; 27 focused cases passing; Dev sync and isolation verified |
| G3A Approved-book Reader descriptive edits | Complete / Local Only | User acceptance received; 24 focused cases passing; Dev health/isolation verified |
| G3B Reader correction requests | Complete / Local Only | 44 Django and 3 JavaScript focused cases passed; migration 0091 applied to backed-up Dev; user acceptance received |
| G5A Completion-award reconciliation foundation | Complete / Local Only | User acceptance received based on 20 focused automated cases; Dev source, database and isolation verified |
| G4A Referenced/completed TBR entry management | Complete / Local Only | 19 focused tests passed; backed-up migration 0092 and Dev health/isolation verified; user acceptance received |
| G4B Staff Book and qualification usability | Complete / Local Only | Provisionally accepted; manual interface validation deferred to Phase E; 18 focused cases passed |
| G5B-1 Historical correction authority | Complete / Local Only | User acceptance received based on 24 focused automated cases and verified Dev safeguards |
| G5B-2 Exceptional Recovery usability | Complete / Local Only | User acceptance received based on 14 focused automated cases and verified Dev safeguards |
| G6A Configurable Bingo/TBR exclusivity | Complete / Local Only | 30 focused cases passed; backed-up additive migration 0093 and Dev safeguards verified; user acceptance received |
| G6B Configurable photo evidence | Complete / Local Only | 30 focused cases passed; backed-up migration 0094 and Dev isolation verified; user acceptance received |
| G6C Remaining configuration/usability | Complete / Local Only | 16 focused cases passed; Dev source, health and isolation verified; user acceptance received |
| H1 Game visibility | Complete / Local Only | 17 focused cases passed; backed-up migration 0095, source/health/isolation verified; user acceptance received |
| H2 Direct Team Game awards | Complete / Local Only | 42 focused Django and 7 JavaScript cases passed; backed-up migration 0096 and Dev isolation verified; user acceptance received |
| H3A Team Discord configuration/permissions | Complete / Local Only | 32 focused cases passing; backed-up migration 0097, 844 Dev hashes and isolation verified; user acceptance received; no automated/graphic delivery |
| H3B-1 Server Reader Rumble rendering investigation | Complete / Local Only | Targeted read-only findings below; recommend shared Canvas module with @napi-rs/canvas; no implementation authorized |
| H3B-1A Bounded server Canvas prototype | Complete / Local Only | User acceptance after manual Top 5/Top 25 comparison review |
| H3B-1B Permanent single-container renderer runtime | Complete / Local Only | User acceptance following manual review of both updated comparison graphics; existing validation retained; no further rendering refinements |
| H3B-2A Ranking data / renderer integration | Complete / Local Only | Publication policy approved; 11 distinct focused cases pass; 3 runtime files synced, 855 hashes and Dev isolation verified; user acceptance based on focused automated validation |
| H3B-2B Team PNG scheduled/manual delivery | Complete / Local Only | 22 distinct focused cases pass; 5 runtime files synced, 856 hashes, health/database/isolation verified; user acceptance based on focused automated validation |
| H3B-2C Text fallback and previous-message cleanup | Complete / Local Only | 31 distinct focused cases pass; backed-up 0098, 8 runtime files, 858 hashes and Dev isolation verified; user acceptance based on focused automated validation |
| H3 controlled Discord acceptance | Complete / Local Only | Owner confirmed all live manual scenarios passed; Dev restored, temporary mechanisms/fixtures removed, health/database/isolation verified |
| H4A/H4B Participants interface and bulk assignments | Complete / Local Only | User acceptance following manual desktop review; remaining mobile/integrated validation deferred to Phase E |
| H4C-1 Cumulative historical statistics | Complete / Local Only | User acceptance received based on focused automated validation |
| H4C-2 Participants Excel export | Complete / Local Only | User accepted interface/workbook review; November Dev export had all 48 participants/required columns; populated historical statistics manual verification deferred to Phase E |
| E1 Focused integrated validation | Complete / Local Only | 19 distinct cross-feature cases passed; populated historical HTTP workbook verified; no confirmed application defects; user acceptance received |
| E2 Reader browser validation and authorized corrections | Complete / Local Only | User acceptance received |
| E3 Staff/configuration/mobile validation | Complete / Local Only | Both authorized fixes passed focused validation; conditional user acceptance recorded; synchronized to Dev |
| E4 Upgrade, image and full regression validation | Complete / Local Only | Corrected-source full Django run: 2,833 tests, 2,831 passed, 2 existing SQLite skips, zero failures/errors; existing 38/38 JS and upgrade/packaging/browser/Dev evidence retained; owner acceptance received |
| F Release preparation | Complete / Local Only | Owner acceptance received; prepared release package approved for publication |
| Release publication / branch push / image publication | In Progress | Approved exact two-license exemption; hashes verified and all other paths pass normal whitespace gate; CI-gated publication resumed |
| Production deployment | Not Started | Separately authorized operation |

Status vocabulary: Not Started; In Progress; Blocked; Awaiting Approval; Complete / Local Only; Released; Deployed.
Local implementation or validation never establishes Released or Deployed.

## Objectives

- One comprehensive book audit: regular book, Theme, Immersive, Bingo and Scavenger book qualifications.
- One coherent staff editor; preserve independent decisions and explicit earned-credit corrections.
- Straightforward Reader, staff and Platform Administrator individual TBR management.
- Preserve permissions, Approved Pages, unrelated qualifications, historical provenance and frozen completion awards.
- Keep Scavenger photos separate and production isolated.

## Verified repository baseline

- Original checkout: /Users/taylor/Documents/Codex/Reading Log.
- Original branch: codex/v1.1.2a-supervised-runtime.
- Original HEAD: b93e140c849b8f7457cd914284ed68ff839966d6.
- Release annotated tag v1.1.4 resolves to f8ac2a6993cb802ff282ca50f3129838b82588d1.
- Original HEAD is 20 commits behind release, zero ahead (prior investigation; refs reconfirmed A2).
- New development branch: codex/v1.1.5.
- New worktree: /Users/taylor/Documents/Codex/Reading Log Roadmap/northbound-v1.1.5.
- New worktree HEAD: f8ac2a6993cb802ff282ca50f3129838b82588d1.
- Before tracker creation: clean status and git diff --exit-code f8ac2a6 passed.
- Existing account-identity/v1.1.4 worktree was inspected read-only and is clean; it was not repurposed.
- At A2 completion no v1.1.5 implementation existed. Phase B changes are recorded below; no model/migration changes.
- No commits, pushes, releases, image builds or production deployments. Authorized Dev synchronization is recorded below.

## Preservation and recovery

Private directory:
 /Users/taylor/Documents/Codex/Reading Log Roadmap/v1.1.5-preservation-20261201T032346Z

The directory is mode 0700; preservation files are mode 0600.
existing-work.tar contains all 24 modified or non-ignored untracked files from the original checkout.
manifest.json records path, size and SHA-256. Every archived member was verified against its manifest.
tracked.patch is a binary-capable tracked diff; status.txt and baseline.txt preserve the original Git context.
The original checkout remains in place, with its changes unstaged and untouched.
No sensitive recovery artifacts, databases, credentials or environment files were committed.
Ignored artifacts remain in their original locations; the archive is not a whole-workstation or database backup.
Restore only into a private recovery directory and compare the manifest before deliberately restoring named files.
Do not extract over an active checkout or reset the original branch automatically.

Modified tracked inventory (19 files):
- ADMIN_GUIDE.md
- FIRST_CHALLENGE_WALKTHROUGH.md
- READER_GUIDE.md
- README.md
- docs/BACKUP_RESTORE.md
- docs/DISCORD_EVENTS.md
- docs/DISCORD_NOTIFICATIONS.md
- docs/EMAIL_CONFIGURATION.md
- docs/GROUP_OWNER_GUIDE.md
- docs/HARDCOVER.md
- docs/HOST_GUIDE.md
- docs/PROJECT_OVERVIEW.md
- docs/READER_GUIDE.md
- docs/RELEASE_NOTES.md
- docs/REMOTE_DEVELOPMENT.md
- docs/ROLES_AND_LIFECYCLE.md
- docs/SELF_HOSTING.md
- docs/V1_1_1_DEPLOYMENT_PLAN.md
- docs/V1_1_1_PHASE_B_VALIDATION.md

Non-ignored untracked inventory (5 files):
- docs/V1_1_1_PHASE_C_VALIDATION.md
- docs/V1_1_1_PRODUCTION_DEPLOYMENT.md
- scripts/SUBMISSION_72_RECOVERY.md
- scripts/recover_submission_72.py
- scripts/rehearse_submission_72.py

## Development environment and isolation

Local validation:
- Existing interpreter reused read-only: /Users/taylor/Documents/Codex/Reading Log/.venv/bin/python.
- Python 3.13.2; Django 5.2.17; pip check: no broken requirements.
- No dependency installation or updates.
- Clean child environment; no inherited DATABASE_URL, PostgreSQL configuration, integration tokens or production secrets.
- Temporary settings import the v1.1.4 worktree settings and override database/media/email/integration gates.
- SQLite base: /private/tmp/northbound-v115-a2/baseline.sqlite3 (disposable, not application data).
- Explicit SQLite test database: /private/tmp/northbound-v115-a2/test.sqlite3, created/destroyed by Django.
- Media: /private/tmp/northbound-v115-a2/media.
- Email: locmem backend.
- Hardcover writeback, Discord notifications, development delivery, scheduler and events disabled.
- Python socket connect/connect_ex/create_connection blocked through temporary sitecustomize.py.
- Guard denial was exercised successfully; focused tests passed with guard active.
- No workers, scheduler or development server launched; no external events delivered.
- Validation scripts, settings and logs reside outside the repository; durable copies are retained in the private preservation directory.
- No production data copied for testing; original local db.sqlite3 not used.

Remote Dev — A2 baseline, before the Phase B working-file sync documented below:
- Container/project/service: northbound-dev / northbound-dev / web; SSH uses the existing unlocked key.
- Same image northbound:v1.1.4-dev-118a950, ID sha256:c23c9faa248f4b0be5254247bf133e67ad30b08eee9ae60bba6332fb81bd1886.
- Image revision label remains 118a950f3b37af10c819222a1636c6011c21e075 (immutable older image metadata).
- Effective NORTHBOUND_VERSION=v1.1.4-dev-f8ac2a6 accurately identifies synchronized Dev source.
- Effective 808 mounted files and six image-owned runtime files match f8ac2a6993cb802ff282ca50f3129838b82588d1 exactly; no extra source files.
- Image-owned Dockerfile.dev also matches release; it is a build input rather than executed runtime code.
- Image-owned manage.py, requirements.txt and deploy files are release-identical; pinned installed dependency versions match.
- 180 runtime application static files match inherited collected output; 41 gzip variants also match. Seventeen *.test.js assets intentionally excluded by .dockerignore are not required collected runtime assets.
- No image rebuild/replacement required; no full filesystem/dependency equivalence beyond inspected source and pinned packages is claimed.
- Four read-only mounts remain /srv/docker/northbound-dev/source/{core,reading_challenge,static,templates} to /app counterparts.
- Writable data remains /srv/appdata/northbound-dev:/data; complete mount tuples match pre-reconciliation state.
- Source has no .git; initial 814 inspected files all matched 118a950. No remote unfinished changes found in inspected roots.
- Changed exactly 19 mounted files (17 test files, context_processors.py and review_queue.html); retained existing ownership and modes.
- SQLite remains /data/northbound.sqlite3, media /data/media. Dev host paths resolve to themselves, database has no symlink/additional hardlink, no symlinks found under Dev data.
- All 90 release core migration names recorded through 0090; no schema/data migration run.
- Compared all 73 tables with consistent backup: only core_platformemailsettings changed, solely enabled/password_resets_enabled true to false.
- All SMTP host/sender/username/encrypted credentials and other configuration columns retained unchanged.
- Discord saved global override remains false, Group webhook configuration unchanged.
- Environment: Discord notification/allow-development/events/scheduler flags all explicit 0.
- Hardcover writeback, Challenge scheduler and backup scheduler remain explicit 0.
- Development banner and live-source remain on, DEBUG off, separate Dev cookies retained.
- No delivery workers; supervisor and Gunicorn master/two workers only.
- Active private Compose config: /srv/docker/northbound-dev/a2-v115-preservation-20261201T034009Z/deployment-a2.json.
- Recreated only web using project northbound-dev, --no-deps --pull never; same image and mounts verified.
- Dev network is not egress-isolated; supported application gates prevent real email/Discord delivery under current configuration.
- Email flags are mutable by an authorized administrator; future intentional re-enablement would remove email isolation. Do not enable during development validation.
- Discord remains blocked even if GUI override is enabled: environment development-delivery safeguard independently denies transport.
- No production paths/services were inspected; evidence establishes Dev path/mount isolation, not historical provenance of existing Dev data.

Production:
- User reports v1.1.4 on deepnorth; previous investigation verified version/revision and migrations through 0090.
- Production was not accessed in A2 and no production mutations were performed.
- No production restart, configuration, container, image, data, credentials or service changes authorized.

## Approved product policies

1. Independent book/Theme/Immersive/Bingo/Scavenger decisions, rejection reasons and scoring states.
2. Every secondary qualification supports explicit unchanged; book approval does not imply secondary approval.
3. Earned-credit corrections remain explicit, previewed and separately confirmed.
4. Queue origin returns to Queue; Book Management origin returns to book context, using validated existing navigation.
5. Preserve route compatibility and Immersive-only oversight, including existing historical review paths.
6. Scoped authorized staff may create and approve missed Immersive qualification in one operation during Active/Finalizing.
7. Record actual staff actor and reason; never impersonate Reader; preserve self-review policy, book approval and uniqueness.
8. Newly missed Immersive uses current owning-Challenge percentage; existing captured rates stay immutable.
9. Before C2 inspect reliable historical configuration evidence; report conflicts before any alternative policy.
10. Reader TBR edits remain possible for eligible registered Readers until actual configured Challenge start.
11. Registration confirmation/closure do not lock TBR or require reopening/reconfirmation.
12. Hard server boundary: configured starts_at, even with delayed activation; early Active also locks.
13. Reuse existing authoritative timezone/lifecycle mechanisms. No Active/Finalizing/Completed/Archived unlocking.
14. Staff individual Add/Edit/Replace/Remove, existing role and scope boundaries, actionable dependency blockers.
15. Stable positions and IDs; support gaps and evaluate available-slot placement; preserve unrelated entries.
16. History-bearing replacement requiring supersession or consequential schema changes needs separate approval.
17. TBR/BOTM atomic reassignment approved with signed impact preview, explicit confirmation, stale-state rechecks and rollback.
18. No taking another Reader's credit, conflicting relationships, frozen-award bypass or permission expansion.
19. Frozen TBR/BOTM/Bingo/Scavenger completion protections remain.
20. C1 must first reproduce unrelated pending-Theme approval, then fix isolation while preserving explicit correction/reconciliation.
21. Present existing Theme/Bingo/Scavenger correction capabilities coherently; no new powers without approval.

## Reported problems and investigation findings

Community reports:
- Separate Immersive approval navigation; incorrect post-review destination.
- Missing staff-on-behalf Immersive correction.
- Complicated or unsuccessful TBR qualification changes.
- Routine removal/replacement requiring Platform Recovery.

Confirmed released-code findings:
- Queue already groups Immersive under parent book; review action remains separate.
- Released Immersive success adapter returns staff to Qualifications, not Queue.
- Direct Challenge redirect from that success branch was not established.
- request_immersive permits submitting Reader only; staff creation is missing.
- TBR/BOTM candidate, Reader-request, assignment/reversal/restoration services already exist.
- Confirmed Reader TBR locks are intentional legacy behavior, now superseded by approved pre-start editing policy.
- Staff list service protects match/award/Reader-selection history; list form renumbers entries.
- Existing list form title/author editing redirects users to separate Edit Book validation.
- Locked rebuild deletes/reconstructs entries, matches, TBR provenance and completion awards.
- correct_submission processes retained Themes and can approve a pending eligible Theme on an approved book.
- Bingo/TBR mutual exclusion remains an existing rule; Scavenger may combine with TBR.

Unconfirmed / remaining:
- Recovery #7, TBR #59 resembles reported incident: nine to eight entries, position 7 omitted, zero qualifying matches before/after, no qualifying completion afterward.
- Exact incident identity, original attempted route/error and dependency state are unconfirmed.
- Positional renumbering is a possible failure mechanism, not established incident root cause.
- Incident reproduction does not block approved overhaul.
- Authentication resolved; released source and supported delivery isolation reconciled and verified. Older image label is documented; no current A2 blocker.
- Phase B authenticated desktop/mobile acceptance is recorded below; no Phase C/D acceptance claimed.

Historical evidence:
- configure_immersive records immersive.configured AuditEvents containing before/after enabled and percent.
- Such events can establish specific recorded changes, but do not prove a complete historical timeline (creation/import/direct updates may lack events).
- Existing request captured_percent is immutable request-specific evidence.
- No per-Challenge historical conflict was established; no rates were backfilled/recalculated.
- C2 must inspect available reliable evidence before implementation; approved current-rate policy remains.

## Implementation phases and acceptance

### A2 — Baseline (Complete / Local Only)
Scope: preserve work; isolated release worktree; reconcile effective Dev; prove database/integration isolation; focused baseline.
Acceptance: archive verified, release source exact, remote drift understood/resolved, tests/checks pass, tracker complete.
Changed repository files: this tracker only.
All local and Dev reconciliation validation passed. No Phase B implementation. See approved reconciliation evidence below.
Approval: stop after complete A2 and request Phase B authorization.

### B — Unified Book Audit (Complete / Local Only)
Components: views.py; submission_review_matching.py; immersive.py/immersive_ui.py; submission_workspace.py; review_attention.py; navigation_context; queue/review/templates/JS.
Reuse transactional review services and independent states; extend stale-state evidence for Immersive.
Preserve Immersive-only oversight and historical paths, photos, route compatibility and origin-aware navigation.
Acceptance: all five book domains from one screen; unchanged secondary decisions; approved books with pending claims reviewable; atomic invalid/stale failure; aligned task counts; scoped self-review; usable desktop/mobile.
Validation: focused review, Immersive, prompts, permissions, rejection notices, navigation and transactional tests.
Risk: different lifecycle/authority per domain and nested operation event duplication.
Approval: update tracker with evidence and stop.

### C — Staff Edit Book (Awaiting Approval; implementation Not Started)
C1: reproduce pending Theme/attribution defect before fix; prove explicit Theme corrections still work.
C2: historical evidence review, staff Immersive create/approve with truthful actor/reason, captured rate and duplication protection; protected revocation.
C3: previewed atomic TBR/BOTM reassignment, reverse/restore and precise blockers.
C4: coherent existing correction controls without expanded authority.
Components: submission_corrections.py; correction forms/views; administrative_matching.py; immersive services; editor/qualification templates.
Acceptance: domain isolation, approved-book preservation, stale/conflict rollback, no frozen-award changes, no preview delivery/persistent mutations, coherent desktop/mobile.
Validation: corrections, rewards/completions, actor/scope/lifecycle, notices, outbox/Discord rollback, reassignment concurrency.
Risk: speculative preview writes; old service rejects enclosing transaction; frozen completion evidence.
Approval: stop after validated C.

### D — TBR Management (Not Started; depends on C approval)
D1: separate registration confirmation from pre-start TBR editability; server-side starts_at and early Active lock.
D2: individual operations, stable IDs/positions, gaps/available slots, size and ownership checks.
D3: staff/Platform ordinary controls and protected dependency-aware corrections; exceptional Recovery separate.
D4: accurate lock/registration labels, blocking reasons, mobile/desktop.
Components: personal_tbr.py; forms/views/permissions; registration and staff TBR templates/JS; scheduling/lifecycle helpers.
Acceptance/validation: registration open/confirmed/closed; before/exact/after start with delayed activation; early Active; Active/Finalizing/Completed/Archived; stale forms crossing lock; confirmed upcoming/empty lists; gaps; pending intent; approved/scored/award references; concurrency; stable unrelated records.
Risk: confirmed_at currently participates in matching/completion; do not clear it merely to allow edits.
Migration decision: no supersession model or consequential schema change without separate approval.
Approval: stop after validated D.

### E — Integration (Not Started; depends on D approval)
Synthetic isolated fixtures; all affected roles and domain boundaries; queue/attention counts; rejection notices; reassignment; TBR lifecycle; frozen credit; void/restoration; team attribution; Chronicle/Wrapped; event deduplication and rollback.
Authenticated browser checks at desktop and 375/440px; record actual outcomes and evidence paths.
Run system/migration-drift/whitespace checks and focused suites. Propose broader release testing only if justified.
Approval: stop after validated E.

### F — Release preparation (Not Started; separate authorization)
Review final scope, docs, upgrade/migration notes and professional emoji-free release notes; capitalize Approved Pages.
Identify backup/rollback precautions. Publication, push, images and deployment remain separately gated.

## Migration and compatibility decisions

- A2: no schema/data migration, application database migration or historical recalculation.
- B: existing independent models expected sufficient; confirm during implementation.
- C2: truthful staff origin may require a field; assess first, obtain approval for consequential design.
- D: retain confirmed_at meaning for matching/history while changing edit permission; investigate dependencies before implementation.
- Preserve legacy POST endpoints, signed navigation, initial vs earned correction boundaries and position-gap lists.
- No historical rate/approval/notification backfill.

## Focused validation results — A2

All checks use the new release worktree, existing interpreter and isolated temporary settings.
- Django check: PASS, no issues.
- makemigrations --check --dry-run: PASS, no changes detected.
- Focused Django baseline: PASS, 43 tests, 16.081s:
  core.test_unified_submission_review
  core.test_approved_prompt_review_ui
  core.test_host_review_access
  core.test_immersive_ui
  core.test_tbr_targeted_fixes
- Test SQLite created/destroyed; migrations exercised in test setup, not remote Dev.
- pip check: PASS, no broken requirements (nonblocking pip-cache permissions warning).
- git diff --check before tracker: PASS.
- Release source diff before tracker: PASS, no changes.
- Outbound connection denial: PASS, deliberate RuntimeError before connection.
- Warning: missing collected staticfiles directory. Expected source-worktree condition; no build/collectstatic performed.
- No full test suite run; passing baseline does not validate new approved behaviors.
- Logs/scripts: /private/tmp/northbound-v115-a2, with durable private copies under preservation directory.
- Desktop/mobile: Not Started. No acceptance claimed.

## Remote verification evidence and reconciliation checkpoint

Verification completed after local key unlock, November 30, 2026 America/New_York.
No system checks/tests were repeated: source/application changes were not made and previous local results remain applicable.
No authenticated browser mutation, delivery probe or external API request was performed.
Remote source manifest and safe runtime summary retained privately in a2-validation/remote-verification.txt and remote-summary.json.
Original 24 preserved file hashes and original Git status reverified unchanged after remote inspection.

Remote source differences from released v1.1.4:
- core/context_processors.py
- core/test_botm_rewards.py
- core/test_challenge_participant_detail.py
- core/test_delegated_submission_permissions.py
- core/test_discord_events.py
- core/test_discord_global_policy.py
- core/test_reader_rumble.py
- core/test_recap_branding_layout.py
- core/test_review_queue_cards.py
- core/test_scavenger_photo_concurrency.py
- core/test_scavenger_photo_foundation.py
- core/test_scoped_review_authority.py
- core/test_submission_management.py
- core/test_team_planning_foundation.py
- core/test_ui2_navigation.py
- core/test_wrapped_branding.py
- core/tests.py
- core/tests_theme_percentage.py
- templates/core/review_queue.html

Original reconciliation requirements (subsequently approved and completed; see below):
1. Preserve the current Dev source snapshot and active Dev configuration before any source/environment change.
2. Align only the four Dev source mounts to released f8ac2a6 (then later approved v1.1.5), preserving unknown/extra work if encountered at change time.
3. Keep current disabled delivery workers, Hardcover writeback and existing Discord global block.
4. Disable configured Dev SMTP/password-reset delivery or establish a verified isolated sink/egress boundary; preserve existing credentials/configuration for recovery without printing them.
5. Harden Discord environment so removing a saved override cannot unexpectedly enable real development delivery.
6. If a Dev-only restart/config override is required, record exact files and rollback, avoid production, then verify effective process gates and source hashes.
7. Keep local synthetic fixtures/network-blocked tests until remote delivery safety is accepted.

Initial verification made no changes. Subsequent user authorization explicitly approved Dev-only email disabling and reconciliation; credentials were preserved.
No production data was accessed; no incident re-investigation was attempted in this resume.

## Approved Dev reconciliation — completed November 30, 2026 America/New_York

### Backups and restoration readiness

Remote private preservation directory:
 /srv/docker/northbound-dev/a2-v115-preservation-20261201T034009Z

Directory mode 0700; sensitive preservation/config files mode 0600.
- source.tar: complete prior source snapshot; 808 non-cache source file hashes verified against source-manifest.json.
- container-inspect.json: prior image, mounts, runtime environment and relevant settings (sensitive).
- compose-original-0.json: exact prior active Compose file.
- compose-effective.json: prior fully resolved Compose settings (sensitive).
- environment.env: existing Dev root environment configuration (sensitive).
- database.sqlite3: consistent SQLite Connection.backup from mode=ro source; integrity_check=ok; foreign_key_check empty.
- database-logical.json: per-table backup row counts/hashes.
- checksums.json: preservation artifact SHA-256; all rechecked after reconciliation.
- RESTORE.md: Dev-only restoration steps, optional database rollback precautions, original image/config usage and credential protection.
- candidate/baseline-manifest.json: release-verified staged source; only four tracked source directories transferred.
- synchronization.json: exact 19 changed files, verified count and baseline.
- post-reconciliation.json: health, migration, database-preservation and startup summary.
- deployment-a2.json is now ACTIVE Dev configuration, not merely disposable backup material; retain it.
No backup/config/database artifact is committed or staged in Git.

Restoration readiness: archive contents and checksums validated; SQLite backup integrity/foreign keys validated.
No destructive restore rehearsal was performed against Dev. Do not claim an exercised full rollback.
Runtime rollback can use preserved source + compose-effective.json with the same retained image; it would restore old outbound risks.
Database rollback requires stopping only Dev web, preserving then-current DB/WAL/SHM, restoring matched backup without stale WAL/SHM and preserving UID/GID/mode. Requires separate authorization if later needed.
No media changes were made; /data/media remains in place.

### Configuration and restart

- Supported PlatformEmailSettings enabled and password_resets_enabled set false in a transaction; all other fields retained.
- Existing environment gates set Discord notifications, allow-development, events and scheduler to 0.
- Existing Hardcover/Challenge/backup worker gates kept at 0.
- Saved global Discord false retained; no webhook/SMTP credential printed/decrypted/replaced.
- NORTHBOUND_VERSION changed to v1.1.4-dev-f8ac2a6; image tag/revision remains pre-merge and is documented.
- Compose JSON validated before stop and recreation; only service web and exact northbound-dev target.
- Stopped Dev web before syncing source; verified no drift from preserved snapshot before edits.
- Recreated Dev web with --no-deps --pull never, without pulling/building/replacing image.
- Supervise command bypasses deploy/start.sh; no startup restore/migrate operation was invoked.
- No additional workers or services enabled.

### Post-reconciliation validation

- 808 mounted release file hashes: PASS.
- Six image-owned runtime files and Dockerfile.dev release hashes: PASS.
- Installed pinned packages: Django 5.2.17, cryptography 45.0.6, dj-database-url 3.1.2, gunicorn 23.0.0, psycopg 3.2.10, Pillow 11.3.0, whitenoise 6.9.0.
- 180 collected runtime static assets and 41 gzip variants: PASS.
- Initial broad static check included 17 intentionally uncollected *.test.js files; classified against .dockerignore, then runtime-only check passed. No static rebuild needed.
- Same image and complete mount tuple comparison: PASS.
- Container running, restart count 0; no Docker healthcheck configured.
- HTTP /health/: 200 OK.
- Django check: PASS, no issues.
- makemigrations --check --dry-run: PASS, no changes.
- Diagnostics used query_only database mode and blocked outbound sockets.
- All 90 released core migration names present: PASS.
- SQLite integrity/foreign keys: PASS.
- All 73 database tables compared to consistent backup: only two approved email flags differ; SMTP credentials, webhooks, challenge/scoring/history tables and migration records unchanged.
- Email disabled-path check: PASS without constructing SMTP backend.
- Discord actual global policy: global_disabled_gui.
- Simulated GUI enable (mock only, no saved mutation): development_blocked.
- Generic Discord POST and cleanup DELETE denial: PASS with synthetic URL, mocked opener and blocked sockets; no transport constructed.
- Source inspection confirms manual/test/digest/immediate/scheduled delivery share policy/transport safeguards.
- Delivery/Hardcover/Challenge/backup workers absent; two Gunicorn workers booted.
- Startup logs since recreation: zero tracebacks, errors or warnings; one listen event and two worker boot events.
- Backup checksums reverified after reconciliation: PASS.
- Previously passing 43 focused local tests not rerun: unchanged local release source and no new application implementation.
- Repository whitespace validation and original preserved-work comparison performed at completion.
- No external messages/emails sent, production accessed, migrations applied, image built/published, commits/pushes/releases performed.
- Desktop/mobile acceptance belongs to later approved phases; not claimed by A2.

## Outstanding risks and next actions

1. No A2 blockers remain. Phase A2 accepted Complete / Local Only.
2. Phase B complete; Phase C is Awaiting Approval and must not begin.
3. Keep active private Compose file and all restoration assets; do not prune or publish them.
4. Image revision label remains 118a950 while effective source is f8ac2a6. Compatibility verified; avoid claiming rebuilt image identity.
5. Dev has application-level email/Discord denial, not a host/container egress firewall. Authorized configuration re-enablement must be avoided.
6. No Docker healthcheck is configured; HTTP health was verified directly.
7. Incident root cause and C2 historical rate evidence remain later scoped investigation; no historical reconciliation authorized.
8. Publication, image builds, release preparation and production deployment remain separately gated.

## Phase B execution log

- Started from accepted A2 worktree; branch codex/v1.1.5; no application changes at start.
- Inspecting existing review transaction, Theme forms, Immersive oversight and signed navigation.
- Phase C1 correction service, staff creation and TBR management remain excluded.


## Phase B completion evidence

Status: Complete / Local Only. Phase C/D implementation Not Started.
Dates: November 30, 2026 America/New_York / December 1, 2026 UTC.
No commits, pushes, image builds/publication, release preparation or production deployment.

### Implemented behavior

- Existing Review & Scoring workspace now renders one Book Audit for book, Themes, existing Immersive requests, Bingo and Scavenger book prompts.
- One consolidated form retains independent decisions. Book/Theme/Immersive/prompt controls default to explicit Leave unchanged.
- Pending-book approval does not approve secondary claims. Valid explicit decisions run in dependency order: book/Theme orchestration, prompt review, Immersive review.
- Underlying rejection conflicting with secondary approval/decision fails atomically under existing domain requirements; ordinary book rejection retains existing dependent handling.
- Existing read, review, scope and lifecycle predicates compose ordinary versus Immersive-only access.
- Group Owner and Completed-Challenge Immersive oversight use the same screen without receiving ordinary book/Theme/prompt actions.
- Archived ordinary/Immersive review remains closed; existing self-review and Team/Host/Floater boundaries remain.
- Immutable/finalized Theme decisions, earned prompts and existing Immersive awards have no ordinary replacement/revocation controls.
- Signed review hash now includes all relevant Immersive request state.
- Fresh actor, Challenge lock, submission lock, request ownership/pending state and domain eligibility rechecked during apply.
- Unchanged book and Theme decisions skip review writes, protecting reviewer attribution.
- Outer existing Discord observer coalesces nested operations and rolls back with business transaction.
- Rejection reasons and private notices continue through existing services. Generic internal failures remain sanitized.
- Queue has one coherent Review & Scoring entry per book; photos retain separate entry/actions.
- Existing signed queue origin is validated and honored after audit or legacy Immersive action; supported filters preserved.
- Book-management origin returns to review context; legacy direct review clients without workspace marker retain queue return.
- No arbitrary next/return URL accepted.
- Rejection fields appear only for rejection when JavaScript is available; all fields remain available without JavaScript.
- Invalid bound forms show saved Theme status separately from proposed selection.
- Pending counts continue to count actionable tasks, not books. An Immersive request awaiting base approval is not an independent actionable queue task until existing eligibility permits it.
- Overall Needs Attention may also contain Host assignment/checkpoint/Reader notices; compare its review component, not all notices, with Review Queue.

### Files/components changed

Runtime (nine files, synced to Dev):
- core/forms.py: audit-only form adapters, unchanged defaults and legacy pending-value compatibility.
- core/submission_review_matching.py: scoped access/presentation, existing validator-based prompt availability, Immersive fields/state, transactional orchestration and protected decision guards.
- core/submission_workspace.py: signed audit return resolver.
- core/immersive_ui.py: legacy Immersive action respects signed queue origin.
- core/views.py: audit workspace adapter, operation-specific controls, forged-input checks and combined submission.
- templates/core/submission_review.html: five-domain audit, saved/proposed distinction and dependency explanations.
- templates/core/review_queue.html: coherent book audit entry, separate photos retained.
- static/css/submission_workspace.css: scoped responsive qualification cards.
- static/js/submission_review.js: unchanged-aware button labels and conditional rejection fields.

Focused tests:
- core/test_book_audit.py: 30 new regressions.
- core/test_review_queue_grouping.py: single queue audit entry expectation.
- core/test_theme_review_integration.py: explicit unchanged-first interface expectation.
- core/test_prompt_scoring.py: updated correction-guidance wording assertion.
- core/test_submission_workspace.py: correction link assertion.
- static/js/submission_review.test.js: labels, unchanged behavior and conditional reason controls.

Project record: docs/V1_1_5_DEVELOPMENT_TRACKER.md.
Unrelated original checkout and recovery artifacts remain untouched.
core/submission_corrections.py, core/personal_tbr.py, core/administrative_matching.py, core/scoring.py and core/immersive.py are unchanged.
No Phase C1 correction-isolation fix, staff-created Immersive, reassignment or Reader TBR-locking work performed.

### Focused automated validation

- Compatibility run: 241 tests PASS, 79.243 seconds, zero failures/errors.
- Modules: core.test_book_audit, core.test_unified_submission_review, core.test_approved_prompt_review_ui,
  core.test_pending_theme_review, core.test_theme_review_integration, core.test_host_review_access,
  core.test_scoped_review_authority, core.test_immersive_ui, core.test_review_queue_grouping,
  core.test_reader_rejection_notices, core.test_prompt_scoring, core.test_scavenger_photo_review,
  core.test_navigation_context, core.test_submission_workspace, core.test_discord_corrections.
- After final read/finalized-Theme guards and saved-status display regression: 70 affected tests PASS, 28.117 seconds, zero failures/errors.
- Final affected modules: book_audit, pending_theme_review, unified_submission_review, theme_review_integration, immersive_ui.
- Final run includes all 30 new audit tests. Counts overlap; do not report 311 unique tests.
- JavaScript label/unchanged/rejection-field harness PASS.
- Local Django system check PASS; migration-drift check PASS (no changes).
- Repository whitespace check PASS; new test/tracker whitespace checked separately.
- Disposable test database and outbound socket guard used. No full suite run.
- Tests exercise pending/no-secondary and individual/all-domain combinations, approved-book pending claims, mixed decisions, reasons, rollback, stale/new requests, duplicate/finalized protection, captured percentages, scope/self-review/historical access, navigation, remaining tasks/photos and event deduplication.
- Initial failures found a direct-service identity bypass in the unchanged shortcut and exposure of raw validation text; both fixed with existing regressions passing.
- Three legacy text assertions updated for intended UI changes; tests of underlying protection retained.
- Browser found invalid-form proposed Theme status presented as saved; fixed and regression added.
- Expected local source-worktree missing staticfiles warning only; no build or collectstatic run.
- Durable final 70-test log: private local a2-validation/phase-b-final70.log.
- Compatibility 241-test result is recorded here and in tool execution evidence; the rolling console log was subsequently replaced by the final affected run.

### Authenticated browser validation

Environment: loopback-only development server, separate synthetic /private/tmp/northbound-v115-a2/browser.sqlite3.
No shared Dev or production data used or populated; outbound sockets blocked; email/Discord workers/gates disabled.
Synthetic reviewer logged in through normal sign-in.
- 1280px desktop, 375px mobile and 440px mobile: rendered/visually inspected, no horizontal overflow; cards and controls usable.
- Final measured viewport/scroll widths: 1280/1265, 375/360, 440/425 (scrollbar excludes 15px from screenshot content).
- Pending book with two Themes, existing Immersive request and both book prompt types inspected.
- Mobile mixed audit first submitted with missing Scavenger rejection reason: validation error displayed; saved book/Themes remained Pending.
- Corrected mixed audit approved book, Community Theme, Immersive and Bingo; rejected Scavenger with reason; Winter Theme left Pending.
- Saved total after mixed audit: 368 Approved Pages + 55 Theme + 368 Immersive + 25 Bingo = 816.
- Book-management-origin success returned to book review context.
- Remaining Winter Theme stayed in Queue; subsequent queue-origin approval returned to Queue and preserved book approval/Approved Pages.
- Queue review tasks went 8 -> 4 -> 3; overall Needs Attention 9 -> 5 -> 4 includes an independent existing Host assignment notice.
- Photos retained separate Review Photo entry.
- No browser console errors observed. The loopback synthetic server was stopped after validation; synthetic database and screenshots retained privately.
- Mobile no longer shows unused rejection boxes. Non-JavaScript fallback retained and server-side validation tested.
- Saved screenshots show an approved book with finalized qualifications and one still-pending Theme, before the subsequent queue-origin decision.

Screenshots:
 /Users/taylor/.codex/visualizations/2026/12/01/01a22f8f-cd6e-7f40-8b0e-489e5ef39bb0/phase-b/audit-desktop-1280.jpg
 /Users/taylor/.codex/visualizations/2026/12/01/01a22f8f-cd6e-7f40-8b0e-489e5ef39bb0/phase-b/audit-mobile-375.jpg
 /Users/taylor/.codex/visualizations/2026/12/01/01a22f8f-cd6e-7f40-8b0e-489e5ef39bb0/phase-b/audit-mobile-440.jpg
 Additional invalid-input screenshot: audit-error-375.jpg in same directory.
JPEG files verified readable. Viewport dimensions differ from image content width because of scrollbars.

### Dev synchronization and operational validation

Private Dev preservation:
 /srv/docker/northbound-dev/phase-b-preservation-20261201T040945Z
- Prior full source archive/member hashes verified; active Compose and container settings preserved securely.
- Consistent SQLite online backup passed integrity and foreign-key checks.
- Pre-sync source was exact A2 baseline; no unexpected remote work found.
- Staged only nine explicit reviewed runtime files; no fixtures, databases, credentials, recovery scripts or documentation copied.
- Stopped only project northbound-dev service web before source replacement; retained ownership/modes and all read-only mounts.
- Restarted only web, --no-deps --pull never, using unchanged active A2 deployment-a2.json.
- No image/config/environment changes and no migration/restore startup operations.
- All 808 mounted hashes match expected baseline plus Phase B; unchanged six image runtime files remain compatible.
- Actual served CSS/JS verified byte-for-byte with identity and gzip Accept-Encoding requests; live-source finders serve updated assets without rebuilding image.
- All 73 Dev database tables compare exactly to pre-sync backup; no shared Dev data mutations.
- All 90 core migration records unchanged; Django system check and migration drift PASS.
- HTTP health 200 OK; zero startup errors/warnings.
- Dedicated /srv/appdata/northbound-dev mount, exact image and complete mount tuples unchanged.
- Discord environment gates explicit 0; saved false override retained; simulated GUI-enable still blocked by development gate.
- Email/password resets remain disabled; SMTP backend not constructed in denial check.
- No background delivery/Hardcover/Challenge/backup workers; Gunicorn only.
- Source/config/DB backup and RESTORE.md retained; no rollback performed.
- Runtime version remains A2 baseline v1.1.4-dev-f8ac2a6; image revision label remains 118a950. These labels are not a claim of a committed/released v1.1.5 image. Dev serves the manifest-recorded uncommitted Phase B working changes.
- Remote verification.json records validation; local runtime manifest retained privately.
- No production service, configuration, container, database or data accessed or modified.

### Migration, compatibility and next approval

- No model, schema or data migration required; both local and Dev drift checks clean.
- Existing routes, direct clients, correction services, independent states, frozen evidence and historical oversight retained.
- Open pre-deployment signed audit forms must reload if their state hash predates the new Immersive-state coverage.
- No Phase B blockers remain. Desktop/mobile acceptance is local synthetic validation; shared Dev has only source sync and non-mutating operational checks.
- No PostgreSQL runtime/browser acceptance performed in this phase; SQLite is the verified current Dev backend.
- Phase C1 defect remains deliberately unfixed; no new correction powers or TBR policies implemented.
- Stop here. Obtain explicit approval before Phase C.

## Coordinated B/C workstream — revised authorization

Final interface acceptance remains pending. Reuse Phase B implementation and 241/70-test evidence.
Checkpoint 1 Complete / Local Only: reproduced with 3 failing tests; fix plus correction suite 22 passed.
Checkpoint 2 In Progress: shared signed Immersive add/revoke and atomic TBR/BOTM reassignment; first 19 focused tests passed.
Checkpoint 3 In Progress: compact shared workspace, pending edits within audit transaction and inline protected previews.
Checkpoint 4 In Progress: prior 138 affected tests passed; narrow Discord verification 5 passed. Final closeout and interface acceptance remain pending.
No approval needed between routine checkpoints. Stop for consequential schema/policy/authority or historical blockers. Phase D excluded.

Checkpoint 1 reproduction: three focused regressions failed as expected before fix (pending Themes became approved/attributed during ordinary edits). Fix now preserves retained pending decisions and existing review attribution; validating explicit selection/reconciliation.

### Discord correction verification — 2026-12-01

Status: Complete / Local Only for this narrow verification. Coordinated B/C remains In Progress; final interface acceptance remains pending. Dev synchronization and its post-sync checks remain unfinished.

Prior validation retained (not rerun):
- The pre-interruption affected regression run passed 138 tests in 49.976 seconds, with no system-check issues.
- Command: test core.test_combined_book_workspace core.test_submission_workspace core.test_book_audit core.test_staff_qualification_corrections core.test_correction_isolation core.test_administrative_matching core.test_submission_corrections core.test_theme_review_integration core.test_prompt_scoring --noinput --verbosity 1.
- Preserved log: /private/tmp/northbound-v115-a2/coordinated-138.log.
- This supersedes the earlier 38-test progress figure; it does not establish final interface acceptance.

Verified existing Discord policy:
- discord_events.book_snapshot observes book, Theme, Immersive and book-prompt review states. It does not observe TBR/BOTM relationship changes or scoring amounts.
- record_book_changes emits only actionable pending/approved/rejected transitions. Revoked is intentionally outside the existing event set.
- immersive_corrections._operate already wraps creation plus approval in observe_book_changes. Nested review_immersive observation is suppressed by the existing context guard: one approved event, no transient review-required event.
- TBR/BOTM reassignment composes the existing administrative reversal and assignment/restoration services without altering an observed review state. Its audit records remain separate from Discord delivery events.
- No missing observer defect confirmed. An additional observer is unnecessary; no application service or notification-policy change made and no new notification types introduced.

New narrowly targeted validation:
- Added core/test_correction_discord_events.py (4 tests).
- Ran only that module plus BookAuditTests.test_consolidated_event_observation_is_once_and_no_transport: 5 passed, 0 failed, 2.295 seconds; system checks clean.
- Staff-created Immersive preview leaves the database unchanged; apply creates exactly one approved Immersive event; repeated signed apply cannot duplicate it.
- Revocation preview is mutation-free and apply creates no new event, preserving existing policy.
- Injected post-operation impact mismatch proves an approval event was actually enqueued inside the transaction, then removed together with all correction writes by rollback.
- TBR and BOTM reassignment previews are mutation-free; successful reassignment and rejected retries create no Discord events.
- Injected destination failures during preview and apply roll back the reversal and all recorded changes for both domains without events.
- Existing consolidated-audit event deduplication/no-transport regression also passed.
- Log: /private/tmp/northbound-v115-a2/phase-b-latest.log (copied to correction-discord-5.log).
- Synthetic notification configuration activated only in the disposable test database; webhook transport mocked and outbound socket guard retained. No real Discord/email delivery, worker activation, browser validation, remote access or Dev synchronization.
- Changed only this tracker and the new targeted test module during this verification. Previous unrelated work preserved.
- Remaining B/C closeout includes Dev source synchronization/post-sync verification, other outstanding final checks, tracker reconciliation and acceptance report. Phase D remains Not Started; production unchanged.

### B/C local housekeeping — 2026-12-01

Status: Complete / Local Only for local housekeeping; coordinated B/C acceptance remains pending.
- Removed only the trailing whitespace at templates/core/submission_editor.html line 30; no application functionality changed.
- Django system check: PASS, exit 0, no issues (0 silenced).
- Migration-drift check (makemigrations --check --dry-run): PASS, exit 0, No changes detected. No migration generated or applied.
- git diff --check: PASS, exit 0, no whitespace errors.
- Django checks used existing isolated a2_settings, temporary local database/media paths and outbound socket blocking; delivery flags remained disabled.
- Logs: /private/tmp/northbound-v115-a2/bc-system-check.log and bc-migration-drift.log.
- No regression tests rerun, browser validation, Dev synchronization or Phase D work. Production untouched.
- Remaining coordinated B/C closeout: Dev source synchronization and post-sync operational verification, final tracker reconciliation and acceptance report. Final interface acceptance belongs to the user.

### B/C Dev runtime synchronization — 2026-12-01

Status: Complete / Local Only for Dev synchronization and operational verification. Coordinated B/C final interface acceptance remains pending user approval. Phase D Not Started.

Preservation and preflight:
- Reused /srv/docker/northbound-dev/phase-bc-preservation-20261201T050007Z.
- Reverified preserved source.tar member hashes against all 808 previous mounted files; SQLite backup integrity/FK checks passed; existing RESTORE.md retained.
- Before changes, Dev source, all 73 database tables, effective Compose configuration, container identity, image, environment, command, entrypoint, labels and mount tuples matched preservation exactly. No unexpected remote work found.
- Confirmed sole service web in Compose project northbound-dev; configuration validation passed.

Synchronization:
- Copied 18 explicitly selected affected runtime files, including five new runtime files. Excluded all regression tests, documentation, databases, credentials, recovery material and local artifacts.
- Stopped and started only northbound-dev/web with the unchanged A2 deployment-a2.json configuration; start used --no-deps --pull never.
- Source ownership/modes retained; all four application mounts remain read-only. Dedicated /srv/appdata/northbound-dev:/data mount unchanged.
- Image, environment and complete mount tuples unchanged; no image build, pull, configuration change, data reset or migration application.
- All 813 effective mounted-file SHA-256 hashes match the expected manifest.
- Six image-owned files match the verified v1.1.4 release; existing image remains compatible.
- Version reporting remains v1.1.4-dev-f8ac2a6; immutable image revision label remains 118a950f3b37af10c819222a1636c6011c21e075. These baseline labels do not identify a released v1.1.5 image; the mounted manifest identifies the uncommitted B/C runtime changes.

Post-sync verification:
- Container running, restart count 0; HTTP /health/ returns 200 OK.
- No Docker healthcheck is configured (existing limitation); direct HTTP health verified.
- Django system check: no issues; migration-drift check: No changes detected; migration plan empty.
- All 90 core migration records unchanged. All 73 database tables exactly match the preserved SQLite backup; integrity ok, no FK errors.
- Discord notification/development-delivery/events/scheduler environment gates remain explicit 0. Saved GUI global block false retained; effective policy global_disabled_gui.
- Email and password-reset delivery remain disabled. Existing stored integration settings preserved; no external messages sent.
- Hardcover, Challenge, backup and Discord worker gates remain explicit 0. Process inspection found supervisor/Gunicorn only; no background workers.
- No startup errors or warnings.
- Actual served workspace CSS and review JS match synchronized source under both identity and gzip requests at the configured Dev bind address.
- Read-only verification used SQLite query_only and external socket blocking for Django diagnostics.
- Diagnostic invocation corrected Docker top to include PID and used Dev's actual published bind address for asset requests; neither adjustment changed application/runtime configuration.

Evidence:
- Private remote bc-preflight.json, bc-changed-manifest.json, bc-expected-manifest.json, bc-changes.tar and bc-verification.json in the reused preservation directory.
- Local manifests/results: /private/tmp/northbound-v115-a2/bc-runtime-manifest.json, bc-image-hashes.json and bc-remote-verification.json.
- No tests rerun, browser validation, application functionality changes, Phase D work, commits, pushes, publication or production access/modification.
- Dev synchronization is no longer an outstanding B/C task. Final acceptance report/tracker reconciliation and user interface acceptance remain pending.

### Pending Book Audit — missing Immersive qualification — 2026-12-01

Status: Complete / Local Only for implementation, focused validation and Dev synchronization. User reported the prior B/C manual interface review passed except this capability; acceptance of this addition remains with the user. Phase D Not Started.

Behavior:
- Eligible authorized pending-book reviewers now see an Immersive section when the Challenge enables it and no request history exists.
- Decision defaults to Leave unchanged. Explicit Add and approve qualification requires a staff reason and approval of the underlying book in the same Save Audit.
- Reuses existing _staff/_book_eligible scope and eligibility checks and immersive_corrections._operate for truthful staff requester/reviewer attribution, staff-created audit evidence, current captured Challenge percentage and duplicate-credit safeguards.
- The existing consolidated audit transaction, original signed state validation and outer Discord observer cover book approval plus request creation/approval. Conflicting, stale, ineligible or failed operations roll back together.
- Existing pending-request decisions and the approved-book missed-Immersive preview/confirmation/revocation workflow remain unchanged.
- No interface redesign, new notification type, permission expansion, schema change or historical recalculation.

Affected runtime files:
- core/submission_review_matching.py: prospective eligibility, explicit form decision/reason and atomic orchestration.
- core/views.py: passes the explicit decision/reason to the consolidated operation.
- templates/core/submission_review.html: adds the missing qualification controls using the existing section layout.
- static/js/submission_review.js: conditionally displays the staff reason for the explicit add/approve choice.

Focused validation only:
- core.test_pending_missing_immersive plus InlineProtectedWorkspaceTests.test_inline_missed_immersive_preview_apply_revoke: 9 passed, 0 failed, 4.850 seconds. System checks clean.
- Covered unchanged default/no implicit request, staff attribution/rate/reason, rejected or unchanged underlying book, required reason, service-failure rollback, stale/existing request and duplicate-credit protection, disabled/ineligible eligibility, cross-Team scope and final-only Discord event deduplication.
- Existing approved-book add/revoke workflow regression passed unchanged.
- JavaScript checks: 4 existing conditional-reason checks and 3 new add/approve reason-visibility checks passed.
- git diff --check passed. No prior regression suite repeated; no browser validation.
- Focused log: /private/tmp/northbound-v115-a2/pending-immersive-9.log. Tests used a disposable database, blocked outbound sockets and mocked notification transport.

Dev preservation/synchronization:
- Confirmed all prior 813 Dev source hashes and effective configuration/image/environment/mounts matched the last verified B/C deployment before writing.
- Preserved the four pre-update runtime files, effective configuration, runtime inspect and a fresh SQLite-safe current Dev database backup with integrity/FK verification.
- Private preservation: /srv/docker/northbound-dev/phase-bc-preservation-20261201T050007Z/pending-immersive-20261201T142522Z.
- Transferred only the four runtime files; no tests, fixtures, documentation or sensitive artifacts copied.
- Restarted only northbound-dev/web via unchanged A2 configuration, --no-deps --pull never; ownership/modes and read-only source mounts retained.

Post-update verification:
- All 813 mounted source hashes match the new manifest; six image-owned files still match v1.1.4.
- HTTP health 200 OK, container running/restart count 0, no startup errors/warnings.
- Django system checks clean, migration drift No changes detected, empty migration plan; all 90 core migrations unchanged.
- All 73 database tables exactly match the fresh pre-update backup; integrity ok, no FK errors; dedicated /srv/appdata/northbound-dev:/data mount unchanged.
- Discord environment gates disabled and saved global block retained (global_disabled_gui); email/password resets disabled; no background workers; image/environment/mounts unchanged.
- Served CSS/JS hashes verified with identity and gzip requests. Existing baseline version/image labels retained; no image build or release.
- Evidence: source-before.json, source-before.tar, database.sqlite3, changed-manifest.json, bc-expected-manifest.json, bc-verification.json and RESTORE.md in the private preservation directory; local /private/tmp/northbound-v115-a2/pending-immersive-verification.json.
- No production access/modification, browser validation, Phase D work, commit, push or publication.

### Phase boundary — 2026-12-01

User accepted Phases B and C. B/C Complete / Local Only, user acceptance received; neither Released nor production Deployed. D1 In Progress under the previously approved pre-start Reader TBR policy. D2, D3 and D4 remain Not Started and unauthorized. No browser validation or prior regression suites in D1.

### Phase D1 — Reader TBR locking — 2026-12-01

Status: Complete / Local Only. User acceptance of B/C recorded above. D2, D3 and D4 remain Not Started; obtain authorization before continuing. No release or production deployment.

Implemented:
- Reader list editability is independent of registration_is_open and confirmed_at.
- Existing active registered Readers can reach a separate TBR-only save path after confirmation/registration closure without re-registering or accepting registration again.
- The shared window predicate uses ChallengeMonth.Status.UPCOMING and timezone-aware starts_at. At or after starts_at, Reader writes fail even when auto-start is disabled/delayed/held. Any early Active transition also locks immediately.
- Existing lifecycle behavior is retained for legacy Challenges without starts_at: Upcoming remains editable until the manual/authoritative Active transition; no alternate timezone/date fallback introduced.
- Ownership, active user/membership/enrollment, Group visibility, TBR enablement and Floater eligibility rechecked on locked current records. Completed/Archived/Finalizing/Active/Draft do not gain Reader editing.
- Signed list/entry state is checked during application; Challenge, enrollment, parent and entry locks plus a final boundary check protect stale/concurrent forms and crossing the boundary during a save.
- Existing registration selection save also checks the hard boundary; registration summaries staged before start cannot modify TBR after start. Post-start registration itself remains available under existing registration rules, without offering new TBR selections.
- Existing confirmed upcoming lists preserve their confirmation timestamp. Registration/enrollment/answers remain unchanged. A first saved list for an already registered Reader uses the existing list confirmation service, without changing participation confirmation.
- Reused the existing whole-list form/validation/script, with a Reader-specific adapter and minimal entry links/copy. No individual D2 operations/endpoints, staff/Platform D3 overhaul or D4 interface overhaul implemented.
- Retained existing entries preserve IDs and positions, including gaps. New/changed unused selections use free positions without rebuilding unrelated entries. Referenced selections and frozen completion history fail closed to existing protected staff workflows; no scoring or historical recalculation.
- Existing staff correction authority and model confirmation/history guards remain unchanged.

Affected runtime files (10):
- core/personal_tbr.py: shared window/ownership predicates; controlled pre-start Reader service; transactional draft guard and signed state.
- core/forms.py: Reader adapter over existing form and validation; existing Staff form remains restrictive by default.
- core/views.py and core/urls.py: TBR-only Reader route, registration/catalog boundary checks and minimal access context.
- templates/core/reader_tbr_edit.html: existing form component wrapper.
- templates/core/personal_tbr_detail.html and month_detail.html: necessary independent management link and accurate locking copy.
- templates/core/includes/challenge_tbr_fields.html and challenge_tbr_script.html: reused fields/script, tolerate absent reorder controls while preserving stable positions.
- templates/core/challenge_registration_confirm.html: confirmation no longer claims to permanently lock selections.

Focused validation:
- Only core.test_reader_tbr_locking run: 18 passed, 0 failed, 6.558 seconds. No B/C or prior regression suites rerun.
- Covered registration open/confirmed/closed; immediately before/exactly at/after start; delayed activation; early Active; Active/Finalizing/Completed/Archived/Draft locks; pre-opened forms; stale registration summaries; empty confirmed lists; first lists; gaps/retained identities; inactive/other ownership; concurrent entry change; crossing boundary during write; preserved staff Active authority; duplicate/size limits; pending-reference and frozen-completion protections; equivalent UTC/Group-zone boundary.
- Initial runs exposed synthetic session expiry due to far-future clock fixtures and a new signed-state timezone serialization discrepancy; corrected fixtures and canonical database state before the final passing run.
- Rendered Reader form JavaScript syntax check passed; unrendered Django template text is not directly valid JavaScript.
- git diff --check passed. Expected local missing-staticfiles warning only.
- Log: /private/tmp/northbound-v115-a2/d1-tbr-18.log.
- Disposable local fixtures, disabled delivery and outbound socket guard retained. No browser validation.

Dev synchronization/verification:
- Before update, all 813 prior source hashes and image/environment/mount/configuration matched the last verified pending-Immersive update.
- Fresh current Dev SQLite-safe backup passed integrity/FK checks; affected prior files/configuration/runtime preserved securely with restoration instructions and new-files inventory.
- Preservation: /srv/docker/northbound-dev/phase-bc-preservation-20261201T050007Z/pending-immersive-20261201T142522Z/d1-tbr-20261201T144136Z.
- Copied only the 10 named runtime files (one new template). No tests, documentation, fixtures, secrets or databases transferred.
- Restarted only northbound-dev/web, unchanged A2 configuration, --no-deps --pull never. Source ownership/modes/read-only mounts retained.
- All 814 mounted hashes verified; six image-owned files remain release-identical. Existing baseline image/version labels retained.
- HTTP health 200 OK; container running, restart count 0; no startup warnings/errors. Existing lack of Docker healthcheck unchanged.
- System checks clean, migration drift No changes detected, empty migration plan; all 90 core migrations unchanged. No schema or data migration.
- All 73 Dev database tables unchanged from fresh pre-update backup; integrity ok, no FK errors. Dedicated Dev database/media mount unchanged.
- Discord environment gates remain 0 and saved global false block retained; email/password resets disabled; all background workers disabled. No external events sent.
- Remote bc-verification.json and manifests in the private preservation directory; local /private/tmp/northbound-v115-a2/d1-tbr-verification.json.
- No production access/modification, browser validation, D2-D4 implementation, commits, pushes, image build/publication or release preparation.

### Phase D2 authorization — 2026-12-01

D2 In Progress: targeted Reader entry operations using D1 authority/locking. Staff/Platform management experience remains D3, not started. Preserve existing staff services; no new historical correction powers or schema changes.

### Phase D2 — Individual Reader TBR entries — 2026-12-01

Status: Complete / Local Only. D3 and D4 remain Not Started and require authorization. No release or production deployment.

Implemented:
- Individual Add, Edit, Replace and Remove routes/actions for eligible Readers under the unchanged D1 pre-start policy.
- Add chooses the first free position, respecting the nine-book limit and existing gaps.
- Edit updates only the unused target entry, preserving its ID, position and custom artwork; its display snapshots reflect the deliberate edit.
- Replace creates a new unused identity only for the affected entry, in the same position. Remove deletes only the unused target. Other entries are neither resaved, renumbered nor recreated.
- Routine operations do not call the whole-list replacement service; the D1 full-list route remains compatible but is not required.
- Reused D1's exact Challenge/enrollment/entry locks, fresh Reader authority, signed list/entry state and final time-boundary recheck via a shared private helper.
- Existing match/history/reader-selection guards and frozen completion protections block affected operations. No earned-credit correction, historical recalculation or supersession schema introduced.
- Registration confirmation, enrollment state, unrelated submissions/qualifications, scoring provenance and completion evidence remain untouched.
- Existing book validation and Hardcover selection handling reused in a one-entry adapter. Explicit Remove uses a read-only confirmation page followed by CSRF-protected POST.
- List/card controls show individual actions for unused entries and blocking explanations for referenced entries; Add is hidden at capacity or with frozen completion history.
- Existing audit action reused with truthful Reader actor and targeted before/after receipt; no new notification types.
- Staff/Platform entry-management experience remains Phase D3. Existing staff services/permissions unchanged; no D3/D4 work.

Affected runtime files (9):
- core/personal_tbr.py: targeted mutation service and shared D1 locking/state helper, existing history guards and targeted audit details.
- core/forms.py: one-entry adapter over existing Reader book validation.
- core/views.py and core/urls.py: scoped action routes and per-entry availability.
- templates/core/reader_tbr_entry.html: individual operation/Remove confirmation page.
- templates/core/personal_tbr_detail.html and reader_tbr_edit.html: targeted entry points.
- templates/core/includes/challenge_tbr_fields.html and challenge_tbr_script.html: reuse book/catalog controls in single-entry mode; default whole-list behavior retained.

Focused validation:
- Only core.test_reader_tbr_entries run: final 19 passed, 0 failed, 7.245 seconds. System checks clean. No prior D1/B/C or broad suites rerun.
- Covered free-slot Add, stable Edit IDs/display, same-position Replace, individual Remove/gaps, no bulk-service invocation, size limits, duplicate/invalid rollback, stale state, early Active/exact start/delayed activation/historical locks, cross-owner/foreign-entry denial, pending and approved match history, reader intent, frozen awards, read-only action GETs, targeted POSTs, catalog evidence, crossing boundary during apply, first-list registration preservation and hidden protected controls.
- Initial fixture issues corrected to obey existing Active-only intent creation and real initial-form management semantics; no policy bypass added.
- Rendered individual and legacy Reader script syntax checks passed; git diff --check passed. Expected local missing-staticfiles warning only.
- Log: /private/tmp/northbound-v115-a2/d2-tbr-19.log.
- Disposable local database, outbound socket guard and disabled delivery retained. No browser validation.

Dev synchronization and safeguards:
- All 814 prior D1 source hashes matched before writing; image/environment/configuration/mounts unchanged.
- Fresh current SQLite-safe backup and previous affected files/configuration/runtime preserved; integrity/FK and source archive verified. New-template inventory and restoration instructions retained.
- Preservation: /srv/docker/northbound-dev/phase-bc-preservation-20261201T050007Z/pending-immersive-20261201T142522Z/d1-tbr-20261201T144136Z/d2-tbr-20261201T145840Z.
- Copied only nine runtime files, including one new template. No tests, docs, fixtures, databases or credentials transferred.
- Restarted only northbound-dev/web with unchanged A2 configuration, --no-deps --pull never; source ownership/modes/read-only mounts retained.
- All 815 mounted-file hashes verified; six image-owned files remain release-identical. Existing baseline image/version labels retained.
- Health 200 OK; container running/restart count 0; no startup warnings/errors.
- Django checks clean, migration drift No changes detected, empty plan; all 90 core migrations unchanged. No schema/data migrations.
- All 73 Dev database tables exactly match the fresh backup; integrity ok, no FK errors. Dedicated Dev database/media mount unchanged.
- Discord environment gates remain 0 and saved false GUI block retained; email/password resets disabled; background workers disabled.
- Evidence: private manifests, source-before.tar, database.sqlite3, new-files.json, RESTORE.md and bc-verification.json; local /private/tmp/northbound-v115-a2/d2-tbr-verification.json.
- No production access/modification, browser validation, previous regression suites, D3/D4 implementation, commit, push, image build/publication or release work.

### Phase D3 authorization — 2026-12-01

D3 In Progress. Reuse D2 single-entry engine behind existing scoped staff authority. Existing protected book correction services handle qualifications; referenced list identities and frozen awards remain protected. No historical deletion/supersession policy or schema change authorized.

### Phase D3 — Staff and Platform TBR management — 2026-12-01

Status: Complete / Local Only. D4 remains Not Started; user acceptance/authorization required before proceeding. No release or production deployment.

Implementation:
- Scoped staff and Platform Administrators now have individual Add/Edit/Replace/Remove actions from ordinary Manage TBR.
- The D2 mutation engine is shared by Reader and staff adapters; no duplicate list mutation implementation. Reader D1 lifecycle/ownership restrictions remain unchanged.
- Staff authorization reuses can_manage_challenge_tbr and existing history/lifecycle restrictions, with fresh active actor, locked Challenge/enrollment/list/entries, actor-bound signed entry state, final permission recheck and existing identity/history/frozen guards.
- Group Owner/Moderator, Challenge Host/Floater/Team Leader, Restricted Host boundaries and Platform overrides retained. Completed/Archived and disabled TBR do not gain ordinary correction access.
- Unused changes preserve stable slots, unrelated IDs/rows, submission records, scoring provenance and registration state. Staff adding to a draft list does not automatically confirm it or impersonate its Reader.
- Existing catalog title/author conflict checks retained; unchanged legacy wording does not block unrelated metadata edits. Provider links/evidence preserved.
- Referenced or credited entries remain immutable as list identities. Protected correction panels expose associated book workspaces only when existing operation-specific authority permits them.
- Existing Book Audit / signed TBR credit preview, reassignment, reversal and restoration services remain the correction workflow. No history erasure after reversal; frozen awards still block incompatible corrections.
- Pending/reader-intent references remain preserved. If no existing book correction is available to the actor/lifecycle, show an actionable explanation; no new correction power inferred from TBR management permission.
- Platform Administration has an ordinary searchable, paginated TBR Management directory leading to the same staff screens. Recovery remains separate and unchanged.
- Legacy staff routes and deliberate list completion/bulk workflow retained, collapsed beneath routine individual actions.
- No schema changes, new historical correction policy, permission expansion, scoring recalculation or notification types.

Affected runtime files (8):
- core/personal_tbr.py: shared D2 engine, staff adapter/version, guarded catalog parity and authorized protected-book discovery.
- core/views.py: shared entry form controller, staff actions, ordinary Platform directory and management availability.
- core/urls.py: staff entry routes and Platform directory.
- templates/core/staff_challenge_tbr.html: ordinary individual actions/protected links, retained legacy completion.
- templates/core/reader_tbr_entry.html: shared operation-specific return context.
- templates/core/staff_tbr_protected.html and platform_tbr_management.html: protected guidance and ordinary administration.
- templates/core/config_dashboard.html: TBR Management entry point.

Focused D3 validation:
- New core.test_staff_tbr_entries module: 17 passed, 0 failed, 3.015 seconds.
- Final catalog-parity reproduction failed as expected; smallest fix aligned the new guard with the existing staff service.
- Two targeted catalog checks then passed, 0 failed, 0.312 seconds (one overlaps the 17-test run): 18 distinct D3 tests passed in total.
- No D1/D2/B/C or other previous suites rerun.
- Covered ordinary Platform access/all operations; owner/moderator/Host/Floater/Leader scopes; restricted vs unrestricted Host; foreign entry/cross-Challenge denial; active actor/current scope; Draft/Upcoming/Active/Finalizing staff access and Completed/Archived/disabled denial; stable IDs/slots/confirmation/registration; no bulk engine; draft confirmation preservation; stale/actor-bound tokens; duplicate rollback/frozen protections; permission-specific correction links; read-only GETs and targeted POSTs; legacy adapters; limits; D1 Reader lock/shared cancellation; references added after form opening; catalog evidence/conflicts.
- Protected-flow integration proved preview is mutation-free, existing atomic TBR credit reassignment works, original/new entry identities stay unchanged, and old referenced entries cannot then be deleted.
- Rendered staff individual/legacy script syntax and git diff --check passed. Expected local missing-staticfiles warning only.
- Logs: /private/tmp/northbound-v115-a2/d3-tbr-17.log, d3-catalog-reproduction.log and d3-catalog-2.log.
- Disposable local database, blocked outbound sockets and disabled delivery retained; no browser validation.

Dev synchronization/verification:
- Confirmed all 815 prior D2 hashes and effective image/environment/configuration/mounts unchanged before writing.
- Preserved current affected files, runtime/configuration and fresh SQLite-safe database with integrity/FK verification and restoration instructions.
- Initial D3 preservation: /srv/docker/northbound-dev/phase-bc-preservation-20261201T050007Z/pending-immersive-20261201T142522Z/d1-tbr-20261201T144136Z/d2-tbr-20261201T145840Z/d3-tbr-20261201T151240Z.
- Eight runtime files transferred (two new templates); then one-file catalog parity update preserved separately in catalog-parity-20261201T151410Z.
- Only northbound-dev/web restarted for each source update using unchanged A2 configuration, --no-deps --pull never. No tests/docs/fixtures/databases/secrets copied; ownership/modes and read-only mounts retained.
- Final all 817 mounted-file hashes match expected; six image-owned files release-identical, image/version baseline labels unchanged.
- HTTP health 200 OK; container running/restart count 0; no startup errors/warnings. Existing lack of Docker healthcheck unchanged.
- Django checks clean; migration drift No changes detected; empty migration plan and 90 unchanged core migration records. No migration applied.
- All 73 database tables match both the initial D3 backup and the final parity backup; integrity ok, no FK errors. Dedicated Dev data/media mount unchanged.
- Discord environment gates remain 0, saved GUI false block retained; email/password resets disabled; no background workers. No external delivery.
- Private final bc-verification.json/manifests/backup/RESTORE.md retained; initial full-phase-database-verification.json proves whole-phase data preservation.
- Local evidence: /private/tmp/northbound-v115-a2/d3-tbr-verification.json and d3-database-preservation.json.
- No production access/modification, D4 work, browser validation, previous suite reruns, commits/pushes, image build/publication or release preparation.

Historical boundary:
- D3 does not delete, replace or supersede history-bearing list identities. Existing signed book-qualification corrections are exposed, not bypassed. Any future identity erasure, frozen-award alteration or unavailable historical correction requires separate product/policy approval.

### Phase D4 authorization — 2026-12-01

D4 In Progress: presentation-only TBR consistency, shared authoritative lock guidance and responsive styles. D1-D3 domain behavior remains unchanged. No browser validation or prior regression suites; Phase E remains Not Started.

### Phase D4 — TBR interface refinements — 2026-12-01

Status: Complete / Local Only; Phase D awaiting user acceptance. Phase E Not Started and unauthorized. No browser validation performed, as explicitly instructed.

Presentation refinements:
- Shared Reader TBR editing notice separates registration status, Reader selection availability and the Group-timezone Challenge start timestamp.
- Guidance explicitly states that registration confirmation/closure do not lock TBR selections; the configured start boundary or earlier Active transition does.
- Legacy Challenges without starts_at retain their existing lifecycle rule and display No start timestamp configured; no date/time policy invented.
- Staff screens distinguish Reader locking from staff authority. Confirmed selection lists are no longer described as reading completion; legacy confirmation button wording identifies its nine-book requirement while POST action values remain unchanged.
- Individual Add/Edit/Replace/Remove labels and accessible book-specific names are consistent; Edit says Save changes and Remove confirmation identifies the affected unused book.
- Challenge links lead to existing individual management/list routes, with the full-list editor retained as an explicit secondary path.
- Capacity and protected-list reasons are visible before attempts. Frozen lists do not present full-list Save controls that cannot perform ordinary corrections; protected per-entry controls point to existing authorized workflows.
- Existing correction guidance explains retained entry/history and frozen-award protections without implying new powers.
- Scoped TBR CSS provides wrapping/touch-sized action groups, single-column narrow layouts, flexible cards/search and readable status text. Platform directory now uses the same responsive card/action conventions.
- No scoring, permission, lifecycle or underlying correction/mutation service changed. View changes are read-only presentation context only; routes and submitted field/action values retained.

Runtime files (10):
- core/views.py: existing window predicate results, capacity/protection text and per-directory-row display flags.
- static/css/tbr_management.css (new): scoped TBR presentation and responsive rules.
- templates/core/includes/tbr_lock_notice.html (new): shared authoritative schedule guidance.
- templates/core/personal_tbr_detail.html, reader_tbr_edit.html, reader_tbr_entry.html: clear actions/status/errors and secondary full-list workflow.
- templates/core/staff_challenge_tbr.html, staff_tbr_protected.html: staff/Reader distinction, confirmed-list terminology and actionable protection guidance.
- templates/core/platform_tbr_management.html: consistent responsive directory/search/pagination.
- templates/core/month_detail.html: existing TBR management entry link clarified.

Focused validation:
- First run of new core.test_tbr_presentation: 12 passed, 0 failed, 3.408 seconds.
- Follow-up affected/focused cases: 4 passed, 0 failed, 1.266 seconds, comprising two new cases and two frozen-list rechecks.
- Total 14 distinct D4 presentation tests passed. No previous D1-D3/B/C regression suites rerun.
- Covered registration-closed/editable distinction; Group start timestamp; start/early-Active locked presentation; descriptive action labels and CSS component links; protected references; frozen editor/action suppression; capacity reasons; accessible invalid-input errors and rollback; confirmed selection vs reading completion; unchanged legacy POST action values; Platform card/search/status/pagination markup; no-timestamp wording; empty confirmed-list copy.
- Read-only interface GETs verified not to mutate relevant domain/audit records. Existing mutation protections reused.
- git diff --check passed. Expected isolated local missing-staticfiles warning only.
- Preserved first-run result summary (not raw console): /private/tmp/northbound-v115-a2/d4-presentation-first-run-summary.txt; follow-up raw log: d4-presentation-4.log.
- Responsive rules/rendered components checked statically and by Django response tests. No actual desktop/375px/440px browser/geometry/screenshots verified in D4; this remains future authorized integration validation.
- Disposable local database and outbound socket guard retained; no real notification delivery.

Dev synchronization and safeguards:
- Verified all 817 prior D3 hashes and image/environment/configuration/mounts unchanged before writing.
- Preserved affected files/configuration/runtime and a fresh SQLite-safe Dev backup with integrity/FK/source archive verification and restoration instructions.
- Preservation: /srv/docker/northbound-dev/phase-bc-preservation-20261201T050007Z/pending-immersive-20261201T142522Z/d1-tbr-20261201T144136Z/d2-tbr-20261201T145840Z/d3-tbr-20261201T151240Z/catalog-parity-20261201T151410Z/d4-tbr-20261201T153632Z.
- Transferred only ten runtime files (two new files); no tests/docs/fixtures/databases/secrets copied.
- Restarted only northbound-dev/web using unchanged A2 configuration, --no-deps --pull never. Source ownership/modes/read-only mounts retained.
- All 819 mounted hashes verified; six image-owned files unchanged. New TBR stylesheet served byte-for-byte correctly for identity and gzip requests.
- HTTP health 200 OK; container running/restart count 0; no startup warnings/errors. Existing Docker-healthcheck absence unchanged.
- Django checks clean; migration drift No changes detected; empty plan and all 90 core migrations unchanged. No schema/data migration.
- All 73 database tables unchanged from fresh backup; integrity ok, no FK errors; dedicated Dev data/media mount unchanged.
- Discord environment gates remain 0, saved false GUI block retained; email/password resets disabled; no background workers. Image/version baseline labels unchanged.
- Remote bc-verification.json/manifests and backup/RESTORE.md retained; local /private/tmp/northbound-v115-a2/d4-tbr-verification.json.
- No Phase E work, browser validation, previous suite reruns, production access/modification, commits/pushes, image build/publication or release preparation.

### Focused TBR interface cleanup — Complete / Local Only; user acceptance pending

Compact Reader/staff selected-book lists and Platform summaries; entry-local protection reasons; Add/Replace-only catalog controls; individual Edit fields; legacy setup collapsed and omitted for confirmed routine views. Presentation/read-only context changes only. Focused validation and Dev synchronization pending. Phase E remains Not Started.

- Implemented compact shared selected-book rows (existing covers, titles, authors, status and authorized actions), Open/Locked and confirmation indicators, start/count/bonus/update metadata, neutral empty state and one primary Add Book action. Platform directory uses compact Reader summaries linking to the same staff list.
- Add/Replace expose catalog/manual entry; Edit exposes only individual fields. Confirmed routine views omit legacy setup; unconfirmed legacy setup/confirmation remains collapsed (validation errors reopen it). Protection reasons stay beside affected entries; protected correction links retain existing services.
- Components: read-only context in `core/views.py`; shared `tbr_entry_list.html`, `tbr_lock_notice.html`, `challenge_tbr_fields.html`; Reader detail/edit/entry, staff management/protected, Platform management templates; scoped `tbr_management.css`. No domain-service, permission, lifecycle, registration, scoring or schema changes.
- Focused validation: 8 new compact-interface tests plus 1 new frozen-entry presentation test passed (9 total, 0 failures). Covered confirmed/empty/unconfirmed views, collapsed legacy forms, operation-specific controls, registration closure/start boundary visibility, individual staff actions, Platform summaries, frozen reasons and read-only rendering. Previous suites were not repeated. `git diff --check` passed. Local missing-staticfiles warning is unchanged; served Dev CSS identity/gzip verified.
- Dev synchronization: prior 819-file source manifest and runtime configuration matched preservation. Fresh SQLite-safe backup passed integrity/FK checks; preserved affected source/config/runtime metadata and restoration instructions under the previous D4 backup's `compact-tbr-20261201T162500Z` directory. Transferred 11 runtime files (one new shared include), recreated only `northbound-dev/web`; all 820 mounted source hashes verified.
- Post-sync: HTTP health 200; Django checks clean; migration drift absent, empty migration plan, 90 core migrations unchanged. All 73 database tables unchanged; SQLite integrity OK, no FK errors. Dedicated Dev mounts unchanged; six image-owned release files compatible. Image/version labels retain the documented preexisting development labels.
- Discord environment gates disabled and saved global block retained; email/password-reset delivery disabled; workers disabled and absent; no startup errors/warnings. No real messages sent. Production untouched.
- Responsive scoped styles refined; authenticated browser/visual validation was not performed in this focused cleanup. Final interface acceptance remains with the user. Phase E remains Not Started; no commits, publication or production operations.

## G1 — Approved policies and revised roadmap — 2026-12-01

Status: Complete / Local Only (documentation only). Product policies are approved;
this does not mark Phase D interface acceptance complete or authorize later phases.

Canonical permanent reference: [Product policies](PRODUCT_POLICIES.md), linked from
[Project overview](PROJECT_OVERVIEW.md). All seven approved policies and all
application-wide standards are recorded there. Existing A–D implementation, tests,
Dev preservation and validation evidence are retained without alteration.

### Revised roadmap and recommended dependencies

| Phase | Scope | Status / dependency |
| --- | --- | --- |
| G1 | Approved policies and documentation | Complete / Local Only |
| G2 | Remove unnecessary workflow friction | Not Started; recommended next authorization |
| G3 | Reader corrections and qualification requests | G3A accepted; G3B Complete / Local Only, user acceptance pending |
| G4 | Staff Book and TBR management | Not Started; history-bearing operations depend on G5 reconciliation foundation |
| G5 | Historical corrections, completion awards and Recovery | Not Started; shared transactional award/history foundation should precede dependent G4 operations |
| G6 | Challenge configuration and remaining application-wide usability | Not Started; integrate default-preserving exclusivity/evidence settings with G3–G5 services |
| E | Integration validation | Not Started / on hold; revised management acceptance and separate authorization required |
| F | Release preparation | Not Started / on hold; separate authorization after accepted integration validation |

Recommended execution: G2 → G3 → G5 foundation → G4 → remaining G5 → G6 → E → F.
Retain the named phases and report the G5 foundation as its own internal checkpoint.
G4 presentation and score-neutral operations may be prepared earlier; do not ship
history-bearing entry mutations before atomic qualification/completion reconciliation
and historical identity preservation exist. G6 configuration semantics should be
specified before dependent eligibility changes; configuration implementation can
remain later. No implementation sequence change is executed by this documentation.

### Recommended next implementation task

Authorize a bounded G2 friction pass: optional routine correction notes with automatic
attribution/history retained; remove duplicate acknowledgments in favor of one impact
confirmation; skip scoring preview only for demonstrably score-neutral changes;
shorten contextual copy. Preserve all existing permission, transactional, stale-state
and duplicate-credit safeguards. Do not fold history-bearing TBR mutations, new
historical award behavior or configurable challenge rules into this first task.
Use focused affected tests when implementation is authorized; no tests were run in G1.

### Remaining design decisions

These are details not resolved by the approved policy, not requests to reconsider it:
- Exact dependency-based score-neutral field classification and pending correction
  request lifecycle/conflict handling.
- Retention/supersession design for referenced entry replacement/removal; consequential
  schema proposals still require approval before implementation.
- Amount selection for a genuinely newly earned completion award after configuration
  changes, distinct from restoration at the original earned amount.
- Supported configurable external photo evidence modes and treatment of existing
  pending submissions after a setting change.
- Historical role/scope enforcement must preserve domain authority while removing
  lifecycle-only barriers; do not substitute a generic staff permission.

### G1 validation and boundaries

Reviewed documentation links, policy coverage and roadmap dependencies; whitespace
validation only. No application functionality, migrations, tests, Dev synchronization,
browser activity or production access. No commit, push, release or deployment.
Phase D interface acceptance remains on hold. Phase E and release preparation remain
on hold. The approved requirements are not represented as already implemented.

## G2 — Bounded correction friction pass — Complete / Local Only; user accepted

Routine notes optional; single preview/apply confirmation; conservative links/notes-only scoring-preview exemption. Conflicting-identity override notes and historical revocation reasons retained. No eligibility, authority, completion award or Reader permission changes authorized. Focused validation and Dev sync pending.

### G2 completion evidence — December 1, 2026

Implemented:
- Routine Immersive creation/revocation and TBR/BOTM correction notes are optional.
  Initial pending-audit missed-Immersive creation also accepts an empty note. Actual
  actor attribution and existing audit/history services remain. Rejection feedback,
  conflicting-identity override notes, historical revocation reasons and Recovery/
  destructive/security-sensitive safeguards remain required where applicable.
- Removed redundant Theme-removal, different-work, approved-book, Immersive and
  credit acknowledgment checkboxes from routine correction interfaces. Signed
  impact review plus the explicit Apply action is the confirmation. Existing
  direct-client confirmation fields remain accepted; missing/invalid/stale preview
  tokens still fail. Conflicting-identity warnings appear in the impact summary.
- Neutral-save exemption is deliberately restricted to reference URL, verification
  URL and review notes. The shared classifier ignores unchanged form values and
  selections but treats identity, dates, format, pages and actual qualification
  changes as consequential. Under the existing locks and authorization, neutral
  saves bypass scoring/matching reconciliation and preserve earned/pending state.
- Review notes now participate in signed correction state and before/after history,
  so concurrent notes cannot silently overwrite each other.
- Changed-only impact rows replace repetitive before/after totals. Correction copy
  and actions shortened. Updated association JS clears the hidden confirmation when
  editing invalidates a preview; script query version advanced to v3.
- Legacy Immersive-only review retains its authority/navigation and historical
  safeguards; redundant Active/Finalizing staff confirmation checkbox removed.

Runtime components (15): core/forms.py, book_workspace.py, immersive_corrections.py,
immersive.py, immersive_ui.py, submission_review_matching.py,
administrative_matching.py, submission_corrections.py, submission_management.py,
views.py; templates/core/includes/audit_protected_corrections.html;
templates/core/submission_editor.html, submission_edit.html, submission_credit.html;
static/js/submission_association.js. No models/migrations, eligibility predicates,
Reader permission rules, completion-award behavior or historical authority changed.

Focused validation:
- New core.test_g2_corrections: 17 distinct cases passed across targeted runs.
  Covered neutral-save isolation, truthful history/attribution, authorization,
  stale state, optional notes, preview rollback, duplicate Immersive prevention,
  routine revoke, explicit apply, book/audit/editor paths, Theme-removal selection
  validation, exceptional override note, historical revoke protection, tampered
  credit token and concise impact summaries.
- Updated and ran only 10 affected existing cases in staff qualification corrections,
  combined workspace, pending missed Immersive, submission management, association
  and editing modules. Updated expectations reflect optional notes, one confirmation
  and revised labels; retained rollback/history assertions. All 10 passed.
- Total: 27 distinct focused cases passing, 0 unresolved failures. Two earlier new
  test failures were fixture issues (non-conflicting sample identity and an
  unresolved RequestFactory route); fixed fixtures and reran only affected cases.
  No previous regression suite/full suite repeated. Existing local missing-staticfiles
  warning only. Django checks and migration drift clean; git diff --check passed.
- No browser automation or visual acceptance claimed.

Dev synchronization:
- Previous 820-file manifest and image/environment/mount/Compose configuration matched
  preservation before changes. Fresh SQLite-safe backup passed integrity/FK checks;
  affected source, configuration, runtime metadata and restoration instructions preserved.
- Backup: previous compact-TBR preservation directory /g2-corrections-20261201T181812Z.
  Local locator: /private/tmp/northbound-v115-a2/g2-corrections-backup.txt.
- Only 15 explicit runtime files copied; only northbound-dev/web recreated with
  unchanged project/mounts and --no-deps --pull never. No tests/docs/secrets/data copied.
- All 820 source hashes verified, six image-owned baseline files unchanged; image
  compatibility and existing development labels retained. Changed association JS
  served correctly for identity/gzip responses.
- HTTP health 200 OK; container running, restart count 0; no startup errors/warnings.
  No Docker healthcheck configured (unchanged). Empty migration plan; all 90 core
  migration records unchanged. All 73 Dev database tables unchanged, SQLite integrity
  OK and no FK errors; dedicated Dev database/media mounts unchanged.
- Discord gates disabled and saved global block retained; email/password-reset
  delivery disabled; worker flags off and no background workers running. No external
  messages sent. Verification: /private/tmp/northbound-v115-a2/g2-corrections-verification.json.

Scope/status: G2 Complete / Local Only; user acceptance received. No schema migration,
image build, new infrastructure, production access, commit/push, release or deployment.
G3 and later phases not begun. Phase D interface acceptance, E and F remain on hold.
Remaining broader product policies (historical correction access, completion award
reconciliation, Reader editing and challenge configuration) are intentionally deferred.

## G3A — Approved-book Reader descriptive edits — Complete / Local Only; user accepted

G2 user acceptance recorded. G3A only authorized; G3B and subsequent phases excluded.
Use existing Reader ownership/participation/lifecycle predicates and signed state.
Completion dates affect dated scoring and reward history, so changes need review.
Start dates, notes/links, normalized identity-preserving or canonical catalog text
corrections, and eligible manual-format corrections are evaluated server-side.
Existing prompt identity and match fingerprints must remain intact; no score or
qualification reconciliation. Focused tests and Dev verification pending.

### G3A completion evidence — December 1, 2026

G2 acceptance received and recorded. G3A implemented only; no G3B request workflow.

Behavior and safeguards:
- Existing Reader Edit Submission route now exposes a compact approved-book details
  form. Reader notes, reference links and valid reading start dates save directly;
  no reason, preview or staff approval. Notes/start date are visible on the owned
  submission detail page. Book-list action eligibility uses the same predicate.
- Title/author edits are accepted only when normalization preserves identity or
  text is corrected to the unchanged canonical catalog work, while preserving
  existing matching fingerprints and prompt identity evidence. Arbitrary replacement
  identities require review. Existing current prompt identity fields are read-only.
- Manual format edits are allowed only without affected Theme/Immersive/prompt
  qualifications; verified-edition formats remain read-only. Disabled fields are
  enforced server-side, including forged POSTs and exact stored-text preservation.
- Completion-date changes remain review-only: score_aggregation uses completed_on
  for dated totals; scoring/Immersive/prompt evidence records effective dates. A date
  change cannot be claimed score-neutral merely because the grand total is equal.
  Start dates may precede Challenge start but must not follow completion.
- Contextual messages direct changes needing review to staff. No unimplemented
  request action, automatic reapproval or new eligibility rule introduced.
- Shared Reader ownership/active account/Group/enrollment/Floater/Active-or-Finalizing
  boundaries reused. Historical Reader participation is not reopened. Actor refreshed
  and eligibility, signed actor/book state and strict field allowlist checked under
  existing Challenge/book locks. Unknown scoring/staff/qualification fields rejected.
- Saves update only eligible descriptive fields; no scoring/matching reconciliation.
  Approved Pages, status, original acceptance/selection evidence, reviewer/team
  attribution, qualifications, completion awards and scoring history remain unchanged.
- Existing submission.reader_edited history records actual Reader actor and before/
  after values atomically with the save. Existing Discord observation policy reused;
  no new event types or external delivery enabled. Stale and failed operations roll
  back; replays cannot duplicate history or credit.

Files: core/reader_submissions.py, reader_submission_views.py, views.py;
templates/core/reader_submission_edit.html, reader_submission.html;
core/test_reader_approved_details.py (new), targeted updated approved-editor assertion
in core/test_reader_submissions.py; docs/READER_SUBMISSIONS.md and this tracker.
No models, migrations, configuration, staff authority or completion-award changes.

Validation:
- 23 new focused G3A cases passed across targeted runs, plus 1 updated directly
  affected existing Reader editor case: 24 distinct passing cases, 0 unresolved
  failures. No previous regression suite/full suite repeated.
- Covered direct save/rendering, notes/links/start date, normalized/canonical text,
  manual/verified/qualified format, identity and completion-date review limitations,
  ownership, forged fields, cross-book tokens, stale staff changes, lifecycle and
  enrollment restrictions, replay/history rollback, clearing fields, pending editor
  compatibility, existing TBR/match/frozen evidence, all pending book qualification
  domains and earned prompt/completion history. Protected scoring records compared
  before/after. Disabled-field exact-text preservation explicitly verified.
- Initial fixture issues (cached pre-transition lifecycle state and missing borrowed
  prompt token helper) corrected; reran only affected cases. Expected isolated local
  missing-staticfiles warning only. No browser automation or visual acceptance claimed.
- Django checks clean; migration drift No changes detected; git diff --check passed.

Dev preservation/sync:
- Previous 820-file manifest and image/environment/mount/Compose settings unchanged
  before synchronization. Fresh SQLite-safe backup passed integrity/FK checks; source,
  runtime/config metadata and restoration instructions preserved.
- Backup: previous G2 preservation directory /g3a-reader-details-20261201T193000Z.
  Local locator: /private/tmp/northbound-v115-a2/g3a-reader-details-backup.txt.
- Only five runtime files transferred; only northbound-dev/web recreated using the
  unchanged project with --no-deps --pull never. No tests/docs/fixtures/secrets/data copied.
- All 820 mounted hashes verified, six image-owned baseline files unchanged, existing
  image/version labels retained. HTTP health 200 OK; container running/restart count
  0; no startup errors/warnings. Docker-healthcheck absence unchanged.
- Empty migration plan; all 90 core migration records and all 73 database tables
  unchanged from fresh backup. SQLite integrity OK, no FK errors; dedicated Dev
  data/media mounts unchanged.
- Discord environment gates disabled and saved global block retained; email and
  password-reset delivery disabled; worker flags disabled and no workers running.
  No real notifications/emails sent. Verification:
  /private/tmp/northbound-v115-a2/g3a-reader-details-verification.json.

Status: G3A Complete / Local Only; user acceptance received. G3B implementation awaits the decision checkpoint below; subsequent phases not begun. Phase D interface acceptance, E and F remain on hold. No schema migration,
image build, commit/push, release, production access or deployment performed.

## G3B — Resolved approval checkpoint (pre-implementation record)

G3A acceptance recorded. G3B was authorized conditionally: stop if consequential
schema changes or unresolved scoring policies are required. Focused static inspection
identified the following checkpoint; no functionality or migrations implemented.

Confirmed existing implementation:
- core/reader_submissions.py stores BOTM/TBR reader_request metadata inside match
  decision_evidence, with pending_review on the match itself. Prior decisions and
  qualifying matches block new requests. Suggestions are discarded when more than
  three exist. These are not general page/date/qualification correction records.
- core/models.py has domain claim/request records and AuditEvent, but no general
  Reader correction-request model retaining proposed values and independent review
  disposition. Repurposing earned/rejected claims as pending would change existing
  review state before approval. Treating audit JSON as an additional mutable queue
  would create a second workflow-state mechanism rather than reuse domain services.
- core/submission_corrections.py distinguishes recorded_pages → submitted_pages
  from approved_page_count → approved_pages; only the latter is the scoring basis.
- Existing earned prompt/date and frozen completion restrictions remain in
  submission_corrections.py and administrative_matching.py. G3B must surface these
  constraints rather than bypass them or implement G5A.

Approval requested before implementation:
1. Authorize a new durable ReaderCorrectionRequest model and schema migration.
   Recommended shape: protected book/Reader references, correction domain and
   proposed values, captured baseline state, independent request status and reviewer
   attribution/timestamps. Keep existing book/qualification/credit rows unchanged
   while pending. Use a database-enforced pending-request uniqueness boundary plus
   locked cross-domain/stale-state checks. Preserve decided requests rather than
   reopen or overwrite them. Exact field/constraint design to be reviewed before
   consequential migration application; no schema authored here.
2. Confirm page-approval semantics. Recommendation: requesting Recorded Pages must
   not implicitly overwrite independently approved page counts. Staff can explicitly
   select Approved Pages through existing authority in the single impact review;
   applying only Recorded Pages leaves Approved Pages unchanged. No automatic copying
   from Reader input into awarded credit should be inferred.

After approval, reuse existing signed correction/credit/Immersive/prompt services
for application; integrate pending requests into the existing unified Review Queue,
Needs Attention and Book Audit; preserve independent decisions and current credit.
Remove the suggestion-count cutoff, add scoped searchable selections and allow
fresh requests following prior decisions through the new request record, rather
than rewriting earned relationships. Existing eligibility/competition boundaries,
completion protections and notification policy remain; no G5A work authorized.

Work performed at this checkpoint: read-only inspection and tracker updates only.
No application changes, tests, migrations, Dev synchronization, browser automation,
production access, commits/pushes, release or deployment. G3B is Awaiting Approval,
not Complete. Phase D interface acceptance, E and F remain on hold.

## G3B — Resumed with approved checkpoint decisions — Complete / Local Only; user acceptance received

Owner approved a dedicated durable correction-request model and additive migration.
Recorded/Approved Pages remain independent: suggest requested pages only when current
values match; otherwise retain current Approved Pages by default, with explicit staff
adjustment. One impact summary/Approve action; pending requests do not alter credit.
G5A remains unauthorized; existing completion/historical protections retained.

### G3B completion evidence — December 1, 2026

Approved decisions implemented: dedicated durable requests/additive migration; independent
Recorded Pages and Approved Pages with the current-value-based suggestion rule and
one staff approval. PRODUCT_POLICIES.md and READER_SUBMISSIONS.md updated. Earlier
checkpoint recommendations are historical; the subsequently approved page defaults govern.

Implementation:
- ReaderCorrectionRequest retains protected book/Reader/reviewer references, original
  values, immutable proposal/baseline, requested/decided timestamps, status, optional
  decision note and append-only decision history. Database uniqueness permits one
  pending request per book/correction type. Decided records cannot be reopened or
  rewritten; a fresh request may follow rejection or withdrawal.
- Reader-owned Active/Finalizing approved books can request Recorded Pages, completion
  dates and Theme/Immersive/BOTM/TBR/Bingo/Scavenger book qualifications. Existing
  approval, qualifiers and credit stay unchanged while pending. Scoped searchable
  BOTM/TBR choices have no three-candidate cutoff; prior decisions are not a veto.
  Scavenger photos remain excluded and unchanged.
- Queue and Needs Attention count each authorized request task, grouping all domains
  under the same book. Book Audit has independent request cards. Approve/Reject never
  submits unrelated audit decisions. Current/proposed page values and calculated
  impact are shown together; Approved Pages remain staff-editable with automatic
  read-only impact refresh. Default values follow the explicit owner policy; no
  Reader-requested value is applied before staff approval.
- Approval token binds actor, immutable request/status, current book/configuration/
  participation/Team state, options and impact. Changed inputs or state invalidate
  approval. Fresh staff review can resolve an existing proposal after unrelated
  updates; Reader resubmission is not mandatory. Rejection needs no scoring preview
  and changes no qualification or credit. Routine notes optional; existing exceptional
  identity-override safeguards retained. History records actual actors for decisions
  and Reader withdrawals.
- Existing correction/credit/Immersive/Theme/prompt services perform all applications.
  Provider-free request orchestration uses a private transaction-aware correction
  path; it explicitly forbids catalog/provider lookups within the outer transaction.
  Whole request/application/audit changes roll back together on failure. Previews use
  rolled-back savepoints and do not persist audit/outbox/history changes.
- A new pending TBR reference is recognized by the existing individual-entry guard;
  resolve/withdraw that request before changing its target. Unrelated entries retain
  their identities/positions. This is request-reference integration, not G4/G5A entry
  correction/reconstruction work.
- Legacy match-request records/review services remain intact for pending submissions
  and existing service compatibility. Approved Reader HTTP paths create durable
  requests rather than repurpose match review records. No historical backfill.
- Existing eligibility, operation-specific scope, self-review, captured rates,
  scoring and frozen protections retained. A request cannot bypass a frozen TBR/BOTM
  completion award or silently invalidate earned prompt identity. Existing explicit
  prompt correction behavior retains earning/completion evidence. No new G5A powers.

Runtime files (19): core/models.py; migrations/0091_reader_correction_requests.py;
reader_corrections.py (new); reader_submissions.py, reader_submission_views.py;
submission_corrections.py, personal_tbr.py, review_queue_presentation.py,
review_attention.py, views.py, urls.py, submission_review_matching.py,
submission_activity.py; templates/core/reader_correction_request.html (new),
includes/correction_request_review.html (new), reader_submission.html,
reader_submission_edit.html, submission_review.html; static/js/reader_corrections.js
(new). Tests/docs not transferred to Dev.

Focused validation:
- 43 request/domain/HTTP/event cases in core.test_reader_corrections plus 1 additive
  migration case in core.test_reader_correction_migration: 44 distinct Django cases
  passed across targeted runs. 3 new Node cases passed (stale-token invalidation,
  out-of-order impact responses and failed refresh safety). Total 47 distinct focused
  cases passing; no unresolved failures. No previous regression suites repeated.
- Covered both page defaults and explicit staff override; pending-credit preservation;
  stale/options/replay/concurrent-domain state; request conflicts/withdrawal/new requests
  after decisions; scope/ownership/Team transfer; independent Theme/Immersive/BOTM/TBR/
  prompt decisions; preserved captured rates/earning evidence; frozen blocks; photo
  separation; current and prior client routes; queue/attention/navigation; read-only
  previews, transactional rollback and truthful immutable history. Transport-mocked
  event test verified no preview events, one existing Immersive approval event,
  deduplicated retries and no new revocation notification type. No real delivery.
- Tests exposed Theme label detection and non-JavaScript audit routing defects; fixed
  and affected cases passed. Other failed attempts were incomplete/wrong synthetic
  fixtures (including accidental frozen single-book BOTM completion); fixtures corrected
  and rerun narrowly. Source changes to current-state token binding were rechecked with
  targeted stale-input, sequential-domain and Team-transfer cases.
- Migration 0091 test downgraded an isolated synthetic DB to 0090, seeded a legacy book,
  applied the one CreateModel operation, checked unchanged book rows/new empty table/
  pending uniqueness, and restored latest migration leaves in finally.
- Django checks clean, migration drift No changes detected, JS syntax and git diff
  --check passed. Existing local missing-staticfiles warning only. No browser automation,
  desktop/mobile geometry or interface acceptance claimed.

Dev preservation, migration and verification:
- Before changes, all 820 prior source hashes and image/config/environment/mounts
  matched preservation. Preserved source/config/runtime and a fresh integrity/FK-checked
  SQLite backup. Stopped only Dev web; took a second immediate pre-migration SQLite-safe
  backup. Ran only migration core.0091 in a one-off Dev process with outbound sockets
  blocked and all delivery/worker flags verified disabled. No production services used.
- Preservation: previous G3A directory /g3b-reader-requests-20261201T201657Z. Local
  locator: /private/tmp/northbound-v115-a2/g3b-reader-requests-backup.txt. Includes
  source-before.tar/manifests, database.sqlite3, database-before-migration.sqlite3,
  database-after-migration.sqlite3, migration-process.log, migration-verification.json
  and RESTORE.md. Private permissions retained; no artifacts/secrets committed.
- Verified all 73 pre-migration tables: existing business rows unchanged; exactly one
  new request table (empty), one core migration row, one content type and four related
  Django permission rows, with only expected metadata sequence increments. No old
  migration rewritten, data backfilled, production data copied or Dev records reset.
- Transferred 19 runtime files (five new), preserved ownership/modes and read-only
  source mounts; recreated only northbound-dev/web with --no-deps --pull never.
- All 825 mounted hashes verified. All 74 tables unchanged since the verified
  post-migration snapshot; SQLite integrity OK, no FK errors. 91 core migrations,
  empty migration plan and no drift. Six image-owned baseline files compatible and
  unchanged; existing image/revision/version labels intentionally retained.
- HTTP health 200 OK; container running/restart count 0; no startup errors/warnings.
  Docker healthcheck absence unchanged. New JS and relevant assets served with exact
  identity/gzip hashes. Dedicated Dev database/media mounts unchanged.
- Discord environment gates disabled and saved global block retained; email/password
  resets disabled; worker flags off and no background workers running. No real messages.
  Verification: /private/tmp/northbound-v115-a2/g3b-reader-requests-verification.json.
- Restore notes preserve any newer request/data history before a database rollback;
  additive schema can remain with older source. Do not blindly reverse migrations or
  restore an older DB over later Dev writes. No image rebuild/new infrastructure needed.

Status at G3B completion: Complete / Local Only; user acceptance subsequently received.
The completion limitations below are superseded by G5A; identity restrictions and deferred browser/
responsive acceptance. Phase D interface acceptance, E and F remain on hold. No
commits, pushes, publication, release preparation, production access or deployment.

## G5A — Shared completion-award reconciliation — Complete / Local Only

G3B acceptance recorded. G5A only authorized: explicit qualification corrections may
revoke/restore associated completion bonuses atomically. Restoration retains original
earning amounts/attribution; genuinely new awards use applicable configured amounts.
Existing award identities/calculators reused for TBR, BOTM, Bingo and Scavenger Hunt;
no schema change required for G5A. G5A user acceptance received based on focused
automated validation; G4A separately authorized below. G4B/G5B remain unauthorized.

### Implementation and validation evidence — December 1, 2026

- Reused Personal TBR, BOTM and prompt completion calculators. Shared transactional
  boundaries validate original award amounts, dates, attribution, frozen sets and
  scoring provenance, and record earned/revoked/restored audit receipts. Qualification
  changes, dependent completion activity and receipts roll back together on failure.
- Restoration reactivates the original award/source, including zero-value awards;
  genuinely new identities use existing configured earning rules. Configuration-only
  changes do not reprice earned awards. Unrelated credit and previous receipts remain.
- Existing correction previews and G3B request confirmation include completion bonus
  subtotals and Reader total. Stable award identities and earning dates participate in
  signed request impacts. No extra confirmation stage or interface redesign added.
- Runtime files: new core/completion_reconciliation.py and includes/completion_impact.html;
  administrative_matching.py, submission_corrections.py, reader_corrections.py,
  personal_tbr_completion.py, botm_completion.py, prompt_scoring.py, models.py
  (audit labels only), and six existing correction/impact templates. Total 15 files.
- 20 distinct focused G5A tests passed, zero failures. Runs: 11, 6, 1, 1, then 2
  (the final run repeated one affected G5A case). No previous regression suites rerun.
  Covers TBR/BOTM/Bingo/Scavenger revoke/restore, mixed photo/book completion, new
  awards, zero awards, changed configuration, attribution/history, unrelated credits,
  signed impacts/date staleness, duplicate prevention, preview non-mutation, rollback,
  unchanged authorization/lifecycle and mocked Discord policy (no new event types).
- Django checks clean; migration drift: No changes detected; git diff --check clean.
  No schema/data migration. No browser automation or broader integration validation.

### Dev synchronization and preservation

- Prior 825 source hashes and image/config/environment/mounts matched preservation.
  Preserved private source/config/runtime snapshots and integrity/FK-checked SQLite
  backup; after stopping only Dev web, took a second SQLite-safe pre-restart backup.
- Backup locator: /private/tmp/northbound-v115-a2/g5a-completion-backup.txt; remote
  directory is the G3B preservation directory /g5a-completion-20261201T213857Z.
  RESTORE.md documents recovery. Preserve later Dev writes before any DB restoration.
  No backups, databases or secrets committed.
- Updated 15 runtime files (two new); only northbound-dev/web restarted with
  --no-deps --pull never. All 827 mounted source hashes verified; ownership, modes,
  read-only source mounts and dedicated /srv/appdata/northbound-dev data mount retained.
- All 74 database tables unchanged from the quiescent backup; SQLite integrity OK,
  zero FK errors; 91 core migrations, empty plan, no drift. No migration applied.
- HTTP health 200 OK; running, restart count 0, no startup errors/warnings. Existing
  absence of Docker healthcheck unchanged. Six image-owned baseline files compatible;
  image/revision label and runtime v1.1.4-dev-f8ac2a6 baseline label retained intentionally.
- Discord environment gates disabled, saved global block retained; email and password
  reset delivery disabled; worker flags off and no background workers running.
  No real external messages sent. Verification record:
  /private/tmp/northbound-v115-a2/g5a-completion-verification.json.

Remaining boundaries: malformed/missing/orphaned/explicitly voided earning evidence
requires authorized repair; no automatic reconstruction. Existing earned-set identity
and role/lifecycle restrictions remain; G4/G5B will address their separately authorized
workflows. No new historical correction powers, commits, pushes, releases, production
access or deployment. G5A Complete / Local Only; user acceptance received based on focused automated validation.


## G4A — Resolved history/schema approval checkpoint (pre-implementation record)

G5A user acceptance recorded based on focused automated validation. G4A authorized
only; stopped at the explicitly required consequential schema/history checkpoint.

Verified current constraints:
- PersonalTBRBook has no retirement/supersession state; unique list/position and
  list/catalog-book constraints include all rows. D2 replacement/removal deletes
  the old row. PersonalTBRMatch, BookSubmission.selected_tbr_book and frozen
  PersonalTBRCompletionAwardBook references use PROTECT. Deleting or rewriting
  referenced identities would lose or reinterpret preserved evidence.
- PersonalTBRCompletionAward is one-to-one with the list; its fingerprint and
  frozen children identify the original nine entry IDs. The completion calculator
  and G5A guards preserve that evidence. A revised nine-book set cannot currently
  become complete without either a restoration rule or a new award identity design.
- Descriptive display fields already exist and may support score-neutral edits,
  but the full replace/remove workflow requires the shared retention decision first.

Approval proposal (not implemented):
1. Add explicit entry retirement and optional supersession linkage, retain old rows
   and references, and scope position/catalog uniqueness and current-list queries to
   current entries. Replacement creates a new identity at the same available position;
   removal retires the old identity. Existing rows remain current through an additive
   migration. No submission or historical match is deleted.
2. Decide completion semantics after a revised list is completed: recommended one
   completion entitlement per list, restoring the original amount/date/attribution,
   with separate current qualification evidence rather than rewriting the original
   earning set. A genuinely new list with no earned award uses current configuration.
   Alternative: new set is a new earning identity, requiring versioned awards and an
   explicit rule preventing overlapping bonuses. Owner approval required.

No application changes, migrations, tests, Dev synchronization or restarts performed
for G4A. Existing work preserved. Production not accessed. Awaiting the schema and
completion-history decisions above; G4B/G5B, browser validation and broader suites
not begun.


## G4A — Ordinary referenced/completed entry management — Complete / Local Only

Owner approved both checkpoint proposals: historical retirement/supersession schema
and one restored completion entitlement per list. PRODUCT_POLICIES.md updated.
G4A only implemented; G4B/G5B, lifecycle authority expansion and browser automation
remain excluded. Previous A–D/G work preserved.

- PersonalTBRBook adds retirement timestamp/actor and predecessor linkage. Current
  manager/related list queries exclude retired entries; unfiltered base/all_objects
  manager preserves historical FK resolution. Conditional current-entry uniqueness
  permits replacements at the same position without renumbering unrelated entries.
- Existing D2/D3 mutation engine reused with unchanged authorization and lifecycle
  predicates. Referenced entries (including Reader selections, correction requests,
  completion snapshots and supersession chains) are retained. Original submissions,
  Reader intent and match decisions remain; affected qualification activity and TBR
  provenance are reconciled via existing reward services. Retired targets cannot be
  selected or approved through ordinary matching clients.
- History-bearing descriptive edits update display fields, preserving matching
  snapshots and earned credit. Replacement creates a new identity; removal frees
  its current slot. Retired entries are excluded from capacity, progress, suggestions
  and ordinary selection interfaces, including the Platform directory count.
- G5A transaction/receipt guards reused. Original completion snapshots/fingerprint,
  amount, effective date and source attribution remain immutable. Separate current
  completion evidence records revised entry IDs and qualifying matches. The existing
  one-to-one award is revoked/restored, never duplicated or repriced.
- Ordinary list-first Edit/Replace/Remove actions replace the protected-page detour.
  Score-neutral saves need no scoring confirmation; credit changes show Reader total
  and completion-bonus impact in one signed confirmation on the existing form. Notes
  optional; actor/history automatic. Preview rollback, actor/state binding and current
  authorization are rechecked server-side.
- Runtime files (10): core/models.py, personal_tbr.py, new staff_tbr_entries.py,
  new migrations/0092_tbr_entry_retention.py, completion_reconciliation.py,
  personal_tbr_completion.py, personal_tbr_rewards.py, matching_resolution.py,
  views.py, templates/core/reader_tbr_entry.html. Local tests: test_tbr_retention.py.
- Final focused run: 19 passed, zero failures (6.838s), including legacy entry/award
  migration preservation; no previous suites rerun. Initial implementation issues
  with restored confirmation state and an in-memory retirement flag were corrected;
  two invalid fixtures were corrected. Final run covers all G4A cases together.
- Coverage: descriptive credit preservation; referenced removal/replacement; restored
  original entitlement after configuration change; original snapshots/provenance;
  pending Reader references and durable requests; retired-target exclusion; stable
  positions and uniqueness; supersession chains; stale/actor-bound confirmation;
  duplicate prevention; preview non-mutation and rollback; ordinary HTTP confirmation;
  Platform access, restricted Host scope and unchanged Reader/historical locks.
- Django checks clean; migration drift: No changes detected; whitespace clean.
  Migration 0092 adds retained-state/evidence fields and changes current-only unique
  constraints. No scoring backfill or historical amount recalculation. Dev migration
  and post-synchronization verification completed below.


### G4A Dev preservation, migration and final verification — December 1, 2026

- Previous 827 source hashes, Compose configuration, environment, image and mounts
  matched the verified G5A preservation state. Private snapshots preserved affected
  source/config/runtime and a SQLite-safe integrity/FK-checked database backup.
  After stopping only Dev web, took an immediate pre-migration SQLite-safe backup.
- Applied only core.0092_tbr_entry_retention in a one-off Dev process with outbound
  sockets blocked and all delivery/worker flags verified disabled. Compared all
  74 tables before/after: every original business column/value preserved; only new
  retention/evidence defaults and one migration row added. No new model/permission
  records, scoring backfill or production data. SQLite integrity OK, zero FK errors.
- Preservation locator: /private/tmp/northbound-v115-a2/g4a-tbr-retention-backup.txt;
  remote directory is the G5A directory /g4a-tbr-retention-20261201T223155Z. Contains
  source-before.tar/manifests, runtime/config, database.sqlite3, immediate
  database-before-migration.sqlite3, database-after-migration.sqlite3, migration
  logs/verification and RESTORE.md. No artifacts or secrets committed.
- One staging-script generation error failed before remote changes; fixed before
  synchronization. The backed-up synchronization/migration then passed.
- Updated 10 distinct runtime files (two new), only northbound-dev/web restarted
  with --no-deps --pull never. A final two-file receipt-detail refinement records
  descriptive page/cover changes and requested values; its affected G4A test passed
  (1 test, 0 failures), in addition to the final 19-test module run. No old suites.
- Final receipt refinement preserved another source/database snapshot under
  /g4a-history-receipts-20261201T223300Z. Locator:
  /private/tmp/northbound-v115-a2/g4a-history-receipts-backup.txt.
- All 829 final mounted source hashes match; all 74 tables unchanged since the
  final quiescent backup. 92 core migrations, empty plan, no migration drift;
  Django system checks clean and git diff --check clean.
- HTTP health 200 OK; container running, restart count 0, no startup errors/warnings.
  Docker healthcheck absence unchanged. Six image-owned files verified compatible.
  Existing baseline image/version/revision labels intentionally retained; no rebuild.
- Dedicated /srv/appdata/northbound-dev data mount and read-only source mounts
  unchanged. Discord environment delivery gates disabled and saved GUI block retained;
  email/password-reset delivery disabled; worker gates off and no background workers.
  No real external notifications or emails. Final verification record:
  /private/tmp/northbound-v115-a2/g4a-history-receipts-verification.json.

Rollback compatibility: after retirement operations exist, older source does not
understand retained entries. Do not roll source back alone or reverse the schema
over retained history. Prefer a forward fix; a matching source/database restore
requires preservation of subsequent writes and explicit consideration of data loss.
RESTORE.md records this restriction and verified backup locations.

G4A Complete / Local Only; user acceptance received. Existing malformed earning
evidence still requires authorized repair; historical authority remains unchanged.
No browser automation, G4B/G5B work, previous regression suites, commits, pushes,
release preparation, publication, production access or deployment.


## G4B — Staff Book and qualification usability — Complete / Local Only

Phase D and G4A user acceptance received and recorded. G4B only authorized. Reuse
existing book workspace, G2 corrections and G5A/G4A history safeguards. No schema,
permission, eligibility, historical authority or photo-workflow changes planned.
Focused validation and backed-up Dev synchronization completed below; user acceptance pending.


### G4B implementation and focused evidence — December 1, 2026

- Ordinary Book Management now opens the unified audit/edit workspace when
  authorized. Historical/removed books retain the existing read-only overview and
  guarded restoration path. Existing direct routes and specialized edition tools
  remain available. Removed duplicate qualification navigation/override explanations.
- Current statuses remain visible; qualification controls use Add, Change, Remove
  and Leave unchanged. Current TBR/BOTM removal resolves the current relationship
  server-side, without requiring a destination selection. New Add actions reuse
  existing Restore internally for previously reversed relationships. Empty eligible
  lists show an unavailable state. Authorized TBR management links reuse G4A.
- Themes, Bingo and Scavenger Hunt book prompt controls remain in the workspace
  using existing correction forms/services. Inline links open the appropriate local
  controls; unchanged selections are omitted from correction inputs. Finalized
  matching cards already represented by current credit controls are not duplicated;
  pending matching decisions and Reader correction requests remain available.
- Proven score-neutral descriptive corrections save directly. The existing domain
  simulation compares full before/after scoring/qualification impacts; signed apply
  rechecks the resulting impact and stale state. No edition, selection or earned
  qualification decision is inferred by this shortcut. Existing notes/links fast
  path retained. Scoring/qualification changes use one concise summary/confirmation
  with G5A completion impacts; optional routine notes and automatic attribution remain.
- Existing authorization, lifecycle, identity-override exceptions, rejection reasons,
  captured historical rates/amounts, transactions and duplicate protections retained.
  Book removal/restoration retains existing destructive safeguards. Photo submissions
  remain separate and are excluded from the book prompt choices. No schema changes.
- Runtime components (10 distinct): core/book_workspace.py, submission_corrections.py,
  submission_workspace.py, views.py; includes/audit_protected_corrections.html and
  new includes/workspace_impact.html; submission_review.html,
  submission_qualifications.html; static/css/submission_workspace.css and
  static/js/submission_workspace.js. Existing domain scoring services reused.
- Focused G4B validation: 18 distinct cases now passing, zero outstanding failures.
  No previous regression suites or already passing tests rerun unnecessarily.
  Coverage includes default workspace/actions, direct neutral saves, changed/stale
  scoring confirmation, TBR removal, prior-decision restoration, BOTM Add/Change/Remove,
  Immersive Add/Remove and captured rates, Theme addition with independent pending
  claims, book-only prompt selection and revoke/restore, pending Reader request
  preservation, neutral-save race rejection, server-side destination validation,
  historical/Reader permission boundaries and guarded book state routes.
- Resume point: 15 distinct cases had passed; the outstanding BOTM case failed
  because its new fixture referenced a nonexistent Challenge-wide bonus field.
  Corrected it to per-book bonus_pages and supplied required page_count_snapshot;
  reran only that case successfully. One additional guarded-navigation compatibility
  case passed. Earlier radio rendering/required-destination issues and stale fixture
  assumptions were resolved in the affected four cases; all are recorded as passing.
- Django checks clean; migration drift: No changes detected; JavaScript syntax and
  git diff --check clean. No browser automation or broader suites.

### G4B Dev synchronization

- Verified prior 829 source hashes and unchanged image/Compose/environment/mounts.
  Initial backup hit SQLite's pathname length limit in the nested preservation chain
  before source/runtime/database changes. Retained incomplete artifacts and used the
  shorter private /srv/docker/northbound-dev/g4b-preservation-20261201T232055Z path.
- Preserved affected source, configuration/runtime metadata and integrity/FK-checked
  SQLite-safe backups, including a quiescent backup after stopping only Dev web.
  Updated 10 runtime files (one new); restarted only northbound-dev/web with
  --no-deps --pull never. No migration, schema/data rewrite or image rebuild.
- Initial verification: all 830 source hashes matched; 74 database tables unchanged;
  SQLite integrity OK, zero FK errors; 92 core migrations and empty plan. HTTP 200,
  no startup errors/warnings; image/environment/mounts unchanged. Six image-owned
  baseline files compatible. Existing version/image labels retained intentionally.
- CSS/JavaScript identity and gzip responses matched source, including the changed
  submission_workspace.js. Discord environment gates disabled, saved global block
  retained; email/password resets disabled; background worker gates off and no workers.
- Final two-file refinement preserves access to existing guarded removal/restoration
  after the default navigation change. Its focused test passed; final synchronization
  and verification results are recorded below. No real external messages, production
  access, browser automation, G5B work, commits, pushes or release preparation.


### G4B final completion evidence

- The guarded book removal/restoration navigation case passed (1 test). A final
  attribution-boundary case passed (1 test): changing completion dates retains the
  single confirmation because Approved Pages move between reporting periods even
  when aggregate totals are unchanged. Total: 18 distinct G4B cases passed, zero
  outstanding failures. Previously passing suites were not repeated.
- Final refinement backups remain under the short primary G4B preservation path:
  /final-state-links-20261201T232237Z/period-attribution-20261201T232427Z. SQLite-safe
  backups passed integrity/FK checks. Source/runtime/configuration preserved before
  each targeted update. Only Dev web restarted; no migration or new workers.
- Final verification: 830 source hashes match; all 74 tables unchanged from the
  final quiescent backup; SQLite integrity OK, zero FK errors. 92 core migrations,
  empty plan, no drift. Django system checks, JavaScript syntax and whitespace clean.
- HTTP health 200 OK; container running, restart count 0; no startup errors/warnings.
  Image/environment/mounts unchanged, six image-owned baseline files compatible.
  Dedicated Dev database and read-only source mounts retained. Identity/gzip asset
  hashes match, including changed workspace CSS and JavaScript.
- Discord environment gates disabled and saved global block retained. Email and
  password-reset delivery disabled. Background worker flags disabled and no workers
  running. No real messages sent. Production never accessed.
- Primary backup locator: /private/tmp/northbound-v115-a2/g4b-book-usability-backup.txt.
  Final backup locator: /private/tmp/northbound-v115-a2/g4b-complete-backup.txt.
  Final verification: /private/tmp/northbound-v115-a2/g4b-complete-verification.json.
  RESTORE.md/source manifests and SQLite backups preserve recovery readiness; do not
  discard subsequent Dev writes during any restoration. No backup artifacts committed.

G4B Complete / Local Only, awaiting user acceptance. No schema migration or unresolved
scoring-policy decision. Verified Hardcover edition changes and destructive book
state changes retain their existing specialized safeguards/routes. No browser
automation or visual acceptance claimed. G5B/E/F and production remain unauthorized;
no commits, pushes, image publication, release preparation or deployment performed.


## G5B-1 — Staff historical correction authority — Complete / Local Only

G4B provisionally accepted, with manual interface validation deferred to Phase E.
Policy 4 authorized for ordinary corrections only: scoped staff through Completed;
Archived corrections require Platform Administrator authority. Reader submission,
registration and participation gates remain unchanged. No schema change planned.
G5B-2/Recovery redesign and G6 excluded. Focused validation and Dev synchronization completed below; user acceptance pending.


### G5B-1 implementation and focused evidence — December 1, 2026

- Shared staff_correction_window is lifecycle-only: Active/Finalizing/Completed for
  existing authorized staff; Archived requires an active Platform Administrator.
  Domain-specific role, Group/Challenge/Team, owner oversight and self-review
  predicates remain in place and are rechecked after locks. Existing TBR planning
  access remains. Generic challenge_history_locked is unchanged for configuration,
  registration and unrelated management.
- Ordinary book edits and TBR/BOTM credit corrections use the same signed correction
  services in historical stages. G4A retained-entry operations and G5A transactional
  completion reconciliation remain authoritative. Book void/restoration preserves
  existing destructive confirmation and attribution/evidence guards. Explicit
  archived book/Immersive corrections synchronize only the authorized affected
  Immersive award path; automatic archived recalculation remains blocked.
- Existing Immersive percentages remain captured; approved-page corrections use
  those rates. Existing Theme percentage snapshots, per-book source history and
  original completion award amounts/dates/attribution remain. Historical first
  prompt/photo qualification uses captured selection points, failing closed for
  missing evidence; no historical rate backfill or blanket recalculation.
- Prompt availability takes explicit staff actor context; default Reader availability
  remains closed historically. Model-level Photo mutation guards recognize the same
  already-authorized correction/review/credit actors. Photo corrections and credit
  transitions remain on ordinary Photo management, separate from book prompts.
- Existing Reader correction requests can be decided historically by their existing
  domain-authorized staff without enabling Reader request creation or editing.
  Review Queue/Needs Attention expose eligible historical qualification, request
  and Photo tasks with aligned task totals. Pending regular book initial approval
  remains under its existing separate lifecycle/acceptance safeguards; ordinary
  historical book queue tasks target already-approved books.
- Reader book/photo creation, Reader editing/TBR locking, registration and
  participation lifecycle checks remain unchanged. No enrollment, Challenge status
  or Team assignment is reopened or rewritten by these permission changes. Missing
  or inconsistent earning/attribution evidence still requires authorized repair.
- 24 distinct focused G5B-1 tests passed, zero outstanding failures; only affected
  failed fixtures/cases were retried. No previous regression suites rerun. Coverage:
  historical book edits and ordinary forms; Active/Finalizing/Completed/Archived
  role matrix; restricted Team scope; inactive/Reader denial; TBR retention and
  entitlement; TBR reverse/restore; Immersive staff attribution and captured-rate
  recalculation; Theme captured percentages; prompt/photo captured points; Photo
  completion amount and accepted Team evidence; existing request decisions; stale
  lifecycle tokens; guarded legacy void; queue/attention alignment and Reader locks.
- Focused assertions verified captured Immersive 20% survives changed 99% config,
  earned Theme 20% survives changed 99% config, and the original Photo completion
  bonus 100 restores after config becomes 900. Original source rows and accepted
  Team evidence remain. Model-level Photo historical gate discovered by testing
  was corrected using existing authorized actor markers, not a generic staff bypass.
- System checks clean; migration drift: No changes detected; whitespace clean. No
  schema/data migration, Recovery redesign, browser automation or G6 configuration.
- Runtime components (21 existing files): permissions, administrative_matching,
  personal_tbr, book_workspace, immersive_corrections, immersive, prompt_reservations,
  prompt_scoring, photo_submissions, photo_actions, photo_review, matching_resolution,
  submission_review_matching, reader_corrections, submission_corrections,
  submission_workspace, views, reader_submissions, review_attention, prompt_models;
  templates/core/review_queue.html. Local focused tests: test_historical_correction_authority.py.

### G5B-1 Dev preservation and synchronization

- Verified the prior 830-file mounted source manifest plus unchanged image, Compose,
  environment and mounts. Preserved affected source/config/runtime and SQLite-safe
  integrity/FK-checked backups; took a second quiescent backup after stopping only
  northbound-dev/web. No database reset, migration or production-data copy.
- Primary preservation: /srv/docker/northbound-dev/g5b1-preservation-20261201T235102Z.
  Locator: /private/tmp/northbound-v115-a2/g5b1-historical-corrections-backup.txt.
  Preserved manifests, source archive, configuration/runtime settings, database
  backups and RESTORE.md retain recovery readiness; preserve later writes on restore.
- Synchronized 20 existing runtime modules, then the final queue-context refinement
  (views, photo action comment and existing queue template; 21 distinct files overall).
  Restarted only Dev web with --no-deps --pull never. No image rebuild or workers.
- Initial post-sync verification passed all 830 hashes, all 74 database tables
  unchanged, SQLite integrity OK/zero FK errors, 92 core migrations and empty plan.
  HTTP 200, no startup errors/warnings, image/mounts/environment unchanged; six
  image-owned files compatible. Existing baseline version/revision labels retained.
- Discord environment gates off and saved global block retained; email/password
  resets disabled; worker flags off and no background workers. No real messages sent.
  Final queue-context preservation and verification are recorded below.


### G5B-1 final verification and checkpoint

- Final preservation directory:
  /srv/docker/northbound-dev/g5b1-preservation-20261201T235102Z/queue-context-20261201T235305Z.
  Locator: /private/tmp/northbound-v115-a2/g5b1-final-backup.txt. Source/configuration
  and SQLite-safe backups are verified; no backup artifacts or credentials committed.
- Final verification record:
  /private/tmp/northbound-v115-a2/g5b1-final-verification.json. All 830 mounted hashes
  verified. All 74 database tables unchanged from the quiescent backup; integrity OK,
  zero FK errors. 92 core migrations, empty plan, no migration drift; system checks
  clean. git diff --check clean. No schema/data migration or historical backfill.
- HTTP health 200 OK; running, restart count 0; no startup errors/warnings. Existing
  lack of Docker healthcheck unchanged. Image/configuration/environment/mounts
  preserved, six image-owned files compatible; baseline labels intentionally retained.
- Dedicated Dev database and read-only source mounts unchanged. Discord environment
  delivery gates disabled and saved global block retained; email/password resets
  disabled; worker flags off and no workers running. No real external messages.
- G5B-1 Complete / Local Only; user acceptance received based on focused automated validation. G4B remains provisionally
  accepted, with manual interface validation deferred to Phase E. Existing missing
  evidence/initial approval safeguards remain; no new Recovery powers or Reader
  lifecycle access. G5B-2, G6, E and F not begun or authorized by this checkpoint.
  No browser automation, previous regression suites, commits/pushes, publication,
  release preparation, production access or production deployment.


## G5B-2 — Exceptional Recovery usability — Complete / Local Only

G5B-1 acceptance recorded. G5B-2 only authorized: route equivalent routine work to
ordinary management, simplify presentation and collapse diagnostics. Repair services,
exceptional/destructive/security safeguards and all legacy POST routes retained.
Focused validation and Dev synchronization completed below; G6/Phase E remain unauthorized.


### G5B-2 completion evidence — December 1, 2026 (America/New_York)

- G5B-1 acceptance recorded, based on focused automated validation. G4B remains
  provisionally accepted with manual interface validation deferred to Phase E.
- Recovery now presents ordinary book, TBR and Group management first. Book, Theme
  claim, matching and TBR pages link directly to their existing management contexts.
  Routine removal/restoration controls are no longer the primary Recovery actions.
- Exceptional record repair, reconciliation, reconstruction and permanent deletion
  remain available. No repair service, POST route, domain capability, permission or
  scoring operation was removed. Recovery-only source rebuilding, malformed-record
  repair, identity overrides and reconstruction are not treated as routine equivalents.
- Proven-equivalent unused manual TBR title GETs redirect to ordinary single-entry
  Edit, removing unnecessary Recovery preview/reason/typed-confirmation/password
  stages for that routine task. The ordinary service retains actor history, signed
  stale state, entry identity, unrelated entries and registration.
- Equivalence is deliberately narrow: catalog/edition links, source URLs, supersession,
  references, completion earning evidence, inconsistent normalization/display fields
  or unavailable ordinary authority retain the repair path. Explicit ?repair=1 and
  existing POST clients retain the original guarded title repair. This is navigation,
  not a scoring-service replacement or a global confirmation relaxation.
- Advanced record diagnostics, tier descriptions and reconstruction/deletion details
  are collapsed by default; invalid repair POSTs reopen their forms. Destructive
  execution confirmations still show impact, required reason, exact target and
  password/backup safeguards as before. Read-only diagnostics do not require new
  acknowledgments. Technical terms and repeated explanatory text reduced.
- Retired TBR identities remain visible in read-only diagnostics. Current selected
  counts exclude retired rows, matching ordinary management. No renumbering,
  submission changes, scoring changes, history rewrites or new repair powers.
- Changed runtime files (13): core/views.py; new core/recovery_presentation.py;
  templates/core/advanced_recovery.html, recovery_submission_detail.html,
  recovery_tbr_detail.html, recovery_tbr_list.html, recovery_theme_claim.html,
  recovery_match.html, recovery_provenance_detail.html, recovery_challenge_detail.html,
  recovery_confirmation.html, recovery_theme_detail.html, recovery_botm_book_detail.html.
  Local focused tests: core/test_recovery_usability.py.
- Validation: 14 distinct focused cases passed, zero failures (batches 10 + 3 + 1).
  No previous suites rerun. Covers all retained dashboard domains, direct management
  links, equivalent ordinary title save, successful guarded legacy repair, denied
  invalid confirmation/password, required destructive reasons and reauthentication,
  non-equivalent/corrupted-evidence fallback, retired identity visibility/current
  counts, read-only GETs, error disclosure, balanced details and Root-only access.
- Django checks clean; migration drift: No changes detected; git diff --check clean.
  No schema/data migration, browser automation or visual acceptance claimed.

### G5B-2 Dev preservation and verification

- Prior 830 source hashes and image/Compose/environment/mounts matched the verified
  G5B-1 baseline. Preserved source/config/runtime and SQLite-safe integrity/FK-checked
  backups, including a fresh quiescent backup after stopping only Dev web.
- Preservation: /srv/docker/northbound-dev/g5b2-preservation-20261202T000916Z.
  Locator: /private/tmp/northbound-v115-a2/g5b2-recovery-backup.txt. Private source
  archive/manifests, configuration/runtime metadata, SQLite backups and RESTORE.md
  preserve recovery readiness. Do not overwrite later Dev writes during restoration.
  No backups, databases or secrets committed.
- Synchronized 13 runtime files (one new); restarted only northbound-dev/web with
  --no-deps --pull never. No migrations, image rebuild, additional services or workers.
- Verified all 831 mounted hashes. All 74 database tables unchanged from the
  quiescent backup; SQLite integrity OK, zero FK errors. 92 core migrations, empty
  migration plan, no drift; system checks clean. HTTP health 200 OK, running, restart
  count 0; no startup errors/warnings. Existing Docker healthcheck absence unchanged.
- Image/configuration/environment/mounts unchanged; six image-owned baseline files
  compatible. Existing version/revision labels intentionally retained. Dedicated
  Dev database and read-only source mounts preserved; served asset hashes verified.
- Discord environment gates off and saved global block retained; email/password
  resets disabled; background worker flags off and no workers running. No real
  external messages sent. Verification record:
  /private/tmp/northbound-v115-a2/g5b2-recovery-verification.json.

G5B-2 Complete / Local Only; user acceptance received based on focused automated validation. No remaining blocker or new
policy/schema decision. Exceptional capabilities retain their existing safeguards
where ordinary management is not equivalent. G6, Phase E and release preparation
not begun. No commits, pushes, image publication, production access or deployment.


## G6A — Resolved configuration-transition checkpoint (pre-implementation record)

G5B-2 acceptance recorded based on focused automated validation. G6A only authorized:
Challenge-level Exclusive/Non-exclusive, default Exclusive for existing and new
Challenges, with independent eligibility/credit and no retroactive reinterpretation.
Stopped before application/schema implementation under the user's explicit rule:
"Stop for approval if unresolved scoring or configuration-transition policies arise."

Verified transition dependency:
- prompt_reservations.assert_tbr_allowed and assert_bingo_allowed currently reject
  coexistence unconditionally. PersonalTBRMatch.clean calls that guard on qualifying
  saves; matching_resolution.synchronize_domain rechecks it during ordinary book
  reconciliation. A simple flag toggle back to Exclusive would therefore block
  revalidation/restoration of an already-earned dual qualification.
- Preserving currently approved dual credit is explicitly approved. What happens
  when a previously earned side is revoked/voided and later restored after the
  Challenge becomes Exclusive is not yet specified, nor is grandfathering of
  pending, unearned dual selections. These decisions affect safe eligibility guards
  and any historical evidence used to distinguish restoration from a new grant.

Recommended transition policy for owner approval (not implemented):
1. Preserve existing earned dual qualifications through a return to Exclusive,
   including routine revalidation; configuration changes perform no credit mutations.
2. Permit explicit restoration of the same previously earned qualification
   relationships, retaining original evidence and amounts. New/different qualification
   relationships remain subject to current Exclusive rules.
3. Apply the current setting to pending/unearned decisions; do not automatically
   approve, reject, remove or rescore them when configuration changes.

No application/model/migration changes, tests, Dev synchronization or restart were
performed for G6A. Existing work, Dev and production remain unchanged by this
checkpoint. The additive setting migration/configuration and targeted implementation
will resume after the transition decision. G6B/G6C and Phase E remain unauthorized.


## G6A — Approved configurable exclusivity — Complete / Local Only

All proposed transition rules approved: retain earned dual credit, restore the same
earned relationships using historical evidence, apply current rules to new/different
relationships and pending/unearned decisions, with no automatic status changes or
scoring reconciliation on a mode-only save. PRODUCT_POLICIES.md updated. Additive
migration 0093 implemented; focused validation and backed-up Dev synchronization verified below.
G6B/G6C remain unauthorized.


### G6A implementation and validation — December 1, 2026

- Added default-Exclusive Challenge setting `bingo_tbr_exclusive` in existing TBR
  configuration. Legacy configuration POSTs preserve the existing setting; invalid
  choices fail validation. Existing configuration role/lifecycle restrictions remain.
- Shared `core/bingo_tbr.py` policy used by Reader submissions/requests, staff
  matching/reviews/corrections, prompt model guards, historical matching and the
  missing-match diagnostic. Non-exclusive allows independent qualifications without
  relaxing either domain's ownership, eligibility or duplicate-credit constraints.
- Returning to Exclusive retains earned relationships. Restoration requires the
  same entry/claim identity and historical evidence; new/different relationships and
  pending/unearned qualifications use current rules. Setting-only saves do not run
  matching/scoring/completion reconciliation or change pending review decisions.
- Existing provenance and prompt earning receipts retain original amounts and
  attribution. TBR earning audit receipts preserve relationship evidence including
  zero-point qualifications without modifying frozen correction/void snapshots.
  Late-approval receipts wait for captured historical rates rather than current
  configuration. No historical rate backfill or automatic qualification recalculation.
- Signed audit/correction state includes current exclusivity; configuration changes
  invalidate stale previews. Reused transactional matching, review, correction and
  G5A completion reconciliation. No new external notification types or delivery.

Changed components (G6A only): `core/models.py`, new `core/bingo_tbr.py`, additive
`core/migrations/0093_bingo_tbr_exclusivity.py`, `core/prompt_reservations.py`,
`core/prompt_models.py`, `core/matching_resolution.py`,
`core/submission_review_matching.py`, `core/late_approval.py`,
`core/submission_corrections.py`, `core/reader_submissions.py`,
`core/reader_corrections.py`, `core/administrative_matching.py`,
`core/personal_tbr_rewards.py`, `core/forms.py`, `core/views.py`,
`core/management/commands/report_missing_personal_tbr_matches.py`,
`templates/core/challenge_signup_settings.html`, new
`core/test_bingo_tbr_exclusivity.py`, Product policies and this tracker.

Focused validation: **30 distinct G6A tests passed, 0 unresolved failures** across
four targeted runs. Initial 19-case run passed 18 with one incorrect test field;
the next nine-case run passed eight (including the corrected case) with one invalid
restricted-Host fixture. The following four-case run passed the corrected fixture,
new captured late-rate case and two directly affected rate/restoration cases. Final
new two-case run passed consolidated pending audit and Reader TBR correction request.
No previous phase regression suites were repeated. Two fixture errors were corrected;
no failed assertion was weakened. Local staticfiles-directory warning is unchanged.

Coverage includes Exclusive defaults, Reader dual submission, independent staff
review and Reader requests, same-relationship restoration, different relationship
rejection, zero-point evidence, pending status preservation/current eligibility,
stale audit/preview/request rejection with rollback, duplicate prevention, mode-only
save isolation, legacy POST compatibility, restricted Host/Reader configuration
boundaries, Completed/Archived correction authority, original TBR/Bingo completion
entitlements and rates, and additive migration preservation/defaults. Local Django
system check: 0 issues; migration drift: none; `git diff --check`: clean.

Dev synchronization and migration:
- Verified Dev source/configuration/image/environment/mounts unchanged against the
  G5B-2 preservation before writing. New private preservation directory:
  `/srv/docker/northbound-dev/g6a-preservation-20261202T010629Z`.
  Affected source archive hash-verified; Compose/runtime settings preserved securely;
  SQLite-safe backups before and immediately before migration passed integrity/FK
  checks. Restoration guidance retained in `RESTORE.md`; no secrets in Git.
- Transferred only 17 affected runtime files. All **833** mounted-source file hashes
  verified. Stopped/restarted only `northbound-dev/web` with unchanged A2 Compose
  configuration, no dependency/image pull or other service operation.
- Applied only additive `core.0093_bingo_tbr_exclusivity`. All old columns/rows in
  **74 tables** preserved; existing Challenge flags default to Exclusive; only one
  migration record added. **93 core migrations**, no pending migrations/drift.
  Post-migration SQLite backup and live database matched across all tables after
  restart; integrity OK and no FK errors. Dedicated Dev data mount unchanged.
- HTTP `/health/`: **200 OK**. Django system check: 0 issues. Container running,
  restart count 0, no startup errors/warnings. Six image-owned compatibility hashes
  and 12 identity/gzip asset responses verified. Existing v1.1.4 image label/runtime
  version discrepancy remains documented; no image rebuild required.
- Discord environment gates disabled and saved global GUI block retained. Email and
  password-reset delivery disabled. All delivery/Hardcover/Challenge/backup workers
  remain disabled and absent. No real messages/emails sent. Production not accessed.
- Local verification evidence: `/private/tmp/northbound-v115-a2/g6a-exclusivity-verification.json`;
  backup locator: `/private/tmp/northbound-v115-a2/g6a-exclusivity-backup.txt`.

No unresolved G6A blocker. Manual interface validation was not performed (excluded).
Awaiting user acceptance; G6B/G6C, Phase E and release/publication/production work
remain unauthorized. No commit, push, image/release build or production deployment.


## G6B — Configurable external photo evidence — Complete / Local Only

G6A acceptance recorded based on focused automated validation. Policy 6 authorized:
Required/Optional Challenge setting, default Required, remove Reader attestation,
retain supplied-URL validation, all role/lifecycle/scoring safeguards and separate
photo workflow. No automatic data or decision changes on configuration saves.


### G6B implementation and validation — December 1, 2026

G6A accepted by the user based on focused automated validation. G6B only implemented;
G6C, Phase E and release/production work remain unauthorized.

- Added Challenge `scavenger_photo_evidence_required`, default True for existing
  and new Challenges. Required/Optional control appears only in existing Scavenger
  Hunt category configuration, with existing Challenge-wide permissions, editable
  lifecycle stages, signed state and automatic change attribution. Legacy service
  and form submissions omitting the setting preserve its current value.
- Required validates a Discord message URL for new Photo submissions, initial
  approvals and evidence/prompt corrections; Optional permits no URL. Supplied URLs
  always retain existing HTTPS Discord-message validation. The pre-G6B behavior
  required a Reader checkbox but allowed a blank URL; the new setting now explicitly
  controls the URL requirement. Existing evidence URLs are not replaced or removed.
- Removed Reader attestation checkbox and misleading Reader-confirmation display.
  New forms do not fabricate attestation. Retained historical Boolean/acceptance
  evidence unchanged and immutable; optional legacy service argument remains accepted.
  Existing staff review verification/attribution and all role/scope/lifecycle guards
  remain. Photos stay separate from Book Audit; no native uploads/new providers.
- Setting-only saves do not touch submissions, prompt category revisions, claims,
  statuses, receipts or awards. Existing blank-link records remain intact; pending
  approvals/corrections enforce current Required policy. Prior earned credit may be
  voided/restored using the original receipt without rejudging it under a later
  evidence setting. No automatic scoring, completion reconciliation or decisions.
- Photo review/management/configuration signed state includes the setting. Services
  lock/reload Challenge configuration and reject stale/invalid operations atomically.
  Missing Required evidence is explained on review with an authorized Add link action.

Changed runtime: `core/models.py`, `core/prompt_models.py`,
`core/photo_validation.py`, `core/photo_submissions.py`, `core/photo_forms.py`,
`core/photo_views.py`, `core/photo_review.py`, `core/photo_actions.py`,
`core/prompt_configuration.py`, `core/prompt_views.py`,
`templates/core/photo_form.html`, `templates/core/photo_detail.html`,
`templates/core/photo_review.html`, and new migration
`core/migrations/0094_scavenger_photo_evidence_policy.py`.
Tests: new `core/test_photo_evidence_policy.py` plus affected attestation assertions
in `core/test_scavenger_photo_foundation.py` and `core/test_scavenger_photo_reader.py`.
Original link-free fixtures explicitly select Optional; default-Required behavior is
covered independently. PRODUCT_POLICIES.md records the implementation semantics.

Validation: **30 distinct focused tests passed, 0 failures** (27 new G6B cases and
three directly affected existing cases). Runs: 22/22; 5/5; 5/5, with two approval
cases repeated only after strengthening their affected model-level save guard.
No previous regression suites repeated. Coverage: Required/Optional forms/services
and HTTP submissions, no mandatory Reader attestation, supplied-URL validation,
legacy configuration omission, signed stale review/correction/configuration,
permissions/historical authority, setting-only data isolation, original attestation
retention, independent Photo scoring/deduplication, correction preview rollback and
history, previously earned restoration, and migration preservation/defaults/constraints.
Local Django check: 0 issues; migration drift: none; whitespace check: clean.
Existing local missing-staticfiles-directory warning unchanged. No browser automation.

Migration and Dev:
- 0094 adds the default-Required Challenge field and removes only the obsolete
  `photo_reader_attested` constraint. Existing attestation values remain; ownership,
  participation, approval-verification and removal-state constraints remain intact.
  No data backfill, status changes, award recalculation or destructive migration.
- Confirmed Dev source/config/image/environment/mounts unchanged against G6A
  preservation before writing. Private preservation:
  `/srv/docker/northbound-dev/g6b-preservation-20261202T011821Z`.
  Affected source archive hash-verified; runtime/Compose configuration preserved.
  SQLite-safe current and immediate pre-migration backups passed integrity/FK checks;
  post-migration backup verified. RESTORE.md documents matched source/database
  restoration: old code/constraint does not support new unattested submissions, so
  do not roll back source alone or down-migrate over later history/writes.
- Transferred only 14 runtime files; verified **834 mounted-source hashes**.
  Applied only `core.0094_scavenger_photo_evidence_policy`; all old columns/rows in
  **74 tables** preserved, all existing Challenges default Required, one migration
  record added. **94 core migrations**, empty pending plan, no drift. Removed
  attestation check verified; approval verification check retained. Live Dev database
  matched post-migration backup after restart; integrity OK, 0 FK errors.
- Only `northbound-dev/web` stopped/restarted using unchanged A2 configuration;
  no dependencies, image pull/rebuild or other services. Container running, restart
  count 0; HTTP `/health/` **200 OK**, 0 startup errors/warnings, Django 0 issues.
  Dedicated `/srv/appdata/northbound-dev:/data` mount unchanged. Six image-owned
  compatibility hashes and 12 identity/gzip asset responses verified. Existing image
  revision/version-label discrepancy unchanged, no new compatibility requirement.
- Discord environment gates off and saved GUI global block retained. Email and
  password reset off. Delivery/Hardcover/Challenge/backup workers disabled and absent.
  No external messages/emails sent. Production services/data not accessed.
- Evidence: `/private/tmp/northbound-v115-a2/g6b-photo-evidence-verification.json`;
  backup locator `/private/tmp/northbound-v115-a2/g6b-photo-evidence-backup.txt`;
  focused logs `g6b-initial-tests.log`, `g6b-attestation-and-ui-tests.log`,
  `g6b-correction-preview-tests.log` in the same private temporary directory.

No unresolved G6B blocker or transition decision. Awaiting user acceptance; manual
interface validation remains deferred to separately authorized Phase E. G6C not
started. No commit, push, publication, release build or production deployment.


## G6C — Remaining interface cleanup — Complete / Local Only

G6B acceptance recorded based on focused automated validation. Bounded residual
copy/control cleanup only; accepted domain services and policy boundaries preserved.
Phase E and browser automation remain unauthorized.


### G6C implementation and verification — December 1, 2026

G6B acceptance recorded based on focused automated validation. Targeted residual
cleanup completed without reopening accepted domain implementations or redesigning
pages:
- Removed obsolete “Phase 1 / scoring not operational” prompt-configuration notice;
  shortened frozen-prompt, registration configuration/agreement and Group catalog
  guidance. Configured rules, question locks, agreement acceptance and token scopes
  are unchanged. Reader bonus history now uses “Bonus Pages” rather than technical
  modifier terminology; underlying earning records and amounts unchanged.
- Legacy Immersive oversight: routine historical revocation notes optional, matching
  approved policy and service behavior. Initial approval/rejection uses the decision
  button without a redundant acknowledgment checkbox. Retained required Reader-facing
  rejection explanation, withdrawal confirmation and existing historical earned-credit
  revocation confirmation. Scope, lifecycle, self-review, transaction, attribution,
  frozen amounts and service eligibility unchanged; origin/navigation untouched.
- TBR Reader/detail/legacy-route and staff lists: removed duplicate full-capacity
  paragraph (selection count retained), hid internal position labels, renamed collapsed
  setup summaries “Full-list setup”, and made existing metadata-refresh actions compact
  with “Refresh cover” / “Refresh details”. Stable identities/positions, covers, statuses,
  individual actions, protection reasons, start/registration/confirmation information
  and completion amounts retained. Other metadata-refresh entry points unchanged.
- Rejection-notice acknowledgment now reads “Dismiss”; optional dismissal remains a
  recipient-only CSRF-protected POST. Viewing still does not dismiss notices, change
  decisions or remove rejection history. Contextual help shortened.

Runtime files (12): `core/immersive_ui.py`; templates `core/immersive_action.html`,
`core/prompt_settings.html`, `core/challenge_signup_settings.html`,
`core/group_edit.html`, `core/personal_tbr_detail.html`, `core/reader_tbr_edit.html`,
`core/staff_challenge_tbr.html`, `core/includes/tbr_entry_list.html`,
`core/includes/metadata_refresh_action.html`, `core/needs_attention.html`,
`core/challenge_participant_detail.html`.
Tests: new `core/test_residual_usability.py`, affected dismissal assertion in
`core/test_reader_rejection_attention.py`, and a valid Required-mode evidence URL in
shared `core/test_review_queue_grouping.py` synthetic Photo fixture (missed by G6B;
no production or application data changed).

Focused validation: **16 distinct cases passed, 0 unresolved failures** (15 new and
one directly affected existing case). Initial run: 11 passed, five failed/errored;
corrected synthetic confirmed-list/provenance assumptions, supplied required evidence
in the old Photo fixture, and applied the same copy cleanup to the separate Reader
legacy-route template. Reran only those five cases: **5/5 passed**. No passing cases
or previous regression suites rerun. Coverage includes actual authenticated rendered
pages, unchanged read-only state/entry IDs/positions, lifecycle lock/action visibility,
configuration security guidance, optional historical notes with credit history and
actor preservation, required rejection reasons, unauthorized review denial, withdrawal
confirmation and nondestructive notice viewing. No browser automation performed.
Local system check: 0 issues; migration drift: none; `git diff --check`: clean.
Existing missing-local-staticfiles warning unchanged. No schema migration required.

Dev: verified source/config/image/environment/mounts unchanged against G6B
preservation before writes. New private recovery directory:
`/srv/docker/northbound-dev/g6c-preservation-20261202T014144Z`.
Affected source archive hashes checked, Compose/runtime settings preserved securely,
SQLite-safe current and stopped pre-restart backups passed integrity/FK checks;
RESTORE.md retained. Transferred only the 12 runtime files; restarted only
`northbound-dev/web` with unchanged configuration/no dependencies or image pull.
All **834 source hashes** verified. **74 database tables unchanged** against the
pre-restart backup; integrity OK, no FK errors. **94 core migrations** unchanged,
no pending migrations/drift. Dedicated Dev data mount unchanged. HTTP health **200
OK**, Django 0 issues, no startup errors/warnings, restart count 0. Six image-owned
compatibility hashes and 12 identity/gzip asset responses verified. Existing image
label/runtime revision discrepancy unchanged; no rebuild needed.

Discord environment gates disabled and saved global block retained; real email and
password reset disabled; delivery/Hardcover/Challenge/backup workers disabled and
absent. No external messages sent. Evidence:
`/private/tmp/northbound-v115-a2/g6c-usability-verification.json`, backup locator
`g6c-usability-backup.txt`, focused logs `g6c-initial-tests.log` and
`g6c-final-affected-tests.log` in the same private temporary directory.

No new policy decision or blocker required for this bounded cleanup. Destructive
Recovery/security checks and configured Challenge restrictions retained. No new
features, scoring/eligibility/permission changes, commits, publication, release build
or production access. Awaiting user acceptance. Manual interface verification and
Phase E remain separately authorized work; Phase E not started.


## Phase H — Community requirements, read-only investigation — December 1, 2026

G6C acceptance recorded. Phase E paused pending discussion of H1/H2/H3 for v1.1.5.
Only this tracker updated. No runtime files changed, tests/checks executed, browser
work, Dev synchronization, remote access, outbound messages or production access.
Findings below are static code verification, not delivery/runtime validation.
H implementation, migrations, infrastructure/image changes and deployment are NOT
authorized. Recommendations and defaults below require implementation approval.

### H1 — Individual Game visibility

Requirement: independent Hide until opening / Hide after closing, both False by
default. Preserve dates/timezone, participation, staff management and rewards; prevent
Reader direct-URL access while hidden.

Verified architecture:
- `core/models.py:Game`: starts_at/ends_at, is_active (retirement), positive maximum
  reward and end-after-start constraints. No date-based visibility flags.
- `core/forms.py:GameForm`: existing date widgets/local input formats.
  game_create/game_edit in `core/views.py` use ZoneInfo(month.group.timezone).
- `_games_view_context`, game_list/game_detail enforce Challenge access/games_enabled;
  only can_operate_challenge (Hosts/Platform Administrator) grants management.
  Reader Game detail currently has no date visibility check.
- `month_detail` separately builds game_preview and game_more_count using all Games;
  filtering the Games list alone would leak names/counts here.
- Routes: game-list, game-detail, game-create/edit/active-toggle/delete,
  game-reward-apply/void; templates game_list/detail/form and month_detail.

Recommendation: additive False-default Game Boolean fields and existing GameForm
controls. One shared scoped visibility predicate/query using aware timezone.now:
recommend opening inclusive, closing exclusive (hide before starts_at / at-or-after
ends_at). Apply to both list sections, Challenge previews/counts and direct detail
lookup (404 recommended). Management bypass uses existing operation-specific Game
authority, not a generic staff flag. Do not overload is_active or alter award/entry
eligibility. Game dates become display gates only when the relevant option is on.

Decision: confirm exact close boundary and whether hidden previews should also be
available to non-managing staff (Floaters/Team Leaders currently cannot operate Games).
Default recommendation: preserve current manager authority, no new staff powers.
Validation: all four flag combinations, opening/closing equality, timezone/DST,
direct URL, preview counts, restricted Host management, retired/disabled Games,
unchanged award eligibility/history and default-preserving migration.

### H2 — Direct Team Game awards

Requirement: Assign to Team (new, once to competitive Team total), Team Members,
Challenge Members, Individual. No Reader score or artificial Reader changes.

Verified architecture:
- `GameRewardApplication.TargetType.TEAM` currently means distribute amount to each
  eligible Team Reader; CHALLENGE distributes to eligible Challenge Readers; READER
  is individual. Preserve these stored values and their existing earned receipts.
- `core/game_rewards.py`: preview_game_reward/apply_game_reward resolve frozen
  recipients; unique application idempotency_key rejects conflicting reuse. Each
  GameRewardRecipient owns one participant-specific ModifierProvenance source.
  Direct awards cannot safely reuse this participant-required provenance model.
- GameRewardApplyForm and game_reward_apply/detail/void templates expose existing
  options and confirmation/history. `_validate_target_scope` and
  visible_game_reward_applications enforce restricted Host Team boundaries.
- `void_game_reward` requires recipient provenance; simply creating an application
  without recipients would produce an unvoidable/incomplete historical record.
  Ordinary grants are Active/Finalizing; ordinary void is history-locked, while
  Recovery has explicit Game retire/reactivate, reward void/restore/recreate.
  `core/recovery_domain.py`, recovery scoring services and Recovery views must learn
  the new record type before it can be safely created.
- `score_aggregation.challenge_team_totals` sums attributed Reader totals only.
  Team lists and Challenge standings call it. `views.team_detail` independently
  sums report_rows (current/retained Reader contributions), so changing only the
  central aggregator would leave Team totals inconsistent.
- `recaps.py` (Chronicle/Wrapped) uses central Team totals for standings/team_points,
  but Reader/group reading score cards sum personal scores. Wrapped slides/exports
  consume these projections (`recap_slides.py`, `recap_exports.py`). Preserve that
  distinction and represent Team-only bonus contributions explicitly.
- Current Community Discord result reports announce published results, not numeric
  Team Game totals (`discord_community.py`). There is no current Game-award event
  category in discord_events/scheduling. Do not add award notifications implicitly.
  Any future numeric Team report should use the same competitive-total projection;
  Reader Rumble and individual/reading metrics must never inherit Team-only credit.

Recommendation: additive distinct stored target (e.g. team_direct); keep existing
team target meaning Team Members, with clear labels for all four options. Reuse the
application's actor, amount/name/maximum snapshots, idempotency and transaction.
Create a dedicated one-to-one Team Game credit receipt/ledger containing fixed Team,
effective date and frozen scoring evidence; validate linkage to its application.
No GameRewardRecipient or personal ModifierProvenance for the direct branch.
Extend target-coherence constraints, preview/apply/void, Recovery restore/recreate,
protected deletion and history projections together. Do not just skip recipient
validation. Add Team-only active credit exactly once to competitive aggregation;
base-only/Reader totals remain unchanged, and member transfers do not move that credit.
Period filtering uses the existing Group-local effective-date convention.

Migrations: additive target/constraint update and Team credit model; no old target
renaming, recipient conversion, historical rate backfill or existing-award recalculation.

Decisions: one direct application per Game/Team or multiple intentional grants with
separate request IDs; empty/archived Team eligibility; retain existing Game historical
correction limits or explicitly extend them; exact presentation of Team-only points
in filtered Team views and Challenge/Group Chronicle/Wrapped competitive summaries.
Recommend clear separate Team-bonus component, no fake Reader or inflated reading pages.
Validation: amount applied once, all four modes, idempotent/conflicting/concurrent
requests, rollback, restricted Host targets, empty Team policy, base/bonus filters,
period boundaries, transfers/departures, standings and Team-detail parity, historical
receipt amount/actor retention, void/restore/recreate and protected deletion, unchanged
Reader totals/Reader Rumble, Chronicle/Wrapped/Discord projections and old awards.

### H3 — Team Reader Rumble Discord notifications

Requirement: Edit Discord Notifications alongside Edit Team / Manage Team Leaders;
per-Team enablement, encrypted destination, schedule, slots, independent base/bonus
inclusion, zero-score inclusion and previous-message deletion. Requested roles:
Platform Administrators, scoped Hosts/Floaters/Team Leaders (own Team only).

Verified reusable architecture and gaps:
- `templates/core/includes/team_identity_header.html` owns the requested action row;
  team_detail in views.py supplies existing Team management and Rumble permissions.
- `reader_rumble.py:can_generate_reader_rumble/build_reader_rumble` checks Reader-score
  visibility and Host restrictions. It ranks active/current Team Readers using
  challenge_score_totals, public names and inherited branding. Current slots are
  5/10/15/20/25. `bonuses=False` means base only; True means base+bonus. There is no
  bonus-only/both-off mode. Preserve independent H2 Team awards outside Reader rows.
- Actual renderer is `static/js/reader_rumble.js` (1080x1350 Canvas PNG), with DOM,
  Image loading, fonts/branding, timezone timestamp, preview/download. Python builds
  data, not pixels. Empty rows currently produce no PNG. No server renderer exists.
  requirements.txt/Dockerfile include Pillow but no Node Canvas or Chromium/Playwright.
- GroupDiscordNotification, DiscordReportSchedule/Delivery/Generation and
  DiscordManualDelivery store Group Community/Moderator endpoints, schedules,
  unique slots/request IDs, attempts/status, webhook fingerprints and known message
  IDs. Current schedule uniqueness is (Group configuration, destination), so adding
  a single Team destination would collide/isolate incorrectly across Teams.
- `discord_notifications.py` validates/encrypts webhooks and sends JSON via urllib;
  no actual binary attachment path. Existing “multipart pages” comments concern
  multiple message pages, not multipart/form-data image uploads.
- `discord_scheduling.py` supplies timezone/DST calculations, cooldowns and persisted
  claims before I/O. `run_discord_scheduler` is the dedicated existing report worker;
  do not use Challenge lifecycle scheduling or enable any worker during development.
- `discord_manual.py`, `discord_cleanup.py`: sanitized failure diagnostics, validated
  message-ID capture and post-success replacement of known prior generations.
  Cleanup checks endpoint fingerprint, gates, exact receipts and bounded retries.
- Existing Group configuration/manual/schedule services allow only Group Owners and
  Platform Administrators. Calling them directly would deny Hosts/Floaters/leaders;
  relaxing their Group-wide predicate would incorrectly grant unrelated access.
- `discord_policy.py` enforces global override and Dev gates at transport time;
  `discord_eligibility.py` recognizes only Community/Moderator Challenge consent.
  A Team-scoped consent/delivery policy is required, not a generic unscoped payload
  fallback or an impersonated superuser to run the renderer.

Recommended H3A boundary — configuration and permissions only:
- Add Team-isolated configuration/schedule and delivery/generation receipts, preferably
  dedicated models reusing shared validators/time/transport/claim helpers rather
  than overloading Group destination rows. Add unique Team endpoint, request/slot
  identity, revision, encrypted webhook and scoped cleanup message tracking.
- Shared Team predicate for UI + save/test/manual + delivery authorization: requested
  roles within existing Challenge/Team scope, restricted Hosts checked first, leaders
  own Team only; preserve existing Group Owner authority without exposing other
  Teams/Group webhooks. Reauthorize server-side on application. Reject cross-Team IDs.
- Recommend initial disabled notifications/schedule; reuse current slot/frequency
  options and Group timezone. Separate base and bonus switches. Configuration and
  test/manual/status controls may be laid out in H3A, but do not fake working graphic
  delivery before H3B. No real delivery or worker activation during H3A.

Recommended H3B boundary — actual renderer, attachment and delivery:
- Extract actual Canvas drawing into a shared callable renderer used by the existing
  manual page and an isolated server render adapter, retaining visual/branding logic.
  Headless Chromium can preserve the actual Canvas implementation, but introduces
  dependency/image/runtime changes requiring explicit approval. Pillow rewrite would
  be a second renderer and does not satisfy actual-renderer reuse by itself.
- Add guarded multipart PNG upload with existing HTTPS/no-redirect URL checks,
  payload size/time limits, global/Dev and Team consent rechecks immediately before
  POST, safe response handling and capture of known message IDs. Never accept an
  arbitrary rendering URL or leak webhook secrets into browser assets/render logs.
- Reuse existing dedicated report worker via Team dispatch, pure scheduling helpers,
  durable once-per-slot/manual claims, safe rate limits, uncertain-send handling and
  delivery status. Serialize each Team/stream replacement; delete only that Team's
  recorded previous messages on the same endpoint after complete new success.
  Webhook change/disable/race must not trigger deletion at a different destination.
  Keep Community/Moderator/manual/test histories and other Team generations separate.

Migrations: Team configuration/schedule, Team manual/scheduled delivery and generation
tracking; exact model split to be finalized at H3A approval. No existing destination
rewrites or initialized outbound jobs.
Decisions: server-render dependency/image approach; slot limits and default values;
reject both scoring switches off (recommended), bonus-only wording; empty-result
skip versus message; automatic lifecycle windows/archived Teams; public posting of
private Reader-score data (Team consent versus publication controls); scheduler
behavior if configuring staff loses authority; whether manual posts replace scheduled
ones (recommend tests never delete real reports); Group Owner/Moderator scope beyond
explicit requested roles. These are not silently decided here.
Validation: full role/Host-restriction matrix on GET/POST/test/manual/scheduler;
webhook encryption/redaction, stale/config/disable races, global/Dev/Challenge gates,
timezone/DST/deduplication and cooldowns, uncertain send/rollback, roster/scoring modes
and zero/empty results, shared renderer PNG/branding/long names/slot parity, attachment
errors/limits, exact Team/destination cleanup isolation, leadership transfers and
no change to Community/Moderator reports or H2/Reader scoring. Use fake transport and
synthetic fixtures; real Dev notifications remain prohibited.

### Proposed ordering and approval checkpoints

H1 independently first (smallest isolated change); H2 as one coherent scoring/history
unit after its decisions; H3A after scope/consent/schedule decisions; H3B only after
render-runtime approval and H3A. H3A can otherwise proceed independently of H2 because
Reader Rumble uses personal scores. Stop after each approved implementation boundary.
Phase E remains paused until these requirements, implementation boundaries and
acceptance are resolved. No implementation or validation claimed by this investigation.


## H1 — Game visibility — Complete / Local Only

H1 only authorized. Inclusive opening/exclusive closing, both switches default off;
existing Game management authority and scoring unchanged. PRODUCT_POLICIES.md updated.
H2/H3 remain unauthorized; Phase E remains paused.


### H1 implementation and verification — December 1, 2026

H1 only implemented. Added `Game.hide_until_opening` and `hide_after_closing`, both
False by default, to the existing Game form with approved labels. Shared
`core/game_visibility.py:visible_games` uses existing `can_operate_challenge` for
management bypass and aware timestamp comparisons for Readers. With both enabled,
visibility is [starts_at, ends_at); either flag also works independently. Existing
Group-timezone form handling retained. Applied the same filter to active/retired
Game listings, Challenge previews and more counts, and Game detail (404 while hidden).
No generic staff bypass: Hosts/Platform Administrators retain existing management;
Floaters/Team Leaders/Group Owners without Game management do not gain hidden access.
Games disabled/retired behavior, award eligibility, participation, recipients,
historical awards and scores unchanged. PRODUCT_POLICIES.md documents the behavior.

Changed runtime (5): `core/models.py`, `core/forms.py`, `core/views.py`, new
`core/game_visibility.py`, and new additive migration
`core/migrations/0095_game_visibility_windows.py`. Tests: new
`core/test_game_visibility.py`. No templates or existing scoring services changed.

Focused results: **17 distinct cases passed, 0 test failures**. Initial H1 run
16/16; after the Dev sequence finding below, ran only the two affected migration
cases (one existing plus one new): 2/2. No prior regression suites repeated.
Coverage: all four flag combinations; microsecond-before/exact-opening/exact-closing
and subsequent boundaries; spring/fall DST instants; hidden direct URLs and active/
retired lists; zero/all/partial Challenge preview counts; existing root/Host and
restricted-Host management; no other staff expansion; disabled/retired Games;
Group-timezone form save and actor audit; default-off creation; unchanged reward
preview, personal/Team scores and frozen provenance; additive row preservation and
SQLite deleted-ID preservation. Local check 0 issues; migration drift none;
whitespace check clean. Existing local missing-staticfiles warning unchanged.

Dev preservation and migration:
- Verified source, image, environment, mounts and Compose configuration unchanged
  against G6C preservation before changes. Private backup directory:
  `/srv/docker/northbound-dev/h1-preservation-20261202T043941Z`.
  Affected source archive hash-verified; Compose/runtime settings and SQLite-safe
  current/immediate-pre-migration backups preserved, integrity/FK checks passed.
- Applied only 0095 (two additive False-default Game fields). Existing columns and
  rows across **74 tables** preserved; only one migration record added. Dev Game
  table was empty, so defaults were additionally validated using populated local
  migration fixtures. No award/scoring recalculation or data backfill.
- Unexpected but resolved: SQLite's standard AddField table rebuild reset the empty
  Game table's allocator from 1 to 0. Preservation verification stopped completion
  before restarting Dev. Added a migration-local AddField safeguard preserving the
  SQLite Game sequence across both forward/backward table rebuilds (other databases
  retain standard behavior). New focused test proves no reuse of deleted Game IDs.
  Dev 0095 was already applied, so it was not rolled back/reapplied: restored only
  the allocator to its verified original value 1 through the Dev container database
  owner, then synchronized the tested migration safeguard. A direct host attempt was
  read-only and made no write; no file permissions or credentials changed. Original
  post-migration/pre-repair backup and migration source retained alongside all backups.
  All old sequences restored/preserved except the expected migration counter increment;
  all application rows/credit/history remained unchanged. RESTORE.md explains recovery
  and warns that older source ignores hide flags (no source-only rollback/exposure).
- Updated only 5 runtime files; **836 source hashes** verified. Stopped/restarted
  only `northbound-dev/web`; dedicated data mount/configuration/image unchanged.
  Post-migration backup (including restored allocator) equals the live database after
  restart across all 74 tables, integrity OK, 0 FK errors. **95 core migrations**,
  no pending plan/drift. HTTP `/health/`: **200 OK**. Django 0 issues, no startup
  errors/warnings, container running with restart count 0. Six image-owned file hashes
  and 12 identity/gzip asset responses verified. Existing image version/revision
  discrepancy unchanged; no rebuild/dependency change.
- Discord environment gates off and saved GUI global block retained. Real email and
  password reset off. Delivery/Hardcover/Challenge/backup workers disabled and absent.
  No external messages; production not accessed. Verification:
  `/private/tmp/northbound-v115-a2/h1-game-visibility-verification.json`;
  backup locator `h1-game-visibility-backup.txt`, focused logs
  `h1-game-visibility-tests.log` / `h1-game-visibility-migration-tests.log` in the
  same private temporary directory. Migration verification/restore instructions also
  stored privately in the remote preservation directory.

No remaining H1 blocker. Awaiting user acceptance; no browser automation/manual
interface acceptance claimed. H2/H3 not started. Phase E remains paused. No commit,
push, release/image publication or production deployment.


## H2 — Direct Team Game awards — Complete / Local Only

H1 acceptance recorded. All H2 policies in the latest user instruction approved and
recorded in PRODUCT_POLICIES.md. Dedicated Team receipts, preserved existing target
values, empty-Team awards, duplicate prevention, original-Team attribution, separate
competitive/reporting totals, and ordinary historical correction/void/restoration
authorized. H3 remains unauthorized; Phase E remains paused.

H2 local checkpoint: 41 distinct focused Django cases and 3 focused JavaScript cases
passed; local system/migration/whitespace checks passed. Dedicated Team receipts,
ordinary historical amount corrections and void/restoration, frozen recipient/date
preservation, Team reporting and Recovery integration ready for backed-up Dev sync.


### H2 implementation and verification — December 2, 2026

H1 acceptance recorded; approved H2 policies documented in PRODUCT_POLICIES.md.
Only H2 implemented. H3 is not started and Phase E remains paused.

Implementation:
- Four explicit assignment options: Assign to Team (`team_direct`, new); Assign to
  Team Members (`team`, existing); Assign to Challenge Members (`challenge`, existing);
  Assign to Individual (`reader`, existing). No target-value conversion or recipient
  backfill. Existing apply snapshots, maximum-per-award constraints, atomic application
  creation and unique request UUIDs reused. Fresh actor and target checks prevent
  stale/unauthorized requests. Multiple intentional applications remain supported.
- `TeamGameCredit` is an immutable one-to-one receipt for its application, original
  Team, amount and effective Group-local date. Direct awards create no Reader
  recipient or personal provenance, including for empty Teams. New ordinary Team
  awards reject Archived Teams; earned credit remains and can be explicitly corrected
  or restored under historical authority. Transfers never move direct Team credit.
- Authoritative Team aggregation adds active direct receipts once. Team standings,
  Team detail and client-side roster filtering use the same separate direct component.
  Base-only and explicit date filters exclude inapplicable credit. Team reporting
  range includes recorded direct award dates (including Finalizing, beyond the
  Challenge calendar); no score amounts/rates are recalculated. Captions identify
  competitive points rather than implying all Team points are reading pages.
- Chronicle/Team and Challenge Wrapped distinguish direct Team Game points from
  personal/reading contributions, including multi-Challenge summaries and export
  slides. Individual Wrapped, Reader rankings, Reader Rumble and personal scoring
  history remain unchanged. Current Discord reports keep existing publication/link
  behavior; no new event category, outbound delivery or H3 capability introduced.
- Ordinary Correct award (amount), Remove award and Restore award are available
  through Game history. Existing Game operators only, with current Team restrictions;
  Active/Finalizing/Completed corrections and Archived Platform Administrators only.
  New standalone grants retain Active/Finalizing rules. Historical Reader participation
  is not reopened. Existing direct targets/frozen Reader recipients and effective
  dates are preserved; target reassignment powers were not introduced.
- Corrections atomically void the erroneous application and create a linked
  replacement using the original Game/target/cap snapshots and earning dates.
  Original amount, actor, recipients and receipts remain. One concise signed impact
  confirmation; routine notes optional, actor/history automatic. Removal/restoration
  need one known-impact confirmation. Stale/conflicting/double submissions fail safely.
  Correction chains cannot have two active versions; independent intentional awards
  are unaffected. Missing/inconsistent receipts require repair rather than invented
  historical evidence. Unrelated personal credits/qualifications are untouched.
- Recovery reuses the same Team receipt transition checks, supports original
  void/restoration and corrected replacement, and does not fabricate personal credit.
  Direct receipt verification is labeled accurately. Existing exceptional personal
  provenance repair remains. Full authorized Challenge purge accounts for the new
  receipt and replacement links within its existing destructive transaction and
  safeguards; ordinary operations never physically delete earning history.
- Existing award selector now displays Team for both Team options and disables hidden
  irrelevant targets (prevents a previous Reader/Team selection conflicting after a
  mode change). No full page redesign, new infrastructure or permission expansion.

Runtime files (22): `core/models.py`, `core/forms.py`, `core/views.py`, `core/urls.py`,
`core/game_rewards.py`, new `core/game_reward_changes.py` and
`core/game_reward_change_views.py`, `core/score_aggregation.py`, `core/recaps.py`,
`core/recap_slides.py`, `core/recovery_modifiers.py`, `core/recovery_domain.py`, new
`core/migrations/0096_direct_team_game_credit.py`, new
`templates/core/game_award_change.html`, templates `core/game_detail.html`,
`core/game_reward_form.html`, `core/game_reward_confirm.html`, `core/team_detail.html`,
`core/team_list.html`, `core/month_detail.html`, `core/recovery_game_detail.html`, and
`static/js/team_roster.js`. New tests: `core/test_direct_team_game_awards.py`,
`static/js/team_direct_total.test.js`, `static/js/game_award_targets.test.js`.
Product policies and this tracker updated; other existing work preserved.

Focused validation: **42 distinct Django cases + 7 JavaScript cases passed**, no
unresolved failures. Django runs were 23 cases (20 passed, three failures corrected),
3/3 affected rerun, 12 cases (11 passed, one migration-counter expectation corrected),
4/4 affected/new cases, 4/4 final guards, 3/3 UI/Recovery, and 1/1 selector. Counts
overlap: do not report 50 unique Django tests. JavaScript: 3 Team-total/search/privacy
cases and 4 assignment-selector cases. No prior regression suites repeated.
Initial fixes: enforce direct-recipient rejection at model save, fingerprint current
lifecycle rather than cached objects, exclude the generated timestamp when comparing
otherwise unchanged personal recaps, and account for the expected migration-ID
increment in sequence assertions. Added/validated out-of-calendar effective-date
reporting, stale actors, conflict rollback and the actual selector script. No scoring
assertion or permission boundary was weakened.

Coverage includes four assignment modes, empty/Archived Teams, intentional repeats
and request/receipt uniqueness, original-Team retention on transfers, original rates/
amounts/actors/dates, Team-detail/standings/filter/search parity, Reader/Rumble/personal
Wrapped exclusion, Chronicle/Wrapped/slides, role/restricted-Host/cross-Challenge
checks, Completed/Archived authority, ordinary and Recovery void/restore/replacement,
preview non-persistence, stale/double confirmation and injected transactional failure,
old target/recipient preservation, populated and empty SQLite ID sequences. Local
Django check: 0 issues; migration drift: none; whitespace check clean. Existing local
missing-staticfiles warning unchanged. No browser automation or manual acceptance
claimed; broader integration remains Phase E work.

Migration and Dev:
- Additive 0096 adds Team receipt model and nullable replacement link; extends the
  coherent target constraint/choice metadata without converting old rows. SQLite
  migration operations preserve previous ID allocators across table rebuilds (H1
  safeguard applied to the affected operations). No rate backfill or award creation.
- Verified Dev source/image/config/environment/mounts unchanged against H1's final
  preservation before any write. Backup directory:
  `/srv/docker/northbound-dev/h2-preservation-20261202T051858Z`.
  Source archives/hash manifests, private Compose/runtime configuration, SQLite-safe
  current/immediate-pre-migration and post-migration backups passed integrity/FK
  checks. Additional old award-form template preserved in
  `additional-source-before.tar` alongside `source-before.tar`; new-file list retained.
  RESTORE.md requires matched source/database recovery with later writes preserved:
  old source does not understand direct credit/correction history. No automatic
  downgrade or source-only rollback.
- Applied only `core.0096_direct_team_game_credit`. **74 old tables' business columns
  and rows preserved**, old replacement links NULL, new Team receipt table empty;
  **75 total tables / 96 core migrations**. Only expected metadata added: one model
  content type, four default permissions and one migration record. All old business
  ID sequences preserved; only expected metadata counters incremented, new receipt
  allocator zero. No test fixtures or new awards inserted in Dev.
- Initial post-migration verification assumed the wrong physical permission-column
  order and stopped before restart. Read-only inspection proved expected metadata
  and intact data/sequences. Fixed verifier to use column names; no database repair,
  migration replay, permission changes or sequence reset was needed. Applied the
  focused selector-template fix while Dev remained stopped, with its original file
  separately backed up. No unexpected configuration or schema requirement remained.
- Final sync **22 runtime files**, **840 mounted-source hashes** verified; restart
  only `northbound-dev/web`, no dependencies or image pull/build. Dedicated Dev data
  mount unchanged. All 75 live tables equal post-migration backup after restart;
  integrity OK, 0 FK errors. HTTP `/health/` **200 OK**, Django 0 issues, no pending
  migration/drift, container running/restart count 0, 0 startup errors/warnings.
  Six image-owned compatibility files verified; 14 identity/gzip asset responses
  verified, including changed Team-total JavaScript. Existing image/version label
  discrepancy unchanged; no rebuild required.
- Discord environment gates disabled, saved GUI block retained; email/password reset
  disabled; delivery/Hardcover/Challenge/backup workers disabled and absent. No real
  messages or email sent. Production services/data not accessed.
- Evidence: `/private/tmp/northbound-v115-a2/h2-team-game-verification.json`, backup
  locator `h2-team-game-backup.txt`; focused logs `h2-initial-tests.log`,
  `h2-corrected-tests.log`, `h2-boundaries-and-migration-tests.log`,
  `h2-reporting-and-migration-corrected-tests.log`, `h2-final-guards-tests.log`,
  `h2-ui-and-recovery-tests.log`, `h2-target-selector-tests.log` in the same private
  temporary directory. Remote preservation contains detailed migration verification.

No remaining H2 blocker. Complete / Local Only; user acceptance received based on
focused automated validation. H3A subsequently authorized below; Phase E remains paused. No commit, push, release/image publication,
release preparation or production deployment.


## H3A — Team Discord configuration — Complete / Local Only

H2 accepted based on focused automated validation. H3A only authorized, with disabled
notifications/schedule, 20 slots, Base on, Bonus/zero off, previous-message deletion
on; at least one scoring category required. Requested Team-scoped roles only.
H3B rendering/automatic delivery and Phase E remain unauthorized.


### H3A implementation and validation — December 2, 2026

- Added **Edit Discord Notifications** beside Team management actions, using fresh
  operation-specific scope checks: Platform Administrators all Teams; unrestricted
  Hosts and Floaters their Challenge; restricted Hosts their assigned Team; Team
  Leaders their own Team. Readers and unassigned Group roles have no configuration
  access. Restricted Host precedence and existing active staffing boundaries retained.
- Independent encrypted Team webhook/preferences: disabled by default; schedule
  disabled by default with all existing frequency/day/time options and Group timezone;
  Reader Rumble slots 5/10/15/20/25, default 20; Base on, Bonus/zero off; previous-message
  deletion on. At least one scoring category required, including a database constraint.
  Reused webhook password widget/URL validation/encryption, ReportScheduleForm/next_run,
  existing staffing predicates and Discord master/development transport policy.
- Separate Team configuration, delivery attempts and destination-bound generation/
  message tracking models. Signed actor/Team/revision/fingerprint test requests and
  signed settings snapshots reject stale/cross-Team requests. Automatic actor/audit
  history contains safe preferences only. Webhooks never redisplay in forms, history,
  errors or audit records. Removal disables the destination but preserves prior tracking.
- Guarded connectivity test only: persistent unique claim before transport prevents
  duplicate sends; fresh permission/destination/master gates rechecked immediately
  before HTTP; per-Team rate-limit status and safe errors. Added optional transport
  callback without changing existing callers. Tests do not replace/delete reports or
  use Group Community/Moderator records. No scheduled jobs, automated Reader Rumble,
  manual-send controls, renderer dependencies or image transport added. Configuration
  and tracking remain independent of eventual graphic/embed format.
- Runtime changes: `core/models.py`, `core/team_discord.py`,
  `core/team_discord_views.py`, `core/discord_notifications.py`, `core/views.py`,
  `core/urls.py`, `core/migrations/0097_team_discord_configuration.py`,
  `templates/core/team_discord_settings.html`,
  `templates/core/includes/team_identity_header.html`. Focused tests added in
  `core/test_team_discord_configuration.py`; approved policy documented in
  `docs/PRODUCT_POLICIES.md`. No scoring or award logic changed.
- **32 distinct focused H3A tests passing**, including role/access matrix, button
  visibility, ownership/CSRF/cross-Challenge denial, schedule options/DST, scoring
  category validation, encrypted/redacted secrets, stale role/timezone/configuration,
  Group/other-Team isolation, test deduplication/final transport gates/rate limits,
  removal retaining tracking, error handling and additive migration/ID preservation.
  Initial 26-case run had 24 passes and two errors (empty tracking-list validation and
  missing test import); corrected and affected cases passed. Six additional boundary/
  migration cases had five passes and found unbound-form invalid-token error handling;
  corrected with a separate escaped page error and all three affected HTTP cases passed.
  No previous regression suite repeated. No real network delivery: sockets blocked,
  transport mocked in tests. Local staticfiles-directory warning is unchanged; Dev
  serves existing assets correctly. No browser automation/visual acceptance performed.
- Local Django checks: **0 issues**; migration drift: **none**; `git diff --check`:
  **passed**. Synthetic migration verified three new empty tables and unchanged old
  records/SQLite allocators, including an empty Team table high-water sequence of 999.
- Before Dev writes verified complete source hashes and image/config/environment/mounts
  against final H2 preservation. Private backup:
  `/srv/docker/northbound-dev/h3a-preservation-20261202T055423Z`.
  Affected old source archive/hash manifests, secure Compose/runtime snapshot, new-file
  list and SQLite-safe current/immediate-pre-migration/post-migration backups preserved;
  integrity and foreign-key checks passed. RESTORE.md requires preserving later writes
  and deliberate matching source/database restoration rather than blind down-migration.
- Applied only additive `core.0097_team_discord_configuration`. All **75 prior tables'
  business columns/rows and business ID sequences unchanged**; three new tables empty,
  **78 total tables / 97 core migrations**. Metadata additions only: three content types,
  12 default permissions and one migration record; expected metadata allocator increments.
  No fixtures, Team destinations or deliveries inserted into Dev.
- Synchronized **nine runtime files** and verified **844 mounted-source hashes**.
  Restarted only `northbound-dev/web`, no dependencies/image pull/build. Unchanged
  dedicated Dev database mount; all 78 live tables equal post-migration backup.
  Integrity OK, zero FK errors. HTTP health **200 OK**, Django zero issues, no pending
  migrations/drift, running/restart count zero, zero startup errors/warnings. Six
  image-owned compatibility files and 14 existing asset responses verified. Existing
  image/revision reporting discrepancy unchanged; no rebuild required.
- Discord environment gates off and saved GUI block retained; email/password-reset
  delivery disabled; delivery/Hardcover/Challenge/backup workers disabled and absent.
  No real Discord/email sent. Production services/data not accessed or modified.
- Evidence in `/private/tmp/northbound-v115-a2/`: `h3a-initial-tests.log`,
  `h3a-corrected-tests.log`, `h3a-migration-and-guards-tests.log`,
  `h3a-final-http-tests.log`, `h3a-team-discord-backup.txt`,
  `h3a-team-discord-verification.json`; detailed migration checks in remote backup.

No remaining H3A blocker. **Complete / Local Only; user acceptance received based
on focused automated validation.** H3B and Phase E temporarily paused. No rendering dependencies, browser automation,
commit, push, release preparation/publication, image build or production deployment.


## H4 — Participants management investigation — Awaiting Approval

December 2, 2026. H3A accepted based on focused automated validation; H3B and
Phase E temporarily paused. Inspection only in `codex/v1.1.5`, HEAD release baseline
`f8ac2a6993cb802ff282ca50f3129838b82588d1` with prior uncommitted development preserved.
No tests, databases, runtime changes, Dev synchronization, browser or production access.
Only this tracker changed for H4. Requirements below await implementation approval.

### H4A — Compact Participants interface

Requested: remove Display Name, Avg Pages, Last Challenge, Completed columns and
Edit Team/Manage TBR row buttons; retain linked Reader/avatar, Team, Registration,
Actions. Rename Correct Registration Answers to Correct Registration. Retain Add,
Assign and Remove. Add Team filter (All/Unassigned/individual Teams), export button,
and right-aligned top/bottom Save Changes. Preserve responsive desktop/mobile layout.

Evidence: `core/views.py:5570` month_participant_list builds all enrollments, current
assignments, per-row authorization and planning metrics. `core/urls.py:194,232,247`
provides list, single edit and assignment routes. `templates/core/month_participant_list.html`
contains separate desktop table/mobile cards; its nominal Display Name column is
actually a Discord username, duplicating Reader identity. `static/css/theme.css:52`
forces 1040px table minimum width, contributing to unnecessary desktop scrolling.
Team ascending/descending sorting already exists (`views.py:5646` onwards), but
sort links reload the page and discard search. Shared `static/js/participant_search.js`
only hides rendered rows/cards; this page has no persisted search ownership marker.

Recommendation: keep established table/cards, remove obsolete columns/min-width,
use one shared participant-management state keyed by enrollment ID; scope new script
and styles to this page rather than altering shared search behavior for other rosters.
Wire existing Team sort to in-page state, add Team filter and two equivalent submit
buttons. Keep existing Add/Assign/Remove routes. No schema migration needed.
Validation: labels/actions by role; empty/unassigned/inactive lists; Team sorting ties;
search/filter composition; long names/Team labels; synchronized desktop/mobile inputs.
Responsive visual acceptance belongs to a later separately authorized validation step.

### H4B — Inline Team assignments

Requested: authorized dropdowns, multi-row staging; both Save buttons submit ALL dirty
rows, including currently filtered/hidden Readers. Preserve changes through search,
sort/filter; show pending count and before-abandon warning. Score-neutral save direct;
one combined impact confirmation for consequential changes.

Reuse `MonthParticipantEditForm`/`TeamAssignmentForm` (`core/forms.py:1642,1733`),
`assign_participant_to_team`, `end_team_assignment`, `record_scoring_team`
(`core/participation.py:115,233,301`) and
`can_manage_team_assignments` (`core/permissions.py:525`). Current per-reader operations
lock Challenge/enrollment/assignment, end old records instead of rewriting identities,
create new assignments with actor audit, maintain credited_team/participation periods,
and end associated Team Leader appointments. Database uniqueness permits one current
assignment per Reader/Challenge. No existing atomic bulk endpoint or signed bulk impact
preview found in these paths; do not submit separate per-row HTTP requests.

Existing authority is IMPORTANT: ordinary Team assignment permits Draft/Upcoming/Active
only, including for Platform Administrators; Finalizing/Completed/Archived remain locked.
Owners, assigned Hosts and Floaters have assignment authority; ordinary Team Leaders
and Readers do not. Restricted Hosts cannot transfer themselves, but current ordinary
assignment services permit their other-reader cross-Team transfers (explicitly covered
by `core/test_team_assignment_lifecycle.py:test_participating_host_cross_team_transfer_and_self_restriction_survive`).
Do not replace this with H3A's different Team-specific Discord predicate or silently
narrow/broaden existing roster authority. Destinations must be non-Archived Teams in
this Challenge; recipients require active normal membership/enrollment, no active
Floater role. Unassigning preserves enrollment. Do not reactivate/enroll via bulk save.

Scoring: `core/score_aggregation.py:79-115` assigns the Reader's full existing competitive
score to their current Team, with credited_team fallback after departure. Transfers
move individual contributions without changing Reader score or historical award rates;
H2 direct Team Game credit stays with its original Team. Unassignment can retain old
credited_team while awaiting_scoring_team is true, so never infer impact as simply
minus Reader score. Calculate actual Team totals and dependent staffing changes.

Recommendation: dirty-map keyed by enrollment ID, stable persisted source snapshot,
shared dropdown state across table/cards, client-side filters/sort, beforeunload/link
warning only when dirty. Send explicit unique dirty IDs/destinations, never infer
changes from visible controls. New thin transactional bulk orchestration calls existing
services in deterministic order under one Challenge transaction; prevalidate every row,
refresh actor/scope/lifecycle/Team/enrollment/assignment/leader state; reject stale state
as a whole, no partial application. Reuse G2 signed preview/rollback pattern (e.g.
`core/administrative_matching.py:193-215`), taking care that previews emit no events or
persistent writes. Sign actor, Challenge, ordered changes, relevant source/scoring
state and combined impact; recheck during confirmation. Include both per-Team totals
and consequential leadership/authority side effects, even if aggregate net points zero.
No schema change expected; optional new focused bulk service/JS/tests alongside current
views/forms/templates. Do not introduce a second scoring engine or rewrite receipts.

Validation: hidden changes saved from either button; sorting/search/filter retains dirty
state; revert-to-original clears dirty flag; stale assignment/credit/lifecycle/actor
changes reject; foreign Challenge/Team/enrollment and duplicate payload IDs denied;
late failure rolls back every change/audit/staffing effect; no-op/zero-score save direct;
combined preview for moving credit, no preview notifications; old assignments, Reader
scores, direct Team awards, inactive historical credit and Leader effects preserved.

### H4C — Historical statistics and complete Excel export

**Confirmed source defect:** `core/reader_planning.py:32-39` filters enrollments with
`month__status=COMPLETED` only. Archived participation is therefore omitted. If a
Reader's only eligible prior Challenge is November and it becomes Archived, their
results become completed=0, average=None and last=None, rendered 0/N/A/N/A.
`git show f8ac2a6:core/reader_planning.py` and the current file are identical. This
confirms a source cause consistent with the incident, NOT Alexess's production
participation/withdrawal/score data, which was not accessed.

Existing definitions: Group-scoped enrollment history; current Challenge excluded;
inactive Withdrawn enrollment excluded, inactive staff-Removed included; zero approved
pages counts as a real zero and in the denominator; historical rows ordered by starts_on
then Challenge ID. Numerator is SUM(approved_pages) on Approved, non-removed books only,
already excluding modifiers/qualification/Game bonuses. No requirement for current
membership activity/Team assignment is added by this helper. No cutoff for Challenges
later than the selected Challenge exists. Do not silently redefine these rules.

Consumers: Participants table, Group member directory (`views.py:3462`), Challenge
Reader detail (`:3566`), Team roster optional historical columns (`:3845`). Group Reader
profile challenge history (`:3475` onwards) independently includes enrolled/submitted
Challenges and uses score aggregation, so this helper's Archived exclusion does not
remove those history entries. Team assignment service does not use these statistics;
only planning display does. Chronicle/Wrapped (`core/recaps.py:18,41,249`) already
accept Completed AND Archived, using independent score/history readers, not this helper;
no identical status omission found there. `core/progress_checkpoints.py:53` ALSO consumes
historical averages for new PREVIOUS_AVERAGE target evaluations: including Archived
will correct future target calculations. Stored checkpoint results must NOT be replayed
or rewritten as part of H4. No scoring backfill/migration needed.

Export request: all Challenge enrollments regardless of search/Team filter; columns
Reader Name, Average Pages, Last Challenge Pages, Completed Challenges, Current Team,
Registration Status, then one column/question in configured position/PK order. Use
base Approved Pages history above, including eligible Completed/Archived, excluding
current Challenge. Numeric statistics (zero stays zero, missing history blank), blank
missing answers, frozen header row and workbook filters. Export saved Team state,
not unsaved UI proposals, with a concise notice if changes remain pending.

`ChallengeSignupQuestion` (`core/models.py:915`) orders by position/PK and supports
short text, Number, single and multiple choice; `ChallengeSignupAnswer` (`:1420`) stores
JSON. `ChallengeRegistrationForm.answer_value` (`core/forms.py:990`) persists Number
answers as decimal strings, multiple choice as string lists. Convert valid Number
answers to numeric cells without converting free text/identifiers; serialize selected
choices readably in one cell; absent answers genuinely blank. Preserve duplicate
question wording as separate ordered columns; no extra identifying data beyond request.

No .xlsx library declared in `requirements.txt`; existing export is audit CSV only
(`views.py:2652` _csv_safe, config_audit_export). Recommend a small isolated workbook
builder using a supported XLSX writer (new explicit dependency/image update approval
needed if selected). A stdlib ZIP/XML writer avoids image dependency but adds format
maintenance; do not implement a mislabeled CSV or assume a library exists in Dev.
All user-controlled cells, including Reader/Team names, question headers and answers,
must be explicitly text, with formula/autolink conversion off; test =,+,-,@, leading
whitespace/control characters and malicious hyperlinks. Existing _csv_safe only checks
first character and is insufficient as the XLSX serialization contract. Never coerce
missing values through truthiness that loses numeric zero. Send private/no-store XLSX
response with safe filename and standard content type.

Permissions: list visibility is broader than answer visibility. Current registration
answer predicate (`views.py:143`) allows Group management or Challenge operations, with
additional per-row Host scope checks in the list. Floater/Team Leader planning access
is NOT blanket access to registration answers. A whole-Challenge export including all
answers must have a dedicated server-side predicate requiring full-Challenge answer
access; reject restricted-scope requests, rather than leaking rows or silently exporting
a partial list. Exact authorized roles require owner approval below. No database
migration expected; new export route/service plus dependency choice.

Validation: Completed/Archived/current/other Group/withdrawn/removed/zero/no-history
matrix; base-only totals with all bonuses present; ordering/ties/null dates; no replay
of checkpoint snapshots; profile/Team/Chronicle/Wrapped boundaries; XLSX full-list export
unaffected by UI filters, question order/all types/missing answers, numeric cells,
freeze/autofilter/text safety and download authorization/cross-Group denial.

### Decisions and recommended implementation boundaries

1. Approve full-list export roles. Recommended: Platform Administrators and existing
   unrestricted Challenge-wide registration-answer managers only; do not expand
   Floaters/Leaders/restricted Hosts to all registration answers implicitly.
2. Confirm historical timing: preserve starts_on/ID ordering and exclude only current,
   or restrict to Challenges earlier than the selected Challenge? Preserve eligibility
   rules (Withdrawn excluded, Removed/zero-page included) unless explicitly changed.
   Null dates/date ties need a deterministic agreed convention if legacy data has them.
3. Confirm export Registration Status means existing Active/Withdrawn/Removed enrollment
   status, rather than an inferred confirmation/agreement status. Recommend same as UI.
4. Approve XLSX dependency/runtime strategy before implementation (no library installed
   or image rebuilt during investigation).
5. Keep ordinary transfer lifecycle locks and staffing side effects as established;
   broader historical roster transfers are a new decision, not implied by H4.

Recommended order: H4C statistics semantics and export access/dependency decisions first;
then H4A/H4B together to avoid a temporary table with removed editing controls and no
replacement. Implement the small bulk orchestration and state handling before wiring
both Save buttons. Add H4C XLSX export against the shared authorized row/history data.
Use focused tests for changed components only; do not repeat prior suites. H3B and
Phase E remain paused; no H4 implementation authorized by this investigation.


## H4A/H4B implementation — Complete / Local Only

Authorized compact Participants interface and atomic inline assignments only. Preserve
existing transfer authority/lifecycle/attribution and direct Team credit. H4C statistics
and export deferred; no placeholder export button. H3B and Phase E remain paused.


### H4A/H4B delivered and verified — December 2, 2026

- Compact four-column Participants list: linked Reader/avatar, editable or read-only
  Team, Registration and authorized Actions. Removed Display Name/history columns,
  Edit Team/Manage TBR row buttons, verbose heading and forced wide-table layout.
  Renamed Correct Registration; retained Add/Assign/Remove/reactivation authority.
  Desktop table becomes compact labeled rows on mobile using one set of controls,
  preventing duplicate desktop/mobile values. No export placeholder.
- Page-specific search, Reader/Team ascending/descending sorting and All Teams/
  Unassigned/individual Team filtering run against one pending-change store. Both
  right-aligned Save buttons submit the complete dirty set, including hidden rows.
  Pending counts, disabled unchanged/in-flight saves, revert-to-original handling and
  before-abandon warnings implemented. Search/sort/filter view is reflected in URL;
  no page reload discards staged edits. Failed saves retain pending selections.
- New thin `participant_management` orchestration refreshes actor and locks Challenge,
  enrollments/assignments/destinations, validates unique explicit dirty rows, and calls
  existing `assign_participant_to_team` / `end_team_assignment`. One atomic bulk apply,
  no parallel scoring path or independent per-row HTTP writes. Fresh signed roster
  snapshot precedes reading editable rows; stale membership/role/lifecycle/assignment/
  staffing/credit changes reject. Signed impact confirmation is bound to actor,
  Challenge, requested changes, source snapshot and exact impact. Replayed successful
  requests fail stale-state validation, so assignments/audits are not duplicated.
- Actual assignment operations calculate combined impact inside a rollback savepoint;
  preview creates no persistent changes or external delivery. Score-neutral changes
  apply directly. Consequential changes use one concise in-page summary/confirmation,
  including per-Reader credit movement, affected Team totals and ending appointments.
  Equal-point swaps still confirm despite zero aggregate net change. Existing
  credited_team/awaiting_scoring_team unassignment behavior is reused rather than
  inferred; ordinary unassignment can remove a contribution from current standings,
  while an existing awaiting-team fallback retains its prior credited Team.
- Existing Draft/Upcoming/Active ordinary roster window retained for ALL roles;
  Finalizing/Completed/Archived assignment locks remain. Existing owner/Host/Floater/
  Platform assignment authority, restricted-Host cross-Team behavior/self restriction,
  inactive-participant protections and Team Leader appointment ending retained.
  Memberships ineligible for a new Team may still be unassigned where the existing
  end-assignment service permits it. No enrollment/reactivation shortcut. Personal
  scoring, original assignment IDs, award/qualification evidence and actual pending
  Reader correction requests preserved. Direct Team Game credit stays with its Team.
- Runtime files (eight unique): `core/participant_management.py`,
  `core/participant_management_views.py`, `core/views.py`, `core/urls.py`,
  `templates/core/month_participant_list.html`,
  `templates/core/includes/participant_team_actions.html`,
  `static/css/participant_management.css`, `static/js/participant_management.js`.
  New tests: `core/test_participant_management.py`,
  `static/js/participant_management.test.js`. Directly affected UI assertions updated
  in `core/test_reader_planning.py`, `core/test_challenge_participant_detail.py`,
  `core/test_registration_answer_corrections.py`. Unrelated views verified against
  pre-H4 Dev source and preserved exactly. PRODUCT_POLICIES.md updated.
- **36 distinct focused Django cases passing** (29 new H4 cases, seven directly
  affected legacy UI cases); **15 focused JavaScript cases passing**. Results are
  cumulative affected runs, not a claim of a repeated whole-suite run. Coverage:
  hidden edits from both saves; filters/sorts; unsaved warnings; revert/cancel/error/
  in-flight behavior; compact authorized/read-only UI; HTTP/CSRF/scope/lifecycle;
  signed-state/confirmation expiry/tampering; page-load snapshot ordering; preview
  rollback; late application failure rollback; assignment history; leadership;
  zero-score and equal-net swaps; credited-Team fallback; direct Team awards;
  actual pending Reader request and unrelated credit preservation.
- Initial focused runs exposed test fixture assumptions (fixture URL attribute,
  unassignment attribution and Game setup requirements) and an unbalanced template
  condition. Corrected these and reran only affected cases; all final cases pass.
  Added final page-load stale-state ordering hardening with a dedicated focused race
  case and affected render check. The local missing-staticfiles warning is unchanged;
  Dev asset responses verified below. No browser automation/manual visual acceptance.
- Django checks **zero issues**, migration drift **none**, `git diff --check` passed.
  **No migration, dependency, image rebuild or configuration change.** H4C history
  helper remains unchanged, including its known Archived omission; export not added.
- Before writes verified Dev source/image/Compose/env/mounts unchanged against H3A.
  Preserved private source archives/manifests/new-file list, Compose/runtime settings
  and SQLite-safe integrity/FK-checked backups under
  `/srv/docker/northbound-dev/h4ab-preservation-20261202T065709Z`.
  Synchronized eight runtime files; restarted only `northbound-dev/web`, no image pull
  or dependencies. Final page-load hardening preserved separately under
  `/srv/docker/northbound-dev/h4ab-final-preservation-20261202T065917Z`, then synchronized
  only `core/views.py` and restarted only Dev web. Both stages have restoration notes;
  preserve later writes, restore source only deliberately, do not replace live data
  without separate need/authorization. Initial and final backup locators retained.
- Final **849 mounted-source hashes** verified. All **78 live tables** equal the
  immediate pre-restart SQLite backup, including allocator/migration records; integrity
  OK, **zero FK errors**, **97 core migrations**, no pending migration/drift. Dedicated
  Dev mount unchanged. HTTP health **200 OK**; running/restart count zero; zero startup
  errors/warnings. Six image-owned compatibility hashes and **18 identity/gzip static
  asset responses** verified, including new script/CSS. Existing image/version label
  discrepancy unchanged; no compatibility blocker.
- Discord environment gates remain off, saved global GUI block retained; real email
  and password-reset delivery disabled. Discord/Hardcover/Challenge/backup workers
  disabled and absent. No real notifications or email sent. Production not accessed.
- Evidence in `/private/tmp/northbound-v115-a2/`: `h4ab-initial-tests.log`,
  `h4ab-boundaries-initial-tests.log`, `h4ab-ui-corrected-tests.log`,
  `h4ab-token-tests.log`, `h4ab-final-boundaries-tests.log`,
  `h4ab-pending-request-tests.log`, `h4ab-load-guard-tests.log`,
  `h4ab-participants-backup.txt`, `h4ab-participants-verification.json` and corresponding
  `h4ab-participants-initial-*` backup/verification evidence. JavaScript runner:
  `node --test static/js/participant_management.test.js` (15/15).

**Complete / Local Only — awaiting user acceptance.** No unresolved H4A/H4B scoring
or authorization decisions. Responsive CSS and synthetic DOM behavior validated;
manual desktop/mobile acceptance remains outstanding. H4C, H3B and Phase E not begun.
No commit, push, release preparation/publication, image build or production deployment.


### H4A/H4B scoped UI refinement — Awaiting Approval

December 2, 2026. User explicitly withheld H4A/H4B acceptance after manual Dev
review. This refinement is implemented locally and synchronized to Dev; overall
H4A/H4B remains **Awaiting Approval for manual visual acceptance**.

- Confirmed CSS cause: shared `theme.css:164` selector
  `.operational-table-region table { min-width:max-content }` had higher specificity
  than `.participant-management-table { min-width:0 }`. Automatic table sizing also
  allowed native selects, actions and identity contents to dictate intrinsic widths.
- Added stronger Participants-only sizing override, fixed table layout and explicit
  four-column proportions (Reader 30%, Team 22%, Registration 18%, Actions 30%).
  Constrained cells/identity flex children/selects, reduced cell/button padding,
  allowed long Reader/Team/status/action text to wrap, and capped desktop Team
  selects at 13rem. Application container/global table rules unchanged; no overflow
  clipping used to hide inaccessible actions.
- Search and filter controls aligned/compacted with bounded flex sizing and shared
  Northbound panel/text/border/radius/font/focus conventions. Assignment selects use
  the same styling and 44px target height. Existing <=760px stacked row layout,
  full-width mobile selects and wrapping actions retained. Both Save controls,
  pending store, filters/sorts and authorization remain intact.
- Removed permanent Team Leader warnings from rows. Existing operation determines
  actual ended appointments; combined impact now identifies the affected Reader
  directly. Appointment removal receives the same single confirmation even with
  zero points, rather than disappearing without disclosure. Unchanged Team choices
  cannot end appointments. Only presentation/confirmation gating and safe impact
  metadata changed; transfer eligibility, assignment side effects, scoring and
  lifecycle policy unchanged. No extra acknowledgment or second confirmation.
- Changed four runtime files: `static/css/participant_management.css`,
  `templates/core/month_participant_list.html`, `static/js/participant_management.js`,
  `core/participant_management.py`. Added CSS/JS version query to this page to refresh
  cached assets. Directly affected tests updated in `core/test_participant_management.py`
  and `static/js/participant_management.test.js`; no unrelated interface changes.
- Focused validation **5 Django / 5 passed**, **2 JavaScript / 2 passed**: compact
  rendering, no permanent warnings, actual appointment-only confirmation with
  rollback before approval, same-Team appointment preservation, existing scoring
  preview rollback, safe per-Reader text disclosure. Only selected affected cases
  ran; previous complete H4 suites not repeated. Django **0 issues**, migration
  drift **none**, `git diff --check` **passed**. Existing local staticfiles-directory
  warning unchanged. No browser automation; desktop/mobile fit remains for manual
  visual acceptance, not claimed verified from a browser.
- Verified previous Dev source/config/image/env/mounts before writes; secure source,
  runtime config and SQLite-safe backups preserved under
  `/srv/docker/northbound-dev/h4-layout-preservation-20261202T124446Z` with restoration
  instructions. Synchronized only the four runtime files, restarted only
  `northbound-dev/web`; no pull/build/migration/config change.
- Final **849 source hashes** match. HTTP health **200 OK**, Django checks clean,
  migration plan empty/no drift (**97 core migrations**), **78 database tables**
  unchanged from immediate pre-restart backup, integrity OK / **0 FK errors**.
  Dedicated Dev database/mounts unchanged. Six image-owned compatibility hashes and
  **18 identity/gzip asset responses** verified (including refined CSS/JS). Running,
  restart count zero; zero startup errors/warnings. Known image/version labels unchanged.
- Discord environment gates remain off, saved global block retained; email/password
  reset disabled; background delivery/Hardcover/Challenge/backup workers off and
  absent. No real external delivery, production access, commits or publication.
- Evidence: `/private/tmp/northbound-v115-a2/h4-layout-focused-tests.log`,
  `h4-layout-backup.txt`, `h4-layout-verification.json`; selected JS command:
  `node --test --test-name-pattern='impact labels|appointment removal' static/js/participant_management.test.js`.

Stop for manual visual acceptance. H4C, H3B and Phase E remain paused/not begun.


## H4C-1 — Cumulative historical statistics — Complete / Local Only

December 2, 2026. H4A/H4B user acceptance received after manual desktop visual
review. Remaining mobile and integrated workflow validation deferred to Phase E;
this does not authorize Phase E. Earlier unaccepted UI checkpoints are history.

- Reproduced confirmed defect with one synthetic regression: a sole 400-page
  Completed Challenge became Archived and the helper returned N/A/N/A/0.
- Minimal runtime change in `core/reader_planning.py`: eligible statuses now include
  Completed AND Archived. Existing Group scoping, selected-Challenge exclusion,
  start-date/ID ordering and base Approved Pages sum unchanged. No selected-Challenge
  date cutoff: eligible later-dated Challenges contribute cumulatively as approved.
- Preserved inactive Withdrawn exclusion, staff-Removed inclusion and real zero-page
  participation in the average denominator. Latest eligible Challenge supplies its
  numeric base Approved Pages total, including zero. No-history N/A remains distinct
  from zero. Modifiers, qualification/completion bonuses and Game credit excluded.
- Shared helper automatically corrects Group member-directory statistics, Challenge
  Reader detail, Team roster optional historical columns and future previous-average
  checkpoint evaluation. Stored checkpoint results are not replayed or rewritten.
  Reader profile history, Chronicle and Wrapped retain their separate calculations;
  none modified. Participants table remains compact without reintroducing statistics.
- Cumulative policy documented in `docs/PRODUCT_POLICIES.md`; tracker updated. New
  focused test file `core/test_cumulative_reader_history.py`. No other runtime file,
  dependency, schema/migration, export or interface change.
- **10 focused tests / 10 passed** after the reproduced regression. Coverage:
  Completed-to-Archived continuity; cumulative later dates/current exclusion; Group
  isolation; Withdrawn versus staff-Removed/zero/no-history; pending/rejected/removed
  books; every ModifierProvenance source category excluded from base totals; latest
  start-date/ID ordering; latest zero; actual directory/Reader-detail/Team consumers;
  future checkpoint evaluation with Archived history and byte-equivalent saved
  checkpoint rows retained after subsequent reads/evaluation processing. Initial
  fixture import alias corrected before the reproduction; no application scope change.
  No previous test suites repeated. Local missing-staticfiles warning unchanged.
- Local/Dev Django checks **zero issues**, migration drift **none** and final
  `git diff --check` **passed**. No migration or statistical backfill performed.
- Verified Dev source/image/Compose/environment/mounts unchanged against previous
  layout preservation before writes. Private source/config/runtime and SQLite-safe
  backups at `/srv/docker/northbound-dev/h4c1-preservation-20261202T125128Z`, integrity/
  FK checked; restoration notes retained. Synchronized only `core/reader_planning.py`
  and restarted only `northbound-dev/web`, without dependencies/pull/build.
- Final **849 mounted-source hashes** verified. HTTP health **200 OK**, running/restart
  count zero; zero startup errors/warnings. **78 live tables**, including checkpoint
  records and SQLite sequences, unchanged from immediate pre-restart backup;
  integrity OK, **0 FK errors**, **97 core migrations**, no pending migrations/drift.
  Dedicated Dev data mount unchanged. Six image-owned compatibility hashes and 18
  existing identity/gzip asset responses verified. Existing image/version label
  discrepancy unchanged; no rebuild required.
- Discord environment gates off, saved global block retained; real email/password
  reset disabled; Discord/Hardcover/Challenge/backup workers disabled and absent.
  No real messages, database corrections or production access.
- Evidence: `/private/tmp/northbound-v115-a2/h4c1-reproduction.log`,
  `h4c1-focused-tests.log`, `h4c1-history-backup.txt`, `h4c1-history-verification.json`.

**Complete / Local Only; awaiting user acceptance.** No blocker. Excel export and
new dependencies not implemented. H3B and Phase E remain paused. No browser
validation, commit/push, release preparation/publication or production deployment.


## H4C-2 — Participants Excel export — Awaiting Approval

December 2, 2026. H4C-1 user acceptance received based on focused automated validation.
H4C-2 implementation Complete / Local Only; stop for **manual export acceptance**.

- Authorized full-Challenge registration-answer managers get **Export Participants**
  beside existing top-level actions. GET directly downloads one .xlsx, no setup page.
  All saved enrollments included regardless of UI search/sort/filter; saved current
  Team assignments, never pending dropdown values. Download link/title identifies
  saved data; no client state submitted. Registration status Active/Withdrawn/Removed.
- Server predicate combines active actor, Challenge access, existing Group management
  capability or assigned Host authority, and absence of restricted-Host scope. Group
  capability cannot bypass a Host restriction. Ordinary Readers/Leaders/Floaters have
  no new permission. No broader participation, review or registration access granted.
- Shared `historical_participation_rows` supplies the exact H4C-1 population to old
  base-only statistics and new export statistics. Existing ReaderPlanningData shape,
  Approved Pages calculation and consumers retained. Bonus-inclusive helper calls
  `challenge_score_totals` once per eligible Challenge for only eligible Readers,
  reading saved Approved Pages and active credit provenance; no rate/award rebuild.
  Both Last values come from the same latest start-date/ID Challenge; six statistics
  share the same cumulative Group population/count. Individual Games included;
  direct Team Games excluded by authoritative individual service, not subtraction.
- Workbook columns: Reader Name (Display Name), Last Base, Last With Bonuses, Total
  Base, Total With Bonuses, Average Base, Average With Bonuses, Completed Challenges,
  Current Team, Registration Status, then configured registration questions in order.
  No history: blank Last/Average, numeric zero totals/count. Eligible zero/staff-Removed
  retained; Withdrawn excluded. Blank unanswered questions; Number answers numeric,
  multiple choices readable. Explicit string cells for every text field/header prevent
  formulas (including whitespace-prefixed payloads) and unintended hyperlinks; legacy
  illegal XML controls sanitized for readable valid XML. Frozen A2, native filters,
  readable wrapped styled header/widths; safe descriptive Group/Challenge filename.
  Response attachment, private/no-store and nosniff. No external sheet service used.
- Files: `core/reader_planning.py`, new `core/participant_export.py`, new
  `core/participant_export_views.py`, `core/views.py`, `core/urls.py`,
  `templates/core/month_participant_list.html`, `requirements.txt`; focused new
  `core/test_participant_export.py`, affected compact-page assertion in
  `core/test_participant_management.py`; PRODUCT_POLICIES.md and tracker updated.
  No model/schema change or migration. No profile-history/Chronicle/Wrapped changes.
- **26 distinct focused Django cases passing**: 15 export cases, 10 affected H4C-1
  shared-population/consumer/checkpoint cases, one affected compact-button case.
  Scope matrix/cross-Group/restricted Host denial; full saved list despite filters;
  six calculations; frozen provenance/configuration/cache distinction; real individual
  Game receipt versus direct Team receipt; Completed/Archived, zero/no history,
  Removed/Withdrawn, cumulative later dates; Display Name/text safety; every question
  type/order/blanks; numeric cells; XLSX XML parsing/read-only round trip/style/filter/
  freeze/filename/download headers. Stored checkpoint snapshots and business credit
  preserved. Existing unrelated suites not repeated; no browser or Excel/Sheets GUI
  automation. Manual Excel/Google Sheets usability acceptance remains outstanding.
- Initial fixture double-closed a Django streaming response, closing its TestCase
  connection; corrected to rely on the test client's automatic streaming close.
  Corrected fixture field/status labels, then created Game awards while Active before
  archiving, within existing advertised amount limits. No application scoring rules
  weakened. Local missing-staticfiles warning unchanged. Django checks **zero issues**,
  migration drift **none**, `git diff --check` **passed**.

### H4C-2 Dev dependency/source reconciliation (future operations must use this configuration)

- Added pinned `openpyxl==3.1.5` and `et-xmlfile==2.0.0` to existing requirements.
  Local validation uses isolated temporary package directory, not a shared venv
  modification. Public PyPI wheels downloaded once; Dev build uses verified wheel
  hashes offline (`--network=none`, no pull) from its existing local image. No rendering
  dependency, new service, production image, release artifact or publication.
- Preserved original Dev source/config/env/mounts/image metadata and SQLite-safe
  current/immediate-pre-restart backups under
  `/srv/docker/northbound-dev/h4c2-preservation-20261202T130821Z`.
  Source hashes/config verified before change. Original image retained; new Dev image
  only adds the two workbook packages and updated requirements. Every pre-existing
  installed package version preserved; pip check passes; inherited user/env/command/
  working directory unchanged. Base image layers retained as prefix of derived image.
- Dev-only image **`northbound:dev-v115-h4c2-openpyxl-3.1.5`**, ID
  `sha256:fd4db3d61fb37e055d16c4748e62fd3958bbaf716021996ffc7a9b6ee1ea66d7`.
  Previous image ID `sha256:c23c9faa248f4b0be5254247bf133e67ad30b08eee9ae60bba6332fb81bd1886`
  remains available. Six mounted runtime files synchronized; requirements updated in
  derived image. Recreated ONLY project `northbound-dev`, service `web`.
- **ACTIVE DEV COMPOSE CONFIG NOW:**
  `/srv/docker/northbound-dev/h4c2-preservation-20261202T130821Z/deployment-h4c2.json`.
  It differs from preserved previous configuration only in Dev image. Do NOT reuse
  hardcoded A2 configuration blindly in future sync scripts: that selects the old
  image without openpyxl. Keep this path private (configuration contains secrets).
  RESTORE.md requires matched source/image rollback, preserving later writes and
  leaving live database intact unless separately necessary. No automatic downgrade.
- Pre-switch image metadata comparison initially assumed optional Entrypoint key;
  corrected to compare absent/None safely. Resume reused its existing private build
  context after correcting directory reuse; no source/runtime switch occurred before
  these checks passed. Post-switch environment verification stopped on list ordering;
  sanitized comparison proved all keys/values identical and no duplicate keys. Fixed
  verifier to compare exact mappings. No environment value or isolation adjustment.
- Final **851 mounted-source hashes** verified. Runtime openpyxl/et-xmlfile versions
  verified. Six image-owned compatibility hashes verified (five unchanged; requirements
  intentionally updated). **78 live tables** equal immediate pre-restart backup;
  SQLite integrity OK, **0 FK errors**, **97 core migrations**, plan empty/no drift.
  Persistent dedicated Dev mounts unchanged. HTTP health **200 OK**, container running,
  restart count zero, zero startup errors/warnings; 18 identity/gzip asset responses
  verified. Base revision/version labels remain inherited (118a950 image label,
  v1.1.4-dev-f8ac2a6 runtime); this is dependency-only Dev packaging, not a release.
- Discord environment gates disabled and saved global block retained; email/password
  reset disabled; Discord/Hardcover/Challenge/backup workers disabled and absent.
  No real external notifications/email or production access. No Dev fixtures/data
  migrations, database repair or scoring recalculation.
- Evidence `/private/tmp/northbound-v115-a2/`: `h4c2-initial-tests.log`,
  `h4c2-corrected-workbook-tests.log`, `h4c2-base-consumers-tests.log`,
  `h4c2-game-and-name-tests.log`, `h4c2-export-backup.txt`,
  `h4c2-export-verification.json`; private remote dependency-build log, package/image
  verification JSON, old/new Compose configs, source/database backups and RESTORE.md.

No unresolved scoring/authorization decision. **Awaiting manual export acceptance**.
H3B and Phase E remain paused. No production access, commit/push or publication.


## H3B-1 — Server Reader Rumble PNG investigation — Awaiting Approval

December 2, 2026. H4C-2 accepted after manual interface/workbook review. User reports
November Dev export contained **all 48 participants and all required columns**, with
no eligible historical statistics populated. Populated-statistics manual verification
is deferred to Phase E. This is NOT classified as a defect: helper includes eligible
Completed/Archived enrollments only and excludes the exported Challenge itself. In
Phase E check actual relevant lifecycle/enrollment/withdrawal eligibility first; do
not assume older calendar dates imply eligible history. No Dev/production database
was inspected for this read-only investigation.

### Existing renderer and reuse boundary

- `core/reader_rumble.py` authorizes scoped staff AND individual-score visibility,
  selects active enrollments/current Team assignments, ranks canonical individual
  scores, and supplies branding, Group timezone, slots 5/10/15/20/25. Direct Team Game
  points are absent because `challenge_score_totals` is individual-only.
- `static/js/reader_rumble.js` draws the actual **1080 x 1350** PNG: gradients,
  roundRect panels, text measurement/wrapping/shrinking, medals, PNG branding and
  cropped banners, locale-formatted values/timestamp. Five slots have podium styling;
  20/25 use two columns. Pure drawing is mixed with document/dialog/Image/toBlob/
  object-URL/download/event logic. Cannot simply require this file in Node unchanged.
- Extract the current drawing code once into a runtime-neutral callable module,
  with supplied Canvas/context, decoded images with normalized dimensions, authorized
  data and explicit timestamp/locale. Keep browser UI/loading/blob/download adapter;
  add small Node image/PNG adapter. Neither duplicate the drawing algorithm nor
  replace it with a Pillow rewrite. Node Images may use width/height instead of browser
  naturalWidth/naturalHeight; normalize at the adapter boundary. Inject time so
  previews/server goldens can compare deterministic output. Preserve current layouts.
- Fonts are **Arial** for content and **Georgia** for title. No bundled woff/ttf/otf
  assets found under static. Browser rendering already depends on installed fonts.
  Server/browser pixel identity is therefore not promised by selecting an engine.

### Options (documented capabilities, not locally benchmarked)

1. **@napi-rs/canvas — recommended first candidate.** Node-API Skia binding, prebuilt
   Linux glibc x64/arm64 targets; project documents no separately installed graphics
   system dependencies and a glibc minimum. Still needs Node runtime, correct native
   package and actual fonts. Native declarations include roundRect, cropped drawImage,
   measurement, paths and PNG encoding needed here. Reuse shared Canvas calls with
   image/encoding adapters; no DOM/browser required. Explicit GlobalFonts registration
   supports deterministic faces; Unicode/emoji/fallback coverage needs validation.
   Expected lighter build/runtime deployment than Chromium and fewer distro graphics
   dependencies than node-canvas source builds. This is an architectural expectation,
   NOT measured latency/RAM or verified fidelity. Pin a published package/Node version
   and architecture-specific binaries/lockfile during approved implementation; main
   branch/package metadata is not a tested release selection.
2. **node-canvas — viable second choice.** Cairo-backed Canvas API also declares
   roundRect/cropped images/measureText and registerFont. Shared renderer reuse is
   possible. Inspected v3.2.0 documentation lists Linux x64 glibc prebuilds; unsupported
   targets/source builds need Cairo/Pango plus build tooling and optional JPEG/SVG/GIF
   libraries as applicable. Do not assume all versions lack ARM prebuilds: upstream
   newer release branches differ; verify the exact selected release. Cairo/Pango font
   shaping/rasterization may differ from browser Skia, so visual parity still needs
   matched fonts and comparison. More potential native-build/runtime-library work in
   the Python slim image, especially across amd64/arm64.
3. **Headless Chromium — contingency only.** Can execute the original Canvas in a
   real browser engine, providing strongest browser-API compatibility, without an
   interactive session. Requires a browser binary, OS packages/fonts and automation
   dependency (or an equivalent bounded command adapter). Larger image, higher cold
   startup/process/memory burden and sandbox/version maintenance than a Canvas-only
   adapter are expected. Puppeteer documents a substantial Linux Chrome download
   plus headless-shell by default; do not treat it as a small npm-only addition.
   Even Chromium needs the same fonts for matching text. Justified only if native
   Canvas fails an approved fidelity/API requirement; no reason to choose it first
   for this fixed image with no HTML/CSS layout. If ever approved, run an ephemeral
   process INSIDE the same application container, no remote browser/sidecar/daemon.
4. **Formatted Discord embeds — explicit fallback.** Lowest incremental dependency
   and rendering-resource cost: reuse existing JSON transport. Reliable structured
   rankings, but cannot preserve medals, branding/layout, typography or the existing
   PNG appearance. Discord controls the presentation. Not a substitute for approved
   graphic reuse and not a silent fallback after a rendering failure; owner approval
   required if offered. Destination privacy requirements remain identical.

### Recommended single-container implementation after approval

- Add Node runtime + pinned @napi-rs/canvas/native binary + approved font files to the
  existing Northbound application image (multi-stage dependency build if useful).
  No new container, service or persistent worker. Keep openpyxl and existing packages.
- Python supplies authorized structured JSON and bounded local/static/media asset
  inputs to a **short-lived Node subprocess**; it returns PNG bytes and exits. No HTTP
  rendering service, interactive browser login/session, eval of supplied code, or
  long-lived Node process. Reuse existing application/scheduling invocation later;
  do not enable currently disabled workers in this phase.
- Prefer trusted local storage reads for inherited logo/banner and the fixed Northbound
  mark rather than loading the application page or fetching arbitrary URLs. Branding
  currently returns storage URLs; resolve through authorized storage in Python and
  enforce size/dimension/time limits. If remote storage is supported, use a controlled
  fetch policy; server-side loadImage must not become an arbitrary URL/SSRF/file reader.
  Keep webhook secrets outside renderer inputs/logs.
- Serial/bounded concurrency, deadline/termination, input/output byte and image limits,
  PNG dimensions/signature validation, error/temporary-file cleanup and safe status
  reporting. One 1080x1350 RGBA surface is ~5.6 MiB before decoded branding, native
  caches, encoding and Node overhead; real peak RSS, cold-start time, PNG size and
  image-layer increase must be measured in the approved prototype. No invented size
  or performance guarantees. Prefer no network in the render subprocess itself.
- Fonts: either use appropriately licensed Arial/Georgia faces supplied/approved for
  distribution, or approve visually suitable open fonts consistently for browser AND
  server. Register all required weights/fallback glyphs; load browser fonts before
  measurement. Do not silently alias unrelated fonts and claim identical appearance.
- No schema migration expected for shared renderer/adapter. Node package manifest/
  lockfile and Docker changes plus fonts/licensing expected; no dependencies installed,
  image built, source implementation or runtime synchronization during investigation.

### Unresolved privacy/scoring visibility decisions

- H3A configuration authority (`core/team_discord.py`) does NOT imply individual-score
  visibility. For example, a Team Leader may configure Team notifications but be denied
  the manual Rumble by Hosts-only score settings. Preserve the existing renderer/data
  authorization; do not impersonate a superuser or weaken it for automation. Decide
  how scheduled jobs revalidate truthful configuration responsibility when roles change.
- Authorized staff viewing data does not authorize publishing it to everyone with a
  Discord channel/webhook destination. Existing `discord_eligibility.py` recognizes
  Community/Moderator, not Team delivery. Team audience consent/visibility policy must
  be approved before real delivery; generic connectivity-test transport is NOT a
  permission bypass for score PNGs. Restrict every payload/artwork/receipt/cleanup to
  its Team and recheck master/Dev gates and scope before dispatch.
- H3A approved Base/Bonus switches are independent; current manual builder only offers
  base or base+bonus. Bonus-only adapter must explicitly use canonical modifier_pages,
  correct labels/filtering and existing tie/zero rules; never accidentally send total
  score when Base is off. No direct Team awards in individual Rumble. Shared drawing
  should remain independent of this authorized data selection.
- Empty-roster behavior (manual currently produces no PNG), automatic lifecycle windows
  and failure fallback/notification choices remain for the later delivery approval;
  this investigation does not enable posting, attachment transport or a scheduler.

### Focused validation recommended after implementation approval

- Existing browser drawing-call expectations after extraction; same data/time/assets
  rendered through both adapters at all slot sizes, podium/two-column layouts, ties,
  long/Unicode/emoji names, large values, all branding inheritance/fallback/crop cases,
  missing assets and empty roster; matched fonts/weights and Group timezone/DST.
- Golden-image/manual visual comparison with a stated anti-aliasing tolerance, not a
  claim of cross-engine byte equality. Measure Linux amd64/arm64 cold rendering, peak
  RSS, concurrent scheduling limits, output size and image increase; failure/timeout/
  cleanup and malformed/oversized asset cases. Verify disabled external integrations.
- Data-scope/Reader-score visibility and recipient-consent tests before attachment/
  automated delivery. Separate renderer acceptance from later Team delivery claims,
  schedule idempotency, destination isolation and previous-message deletion tests.

Primary documentation consulted (read-only; capabilities not executed):
- https://github.com/Brooooooklyn/canvas (README, index.d.ts, package.json on main)
- https://github.com/Automattic/node-canvas/blob/v3.2.0/Readme.md
- https://github.com/Automattic/node-canvas/blob/v3.2.0/index.d.ts
- https://pptr.dev/guides/headless-modes
- https://pptr.dev/guides/installation
- https://pptr.dev/guides/system-requirements

**Recommendation:** approve a bounded shared-renderer + @napi-rs/canvas prototype,
with explicit font choice and visual/performance acceptance, before Team Discord
attachment/scheduling implementation. This turn changed only this tracker. No tests,
dependencies, rendering code, database access, Discord message, Dev synchronization,
production access or Phase E work performed. Stop for approval.


## H3B bounded Canvas prototype — Awaiting Approval

Authorized shared-renderer extraction and synthetic browser/server comparison only.
No Discord delivery, scoring/privacy changes, new services/containers/workers or
permanent Dev startup/dependency integration. Browser appearance/fonts unchanged.


### Bounded prototype results — December 2, 2026

**Complete / Local Only; Awaiting Approval for review, not permanent runtime integration.**

- Extracted the existing Canvas drawing verbatim into
  `static/js/reader_rumble_canvas.js`. Browser adapter `reader_rumble.js` and its
  template load the shared module; existing preview, enlargement, download, filename,
  dimensions, typography declarations, colors, medals, branding crops and layout
  formulas retained. No graphic redesign or substituted font. Updated only affected
  browser test loading. New prototype-only `tools/reader_rumble_prototype/` contains
  bounded Node CLI, Python child-process launcher, pinned candidate manifest and README;
  no application endpoint, scheduler or delivery feature.
- Synthetic rankings/branding only. Compared original pre-extraction browser code
  against refactored browser using identical fixed data/time/assets in isolated local
  Chrome: **eight pairs byte-identical**. Cases Top 5/10/15/20/25, Northbound-logo
  fallback, sparse 25-slot layout and no-branding case. Existing **54 affected browser
  Canvas cases pass**, including long names, zero/empty lists, branding failures,
  timestamp, shared preview/download bytes and stale-control behavior. No unrelated
  application regression suite or Phase E work performed.
- Generated **1080x1350 PNGs inside existing northbound-dev** through a fresh short-lived
  Node child per render. Candidate Node **v22.23.5**, @napi-rs/canvas **1.2.1**, Linux
  x64 glibc 2.41. Official Node archive SHA-256 and npm package SHA-512 integrity
  verified. No additional container/service/worker created, and no application image
  built/replaced for this prototype. Dependencies staged only under container /tmp.
- **Demonstrated font issue before any font change:** stock Dev has no font files;
  layout/artwork renders but text is absent. One bounded private comparison then used
  the same original installed Arial/Georgia regular/bold files from the Mac, without
  substitutes. Explicit registration weights corrected native automatic face selection
  (otherwise regular text selected the last bold face). Browser files/fonts unchanged.
  Font files never entered Git, permanent dependency packaging or a published artifact.
- With original faces, side-by-side review shows matching layout, colors, medals,
  artwork and broadly matching text. Latin accents, Cyrillic and Greek work. **CJK
  and emoji still show missing-glyph boxes on the server** because browser OS fallback
  fonts are absent. This is a real limitation, not claimed pixel parity. No time spent
  substituting fonts or chasing minor antialiasing differences. Additional approved
  fallback coverage/font distribution plan remains necessary before permanent use.
- All eight final original-font synthetic layouts rendered successfully. Mean absolute
  RGB difference against browser is 0.536–1.829 /255 across complete images; this is
  diagnostic only and does not waive glyph failures or imply visual acceptance.
- Approximate observed cold child-process time **184.5–243.85 ms**, median **203.36 ms**;
  peak renderer RSS **83.71–90.59 MiB**. Sample PNGs **256,464–373,136 bytes**.
  Eight serial synthetic samples on this Dev host, not a concurrency/load or ARM64
  benchmark. Python/Gunicorn baseline memory is additional to the Node child RSS.
- Docker impact estimate from actual staged files: Node/native JS package payload
  **153.65 MiB uncompressed**, original four font faces **2.16 MiB**, approximately
  **155.81 MiB** added runtime payload if packaged unchanged. Existing Dev image
  **209.26 MiB**; naive uncompressed projection about **365 MiB**. No image build or
  compressed-layer size measured; future fallback fonts/packaging can change this.
  This is lighter than requiring a browser stack architecturally, not a measured
  head-to-head Chromium image-size comparison.
- Graceful failure checks: empty roster, invalid slots, missing Node binary and forced
  deadline return structured failure metadata/no PNG; missing/disallowed artwork
  falls back to available branding with warnings. Final adapter also fails explicitly
  on missing required Arial/Georgia rather than returning a textless PNG. Original
  font successful path rechecked after that guard. Approved eventual fallback is a
  **formatted text Discord message**, not implemented/sent by this prototype.
- Runtime limits: 256 KiB JSON, <=25 rows, bounded local PNG assets (5 MiB /16M pixels /
  6000px side), 8 MiB output, 10-second default child deadline. No renderer URL fetch,
  application session, webhook secret or real scoring data. No scoring/privacy rule
  changes. Shipping validation/authorization and Unicode handling still need their
  later approved integration work; this CLI is not an exposed production service.

Side-by-side artifacts (original browser LEFT, server RIGHT):
`/Users/taylor/.codex/visualizations/2026/12/01/01a22f8f-cd6e-7f40-8b0e-489e5ef39bb0/reader-rumble-prototype/`
contains `top5-comparison.png`, `top10-comparison.png`, `top15-comparison.png`,
`top20-comparison.png`, `top25-comparison.png`, `fallback-comparison.png`,
`sparse-comparison.png`, `no-branding-comparison.png`, `unicode-comparison.png`.
Raw images, fixture JSON, original browser script, official dependency metadata,
stock/final metrics, failure results and final runtime check are preserved privately
under `/private/tmp/northbound-v115-a2/rumble-prototype/`.

- After preserving results locally, **removed the task's temporary Dev runtime and
  private font files**. Verified original application image ID unchanged; all **851
  mounted source hashes unchanged** against H4C-2, environment/mounts unchanged,
  health **200**, one project container (`northbound-dev`), no Node processes or
  additional/background workers. Discord environment gates off, saved global block
  retained, email/password reset disabled. No Dev restart/source synchronization or
  persistent image/startup integration. No database writes, webhook messages,
  production access, commit/push, release artifacts or publication.
- Final `git diff --check` passed. Investigation/reference Chrome harness required a
  virtual-time adjustment for async encoding; final eight comparisons succeeded.
  Cleanup verifier placeholder collision was corrected before execution; final
  cleanup/isolation verification passed. These were task-harness fixes, not product
  behavior changes.

**Assessment:** technically suitable as a bounded same-container PNG renderer;
review original-font distribution/Unicode fallback coverage and ~156 MiB uncompressed
payload cost before permanent integration. Preserve browser output; do not replace
its renderer or redesign it. Stop for visual review. H3B delivery and Phase E have
not begun. H4 historical-statistics manual validation remains deferred to Phase E.


## H3B-1B — Permanent renderer runtime — Blocked at font licensing checkpoint

H3B-1A accepted following user manual review of Top 5 and Top 25 comparison graphics.
H3B-1B authorized: pinned Node/@napi-rs/canvas inside the same application image,
shared browser/server drawing unchanged, no added service/container/worker, original
Arial/Georgia declarations, supplementary CJK/emoji fallback, bounded subprocess and
safe failures. No Discord delivery or scoring/privacy expansion.

### Verified licensing findings before packaging

- Prototype used exact original Arial/Georgia regular/bold files installed on the
  Mac. They were temporary/private comparison inputs, removed from Dev, never Git
  assets or part of a distributable image. Their presence on a licensed desktop is
  NOT evidence of permission to redistribute them in Northbound's application image.
- No verified redistribution grant for those exact files is available in this
  workspace. Microsoft lists Arial and Georgia as proprietary families and directs
  software/server redistribution users to extended licensing. Its Windows font FAQ
  explicitly distinguishes bitmap graphic output from redistributing font software,
  and says document embedding permissions do not authorize embedding fonts in apps.
  This FAQ is Windows guidance, not a determination of the Mac files' specific EULA;
  do not claim that it independently proves the applicable Mac license prohibits use.
- Retaining Arial/Georgia family declarations is different from shipping those font
  binaries. An OS-installed fallback can render a declaration without that face, but
  silently substituting a different Latin face would no longer preserve the accepted
  prototype typography. Do not register unrelated fonts under proprietary names and
  represent them as the originals.
- Noto Sans CJK's actual `Sans/LICENSE` and Noto Emoji's root LICENSE are SIL OFL 1.1.
  They explicitly permit bundling/redistribution with software subject to included
  copyright/license notices and other OFL conditions. These are suitable licensed
  supplementary candidates; preserve exact pinned upstream files, notices and checksums
  when implementing. This verifies candidate license terms, NOT yet runtime coverage,
  emoji compatibility or a completed packaged-font inventory.
- Legacy Microsoft Core Fonts packages have distinct historical distribution terms;
  no package/EULA was selected or assumed to grant rights for these Mac font versions.
  Do not infer permission from third-party mirrors, a document-embedding flag or the
  fact a package manager can download a font.

Primary sources read:
- https://learn.microsoft.com/en-us/typography/fonts/font-faq
- https://learn.microsoft.com/en-us/typography/font-list/arial
- https://learn.microsoft.com/en-us/typography/font-list/georgia
- https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/LICENSE
- https://raw.githubusercontent.com/googlefonts/noto-emoji/main/LICENSE

### Specific decision required

Choose either a font source/license explicitly covering the intended server and
application-image redistribution of genuine Arial/Georgia faces, or approve evaluation
of explicitly licensed open-font Latin fallbacks while retaining the existing family
names in declarations. The latter is a typography decision; visual comparisons would
be required before acceptance. No substitutes are selected or installed by this turn.
An explicitly confirmed suitable existing license can supply the original font path;
ordinary desktop availability alone is insufficient evidence for this packaging gate.

No runtime/Docker/dependency/application implementation change made during this
checkpoint. No tests, image build, Dev synchronization/restart, font copying,
containers/services/workers, webhook messages, scoring/privacy changes, Phase E or
production access. Only this tracker updated. Existing local prototype work preserved.
Image-size/performance/font-coverage validation remains pending the font-source
resolution; no completion or new validation is claimed. Resume H3B-1B after the
primary-face licensing/typography decision, retaining all approved single-container
and bounded-renderer requirements.


### H3B-1B resumed — approved open-font plan

Option 2 approved. Use unmodified, licensed Liberation Sans/Gelasio on server with
Noto Sans CJK/Noto Color Emoji supplements. Browser/shared Arial/Georgia declarations
remain unchanged. No proprietary font binaries bundled. Runtime/image validation
In Progress; no Discord delivery, scoring/privacy changes or Phase E.


## H3B-1B — Open-font runtime delivered — Awaiting Approval

December 2, 2026. Licensing checkpoint resolved by explicit Option 2 approval.
Implementation **Complete / Local Only; stop for updated graphic/manual review**.
No delivery/scoring/privacy policy changes or Phase E work.

### Runtime, appearance and license compliance

- Existing Canvas module/layout and browser Arial/Georgia declarations unchanged.
  Browser preview/enlarge/download uses shared drawing and retains the accepted
  original-browser output. Server-only context adapter resolves Arial to **Liberation
  Sans**, Georgia to **Gelasio**, then explicit **Noto Sans CJK SC / Noto Color Emoji**
  fallback. No renamed/modified font binaries and no proprietary Arial/Georgia files.
- Exactly five unmodified font files: Liberation Sans Regular/Bold, variable normal
  Gelasio, Noto Sans CJK SC Regular and Noto Color Emoji. Font software notices permit
  software bundling under **SIL OFL 1.1**, with notices included. Exact font/notice
  source URLs, commit/package versions and SHA-256 hashes are in
  `deploy/reader_rumble/manifest.json`; notices in `deploy/reader_rumble/licenses/`.
  Runtime preserves those notices plus font-embedded copyright records in
  `THIRD_PARTY_NOTICES.txt`. No extra font families or full OS font package installed.
  These are explicit open-font fallbacks, not claims of genuine Arial/Georgia.
- Node **v22.23.5**, @napi-rs/canvas **1.2.1**, matching Linux native package pinned by
  official archive SHA-256/npm SHA-512 integrity. Production Dockerfile now assembles
  this reproducible payload in a build stage and copies it into the existing app
  image. No additional application container/service/daemon/worker. Node runs only
  as a short-lived child on a render call. Existing Python/openpyxl dependencies kept.
- `core/reader_rumble_rendering.py` and `reader_rumble_renderer.cjs` provide internal
  bounded rendering only. No exposed route, actor bypass, scheduler or Discord POST.
  Existing service must authorize data/recipient scope during later integration.
  Resource/input/output limits and timeout kill/reap are documented in
  `deploy/reader_rumble/README.md`; 96 MiB JS heap is NOT a hard native-RSS cap.
  Safe failures retain approved formatted-text fallback metadata, without sending it.

### Focused actual validation

- **8/8 focused Python tests pass**: one-child/minimal environment/no shell, resource
  limits, busy gating, missing binary, timeout kill/reap, invalid PNG, sanitized failures,
  manifest pins and license hashes. **54/54 directly affected browser Canvas checks
  pass** for original layout, text bounds, branding/fallback, preview/download and stale
  controls. No unrelated suites repeated. Django checks **0 issues**, migration drift
  **none**, `git diff --check` **passed**. No schema migration.
- Same eight synthetic cases rendered in the actual packaged Dev image: Top 5/10/15/
  20/25, Northbound fallback, sparse 25-slot and no-branding. **8/8 successful**, all
  1080x1350. Same input data/assets/fixed timestamp as accepted original-browser
  comparisons. **李明 · 月** and **River 🌙** now render correctly, including color moon,
  instead of missing-glyph boxes. Latin accents, Cyrillic and Greek remain readable.
  Did not chase minor typography/antialias differences or evaluate alternative faces.
  No claim of exhaustive emoji/ZWJ/language coverage; only the requested sample and
  layout cases demonstrated. Linux amd64 executed; ARM64 source pins exist but its
  image has not been built/tested in this checkpoint.
- Five additional actual image failure paths checked: empty list, invalid slots,
  forced deadline, missing runtime, and forbidden/missing artwork. First four return
  safe text-fallback metadata/no PNG; artwork case retains available branding with
  two warnings and generates PNG. Synthetic validation files removed afterwards;
  no real rankings, reading data or webhook credentials used.
- Actual packaged-image cold wall time **215.03–269.39 ms**, peak Node RSS
  **81.20–93.42 MiB**, PNG sizes **258,713–374,391 bytes**. Eight serial samples, not
  load testing; Python/Gunicorn memory additional. Local Docker image size
  **408,705,974 bytes (389.77 MiB)** versus old **219,428,506 bytes (209.26 MiB)**:
  measured increase **189,277,468 bytes (180.51 MiB)**. This is uncompressed local
  image Size, not registry-transfer size. No published/compressed image measurement.
- Font source retrieval initially selected a commit/path lacking a current notice,
  then the upstream Noto Emoji current branch no longer had font binaries. Resolved
  by pinning coherent upstream font/license revisions and the last revision containing
  the approved Noto Color Emoji binary; all chosen bytes/hash notices verified. No
  different font family selected or licensing exception assumed.

### Dev preservation, image and compatibility

- Secure preservation directory:
  `/srv/docker/northbound-dev/h3b1b-preservation-20261202T194225Z`.
  Verified previous source/config/image/env/mounts against final H4C-2 baseline;
  source archives/manifests, old image metadata, config and SQLite-safe current/
  immediate-pre-restart backups retained, integrity/FK checked. RESTORE.md describes
  matched source/image rollback with later writes preserved; no automatic DB restore.
- Dev image **`northbound:dev-v115-h3b1b-renderer`**, ID
  `sha256:945ee8a1ca0feaebec562b4d070f7009f53346ddf544768b363a7bfb9e79e976`.
  Built offline from preserved existing H4C-2 image using the exact verified runtime
  payload, without pulls or extra runtime packages. Old image retained. The same
  build_runtime.py/manifest assembled the payload; production Dockerfile uses that
  builder in its normal image build. Full release/multi-architecture image validation
  remains deferred; no release preparation or publication.
- **ACTIVE DEV COMPOSE CONFIG NOW:**
  `/srv/docker/northbound-dev/h3b1b-preservation-20261202T194225Z/deployment-h3b1b.json`.
  Only Dev image differs from previous config. Future Dev syncs must use this path,
  not old A2/H4C-2 configs, which select images lacking the renderer. Config is private.
  Recreated only `northbound-dev/web`. Five mounted runtime files synchronized:
  core renderer/helper, shared Canvas, browser adapter and Reader Rumble template.
- Final **854 mounted-source hashes**, **27 packaged runtime file hashes**, six existing
  image-owned compatibility hashes and **22 identity/gzip static asset responses**
  verified, including new shared Canvas/adapter. **78 live tables**, including SQLite
  sequences, unchanged from immediate pre-restart backup; integrity OK, **0 FK errors**,
  **97 core migrations**, plan empty/no drift. Dedicated Dev data mount unchanged.
  Health **200 OK**, running/restart count zero, zero startup errors/warnings.
  Existing source-version/base-image revision reporting remains inherited; not a release.
- One project application container, no persistent Node process or additional workers.
  Discord environment gates off, saved global block retained; real email/password
  reset disabled; Discord/Hardcover/Challenge/backup workers disabled and absent.
  No real outbound messages, DB migrations/corrections, production access or deployment.

### Files and review evidence

- Product source: `Dockerfile`, `deploy/reader_rumble/build_runtime.py`, manifest,
  README and four license notices; `core/reader_rumble_rendering.py`,
  `core/reader_rumble_renderer.cjs`; shared/browser Canvas/template from accepted
  prototype now synchronized. Focused `core/test_reader_rumble_rendering.py` added.
  Browser/shared drawing not redesigned. Existing prototype files preserved as evidence.
- Updated side-by-side graphics (browser LEFT; packaged server RIGHT):
  `/Users/taylor/.codex/visualizations/2026/12/01/01a22f8f-cd6e-7f40-8b0e-489e5ef39bb0/reader-rumble-open-fonts/`
  contains `top5-comparison.png`, `top10-comparison.png`, `top15-comparison.png`,
  `top20-comparison.png`, `top25-comparison.png`, `fallback-comparison.png`,
  `sparse-comparison.png` and `no-branding-comparison.png`.
- Private evidence `/private/tmp/northbound-v115-a2/rumble-open/`: source hashes/font
  notices, candidate/runtime payload, focused test log, packaged-metrics.json,
  final-summary.json and raw PNGs; locators `h3b1b-runtime-backup.txt` and
  `h3b1b-runtime-verification.json` in the parent directory. No proprietary fonts
  in packaged inventory or repository.

Await user review. No Discord delivery, scoring/privacy changes, Phase E,
production access, commit/push, release artifacts or publication performed.


## H3B-2A — Ranking data and publication investigation — Complete / Local Only

December 2, 2026. H3B-1B accepted by the user after manual review of both updated
comparison graphics. No further font/rendering changes requested. This checkpoint
inspected local source only and changed only this tracker; no tests, database access,
Discord messages, Dev synchronization, production access or Phase E work.

### Confirmed existing behavior

- **Visibility:** `core/reader_rumble.py::can_generate_reader_rumble` requires an
  authenticated active actor, Challenge access, `can_view_reader_scores` and scoped
  staff/oversight access. Restricted Hosts remain constrained to their assigned Teams.
  `core/permissions.py::_can_view_competition_domain` governs Challenge-level Reader
  score visibility: Everybody, Hosts, Hosts/Floaters, Hosts/Floaters/Team Leaders and
  Team Members, with existing administrative oversight. Completed/Archived scores
  become visible to Group members; this is not anonymous publication permission.
- **Reader preferences:** no per-Reader individual-score hiding or Discord-score
  publication consent preference exists in the inspected profile/models and ranking
  path. `UserProfile.discord_username_is_public` controls Discord username disclosure,
  not score visibility or publication. Rumble uses public/display names, not Discord
  usernames. Existing Challenge Community/Moderator opt-ins authorize those separate
  destinations; they do not currently authorize a Team destination.
- **Roster/transfers:** `build_reader_rumble` includes active Challenge enrollments
  with a current, unended assignment to this Team, within the Group. Unassigned or
  inactive enrollments are excluded. A transfer changes the next generated roster:
  the Reader's whole individual Challenge score follows their current roster position.
  This does not rewrite earning attribution. Rumble is a current roster ranking,
  not a reconciliation of all historical contributions retained in Team standings.
- **Scores:** `core/score_aggregation.py::challenge_score_totals` supplies Base from
  Approved Pages on approved/non-removed submissions, Bonus-only from active eligible
  `ModifierProvenance.amount`, and combined as their sum. Frozen credited amounts,
  including individual Game awards, are read rather than recalculated using current
  settings. Dedicated Direct Team Game credits enter `challenge_team_totals` separately
  and cannot enter these individual ranking totals.
- **Zeros/ties/slots:** existing options are 5/10/15/20/25 (default 20). Exclude-zero
  filters on the selected score, not Base alone. Ranking sorts descending score,
  then case-insensitive public name and membership ID; consecutive ranks and a hard
  slot cutoff are used, including ties at the cutoff. Fewer eligible Readers yield
  fewer rows. Preserve these conventions.
- **Settings:** `TeamDiscordNotification` already stores independent Base/Bonus,
  include-zero, slots, enablement, encrypted destination, schedule/timezone, deletion,
  revision and configuring actor. `core/team_discord.py` preserves scoped configuration
  authorization; configuration access is not identical to score-view authorization
  (e.g. a Team Leader may configure while Hosts-only scores prevent Rumble generation).
  Team-specific delivery/generation records already exist. No new configuration is
  required to select ranking content.

### Recommended bounded implementation after approval

Reuse/extend `build_reader_rumble` rather than duplicate its roster, authorization,
branding and ordering. Preserve existing browser defaults/API; add internal selection
of `base_pages`, `modifier_pages` or `total_pages` from the same canonical scoring
result for Team preferences (the current browser builder supports Base/combined only).
Pass its existing rows/labels/branding into `render_reader_rumble`, resolving only
trusted local branding assets through the accepted adapter. No new scoring service,
Reader privacy controls or ranking schema is demonstrated necessary.

Before delivery, reload Team/configuration and recheck active actor, scope, score
visibility, configuration revision/destination and master controls. Recommend using
`configured_by` as the scheduled authorization principal and blocking delivery when
that actor loses access, until an authorized manager saves the configuration again.
Do not impersonate a Reader or give a scheduler blanket score-view authority.
Keep Team destinations, message tracking and cleanup independent; neither reuse a
Community/Moderator webhook nor pass real ranking data as an unscoped connectivity
notice. Existing `discord_eligibility.py` recognizes only Community/Moderator;
Team-specific eligibility must be implemented explicitly during delivery work.

### Actual policy decision before delivery

**Does enabling a Team destination explicitly authorize publishing that Team's
Reader names/scores to its configured Discord audience, provided the configuring
actor still has scoped score-view authority, even when Challenge score visibility is
restricted?** Recommend yes, using existing Team enablement as the explicit opt-in,
without new Reader controls or requiring Community/Moderator opt-ins. This is a
recommendation, not an approved policy: external webhook recipients are unauthenticated,
and existing `discord_community.py` explicitly does not equate authenticated score
access with external audience permission. The accepted renderer and guarded generic
webhook tests do not resolve that publication boundary. No new scoring decisions are
required; retain existing roster, ties, slots and frozen-credit behavior.

Later focused validation should cover all three scoring modes, current transfers,
inactive/unassigned enrollments, zero filtering/ties/slots, direct-Team-credit exclusion,
actor permission loss, restricted Hosts, current configuration/destination checks and
safe renderer failure. No validation was executed in this read-only checkpoint.
Delivery implementation remains Awaiting Approval; Phase E remains paused.


## H3B-2A — Authorized Team ranking/render integration — Complete / Local Only

December 2, 2026. User approved Team enablement as authorization for external
publication of Team Reader Display Names, rankings and selected scores, including
restricted-visibility Challenges. Configuration authority alone does not grant score
access. Policy recorded in `PRODUCT_POLICIES.md`; no additional preferences,
checkboxes or confirmations introduced. Awaiting user acceptance of this checkpoint.

### Implementation

- `core/reader_rumble.py`: backwards-compatible `include_base=True` option; Base,
  Bonus-only and combined select the existing authoritative base/modifier/total keys.
  Browser defaults unchanged; no new scoring calculation or historical-rate changes.
- `core/team_discord_rumble.py`: reload current actor/Team/configuration through H3A
  authorization, require enabled Team settings, then use existing independently
  authorized Rumble service. Preserve active enrollment/current assignment filtering,
  Team transfer behavior, zero filtering, deterministic name/ID ties and slot limits.
  Return one authorized payload alongside accepted renderer result for eventual text
  fallback. Normalize only trusted inherited model artwork/static fallback into bounded
  temporary PNG files; no arbitrary URL fetches. Node subprocess remains short-lived.
- `templates/core/team_discord_settings.html`: one concise publication notice; existing
  notice that automated delivery is inactive retained. No manual/scheduled report
  delivery, transport calls, webhook messages, dependencies, containers or migrations.
- **Correction to prior investigation wording:** `core/identity.py::public_name` uses
  the legacy `UserProfile.discord_username` field as the current **Display Name**.
  `discord_username_is_public` is retained legacy state, not an operative score or
  publication preference; account tests confirm it is not editable there. Existing
  Display Name behavior remains unchanged with either legacy flag value. No separate
  Discord username/contact/mention fields are added to ranking output. The earlier
  statement that this flag currently controls username disclosure was inaccurate.

### Focused validation

**11 distinct directly affected tests passed**: 9 new adapter cases plus 2 existing
ranking compatibility cases. Covers all three metrics, frozen provenance and
individual Game credit, actual dedicated Direct Team credit exclusion, permissions
(including configuration without score access, inactive actor, restricted Host and
other-Team denial), current transfers/inactive rosters, zero/tie/slot handling,
Display Name compatibility, shared PNG/text rows, renderer authorization and trusted
local JPEG-to-PNG artwork normalization. Existing renderer/font suites not repeated.

First local invocation lacked the already-approved openpyxl dependency on its Python
path; used the existing H4C-2 isolated package directory, installing nothing. Two new
synthetic fixtures initially failed (duplicate existing profile / missing required
Game-award reason); corrected fixtures and reran only failed/new tests. Previously
passing cases were retained. Initial 6 passes + subsequent 4 passes + final 1 pass
cover the 11 distinct cases. Local system checks: 0 issues; migration drift: none;
`git diff --check`: passed. One existing local WhiteNoise missing-staticfiles warning
on the compatibility view test; no Dev startup warnings/errors.

### Dev synchronization and preservation

- Prior 854-file source manifest matched; existing renderer image/mounts/environment
  values unchanged. Environment list order differed only; compared name/value maps.
- Preservation: `/srv/docker/northbound-dev/h3b2a-preservation-20261202T200947Z`.
  Affected source archive/hashes and current SQLite-safe backup verified; immediate
  pre-restart backup retained. Restoration instructions preserve database unless
  explicit restoration is required; remove only listed new files when rolling back.
- Synced exactly 3 runtime files named above; all **855 mounted source hashes** match.
  Restarted only `northbound-dev/web` using the existing H3B-1B renderer Compose config.
  Existing image, dedicated Dev mounts and read-only source mount behavior retained.
- HTTP `/health/`: **200 OK**; container running; startup errors/warnings **0**.
  All **78 database tables unchanged**, integrity OK, FK errors 0, **97 core migrations**,
  empty migration plan, no schema drift. All 27 packaged renderer files verified.
- All 7 existing environment integration/worker flags remain disabled; saved Discord
  global block retained; email/password-reset settings false; no background workers.
  No real messages or emails sent. Production untouched; no Phase E, commits, pushes,
  image builds/publication or release work. Existing Dev version/image-label discrepancy
  documented in H3B-1B remains unchanged.
- Verification evidence: `/private/tmp/northbound-v115-a2/h3b2a-ranking-verification.json`.
  Scheduled/manual delivery remains Awaiting Approval and was not implemented.


## H3B-2B — Team PNG delivery — In Progress

H3B-2A accepted based on focused automated validation. Bounded scheduled Active/Finalizing
and manual Active/Finalizing/Completed delivery authorized; mocked transport validation
only. Previous-message deletion and text fallback remain H3B-2C. No real Discord posts,
new dependencies/workers, Phase E or production access.


## H3B-2B — Team PNG delivery verified — Complete / Local Only

December 2, 2026. H3B-2A acceptance recorded above. H3B-2B implementation and focused
validation complete; awaiting user acceptance. H3B-2C and Phase E not begun.

### Implementation and safeguards

- `core/team_discord_delivery.py`: Team-scoped signed manual request IDs and durable
  `TeamDiscordDelivery` claims; deterministic per-Team scheduled-slot UUIDs backed by
  the existing unique request constraint. Claims commit before transport. Existing
  claimed/failed/uncertain requests are not automatically retried or reposted.
- `core/discord_scheduling.py`: existing `process_due_reports` dispatches Team jobs
  using the same worker, next-run/timezone/DST/slot helpers and 90-second grace. No
  missed-slot catch-up; configuration save/timezone-change boundaries prevent old
  slots from being sent. Disabled schedules do nothing. Scheduled reports require
  Active/Finalizing Challenges and current saved configuring-actor authorization.
- Existing H3B-2A authorized rankings/renderer supply saved slots, Base/Bonus/combined,
  zero filtering and current roster. Empty rankings send nothing; failed rendering
  records a safe failure, preserving the shared payload for later text fallback.
- `core/discord_notifications.py`: backwards-compatible optional PNG multipart
  attachment in the existing webhook transport. Keep webhook validation, no redirects,
  bounded request/response, final uncached global/Dev policy and caller delivery guard.
  Capture validated Discord message IDs; disable mentions. Team generation records
  isolate message history by Team/configuration/fingerprint and remain available for
  later cleanup. No Team message deletion occurs, regardless of saved preference.
- `core/team_discord_views.py` / `templates/core/team_discord_settings.html`: **Send
  Reader Rumble Now**, concise availability/blocking guidance and combined delivery
  history. Manual Active/Finalizing/Completed allowed; Draft/Upcoming/Archived blocked.
  Configuration and score-view checks both required, including at the final POST.
  Current actor/scope, Group/Challenge state, config revision/destination, master policy
  and rate limits are rechecked. Credentials/errors remain sanitized. Existing generic
  connectivity tests remain separate. No redundant consent or confirmation added.
- `PRODUCT_POLICIES.md` records this bounded delivery behavior. No new dependency,
  container, worker, model change or migration. Existing configured worker remains
  disabled in Dev; code availability does not activate delivery.

### Actual focused validation

**22 distinct focused tests passed: 20 new delivery/transport cases and 2 existing
transport compatibility cases.** Only affected tests ran; H3B-2A and earlier suites
were not repeated. Coverage: manual/scheduled claims and duplicate tokens/slots,
claimed/uncertain non-repost, Active/Finalizing/Completed lifecycle distinctions,
saved schedule/timezone/DST boundaries, no backfill, configuring-actor permission
loss, configuration-only versus score access, Reader/cross-Team denial, stale tokens,
mid-render and final-transport authority checks, global/Dev gates, empty/render failure,
rate limits, sanitized credential/transport failures, isolated generation history,
settings POST, existing scheduler dispatch, multipart bytes/message IDs and legacy
JSON/no-redirect/error behavior. All webhook delivery mocked; sockets blocked in new
delivery tests; no real messages.

First run: 3 transport cases passed and 14 delivery cases were blocked by a synthetic
fixture using prohibited direct lifecycle model saves. Fixture setup changed to
explicit test-only status updates; lifecycle rules unchanged. Next run: 13 passed,
1 fixture assumed a timezone different from its actual default. Corrected that
fixture and ran only its retry, 3 new failure/claim cases and 2 legacy compatibility
cases: 6 passed. Thus all 22 distinct cases pass; no previously passing group repeated.
Local system checks 0 issues, migration drift none, `git diff --check` passed. The
existing local missing-staticfiles warning appeared on a view test; Dev startup had
no errors/warnings. No browser automation or Phase E validation.

### Dev preservation and verification

- Prior 855-file source manifest, renderer image, effective environment values and
  mounts matched the accepted H3B-2A state. Preservation directory:
  `/srv/docker/northbound-dev/h3b2b-preservation-20261202T202307Z`.
  Verified affected-source archive/hashes, secure config snapshot and SQLite-safe
  backups, including immediate pre-restart backup; restoration instructions retained.
- Synced exactly the 5 runtime files above and restarted only `northbound-dev/web`
  with the unchanged active H3B-1B Compose config/image. **856 source hashes verified**.
  Dedicated Dev data mount/read-only source mounts unchanged; single container retained.
- HTTP health **200 OK**; container running; startup errors/warnings **0**. All **78
  database tables/content preserved**, SQLite integrity OK, FK errors **0**, **97 core
  migrations**, empty migration plan and no schema drift. Existing 27 packaged renderer
  files verified. No migration or image rebuild needed.
- All 7 integration/worker environment flags disabled; saved Discord global block
  retained; email/password-reset delivery disabled; no background workers. No real
  messages/emails, production access, commits/pushes, image publication or releases.
- Evidence: `/private/tmp/northbound-v115-a2/h3b2b-delivery-verification.json`.

Remaining limitation by scope: no formatted-text fallback or previous-message cleanup
until H3B-2C approval. Rendering failures currently send nothing. Live Discord delivery
has intentionally not been tested; Dev isolation remains in force. No unresolved
schema, authorization or scoring policy decision was encountered.


## H3B-2C — Text fallback and Team cleanup — Complete / Local Only

December 2, 2026. H3B-2B accepted based on focused automated validation. H3B-2C
implementation and focused verification complete; awaiting user acceptance. Phase E
remains paused. No real Discord messages or production access.

### Implementation

- `core/team_discord_delivery.py`: choose PNG or text before transport, using the
  exact same authorized ranking payload. Text retains Team/Challenge, selected metric,
  slots, rank order and timezone; reuse `discord_embeds` escaping, field chunks,
  pagination, UTF-16 budgets and mention suppression. Long reports may use multiple
  bounded messages. Never send text after an ambiguous PNG POST or restart a partial
  text delivery. Record each confirmed message ID immediately; only an entirely
  confirmed delivery becomes complete and may supersede previous reports.
- `core/team_discord_rumble.py`: unexpected artwork/render failures retain the
  already-authorized payload and return sanitized render-failure metadata, allowing
  text fallback. Ranking/authorization failures remain outside this fallback boundary.
  Neither format exposes internal errors or separately obtains different ranking data.
- `core/team_discord_cleanup.py`: Team destination adapter for the shared cleanup
  engine. Only older confirmed Team generations from the same configuration/webhook
  fingerprint become cleanup candidates following a successful replacement. Failed,
  partial and uncertain replacements retain previous messages. Recheck current Delete
  Previous preference, webhook identity, replacement actor's scoped publication
  authority, Challenge eligibility and master controls, including at each DELETE.
- `core/discord_cleanup.py`: extracted existing claim/retry engine for both Group
  and Team generations; preserved conditional SQLite-safe claims, 5-attempt limit,
  5-minute crash lease, exponential backoff, atomic state/cooldown updates and per-ID
  progress. Reuse existing specific-message DELETE transport (404 means deleted,
  bounded 429 cooldown, no redirects). Optional guarded Team deletes allow immediate
  manual cleanup without activating scheduling. Existing scheduler retries pending
  Team cleanup when scheduling/delivery gates permit. No new worker or container.
- `core/models.py` / `0098_team_rumble_cleanup_metadata.py`: seven additive Team
  generation metadata fields (format, superseded state, cleanup status/count/due/claim/
  failure). Preserve existing IDs/messages/default PNG classification; migration alone
  queues no deletions. Use sequence-safe AddField operations in both directions.
- `core/team_discord_views.py` / Team settings template: Text fallback diagnostic
  labels and previous-report cleanup status/attempt/failure history. Existing saved
  Delete Previous preference retained (default enabled). Policy documented in
  `PRODUCT_POLICIES.md`. No dependency, scoring, permission or eligibility changes.

### Focused validation — actual results

**31 distinct affected tests passed:** 16 new Team fallback/cleanup tests, 1 additive
migration/history/sequence case, 13 existing shared Group cleanup compatibility tests,
and 1 updated directly affected B2B render-failure case. Initial run **28/28 passed**.
Added final DELETE-gate and crash-lease checks plus updated former render-failure
expectation: 2 passed, 1 test helper accidentally captured a mock and recursed. Fixed
only that test's real-helper alias; targeted run **3/3 passed**, including that check
and two affected atomic cooldown/progress regressions. No broad or prior phase suites
repeated; 31 distinct cases now pass.

Coverage includes Unicode/embed budgets and multi-message order, mention suppression,
shared authorized payload, sanitized rendering exceptions, PNG ambiguity without text
repost, PNG/text replacements, full/partial text confirmation, preference/global and
permission pauses, webhook/Team isolation, retained previous messages on failure,
404 and 429 handling, partial deletion progress, bounded retries, expired cleanup
leases, manual operation with scheduler disabled, scheduled fallback and retry hooks,
current diagnostics, migration defaults and deleted-ID high-water preservation.
All webhook/DELETE transport mocked; sockets blocked in new delivery fixtures. No real
messages or emails. Existing local WhiteNoise missing-staticfiles warning on a view
fixture remains; Dev startup errors/warnings 0. System checks 0 issues, migration drift
none, whitespace check passed. No browser automation or Phase E validation.

### Dev migration, preservation and source synchronization

- Preservation: `/srv/docker/northbound-dev/h3b2c-preservation-20261202T204018Z`.
  Prior 856 mounted source hashes, image/command, mounts and effective environment
  matched H3B-2B. Secure source archive/config snapshot, SQLite-safe current and
  immediate pre-migration backups verified. Post-migration/pre-restart backups and
  matched rollback instructions retained; never discard subsequent delivery history.
- Dev starts `python deploy/supervise.py` directly, unlike the generic image startup
  script. Initial startup guard stopped before sync. Staged only the backwards-
  compatible migration into the existing running container; applied it via a short-
  lived `docker exec` Python process with external sockets blocked and all 7 integration
  flags checked disabled, before installing dependent runtime code. No temporary
  migration container, Compose/environment change or additional worker.
- Migration 0098 preserved every original business column/row, all 78 tables, all
  existing ID high-water marks and saved settings/messages. Only one migration record
  added. SQLite initialized a previously absent `core_teamdiscordgeneration` sequence
  to **0**; strict verification paused on that expected addition. Verified it was the
  sole new sequence, no existing sequence fell, no data/source drift occurred, then
  resumed from the same preservation snapshot without rerunning migration.
- Installed **8 runtime files**, restarted only `northbound-dev/web` using the unchanged
  renderer Compose config/image, verified all **858 source hashes**. Schema migration
  verification retained separately as `migration-verification.json` in preservation.
- HTTP health **200 OK**, container running, no startup errors/warnings. SQLite integrity
  OK, FK errors **0**, all original data preserved, **98 core migrations**, empty migration
  plan, no model drift. All 27 packaged renderer files and existing image-owned source
  checks retained. Existing Dev version/image-label discrepancy unchanged.
- Dedicated Dev data mount and read-only source mounts unchanged. All 7 integration/
  worker environment flags disabled; saved Discord global block retained; email and
  password resets disabled; no background workers. Single existing container retained.
- Verification: `/private/tmp/northbound-v115-a2/h3b2c-cleanup-verification.json`.
  Test logs: `h3b2c-initial-tests.log`, `h3b2c-final-tests.log`,
  `h3b2c-guard-retry-tests.log` in the same private directory.

No live Discord delivery/cleanup was tested, by instruction. No unresolved policy or
scoring decisions. Awaiting H3B-2C acceptance; Phase E, publication and production
remain unauthorized. No commits, pushes, release artifacts or production changes.


## H3 — Final owner acceptance and Dev restoration — Complete / Local Only

December 2, 2026. Owner explicitly confirmed all manual Discord acceptance scenarios
passed: PNG delivery, Team branding, rankings, Base-only/Bonus-only/combined scoring,
previous-message deletion and retention, formatted-text fallback and scheduled delivery.
This is owner acceptance evidence; Codex did not repeat live delivery or browser tests.
All planned H3 work is accepted. Ready for Phase E authorization; **Phase E not begun**.

### Current Dev baseline — original safeguards restored

Active Compose configuration:
`/srv/docker/northbound-dev/h3b1b-preservation-20261202T194225Z/deployment-h3b1b.json`.
Original renderer image, effective environment and persistent/read-only source mounts
restored exactly; same single-container architecture. All **858 runtime source hashes**
match accepted H3B-2C. Accepted ranking, rendering, delivery, fallback and cleanup
functionality retained; temporary function overrides removed.

All seven integration flags are **0**: Discord notifications, development allowance,
Discord events, Discord scheduler, Hardcover, Challenge scheduler and backup scheduler.
Saved GUI Discord override **False**. Email and password-reset delivery **False/False**.
All background workers absent. Existing scheduler/service functions restored to their
normal modules; no acceptance settings module, runtime mount or test guard remains.

### Targeted cleanup and data preservation

- Restored global block first, cleared temporary destination, disabled test scheduling,
  then recreated only Dev/web from the verified original configuration. No whole-DB
  restoration, reset or loss of intervening Dev work.
- Removed synthetic isolated Group/Challenge/Team, 5 Readers/profiles, 6 fixture
  memberships, 5 enrollments/assignments, 4 books, 3 scoring provenance rows, 4 synthetic
  audit events and their notification histories. **2 synthetic media files removed**;
  **2 shared pre-existing branding assets preserved**.
- Verification caught one additional notification configuration created during testing
  on an existing Team, also using the temporary destination. It was absent before
  testing and explicitly identified in memory by destination without logging the
  credential. Removed that configuration as well as the synthetic Team's configuration
  (2 temporary configurations total), 6 associated delivery records and 4 generations.
  The existing Team and its Reader/scoring data remain unchanged. All pre-existing
  Group/Team webhook configurations exactly match pre-test snapshots.
- Cleanup ran atomically and compared every table before/after against precisely the
  collected fixture deletions. **Every unrelated row and all ID sequences unchanged**.
  An initial strict check detected the additional test-only configuration and rolled
  the cleanup transaction back; after identifying it, the scoped cleanup passed.
- Removed private acceptance overlay, temporary Compose activation file, forced-text
  injection, fixture manifest, test readiness/guard scripts and owner-test instructions.
  Removed corresponding local temporary helper files. No temporary webhook credential
  or testing mechanism remains in release-bound source, configuration or documentation.
  Legitimate permanent regression tests and accepted rendering assets retained.

### Necessary restoration verification — actual results

- HTTP health **200 OK**; one running Dev container; original image/environment/mounts
  match preservation. No scheduler/event/Hardcover/Challenge/backup workers.
- Dedicated `/srv/appdata/northbound-dev` data mount and `/data/northbound.sqlite3`
  retained. SQLite integrity **OK**, foreign-key errors **0**, **98 core migrations**,
  empty migration plan. Django system checks **0 issues**, migration drift **none**,
  `git diff --check` **passed**. No regression suites repeated.
- Source hashes **858/858** unchanged. Normal publication, ranking renderer and scheduler
  function identities verified. Current Dev logs have no webhook-credential URL pattern.
  Repository/configuration/documentation scan for acceptance hooks and supplied test
  destination found none after retiring the temporary instructions.
- Original preservation assets and credential-free restoration/cleanup evidence remain
  securely under `/srv/docker/northbound-dev/h3-acceptance-20261202T211852Z`:
  `final-restoration-verification.json`, `fixture-cleanup-verification.json`, original
  configuration/source manifest and pre-test database backup. Fresh
  `database-restored.sqlite3` preserves the post-cleanup baseline. Do not restore the
  older database over subsequent work without separate approval.
- Local evidence: `/private/tmp/northbound-v115-a2/h3-final-restoration-verification.json`.
  Prior temporary activation/configuration files have been removed; this directory is
  preservation evidence, not an active acceptance environment.

No further Discord messages or deletion requests were sent during restoration. The
owner-created Discord webhook itself was not accessed/deleted; its Northbound temporary
configurations were removed. Production untouched. No Phase E, commit, push, image build,
publication, release preparation or deployment. Next checkpoint: **Phase E requires
separate authorization**, retaining previously deferred mobile/integrated scenarios and
populated historical export checks.


## E1 — Focused integrated validation — In Progress

Authorized validation only. Private synthetic test database and media under
`/private/tmp/northbound-v115-e1`; all network connections and SMTP delivery fail
closed, integration flags off. Cross-feature audit/Reader/staff correction, TBR
retirement/completion, historical configuration/authority, transfer/scoring/export
scenarios. No application fixes, Dev business writes, E2–E4 or production access.


## E1 — Focused integrated validation results — Complete / Local Only

December 2, 2026. Authoritative product policies and current tracker reviewed. Branch
`codex/v1.1.5`, HEAD `f8ac2a6`; existing 209-file dirty/untracked development state
preserved. Validation only: no application changes, fixes, Dev synchronization,
commits, production access or E2–E4 work. Awaiting owner review before further phases.

### Results and bounded coverage

**19 distinct new cross-feature scenarios passed; 0 unresolved failures; 0 confirmed
application defects.** No severity/reproduction/correction entries are required because
no application defect was established. Passing scenarios do not constitute full release
validation or replace the E4 regression suite.

- **Unified audit → Reader changes → independent qualifications:** ordinary approval
  leaves pending decisions intact; Reader notes/reference edits preserve approval and
  credit; page requests preserve existing credit while pending and reconcile upon
  approval. Subsequent Immersive approval retains captured percentage despite changed
  Challenge configuration. Pending Themes/prompts and reviewer attribution preserved.
  A late Immersive failure rolls back regular approval, Theme and prompt changes.
- **Queue and scope:** Reader correction tasks enter/leave both Review Queue and Needs
  Attention consistently; resolving one secondary leaves unrelated pending tasks
  visible. Group Owner Immersive-only oversight cannot decide other domains; outsider
  audit denied. Existing photo queue path remains separate.
- **Staff corrections → pending requests:** missed Immersive correction uses actual
  staff attribution, coexists with pending Reader pages and pending Theme, and correctly
  reconciles pages later. Atomic BOTM reassignment keeps TBR qualification and pending
  Reader request; subsequent page approval preserves independent Theme decisions.
- **Historical corrections:** Completed Host review of an existing Reader request,
  then Archived Platform Administrator page correction preserves captured Immersive
  rate and approved book. Archived non-admin and historical Reader edits denied. TBR
  descriptive edit keeps credit; historical removal revokes only dependent entitlement.
- **TBR lifecycle/scoring:** credited replacement retires original ID, preserves old
  match references/position and pending request; revised completion restores the one
  original 1000-point entitlement despite a later configured value of 9000, retaining
  frozen original earning set and separate current evidence. Forced reconciliation
  failure rolls back retirement, credits and request state. No duplicate entitlement.
- **Configured exclusivity:** earned dual Bingo/TBR survives policy transitions and
  page corrections; restoration uses original TBR amount, not changed configuration.
  Retired credited entries are not reactivated by a pending Reader page approval.
- **Configured photo evidence + shared completion:** Optional link-free photo and book
  prompt jointly complete Scavenger Hunt. A switch to Required followed by Completed
  void / Archived administrator restore preserves original evidence, credit and bonus;
  Host Archived restore denied and unrelated book approval remains intact.
- **Team transfers + Game credit + requests:** bulk preview makes no persistent change;
  application moves personal attribution while direct Team credit stays with its
  original Team. Pending Reader correction remains reviewable with fresh current scope:
  old Team Leader loses authority; new Team Leader can approve it. Replaying the same
  direct award request cannot duplicate credit. Late second-assignment failure rolls
  back assignments, Team Leader appointment changes and pending requests atomically.
- **Historical/export integration:** populated saved Completed/Archived Base and bonus
  scores, including individual Game receipts, export through the actual HTTP endpoint.
  Direct Team awards and stale submission score caches excluded. No selected-Challenge
  date cutoff. Staff-Removed/zero history included, Withdrawn and other Group excluded.
  Current Challenge excluded. Same eligible population used for all six columns and
  base-only planning statistics. Full saved roster exported despite search/Team/sort
  and pending-proposal query parameters. Persisted post-transfer Team is exported.
  Reader/Leader/Floater/outsider and restricted Host export denied; cross-Group URLs
  return 403/404. Stale roster scoring snapshots rejected without partial writes.

### Populated workbook evidence

Synthetic endpoint export saved at:
`/private/tmp/northbound-v115-e1/populated-participants.xlsx` (5,545 bytes).
For the returning synthetic Reader after transfer to South:
Last Base **100**, Last With Bonuses **130**, Total Base **300**, Total With Bonuses
**450**, Average Base **150**, Average With Bonuses **225**, Completed Challenges **2**.
Adding eligible staff-Removed zero-page history produces Last **0/0**, Totals **300/450**,
Averages **100/150**, Count **3**. Withdrawn and other-Group high scores do not leak in.
Numeric statistics, full roster, frozen header and filters verified by loading the
serialized .xlsx. This is synthetic automated HTTP/workbook verification; no browser
or native Excel UI validation was performed in E1.

### Previously empty November Dev statistics — resolved observation

One read-only diagnostic against Dev, with SQLite `query_only=ON` and sockets blocked:
November 2026 Challenge has **48 saved participants**, status **Active**. Its Group
contains **1 Active and 1 Upcoming Challenge**, and **0 other eligible Completed or
Archived Challenges**; **0 participants have eligible history**. Empty historical cells
in that earlier November export are therefore expected for the current lifecycle
population, not a reproduced statistics defect. No Challenge status or record changed.
All seven Dev integration flags, saved global Discord block and email/password-reset
isolation were checked and remain disabled. No messages or emails sent.

### Isolation, execution and evidence

- New private scenarios only in `/private/tmp/northbound-v115-e1/e1_integrations.py`;
  fresh SQLite test DB `/private/tmp/northbound-v115-e1/isolated.sqlite3` per targeted
  run, automatically destroyed afterwards. Synthetic local media; no production or
  Dev business data copied into fixtures. Network sockets, SMTP and Discord transport
  fail closed; integration flags disabled. Existing fixture factories reused, not
  their previously accepted isolated tests.
- Retained passing evidence: initial **9** valid cases, then **2**, then **1**, roster/
  export **4**, deferred **3** = **19 distinct passes**. Only blocked/new cases reran.
  Test-setup corrections (not application defects): actor-bound token helper, internal
  correction field name, required BOTM page snapshot, initial Game Active/Finalizing
  window, new-award reason and advertised award ceiling. Historical Game receipts were
  earned while Active before synthetic historical transition. No policy relaxed or
  application behavior changed to make tests pass.
- Test-name/status manifest and module hash: `summary.json` (19 pass / 0 unresolved),
  logs: `initial-results.log`, `second-results.log`, `third-results.log`,
  `roster-export-results.log`, `deferred-results.log` in the same private directory.
  Read-only Dev diagnostic: `dev-read-only-eligibility.json`. Reproduction wrapper:
  `run_e1.py`; individual cases can be selected by fully qualified test name from the
  manifest. Keep these as evidence for follow-up; not release-bound source changes.
- Django checks **0 issues**, migration drift **none**, `git diff --check` **passed**.
  Existing local WhiteNoise missing-staticfiles warning on HTTP fixtures only; no claim
  of deployed UI/static validation. Full regression suite not run (reserved for E4).

**Next gate (superseded):** E1 accepted by owner; E2 subsequently authorized. E3 and E4 still require separate authorization.
Remaining browser/manual presentation checks have not been performed; full regression
is reserved for E4. No fixes are proposed from this
run; no new features or accepted-interface redesign. No release preparation/deployment.


## E2 — Reader browser validation — In Progress

E1 acceptance recorded. Fresh isolated accepted-worktree instance on localhost:8767,
private SQLite/media under `/private/tmp/northbound-v115-e2`, DEBUG off and development
banner on; all integrations disabled and network/SMTP blocked. No Dev business records
changed. Synthetic Reader flows at desktop/375px/440px; no fixes or E3/E4.


## E2 — Reader browser validation results — Complete / Local Only

**2026-12-02:** E1 acceptance recorded. E2 validation completed; interface acceptance
and any corrections await owner approval. No application fixes, E3/E4, release work,
remote Dev synchronization or production access performed.

### Scope and isolation

- Actual authenticated browser use against the accepted worktree on localhost:8767:
  desktop 1280×900, mobile 375×812 and 440×900; real source templates/static assets,
  DEBUG off, development banner on. This is isolated local browser validation, not a
  claim of remote Dev container/browser parity. Temporary viewport override reset.
- Fresh private SQLite/media and synthetic ordinary Reader, reviewer, Group, four
  Challenges and six approved books under `/private/tmp/northbound-v115-e2`.
  No existing Dev business records copied or changed. Saved global Discord block,
  email/password-reset disables and all integration flags retained in the fixture;
  outbound socket and SMTP guards fail closed; no workers. No external messages sent.
- Private DB integrity `ok`; original six approval statuses and Recorded/Approved
  Pages pairs unchanged. Reader edits recorded with actual `e2-reader` actor.
  Temporary browser tab closed and dedicated localhost server stopped after checks.
  Fixtures/evidence retained privately for approved follow-up, outside release source.
- No test suite run, no E1 scoring tests repeated. Only tracker changed by E2 in repo;
  existing dirty application work preserved. Local staticfiles-directory warning is
  setup-only; source assets rendered. Browser setup/seed corrections are not defects.

### Observed Reader scenarios

| Area | Actual browser result |
| --- | --- |
| Approved descriptive editing | Normalized title/author, format, reference, notes and start date saved directly without reason/preview; approval and Approved Pages preserved. Identity-changing title/author rejected with review guidance. Completion date appropriately read-only in direct edit. |
| Correction requests | Pages, completion date, Immersive, BOTM and Personal TBR requests submitted; independent requests coexist. Recorded 350 / Approved 300 remain explicit and unchanged while proposed pages 360/date changes await review. Duplicate pending page request blocked with actionable withdraw guidance. |
| Feedback and subsequent requests | Seeded rejected page request shows reviewer feedback; later request 260 accepted without rewriting old rejection or Approved Pages 200. |
| Searchable selections | Five BOTM alternatives shown; search finds fifth selection; request submitted, with no arbitrary three-candidate limit. |
| Confirmed upcoming TBR | Registration closed and list confirmed: Add, Edit, Replace, Remove all completed through ordinary forms; list remained confirmed. Original entries 10/11/12 and positions 1/2/3 preserved. |
| Reader TBR locking | Active list hides entry mutations; direct Add URL denied. Opened Upcoming edit form, moved only private configured start into past while lifecycle stayed Upcoming, then submitted: server rejected stale form, original title intact; list displays Reader Locked. |
| Bingo/TBR configuration | Earned Bingo book in Exclusive Challenge has no TBR alternatives; Non-exclusive equivalent exposes nine alternatives and accepts TBR request without changing existing approved book/credit. Missing Exclusive explanation recorded below. |
| Photo evidence | Required blank URL blocked, valid synthetic Discord message URL accepted. Optional blank URL accepted; supplied non-Discord URL rejected with concise error. No attestation; pending photo clearly states no points awarded. No external URL followed. |
| Games | Future-hidden and closed-hidden Games absent from Challenge preview and Games listing; their direct URLs return Not Found. Open Game visible and readable without management actions. |
| Needs Attention | Ordinary Reader menu shows one photo rejection, reason, View/Resubmit/Dismiss only; no staff queue/settings. Resubmit succeeds and clears attention to empty state. Pending correction statuses remain visible on each book. |
| Responsive layouts | Actual desktop/mobile screenshots inspected: request/edit forms, TBR cards, photo and attention flows remain usable; one narrow own-books-table concern below. Screenshots saved only for specific issues. |

### Confirmed defect — E2-01 (Medium, guidance; no scoring bypass)

**Reproduction:** Earned Bingo book in an Exclusive Challenge → Request Correction →
Personal TBR. No eligible targets exist, but the page presents an empty required Book
selection, search and enabled Request Correction button. Browser validation prevents
submission; no reason explains exclusivity or what the Reader should do instead.
Non-exclusive equivalent does offer eligible choices.

**Source:** `core/reader_corrections.py:57` RequestForm derives eligible target queryset;
`templates/core/reader_correction_request.html:4` always renders the request form/button
without an empty/blocked-state explanation. Existing eligibility enforcement works.
**Recommendation:** explain configured restriction contextually and suppress/disable the
unavailable Add action while retaining legitimate other operations. No rule change.
Evidence: `/private/tmp/northbound-v115-e2/screenshots/exclusive-empty-choice-375.jpg`.

### Usability concerns — separate from functional failures

- **E2-02 (Medium): indirect edit navigation.** Challenge → own book title opens
  Submission Activity/history, with no Reader edit/request link. My Stats book titles
  are also plain text. The working path is Challenge Participants → own profile →
  Submissions → book workspace. Recommendation: owner-aware workspace link or a concise
  Edit/Request Correction action on history. Source: `templates/core/month_detail.html:21`,
  `templates/core/my_stats.html`; owner-aware path already exists in
  `templates/core/challenge_participant_detail.html:11`.
- **E2-03 (Medium): mobile own-book actions.** At 375px, participant Submissions table
  measures about 686px inside a 312px wrapper; Actions lie offscreen horizontally.
  Nine TBR and five BOTM previews also precede the books, adding substantial scrolling.
  Title remains usable; no action/data loss observed. Recommendation: compact Reader
  book cards or wrap actions, with a direct jump to own submissions. Source:
  `templates/core/challenge_participant_detail.html:11`.
  Evidence: `/private/tmp/northbound-v115-e2/screenshots/mobile-book-actions-375.jpg`.

No confirmed scoring, authorization, duplicate-credit or data-integrity failure in E2.
No changes to accepted policies recommended. Source eligibility protections were not
relaxed. No fixes implemented; owner approval required before addressing findings.

### Evidence and next gate

Private `results.json` records saved book states, request statuses, actual Reader edit
attribution and SQLite integrity; `manifest.json`, `seed.py`, `bootstrap.py`, `serve.py`
and `server.log` retain synthetic reproduction setup. Screenshot paths above are issue
artifacts, not release files. `git diff --check` passed after tracker update.

**Awaiting Approval:** review E2 findings and authorize any corrections separately.
E3, E4, release preparation and production work remain unauthorized.


## E2 corrections / E3 — In Progress

Owner authorized E2-01/02/03 corrections and E3 staff/configuration/mobile validation.
Only affected E2 behavior will be rechecked; existing isolated browser fixtures reused.
E4 and production remain unauthorized. No scoring/permission policy changes.


## E2 corrections / E3 results — Complete / Local Only

**2026-12-02:** Owner authorized the three E2 corrections and E3. Acceptance is not
inferred. E4, release preparation and production remain unauthorized. No Dev sync or
remote access was performed; changes remain in the isolated local worktree.

### E2 corrections and affected validation

- Exclusive Bingo/TBR conflicts now show the configured restriction and omit the
  unavailable request controls/search. Existing `bingo_tbr.tbr_allowed` decides
  availability; server validation still applies. Existing earned-relationship paths
  remain available. No new scoring/permission logic.
- Own Challenge book-title and My Stats links open the Reader workspace; other
  viewers retain existing history links and authorization.
- Participant book table becomes labeled stacked rows below 640px; all actions fit.
  Browser measured table/wrapper **310/312px at 375px**, **375/377px at 440px**.
  Desktop participant layout remains unchanged. Stylesheet version bumped to 51.
- **3 distinct focused Django behavior tests passed**, using existing fixture setup.
  Initial four-case run included one static-template assertion subsequently removed;
  it is not counted as retained regression evidence. Only the affected restriction
  case reran after final template refinement: **1 passed / 0 failed**. No accepted
  feature suites or E1 cases repeated.
- Files: `core/reader_corrections.py`, new `core/test_reader_usability.py`,
  `templates/core/reader_correction_request.html`, `templates/core/month_detail.html`,
  `templates/core/my_stats.html`, `templates/core/challenge_participant_detail.html`,
  `templates/base.html`, `static/css/theme.css`, and this tracker. No migration.

### E3 browser evidence (desktop 1280px; mobile 375px and 440px)

Reused the E2 isolated instance/Reader, added private synthetic Host, Platform
Administrator, long Reader/Team names and historical enrollment. No existing Dev
business data copied or modified. Fixtures and outbound socket/SMTP guards retained
under `/private/tmp/northbound-v115-e2`; no credentials/webhooks added to release files.

| Deferred check | Observed result |
| --- | --- |
| Pending five-domain audit | Queue → book workspace: inline title edit plus regular/Bingo/Immersive approvals and Scavenger rejection saved together. Theme left unchanged and remained pending in Queue. Conditional rejection reason and sticky Save usable at 375px. |
| Approved-book requests/corrections | Independent Recorded Pages request approved while Approved Pages 300 and unrelated pending date request remained intact. Missed Immersive add used one concise preview/confirmation at 440px; staff requester/reviewer attribution truthful, underlying book and separate Reader request preserved. Navigation issue below. |
| TBR ordinary management | Completed-entry descriptive edit saved directly without preview. Credited replacement preview showed Reader total 3455→3335 and completion 100→0; confirmation retired entry 13, created entry 33 at position 1, retained original approved submission and unrelated entry IDs/positions. |
| TBR reassignment | Ordinary book workspace exposed current relationship and alternatives. One signed confirmation changed book 11 from entry 14 to entry 33; 20-point book credit retained, old relationship/history preserved. No destructive list rebuild. Shared BOTM service evidence retained from accepted automated coverage; not redundantly rerun. |
| Bulk participant assignments | Two pending changes persisted through search hiding one Reader. Bottom Save included both; combined confirmation showed 509 points moving with Reader. Both assignments persisted; save disabled once clean. Long names fit desktop and both mobile widths. Desktop region 1132px, content scroll 1130px. |
| Populated Excel download | Actual Export button downloaded all three persisted enrollments while Team filter showed one. Saved post-transfer Teams exported. Completed + Archived synthetic history populated six columns: Last 100/130, Total 300/410, Average 150/205; count 2. No-history Last/Average blank, totals/count zero; frozen header A2 and filters A1:J4. Browser download and read-only serialized cells verified; no native Excel/Google Sheets session claimed. |
| Challenge settings | Non-exclusive→Exclusive and Required→Optional saved through existing controls without altering existing decisions. Game edit displays both independent hide flags and Group-local timestamps. Scavenger structural freeze remains clear after activity. |
| Team Discord | Correct Team detail entry point; publication guidance and schedule/score/slot controls usable at 375px. Disabling both scoring categories blocked with clear error; combined settings saved with notification/schedule disabled and no webhook. Send/test unavailable; no transport invoked. Existing manual Discord acceptance was not repeated. |
| Historical/admin/Recovery | Scoped Host denied Archived ordinary book correction; Platform Administrator could open it through ordinary workspace after separate owner sign-in. Recovery links lead to ordinary management, diagnostics/safeguards collapsed; no repair/destructive operation run. Existing role matrix retained from prior focused validation, not repeated comprehensively in UI. |
| Separate photo workflow | Pending photo reviewed independently; link-only staff correction saved directly, retained Approved state and activity explicitly states no scoring change. No external evidence URL visited. |

### Remaining confirmed defects (no fixes applied)

**E3-01 — Medium: correction notes can focus the wrong request.** With pending
Immersive and BOTM requests on book 4, both forms render textarea `id_note` and labels
`for=id_note`. Clicking the BOTM note label focuses the Immersive textarea in
`correction-request-5`, not BOTM `correction-request-6`. The second textarea has no
unique accessible label; a note may therefore be entered against the wrong decision.
Source: `core/reader_corrections.py` `review_row`/`ReviewForm` and
`templates/core/includes/correction_request_review.html`. Recommend request-specific
HTML IDs (and verify live preview refresh preserves correct association), without
changing POST/service decision scope.

**E3-02 — Low: direct-workspace Reader-request decisions return to Queue.** Directly
open approved book 1 management (no Queue origin), approve its Recorded Pages request:
redirect goes to Review Queue. Other correction actions refresh the book context.
The request form omits `workspace_return=1`; `audit_return_url` defaults to Queue when
no signed origin/flag exists. Source: `templates/core/includes/correction_request_review.html:4`,
`core/reader_corrections.py:341`, `core/submission_workspace.py:39`. Recommend preserving
the existing validated workspace-return flag, while retaining signed Queue origins.

**Usability concerns, not established scoring defects:** Previously rejected, unearned
Scavenger book prompt has a Change or remove link but no initial approval choice in
its inline correction controls (earned Bingo exposes Restore/Remove). Existing
`configure_form` adds credit-decision fields only with earning evidence. A renewed
Reader correction request remains the supported route; direct staff retry is unclear.
Clarify that path before proposing any permission/service change. Optional photo
configuration retains generic “Require a Discord message link” help text after selecting
Optional; minor wording inconsistency. No E3 fixes implemented.

No confirmed scoring, authorization or atomicity failure. No new visual defect requiring
a screenshot artifact was found; no redundant screenshots retained.

### Final checks and stopping point

- Django checks **0 issues**; migration drift **none**; `git diff --check` **passed**.
- Private SQLite integrity **ok**; saved approval/independent qualification/request and
  retention invariants verified from browser results. Retired entries checked through
  `all_objects`; private verification-helper assumptions corrected, not app defects.
- Saved global Discord block, all seven integration flags, email/password-reset
  disables remain off; no workers, no external sends. Temporary browser tabs closed,
  viewport restored, exact localhost validation process stopped. Remote Dev and
  production untouched. No commit/push/build/deploy.
- Private evidence: `pre-e3.sqlite3` (consistent pre-E3 fixture backup),
  `prepare_e3.py`, `e3-results.json`, `export-check.json`, `fix-tests.log`,
  `final-guidance-test.log`, `server-e3.log`. Synthetic workbook downloaded to the
  normal browser Downloads folder; no release-bound fixture artifacts.

**Awaiting Approval:** E2 correction acceptance and E3 findings/corrections.
Stop before E4. No full regression suite run.


## E3 corrections / E4 — In Progress

Owner accepted E2 and authorized the two E3 fixes, conditional E3 acceptance after
validation, Dev synchronization, and E4 upgrade/image/full-regression verification.
Minor guidance concerns remain documented. Phase F and production remain unauthorized.


## E3 acceptance, Dev synchronization and E4 results — Blocked

**2026-12-03:** E2 user acceptance recorded. Both authorized E3 fixes passed focused
validation; the owner's conditional **E3 acceptance is now recorded**. Minor guidance
concerns remain deferred. E4 verification performed; it is **not accepted/complete**.
Phase F, publication and production work have not begun.

### E3 fixes — Complete / Local Only; synchronized to Dev

- `ReviewForm` now assigns request-specific `auto_id` values, including notes, hidden
  tokens and Approved Pages, while preserving field names consumed by existing JS and
  services. Live impact refresh retains the same request-specific IDs/labels.
- Reader correction forms carry the existing `workspace_return=1` flag. Direct
  workspace decisions return there; a validated signed Review Queue origin retains
  its Queue destination and supported filter. No arbitrary URLs or permission change.
- **2 focused tests passed**: unique labels/IDs and refreshed fragments; approval from
  workspace versus signed filtered Queue. A fixture Group-reference error was corrected
  before the successful run; no application policy relaxed. These cases also passed
  during the one subsequent full run.
- Files changed this step: `core/reader_corrections.py`,
  `templates/core/includes/correction_request_review.html`, focused tests in
  `core/test_reader_corrections.py`, and this tracker. No new migration introduced.

### Dev preservation/synchronization — verified

- Existing restored Dev source matched its authoritative preservation manifest before
  changes. Fresh private preservation:
  `/srv/docker/northbound-dev/e4-preservation-20261203T010806Z`.
  Full source archive/hash manifest, original container/configuration, SQLite-safe
  database backup and restoration instructions retained; secret configuration remains
  private with restrictive permissions and is not copied into Git.
- **8 outstanding runtime files synchronized** (E2 + E3); **858 mounted-source hashes
  verified**. Only `northbound-dev` stopped/started. No database migration applied to
  Dev (already at core 0098), and all database rows/sequences match the immediate
  pre-restart snapshot. Integrity `ok`, zero FK violations, empty migration plan,
  Django checks 0 issues, migration drift none. Updated CSS identity/gzip verified.
- Original accepted Dev image/configuration/environment and all mounts preserved:
  dedicated `/srv/appdata/northbound-dev`, four read-only source mounts. HTTP health
  200; one Dev container, no startup errors or enabled background workers.
- Global Discord block, all seven integration gates, email and password-reset
  disables preserved. No real notifications/emails or production access.
- Evidence: `/private/tmp/northbound-v115-e4/dev-verification.json`, `changes.json`,
  `backup.txt`; remote `synchronization-verification.json`. Only runtime files are
  synchronized; tests/tracker remain in the local development worktree.

### E4 isolated v1.1.4 → v1.1.5 upgrade

**Confirmed High-severity release blocker E4-01: SQLite identity high-water regression.**

Baseline migrated to released commit `f8ac2a6` / core 0090 using migration definitions
byte-verified against the tag. Isolated historical models populated synthetic Completed
and Archived enrollment, Teams, approved books, frozen Theme provenance/decisions,
confirmed TBR entries/completion receipts, and legacy individual Game awards/recipients.
High-water marks above surviving IDs model previously deleted identities. No Dev or
production records were used.

| Responsible migration | Table | Before sequence | After sequence |
| --- | --- | --- | --- |
| 0092 TBR retention | core_personaltbrbook | 10018 | 18 |
| 0092 TBR retention | core_personaltbrcompletionaward | 10002 | 2 |
| 0093 Bingo/TBR configuration | core_challengemonth | 10002 | 2 |
| 0094 photo evidence configuration | core_scavengerphotosubmission | 10000 | 0 |

Existing SQLite rebuilds in 0092–0094 reset sequence values to surviving row maxima.
0094 also rebuilds ChallengeMonth, so safeguards must cover **every affected rebuild**,
not just each table's first observed loss. Later sequence-safe 0095–0098 preserve their
input state but cannot recover already-lost high-water marks. Future IDs can reuse
previously deleted identities, threatening retained history/reference integrity.
**Recommendation (not implemented):** apply the established sequence-preservation
pattern to all earlier affected rebuilds and validate the full upgrade with deleted-ID
sentinels. Separately assess already-upgraded environments before any repair; do not
invent historical high-water values or modify Dev data silently.

Checks that passed:

- 73 baseline tables → 78 target tables; **all original business columns and rows
  preserved exactly**, including IDs, attribution, dates, legacy Game records and
  frozen earning evidence. No conversion of existing awards.
- Actual released v1.1.4 `challenge_score_totals` compared read-only against upgraded
  services: historical Base/Bonus/Total **200/95/295** and **100/55/155** identical,
  despite current Theme settings differing from frozen amounts.
- SQLite integrity `ok`, zero FK violations, target migration plan empty. Retained
  baseline, upgraded and stepwise copies all independently integrity/FK checked.
- Stepwise diagnosis isolates 0092–0094; no new migration/repair applied to source.

Evidence: `upgrade-result.json`, `migration-steps.json`, `v114-before.sqlite3`,
`upgrade.sqlite3`, `upgrade-steps.sqlite3`, and archived baseline source under
`/private/tmp/northbound-v115-e4`. Private fixture setup errors (Game end timestamp and
scoring import path) corrected before the completed diagnostic; no full suite rerun.

### E4 release-image packaging verification — passed, native architecture only

Built the existing production Dockerfile under a **Dev validation tag**, not a release:
`northbound:dev-v115-e4-packaging`, image
`sha256:5871a24aa33c859b79c7dbe9496dcaef7cc7a7f616902b96b40e5d9506287850`.
Native amd64 size **409,199,116 bytes (~390 MiB)**. Not published or deployed; running
Dev retains its original accepted image and updated source mounts.

- Clean full application build, non-root user, normal `deploy/start.sh` command.
  Dependency resolution passes `pip check`: Django 5.2.17, openpyxl 3.1.5, pinned
  Node v22.23.5 / Canvas 1.2.1. All 27 renderer inventory hashes verified, font licenses
  and attribution packaged; no environment credential or test files in `/app`.
- Temporary **network-disabled**, read-only container with fresh tmpfs database ran
  migrations/checks, single-container supervisor/Gunicorn and health 200. No host data
  mount, workers, additional service or persistent container introduced. Probe removed
  itself; ordinary Dev still one container, healthy and untouched by probe.
- Real shared renderer PNG, synthetic CJK/emoji input: **1080×1350**, **253,993 bytes**,
  **169.24ms**, Node peak RSS **152,076 KiB**. No Discord delivery attempted. Native
  architecture verified; ARM64/multi-architecture publication not claimed.
- Initial probe used an incorrect helper import; corrected to the existing renderer
  API before the successful probe. This was verification setup, not an image defect.

Evidence: local `image-build-result.txt`, `image-probe-result.json`; remote
`e4-image-build.log`, `e4-image-result.json`, `e4-image-probe.log` in preservation folder.

### E4 one full regression run — failed / release blocker E4-02

**No full-suite rerun performed.**

| Suite | Actual result |
| --- | --- |
| Django | **2,832 tests**, **2,603 successful**, **2 skipped**; **216 failure events and 80 error events** across **227 distinct affected test methods** (subtests cause multiple events). Runtime 1,317.191s. |
| JavaScript | **38 runner cases: 36 passed, 2 failed**. |

The complete run is **not green**; do not characterize all failures as confirmed
application defects. Initial bounded triage found:

- Migration-test incompatibility: `HostAccessMigrationTests` uses current ORM against
  old schema and restores only core 0090 rather than current leaves. Missing new
  columns and downstream schema-state errors must be corrected in test isolation.
- Isolation-harness conflicts: 54 failure/error events occur in Hardcover modules
  while write-back is deliberately disabled; 11 other events hit the fail-closed
  outbound-network guard. Tests need explicit mocked/isolated integration setup;
  **do not loosen Dev delivery safeguards** to make tests pass.
- At least 18 events use fixtures incompatible with accepted Challenge-start TBR
  locking or required photo evidence. Other failures include outdated interface
  wording/markup expectations; **203 events remain in a broad, untriaged bucket** and
  must not be dismissed as stale tests without focused examination.
- JS `challenge_book_picker.test.js` fixture omits current choice controls and fails
  at listener setup. `submission_association.test.js` still expects old confirmation
  checkbox/preview-button behavior. Static evidence indicates test-maintenance issues;
  no JS application change or test weakening performed.

These counts are provisional diagnostic categories, not an approved repair plan or a
claim that remaining behavior is correct. Retain all results and obtain authorization
for focused triage/corrections before rerunning only affected cases. The requested full
regression run has already been used once.

Evidence: `full-django.log`, `full-django.exit`, `full-js.log`, `full-js.exit`,
`failure-manifest.json`, `regression-summary.json` in the private E4 directory. Network
and SMTP guards remained active throughout; no existing Dev business records used.
Django system check 0 issues; final `git diff --check` passed.

**Stopping point:** E2/E3 accepted; fixes synchronized and Dev safe. E4 **Blocked** by
SQLite migration identity loss and unresolved regression results. No migration fix,
additional feature work, Phase F, commit/push/publication/deployment or production access.


## Targeted E4 remediation — In Progress

Owner authorized sequence preservation in 0092–0094 and grouped triage of existing
failure logs. No full regression rerun, other application/test fixes, Dev data changes,
production access or Phase F. Original E4 evidence retained.


## Targeted E4 remediation results — sequence fix Complete / Local Only; triage complete

**2026-12-03:** Only the approved sequence fix implemented. No other application/test
repair, full-suite rerun, Dev synchronization/data change, production access or Phase F.

### SQLite upgrade correction

- 0092–0094 now use the existing later-migration `SequenceSafe` pattern for every
  AddField/RemoveConstraint/AddConstraint capable of rebuilding a SQLite table, in
  both directions. Original state operations, defaults and schema remain unchanged;
  non-SQLite and collected-SQL behavior preserved. No additional migration introduced.
- New focused `core/test_upgrade_sequences.py`: **1 passed**, complete core 0090→0098
  chain with real inserted/deleted high-ID TBR entries, completion awards, Challenges,
  Photos and Games. Checks each intermediate migration, all original row projections,
  frozen credit, integrity/FKs; restores latest leaves in `finally` using historical
  models. No historical ID reuse or sequence decrease observed.
- Reused preserved v1.1.4 synthetic historical snapshot in a separate private upgrade:
  **zero sequence regressions**, original records/attribution preserved, exact released
  authoritative historical scores retained (**200/95/295**, **100/55/155** Base/Bonus/Total),
  integrity `ok`, zero FK errors, empty migration plan. Original failing evidence retained.
- Django checks **0 issues**, migration drift **none**, `git diff --check` **passed**.
  Files: migrations 0092/0093/0094, new focused upgrade test and this tracker only.
  Already-upgraded databases are **not repaired by editing applied migrations**. No
  high-water value has been inferred or changed in Dev. Future deployment must use
  the corrected source/image; the earlier E4 packaging image predates this fix.

### Grouped original failures — no full regression rerun

Counts below are **Django failure/error events**, including subtests, totaling the
original **296 events across 227 test methods**; they are not 296 distinct app defects.
Source/policy inspection and four targeted released-v1.1.4 comparisons were used.

| Classification / shared cause | Events | Recommended remediation |
| --- | ---: | --- |
| Test isolation: Hardcover disabled in E4 settings | 54 | Explicitly enable mocked feature behavior inside contract/processor fixtures; retain fail-closed sockets and real Dev disablement. |
| Test isolation: Discord transport replaced before tests import/mock it | 16 | Keep actual function under test; mock lowest HTTP boundary and retain outbound socket/SMTP guard. |
| Test isolation: migration tests use current ORM at old state / restore only 0090 | 10 | Query historical models; always restore captured current leaves in finally, and test ordering isolation. |
| Fixture lifecycle/time/evidence incompatible with accepted defaults | 20 | Use configured boundary-aware dates and valid required evidence; explicitly select Optional only in Optional-evidence scenarios. |
| Outdated accepted UI/labels/workspace/participant-column assertions | 128 | Assert current semantic controls/data/privacy rather than removed strings, CSS hooks, tab count or old buttons. |
| Outdated authority, reasons, Reader edits, award/exclusivity assertions | 54 | Update expected behavior to approved G policies, retaining negative scope/Archived-Admin checks, frozen amounts, receipts and atomicity. |
| Outdated error wording on incomplete frozen-award fixture | 1 | Assert the genuine integrity block and no mutation; use complete earning evidence for ordinary correction success. |
| Confirmed application regression: missing reference/edition hyperlinks | 5 | Restore existing safe external-link components in shared book summary/review and legacy edit context. |
| Confirmed application integration gap: new routes unclassified | 2 | Classify all 11 new routes as appropriate parents or intentional action/download exceptions; keep exact coverage assertion. |
| Unresolved: authority/history response expectations | 3 | Check response contents and POST authority against accepted policies, not status alone. |
| Unresolved: rereview idempotency and newly referenced-entry race | 2 | Verify no duplicate award/audit and proper stale/impact handling while preserving new referenced-entry correction powers. |
| Unresolved: metadata refresh control availability | 1 | Check actual scoped availability and rendered controls before changing assertion or application. |

Totals: **100 isolation/fixture**, **183 outdated approved-change assertions**,
**7 confirmed application-regression events (two shared causes)**, **6 unresolved**.
These classifications guide targeted repairs; no assertions were weakened or tests
changed to force passing results. Cases may expose further issues after their first
obsolete assertion/setup error is repaired; no clean-suite claim is made.

**Pre-existing comparison:** 4 selected tests run against exact `f8ac2a6` source.
Navigation classification, book-reference links and the previous zero-rate reward
behavior **passed**. The same Hardcover contract error reproduced with the E4 harness
because write-back was disabled: **one verified pre-existing harness incompatibility**,
already included in the 54 above, not a proven pre-existing production application bug.
No pre-existing application defect was established by this bounded comparison.

Reference-link gap: 5 events span the shared legacy edit/reference and review/Hardcover
paths; the old reference test passes for all three staff roles. Current audit summary
omits clickable references for ordinary editors, although editable URL values remain.
Navigation gap: 11 new entry, correction, export, Team Discord, Game correction and
participant-save routes are absent from NAVIGATION_PARENTS/EXCEPTIONS. Existing tests
correctly detect this; relaxing coverage would conceal the integration gap.

**JavaScript: two existing failures**, not rerun. Challenge picker fake DOM omits the
new choice-select controls; association test expects removed confirmation-checkbox
and old preview-button behavior. Recommend updated realistic fixture controls plus
strong assertions for tokens, selections, invalidation and guarded apply. No confirmed
JS application regression established from these two failures.

### Evidence / next work

Private `/private/tmp/northbound-v115-e4`: `sequence-remediation.log`,
`migration-fixed-steps.json`, `upgrade-fixed-result.json`, `upgrade-fixed.sqlite3`,
`baseline-triage.log`, `grouped-triage.json` (event-level categorization),
`targeted-triage-summary.json`. Existing full-run logs remain unchanged.

**Recommended sequence:** repair test isolation/fixtures first; restore safe reference
links and classify new routes; update approved-change expectations with equivalent or
stronger data/permission assertions; resolve the six remaining events using focused
reproductions. Run affected groups only, then request the next full regression gate.
No additional repairs or full run performed in this bounded authorization.
Dev remains at its previously verified state with all safeguards intact; modified
migration source/test remains local. E4 still Blocked. Stop before Phase F.


## Remaining E4 remediation — In Progress

Owner authorized grouped test/fixture repairs, reference links/navigation fixes and
six unresolved cases, followed by affected checks and one final full Django/JS run.
Dev synchronization is conditional on passing validation. No Phase F/production.

### Grouped remediation progress

- Corrected isolated test harness: retain real Discord functions under test and mock
  transport; block outbound sockets/SMTP; normal mocked Hardcover feature default;
  retain SQLite IMMEDIATE transactions. Dev configuration is unchanged.
- Historical migration fixtures now use historical models and restore captured leaves;
  date/evidence fixtures explicitly satisfy the scenario's lifecycle and configured rules.
- Restored safe reference/Hardcover links in the shared workspace; classified all eleven
  new navigation routes without relaxing route coverage.
- Updated obsolete UI/policy expectations while retaining negative authorization, preview
  rollback, preserved IDs/amounts/attribution and independent decision assertions.
- Six unclassified cases resolved: identical review is idempotent; reference changes
  now invalidate signed staff TBR entry state; Completed correction/read controls reflect
  approved authority; metadata refresh tested by its actual control.
- One additional defect surfaced after obsolete assertions were removed: an already-removed
  Game award GET attempted to add an error to an unbound form and crashed. It now shows
  the existing blocking reason without correction controls; no award/authorization change.
- All 227 originally affected Django methods have passing focused evidence across the
  successive affected-only runs. Two repaired JS fixture cases pass. Final full regression
  gate is next; no full rerun, Dev synchronization or release-readiness claim yet.
- Existing complete upgrade/deleted-ID and packaging evidence retained; no migration or
  dependency changes in this remediation invalidate those checks.

## E4 remaining remediation results — Awaiting Approval

### Corrections by shared cause

- Original 296 events are resolved: **100 isolation/fixture**, **188 outdated approved-policy/UI
  assertions**, **8 application-gap events** (reference links, route classification,
  newly acquired TBR references). All 227 originally affected methods have passing
  focused evidence. The six previously unclassified events are resolved; none remain
  unclassified. No assertions were relaxed to permit unauthorized scope, lost history,
  duplicate credit or partial application.
- Restored safe book reference/Hardcover links through a shared component; classified
  all 11 new routes with parents or intentional action/download exceptions.
- Staff entry stale tokens now include existing scoped reference/credit/request state.
  A new reference after opening an entry form invalidates its token.
- Additional application defect found during focused remediation: GET of an already-removed
  Game award added an error to an unbound form and crashed. The existing reason is now
  displayed safely with unavailable correction controls omitted. No scoring/permission change.
- Shared migration fixtures use historical models and restore current leaves; fixture dates
  and evidence meet their intended rules. The private isolated harness retains IMMEDIATE
  SQLite transactions and normal mocked feature behavior without replacing functions under
  test. Outbound socket and SMTP guards remain fail-closed. No Dev gate was enabled.

### Final regression evidence

- **One full Django run: 2,833 methods, 2,823 successful, 2 skipped; 28 assertion-failure
  events and 1 error across 8 methods, 1,339.828 seconds.** This was not a clean full run.
- Residuals: 27 display-assertion events across 6 methods came from overly broad wording
  replacements in this remediation; narrowed to the actual surfaces (Challenge cards versus
  Team standings, overview completion counts versus TBR selections, advanced-editor preview
  headings, and the specific removed override label). One stale-editor fixture needed an
  explicit timestamp advance under its fixed clock. One previously passing Team-ranking
  fixture used two immediate now() calls for a positive Game interval; equal timestamps
  hit the end-after-start constraint. It now supplies an explicit positive duration.
- These were test-only follow-ups; **no application code changed after the full run**.
  **9/9 focused rechecks passed**, covering all 8 residual methods and a stronger TBR
  reference/history-preservation assertion. No known unresolved test failures remain.
  No second full Django run was performed. Owner review must distinguish this combined
  evidence from a clean single full-suite result.
- **Full JavaScript: 38/38 passed**, zero failed/skipped.
- Django system checks: zero issues. Migration drift: none. `git diff --check`: passed.
- Existing complete v1.1.4 upgrade/deleted-ID and packaging evidence retained. No redundant
  upgrade replay or dependency/image build was needed: this work changed no dependencies
  or schema state. The repaired 0092–0094 execution safeguards are now synced to Dev;
  the existing 0098 Dev database required no migration reapplication.

### Dev synchronization and safeguards

- Confirmed effective remote source unchanged against the previous preservation manifest.
  Preserved source/config/runtime metadata and a consistent SQLite backup at
  `/srv/docker/northbound-dev/e4-preservation-20261203T063855Z`; archive hashes, SQLite
  integrity and foreign keys verified; private restoration instructions retained there.
- Synced **9 runtime files**: migrations 0092–0094, context processors, Personal TBR,
  Game award change view/template, shared submission workspace and new reference-link
  include. Tests/docs/backups/secrets were not transferred into runtime.
- Restarted **northbound-dev only**. **859 source hashes** match; image, Compose scope,
  environment and mounts unchanged; four source mounts remain read-only. Dev data
  remains exclusively `/srv/appdata/northbound-dev`.
- Health HTTP **200**; system check zero issues; no pending migrations/drift. Database
  records exactly match the new pre-restart backup; integrity `ok`, zero foreign-key errors.
- All seven environment integration/worker gates remain off; saved global Discord block
  retained; email/password resets disabled; no background delivery, Hardcover, Challenge
  or backup workers running. Existing image/single-container architecture unchanged.
  Static identity/gzip delivery verified. No real notifications or email sent.

### Evidence and release gate

Private evidence: `/private/tmp/northbound-v115-e4/` contains original and focused logs,
`final-full-django.log`, `final-full-js.log`, `post-full-targeted.log`, `final-checks.log`,
`sync-remediation.log`, `dev-verification.json`, and original upgrade/packaging results.
Known application remediation is complete locally and in Dev. **E4 Awaiting Approval**,
with the clean-full-run limitation above explicit; do not claim a zero-failure full Django
run. Phase F, commits/pushes, release/image publication and production deployment were
not performed. Production services/data remain untouched.

## E4 corrected-source full Django gate — Complete / Local Only

Owner separately authorized one full Django regression run against corrected source.
Executed once on December 3, 2026, using the established isolated SQLite harness
with outbound sockets and SMTP blocked. **2,833 tests: 2,831 passed, 2 skipped,
zero failures and zero errors; 1,328.450 seconds; process exit 0.** Django's test
system check reported zero issues. Runtime/test source hashes remained unchanged
throughout the run. No functionality or test changes were made during this gate.

The two existing SQLite skips require `has_select_for_update`: Host scope removal
versus roster changes, and submission versus in-flight withdrawal. No additional
backend/infrastructure or validation was introduced.

This clean full result supersedes the previous outstanding clean-full-run limitation;
prior failed-run and focused-remediation evidence remains preserved above.
**E4 Complete / Local Only; ready for owner acceptance. Acceptance is not recorded
on the owner's behalf.** No known E4 release blocker remains. Phase F still requires
separate authorization and has not begun.

Evidence: `/private/tmp/northbound-v115-e4/corrected-full-django.log`,
`corrected-full-django-result.json`, and `corrected-full-source.json`.
Existing JavaScript (38/38), upgrade/deleted-ID, packaging, browser, and verified
Dev synchronization/isolation evidence is reused. No separate JavaScript, migration,
packaging, browser or Dev synchronization checks were repeated. No Dev business
records, integrations, runtime configuration or workers were changed. No real
Discord/email delivery, production access, commit/push, release preparation or
publication occurred.

## Phase F release preparation — In Progress

E4 acceptance received from the owner on December 3, 2026. Phase F local preparation
only is authorized. Version metadata, professional release body, affected canonical
guides/Wiki payload and explicit 0091–0098 compatible upgrade/rollback procedures
are prepared. Application functionality and accepted validation evidence are unchanged.
Commit contents/message and static release-bound review are being finalized. No test
suites, Dev synchronization, remote runtime changes, production access or publication.

## Phase F results — Complete / Local Only

E4 owner acceptance is recorded. Release preparation is ready for review; this is not
a claim of Released/Deployed status or authorization to perform external operations.

- Version metadata: `VERSION` = 1.1.5; production Docker default = v1.1.5. Existing
  tagged CI supplies the same value plus actual revision metadata. Dev settings and
  Python development fallback remain unchanged. No new image was built.
- Prepared `V1_1_5_RELEASE_NOTES.md` (GitHub-ready, no emojis, Approved Pages capitalized),
  `V1_1_5_RELEASE_PREPARATION.md`, `V1_1_5_UPGRADE.md`, commit message and exact
  **293-file allowlist**. No staging/commit was performed.
- Updated README and affected canonical Reader/Host/Group/permission/matching/TBR-cover/
  Discord/backup/self-hosting guidance. Historical root manuals remain unchanged.
- Wiki status verified via read-only repository metadata: **disabled (`has_wiki=false`)**;
  the Wiki Git endpoint is unavailable. Local Home/release/sidebar payload and publication
  instructions prepared under `docs/wiki/`. No Wiki settings or remote pages changed.
- Prototype files remain local, hash-identical and excluded from Git/Docker release
  payload. Reviewed all candidate file paths and credential/artifact patterns: no
  credential/private-key/test-webhook matches or unintended binary/data/backup paths.
  Existing temporary acceptance/forced-text mechanisms are absent from runtime.
- **80 documentation links/anchors**, version consistency, release text checks and
  whitespace validation passed. F changed no application functionality, dependency
  pins or schema/migration logic. No test suites or Dev checks were repeated.
- Reused accepted E4: full Django 2,833 (2,831 passed, 2 SQLite feature skips, zero
  failures/errors); JS 38/38; complete upgrade/deleted-ID and historical score evidence;
  native amd64 packaging; browser/Discord acceptance and restored Dev isolation.
- Upgrade/rollback explicitly covers 0091–0098, fresh SQLite-safe backup/integrity,
  matching media/configuration/keys/old image, no image-only or populated reverse-
  migration rollback, restored external-work quarantine and independent Discord/SMTP
  controls. Deployment-time production state remains unverified because no access
  was authorized or performed.
- Publication plan uses existing CI and immutable version/channel policy. Final commit
  ID, CI results, published versioned/ARM64 image and manifest digest are future gates,
  not inferred from the native Dev probe. Main pushes can publish images, so they
  require the corresponding authorization.

Private review evidence: `/private/tmp/northbound-v115-f/` (`before.json`, `review.json`,
`links.json`, `release-files-hashes.json`). No backup artifacts/secrets staged. No
commit, push, tag, image/release/Wiki publication, Dev synchronization or production
access/deployment occurred. Production remains untouched.

## Authorized v1.1.5 publication — In Progress

Phase F acceptance received December 3, 2026. Owner authorized the prepared commit
allowlist/release body/publication plan: commit and push, CI gate, v1.1.5 tag and
GitHub release, multi-architecture GHCR image and verified latest/stable promotion
only after publication gates pass. Stop on any failed gate. No new functionality
or unnecessary local suites; all accepted validation evidence reused. Wiki remains
disabled and unchanged. Production access/deployment is not authorized.

Preflight: the prepared 293-file package is hash-identical to accepted preparation;
index initially empty; local branch codex/v1.1.5 and remote main both start at
f8ac2a6993cb802ff282ca50f3129838b82588d1. No existing v1.1.5 release was listed.
PR CI must pass before merge; tag CI/image verification must pass before release
publication. Commit/tag/digests are pending until observed, not assumed.

## Publication stopped — Blocked

Local release commit: **64a3c510395372b9d67ddb2b19c8b8061804dd71** on
`codex/v1.1.5`, exact 293-file allowlist. Phase F acceptance is recorded in that commit.

The first staged `git diff --cached --check` reported trailing whitespace at line 21
in `deploy/reader_rumble/licenses/Gelasio-LICENSE.txt` and
`deploy/reader_rumble/licenses/NotoColorEmoji-LICENSE.txt`. These notices exactly match
the pinned upstream license hashes and must not be edited casually. Earlier unstaged
checks did not inspect these then-untracked files. No application defect is indicated.
The command sequence lacked fail-fast handling and continued to create the local
commit after that check; publication was stopped before push, as required.

No PR/CI, remote push, tag, GitHub release, image build/publication or latest/stable
promotion was triggered. Remote main was verified at f8ac2a6 before the attempt.
No release URL or image digest exists from this attempt; linux/amd64 and linux/arm64
remain planned, not verified published architectures. Wiki is unchanged. No local
suites were rerun, functionality changed, production accessed or deployed.

Next decision: approve a narrowly scoped whitespace-check exemption for original
byte-preserved third-party license notices, or authorize a reviewed preparation fix.
Do not silently weaken general whitespace checks or alter the pinned license hashes.
This blocker record is a local uncommitted tracker update after the stopped commit.

## Publication resumed with approved license exemption — In Progress

Owner authorized an exemption limited to `deploy/reader_rumble/licenses/` files
`Gelasio-LICENSE.txt` and `NotoColorEmoji-LICENSE.txt`. Source and commit bytes match
their pinned upstream license hashes. All other 293-file-package paths pass the
normal whitespace gate. Prepared body/content reviewed against the approved manifest;
only tracker/publication-procedure documentation is amended to record this decision.
No runtime, tests, dependency, migration or license contents change. Subsequent gates
use subprocess check=True / explicit response assertions and halt on failure.
No local regression suites rerun. Wiki and production remain excluded.
