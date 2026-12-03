# v1.1.5 release preparation

Status: **Complete / Local Only; awaiting release authorization**. E4 acceptance
received December 3, 2026. No commit, tag, push, image publication, Wiki publication
or production deployment is performed by this plan.

## Prepared artifacts

- `VERSION`: 1.1.5; production Docker build default `NORTHBOUND_VERSION=v1.1.5`.
  Tagged CI explicitly supplies the same value and OCI version/revision metadata.
  Dev Dockerfile/environment and Python's unset-environment development fallback remain
  unchanged. The versioned runtime image has not yet been built/published.
- [GitHub release body](V1_1_5_RELEASE_NOTES.md), professional Markdown without emojis.
- [Production upgrade/rollback](V1_1_5_UPGRADE.md), including all migrations 0091–0098.
- Updated canonical README, Reader, Host, Group Owner, permissions/workspace, matching,
  Discord, backup and self-hosting guidance; approved product policies retained.
- [Wiki payload](wiki/README.md): local pages only. Read-only GitHub metadata reports
  `has_wiki=false`; the Wiki Git repository is unavailable. Enabling/publishing the Wiki
  requires separate owner action/authorization and is not a prerequisite to using repo docs.
- [Exact commit file allowlist](V1_1_5_RELEASE_FILES.txt) and
  [commit message](V1_1_5_COMMIT_MESSAGE.txt). Index/commit have not been created.

Historical root `ADMIN_GUIDE.md`, `READER_GUIDE.md`, and `FIRST_CHALLENGE_WALKTHROUGH.md`
are unchanged and excluded from new staging; they explicitly describe v1.0.1.
The original dirty checkout, preserved recovery material and all private Dev backups
are untouched. The local rendering prototype is retained but ignored/excluded from
both the commit allowlist and Docker build context; runtime uses the accepted core
renderer/shared Canvas and pinned deploy payload, not that prototype.

## Accepted validation reused

- Full corrected-source Django: **2,833 tests, 2,831 passed, 2 existing SQLite row-lock
  feature skips, zero failures/errors**, 1,328.450 seconds. E4 owner acceptance recorded.
- Full JavaScript: **38/38 passed**. Existing focused phase, desktop/mobile and manual
  Discord acceptance retained; Dev isolation was restored afterward.
- Complete isolated v1.1.4→v1.1.5 upgrade, deleted-ID high-water marks, original records,
  frozen scoring and database integrity passed. No schema state or functional code is
  changed during release preparation.
- Native amd64 packaging probe: 409,199,116-byte image, pinned Python/Node/Canvas,
  redistributable font licenses, real PNG and single-container health passed. This is
  dependency/runtime evidence, not a final release-image digest or ARM64 execution proof.
- Last verified Dev: 859 source hashes, health 200, unchanged SQLite records/integrity,
  no migration drift; Discord/email/password-reset delivery and workers disabled.
  No Dev access/synchronization was repeated for documentation/version preparation.

Version metadata and prototype-context exclusions are the only new build-input changes;
no functionality/dependency changes or new tests are introduced. The future exact
release image must be built from the approved clean commit and verified by CI.

## Local commit preparation

Review the exact allowlist and diff, including all new migrations/services/templates,
focused tests, renderer source/manifest/licenses and documentation. Never use `git add .`
or `git add -A`. After separate commit authorization, from this isolated worktree:

```sh
git add --pathspec-from-file=docs/V1_1_5_RELEASE_FILES.txt
git diff --cached --check -- . \
  ':(exclude)deploy/reader_rumble/licenses/Gelasio-LICENSE.txt' \
  ':(exclude)deploy/reader_rumble/licenses/NotoColorEmoji-LICENSE.txt'
git diff --cached --stat
git commit -F docs/V1_1_5_COMMIT_MESSAGE.txt
```

Verify the staged paths equal the allowlist, with no ignored secrets/data/prototype or
unrelated historical manuals. Record the resulting commit ID; none is invented here.
If any application/dependency/migration change is needed, review its validation impact
rather than treating E4 as evidence for untested behavior.

