# Northbound v1.1.7 development handoff

Status: Dev implementation accepted. Deployed to the existing Dev environment as `v1.1.7-dev` on 2026-12-28 UTC. The user approved UI/layout, individual acknowledgement, persistence and bulk acknowledgement. Shared visibility and permissions were accepted based on automated coverage; additional manual cross-account testing was explicitly waived. Migration 0099, the focused validation results, unchanged Discord behavior and healthy Dev were accepted. Release preparation, commit, branch push and PR creation are now authorized; merge, tagging, publication, image promotion and Production deployment remain withheld. See the [release preparation record](V1_1_7_RELEASE_PREPARATION.md).

## Baseline and audit

- GitHub's latest published release was verified as [v1.1.6](https://github.com/yetti7/northbound/releases/tag/v1.1.6). Remote main and the peeled release tag both resolve to `9db9a2a1c5eed8059c8c3910e46e544bacaf3aef`.
- Production reported `v1.1.6`; Dev reported `v1.1.6-dev` before deployment.
- The original Reading Log workspace remains on `codex/v1.1.2a-supervised-runtime` with unrelated modified documents and untracked scripts. Those files were preserved. The existing v1.1.6 worktree was clean and was left unchanged.
- Development is isolated in `Reading Log/v1.1.7-development`, branch `codex/v1.1.7`, based on the v1.1.6 release merge. At the Dev handoff, changes were local and uncommitted and no branch push or PR had occurred. Subsequent release preparation is recorded separately.
- Dev uses its existing supervised image with four read-only runtime source mounts. Comparison against the release baseline found exactly the eight expected runtime file differences for this feature.

## Cause and implementation

`core/progress_checkpoints.py` evaluates each scheduled checkpoint once and stores immutable `ProgressCheckpointResult` snapshots. Each result contains the participant, checkpoint, evaluation time, threshold, progress and target bases, required pages, observed pages and outcome. Results are not recalculated as later books are approved. Needs Attention previously selected every `below` snapshot in the viewer's existing scope, with no administrative acknowledgement state.

The new `ProgressCheckpointAcknowledgement` table has a database-unique one-to-one link to the result, an actor account and a timestamp. Individual and bulk actions create shared records; Needs Attention excludes those records, so challenge totals and the global badge use the same filtered results for every authorized viewer. AuditEvent records retain result, checkpoint, participant and challenge IDs plus evaluation and acknowledgement timestamps. Account deletion uses existing nullable-actor conventions.

Each challenge card retains its combined count and review navigation, displays its separate review and checkpoint counts, provides individual Acknowledge buttons, and links to a server-rendered Acknowledge All confirmation page. The confirmation lists specific results; checkpoints appearing after the page was opened are not implicitly included. No JavaScript is needed for confirmation. Controls disappear when no applicable checkpoint remains. Existing rejected-submission controls and navigation visibility, including the Platform Administrator exception, are preserved.

## Permissions and request behavior

- Checkpoint notifications already belonged to Platform Administrators and active Hosts. General review access for Team Leaders, Floaters, group moderators or group owners did not itself grant checkpoint alert access. This release preserves that distinction and does not add role capabilities.
- Unrestricted Hosts and Platform Administrators can acknowledge visible results challenge-wide. Restricted participating Hosts are limited to currently active enrolled participants on their permitted teams, using the existing `restricted_host_team_ids` helper.
- The service rechecks authorization for each supplied result set. Mixed authorized/unauthorized bulk selections fail before writes. Inactive users and out-of-scope direct requests cannot create acknowledgements.
- Normally only Active and Finalizing challenges generate these attention entries. The existing historical exception for an unseen Host-assignment notice is preserved; once that notice is seen, the existing historical exclusion resumes.
- Individual acknowledgement requires POST. Bulk GET only renders confirmation; bulk POST requires an explicit confirmation value and result IDs. Both state-changing endpoints use Django CSRF middleware and authentication. Unauthorized authenticated requests return 404 without exposing result details.
- A unique result link arbitrates duplicate/concurrent inserts. Acknowledgement and its audit event commit together. On SQLite the transaction starts with the insert to avoid a read-to-write upgrade race. Repeats leave the original actor/time intact. Bulk work uses one transaction per result, so a transient failure can leave some entries acknowledged; retrying is safe.

## Identity, configuration and recurrence decisions

- Identity is the stored evaluation result: specific checkpoint, participant and evaluation occurrence. Different checkpoints, challenges, months and participants remain independent.
- Evaluated checkpoint configuration is already locked. Editing a pending checkpoint has no existing result acknowledgement to inherit. This release does not change checkpoint configuration rules.
- Team reassignment changes who can see or act on an outstanding result, using current scope. A shared acknowledgement stays with the participant's original result and remains acknowledged after reassignment; it is not tied to the acting moderator or team.
- Existing Tier 3 recovery deletes a whole evaluation's results. Its linked acknowledgements are deleted with those results; independent AuditEvents remain. A later evaluation creates new results and new actionable occurrences. Recovery confirmation wording and workflows are unchanged.
- Acknowledgement never changes the historical `below` outcome, approved pages, goals, scores, submissions, completion, participant statistics or reward eligibility. Participant progress displays continue to use their existing results.

## Discord audit

The current moderator digest uses `group_pending_review_counts` for book, Theme, prompt, photo and Immersive tasks. Neither those digests nor the scheduled moderator status categories include progress checkpoint results. No checkpoint delivery path was found in the Discord event or scheduling implementations. Acknowledging checkpoints therefore has no Discord delivery change. Informational reports, scheduling, cleanup, webhook configuration and preferences are unchanged. Regression coverage verifies existing digest counts remain identical after acknowledgement.

