# Northbound v1.1.7 release preparation

Status: prepared for a pull request against main. Dev manual acceptance is complete.
This authorization covers release preparation, committing, pushing `codex/v1.1.7`
and creating its PR. Stop after confirming the initial GitHub Actions trigger;
do not wait for CI, merge, tag, publish, promote images or deploy to Production.

## Accepted implementation

The user approved the UI/layout and manually tested individual acknowledgement,
persistence and bulk acknowledgement. Shared acknowledgement and permissions were
accepted based on automated regression coverage; additional manual cross-account
testing was explicitly waived. Migration 0099, healthy Dev and unchanged Discord
behavior were accepted. The accepted focused development results are reused:
100 distinct tests passed, with one preexisting SQLite-incompatible test skipped.
No full or focused Django suite was rerun during release preparation.

Before release metadata changes, all 665 current runtime files were verified
against both the accepted deployed manifest and the live Dev source. The same
hash comparison passed after release preparation: feature code, templates,
migrations and tests were preserved. Dev remains healthy as `v1.1.7-dev` with its
existing image, configuration and source mounts; release preparation did not
deploy or restart it.

The skipped test is
`core.test_participating_host_scope.HostScopeConcurrencyTests.test_removal_waiting_for_roster_change_rechecks_scope`.
It already exists unchanged in the v1.1.6 baseline and uses
`@skipUnlessDBFeature("has_select_for_update")`. SQLite lacks that row-lock feature.
It tests participant-removal/roster scope, rather than the new acknowledgement
implementation. The new acknowledgement concurrency test passed in development
using independent connections to a file-backed SQLite database.

## Repository and publication baseline

- Release branch: `codex/v1.1.7`, based on `9db9a2a1c5eed8059c8c3910e46e544bacaf3aef`.
- Remote main still resolves to that v1.1.6 release merge.
- Latest published GitHub release: [v1.1.6](https://github.com/yetti7/northbound/releases/tag/v1.1.6); no v1.1.7 release was published.
- GHCR `v1.1.6`, `latest` and `stable` all resolve to
  `sha256:988f7f1ab6986391f274fe7c8dc7b3e1b70f09e3ed0bd2f8bb75631102603ae9`.
  Both amd64 and arm64 source labels identify the v1.1.6 main revision above.
- GHCR `dev` resolves to
  `sha256:2b244891aaa0ce306e4d56d2ac3a646b2d75fa9253f7ee838e0726126877b019`.
  This registry tag is distinct from the existing local image used by live Dev.
- GHCR `v1.1.7` was not published at preparation time. No tags were changed.
- Production was inspected read-only: running `v1.1.6` from the existing `stable`
  image. No Production container, database, configuration or backups were changed.
- The parent Reading Log workspace's unrelated modified documentation and
  untracked scripts remain untouched and are excluded from this isolated release.

## Release preparation changes

The established metadata conventions use `1.1.7` in `VERSION` and `v1.1.7` for the
Dockerfile `NORTHBOUND_VERSION` default. Updated README and the release-notes index,
recorded accepted Dev validation, and prepared the exact user-provided
[GitHub release notes](V1_1_7_RELEASE_NOTES.md) for later publication. Separate
[upgrade notes](V1_1_7_UPGRADE.md) explain migration 0099 and recovery considerations.
The release notes remain local repository content; no GitHub release was created.

Files changed during release preparation:

- `VERSION`
- `Dockerfile`
- `README.md`
- `docs/RELEASE_NOTES.md`
- `docs/V1_1_7_DEV_VALIDATION.md`
- `docs/V1_1_7_RELEASE_NOTES.md`
- `docs/V1_1_7_UPGRADE.md`
- `docs/V1_1_7_RELEASE_PREPARATION.md`

The accepted feature's implementation, migration, templates and focused tests are
included in the release commit alongside these preparation changes.

## Release-specific checks

Passed version consistency, all 665 accepted runtime file hashes, Python syntax
checks for feature files, whitespace checks and unchanged release-base checks.
The existing CI workflows, dependencies and skipped test are unchanged. CI keeps
its complete maintained Django suite and PostgreSQL migration checks. Its existing
pull-request trigger starts the normal pipeline; PR builds do not publish images.
Do not modify CI, reduce coverage or wait for completion as part of this handoff.

No unexpected implementation changes or release blockers were identified.
Existing private Dev backups are retained. Merge, release tag, GitHub publication,
image promotion and Production deployment require subsequent explicit authorization.