## Future repository and image publication gates

Each external mutation below needs explicit authorization; do not execute from this document.

1. Publish the approved branch/PR only when authorized. Existing PR CI is non-publishing:
   Django/SQLite, release-channel policy, PostgreSQL migration checks and PR image build.
2. Review the exact final revision and required CI before merge. The existing `main`
   push workflow can publish SHA images: merge/push itself therefore needs image-publication
   authorization, not merely permission to prepare a PR.
3. With separate tag/image permission, create `v1.1.5` on the approved final revision.
   The existing container workflow publishes immutable `ghcr.io/yetti7/northbound:v1.1.5`
   and SHA tags for linux/amd64 and linux/arm64. It refuses to overwrite a mismatched
   existing immutable version. Do not force-repoint a tag or registry version.
4. Verify actual workflow success, manifest existence, digest, both platform entries,
   exact OCI version/revision, renderer/runtime/font notices and prototype/secret exclusion.
   Native-only E4 evidence does not establish ARM64 execution; verify that artifact before
   claiming multi-architecture availability. Record any pending/failed architecture gate.
5. Publish the GitHub release with the exact prepared body only after owner approval.
   Existing release-event policy promotes latest/stable only for the newest published
   non-draft/non-prerelease stable release. A tag push alone does not promote channels.
6. Verify v1.1.5/latest/stable resolve to the expected manifest after approved promotion;
   do not infer GHCR availability from a GitHub release page or completed source commit.
7. Wiki enablement/publication is separate. Use the local payload or existing canonical
   docs, not private tracker/operational backup material as public Wiki pages.

No CI, registry or GitHub release has been triggered during this local preparation.
Final commit/release digests remain pending until those authorized operations occur.

## Production handoff

Use [the specific procedure](V1_1_5_UPGRADE.md) after independent deployment approval.
It requires a fresh verified pre-upgrade database/media/configuration/keys snapshot,
retained old image, scoped migration/health/scoring checks and compatible rollback.
Never copy Dev data/configuration or run the old image against the new schema.
The active December Challenge and all existing earning/checkpoint evidence must remain
intact. Publication does not deploy a running installation.

## Local preparation review results

- Exact commit allowlist: **293 files**, including accepted application/test/migration
  work and release documentation; index unchanged and no commit created.
- Release-bound credential/private-key/temporary-webhook pattern scan: **zero matches**;
  no unintended database/archive/binary/artifact paths. Temporary acceptance/forced-text
  hooks are absent from runtime. Expected synthetic test fixtures and licensed build
  inputs remain; private evidence/backups are not copied into Git or runtime.
- Historical root manuals and all four prototype files hash-identical to pre-F state.
  Prototype has no runtime/import/build dependency and is excluded by Git/Docker rules.
- Application/core/static/template/settings source is unchanged by F. Only documentation,
  release version metadata and prototype exclusion patterns changed. Runtime dependency
  pins and migration implementations remain exactly those covered by E4.
- **80 relative documentation links/anchors passed**; release body has no emojis or
  lowercase application-specific Approved Pages. Version file and Docker default agree.
  `git diff --check` passed. No test suites were rerun.
- Remaining external gates: actual commit/CI, exact versioned multi-architecture image,
  immutable digest verification, tag/release/channel/Wiki publication and production
  maintenance are not executed. Wiki is disabled; local payload is ready if later enabled.

## Approved upstream-license whitespace exception

Owner approved an exemption solely for original `Gelasio-LICENSE.txt` and
`NotoColorEmoji-LICENSE.txt` under `deploy/reader_rumble/licenses/`. Both retain
exact contents and match `license_sha256` in the pinned renderer manifest. Their
upstream trailing spaces are not normalized. Every other path uses the normal
whitespace gate. Verify hashes before using the narrowly excluded check above.
All publication driver subprocesses use checked return codes: a failing gate halts
later commands. No global Git whitespace configuration is weakened.