## Migration and deployment evidence

Migration `core.0099_checkpoint_acknowledgement` creates one new table with its unique result link and foreign keys. It changes no existing domain table or result rows. Django post-migrate also adds one content type and four standard model-permission records; those records do not grant application role capabilities.

- Rehearsed migration in a network-isolated disposable container against a consistent copy of Dev SQLite.
- Verified every existing row across 76 tables was preserved. Only the expected Django model metadata was added.
- Stopped only Dev workers for the source/schema cutover; took another consistent SQLite backup; applied migration 0099 before restarting workers.
- Live cutover again preserved every preexisting row across 76 tables, all 52 media files, and SQLite integrity.
- Existing image, mounts and environment configuration were retained; only `NORTHBOUND_VERSION` changed to `v1.1.7-dev`.
- Dev health returned HTTP 200; container is running; Django system checks passed; migration 0099 is marked applied.
- Read-only rendering of Needs Attention and bulk confirmation succeeded against the real Dev data. Five outstanding checkpoint results were present across one challenge card, with consistent counts. No real acknowledgement was created during verification.

Dev: [http://192.168.0.11:8061](http://192.168.0.11:8061)

All 665 deployed runtime files were verified against the final source manifest after the compatibility correction; Dev was restarted and read-only rendering/health were checked again. Disposable remote staging files and the local temporary test workspace were removed.

Private Dev rollback material is retained at `/srv/docker/northbound-dev/v117-checkpoint-backup-20261228`: original source archive, original container/configuration snapshots, preflight and cutover SQLite backups, media hashes, rehearsal and deployment evidence. It may contain secrets or personal data and must stay private. Active source is `/srv/docker/northbound-dev/source`; the version override is `/srv/docker/northbound-dev/compose.v117.json`. A source-only rollback must first stop Dev workers, restore the previous source and original Compose file list, then restart Dev. The additive table can remain. Do not restore an old database over later Dev activity without a separate reviewed recovery decision.

## Focused validation

The focused selection was: checkpoint acknowledgements, original checkpoint behavior, Needs Attention, reader rejection attention, Discord notifications, checkpoint recovery and participating Host scope. It selected 100 tests: 99 passed and one existing row-lock test was skipped because SQLite does not support `select_for_update`. The final acknowledgement selection passed all 14 tests, including the additional historical Host-notice regression. Across these selections, 101 distinct tests were covered: 100 passed and one was skipped. SQLite simultaneous acknowledgement coverage uses two separate connections against a file-backed test database and verifies exactly one acknowledgement and audit event. No full suite was run.

Coverage includes individual and bulk actions, confirmation, shared visibility, per-challenge/global counts, persistence through session changes and connection reopen, repeated/concurrent requests, future occurrences, cross-challenge/month isolation, changed team assignment, restricted/unrestricted scope, unauthorized requests, GET safety, CSRF, preserved domain rows and reward eligibility, zero-count navigation, unchanged Discord counts, and reset/re-evaluation identity. `makemigrations --check --dry-run`, Django checks and `git diff --check` passed.

## Files changed

- `VERSION`: development version marker.
- `core/models.py`: acknowledgement model and audit action label.
- `core/migrations/0099_checkpoint_acknowledgement.py`: additive schema migration.
- `core/checkpoint_acknowledgements.py`: shared scope and acknowledgement service.
- `core/checkpoint_acknowledgement_views.py`: POST action and bulk confirmation flow.
- `core/review_attention.py`: filtered checkpoint counts.
- `core/urls.py`: challenge-scoped acknowledgement endpoints.
- `templates/core/needs_attention.html`: counts and actions.
- `templates/core/checkpoint_acknowledge_all.html`: bulk confirmation.
- `core/test_checkpoint_acknowledgements.py`: focused regression coverage.
- `docs/V1_1_7_DEV_VALIDATION.md`: this handoff.

## Manual acceptance on Dev

1. Open Needs Attention as an authorized Host or Platform Administrator. Note the combined count, separate review count, checkpoint count and global badge. Confirm Review Queue and Challenge Participants links still work on desktop and narrow screens.
2. Acknowledge one checkpoint. Confirm that one item disappears and both counts drop by one. Reload, sign out/in, and check as another authorized moderator: it should stay cleared. Participant progress should still show its below-threshold historical status.
3. Open Acknowledge All. Confirm the challenge and listed participants; cancel once and verify nothing changed. Reopen and confirm: only listed checkpoints in your scope should disappear. Pending reviews and rejected submissions should remain.
4. Check a restricted Host: only their permitted team results should appear or be actionable. A Host without restrictions can act across the challenge. Accounts without existing checkpoint access should see no checkpoint controls.
5. After the last outstanding task is cleared, non-Platform-Administrator navigation should hide Needs Attention. Platform Administrators should retain their existing link. Other remaining review/rejection/assignment tasks should keep the link and counts.
6. Check a subsequent missed checkpoint or a different challenge/month using suitable Dev data: the earlier acknowledgement must not clear it. Do not change Production data for this test.

Automated coverage and user manual acceptance are complete. Additional manual cross-account testing was explicitly waived. The instructions above are retained as the acceptance procedure. Stop after the authorized release PR and initial CI trigger; wait for explicit authorization before merging, tagging, publishing, promoting images or deploying to Production.
