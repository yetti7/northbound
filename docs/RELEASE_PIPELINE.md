# Northbound release pipeline

Status: implemented locally for review; not committed or exercised on GitHub.
Repository settings, existing releases/tags/images and running installations are
unchanged. The accepted v1.1.8 SQLite correction remains separate and unmodified.

## Lifecycle

Previously: PR full suite/build → merge full suite/build → tag full suite/build →
two publication full suites → one successful promotion. The corrected v1.1.7 path
used 152 minutes of sequential Actions time; initial failure and handoffs extended
the observed release to four hours. The actual promotion command took six seconds.

Now:

1. **PR:** cheap preflight, complete four-shard SQLite regression validation,
   PostgreSQL configuration/migrations and an intentional file-backed SQLite lane.
   Seal an inventory-bound validation receipt. PR jobs cannot publish images.
2. **Main:** independently compare the exact source tree, reviewed CI policy,
   inventory, dependency hashes and execution inputs with a successful same-repo PR
   run. Reuse only when every check matches; otherwise run fresh validation.
3. **Candidate:** on a stable-version main push only, build one AMD64/ARM64 image
   under `ci-<full-merge-SHA>`, embedding the actual merge SHA and `v<VERSION>`.
   Run isolated image startup/health/static smoke checks. Verify registry metadata,
   sign build provenance and a release-candidate predicate over the OCI digest.
4. **Annotated version tag:** bind the already-built candidate digest to `vX.Y.Z`.
   No tests, dependency installation or image rebuilding. An existing conflicting
   version digest, a moved tag or a lightweight tag fails closed.
5. **GitHub release:** publish the approved notes after tag binding succeeds. Only
   `release: published` triggers automatic promotion. Verify live release authority,
   candidate provenance and source validation again, move `latest` and `stable`
   to the exact existing digest, and verify all three tags.

The build gate has moved from PR to trusted main, as approved. A failing main build
blocks tagging/publication. `Release ready` is the stable PR check to protect; on
main it also checks the candidate build when VERSION is a release version.

`VERSION=1.1.8-dev` intentionally creates no release candidate. Release preparation
must explicitly change VERSION to `1.1.8` in the reviewed PR. Dockerfile's default
is `development`; release builds always pass the verified version explicitly.
No routine main push or tag push advances floating release channels.

The first rollout changes CI policy, so its PR receipt is not eligible for reuse
against the old base policy. Main deliberately validates freshly once. Subsequent
ordinary source-only releases may reuse matching reviewed-policy validation.

## Complete test inventory and isolation

The reviewed baseline contains **2,877 test IDs**: the 2,858 v1.1.7 cases plus the
19 accepted v1.1.8 cases. Collection executes no test methods or database setup.
Django's normal discovery/deduplication is retained, including inherited test IDs.
No inherited cases were removed. Missing/renamed baseline IDs require an explicit
inventory review; additional cases are automatically included.

Whole TestCase classes are assigned deterministically, largest case-count first,
to the least-loaded shard with stable tie-breaking. Current sizes are **720, 719,
719 and 719**. Each matrix job has an independent runner/database/media/temp scope.
The result records planned IDs, actually executed IDs, skips and timings. Sealing
requires all four disjoint reports to equal the full inventory exactly once.
The two existing SQLite row-lock skips are explicitly enumerated in ci-inputs.json;
any additional/missing skip or missing/duplicated execution fails validation.

The intentional additional file-backed lane runs the 33 checkpoint acknowledgement
and contention cases against a private file with timeout=20 and IMMEDIATE mode.
Those repeated IDs and their reason are included in the inventory; its full report
must also match, with no skips. PostgreSQL retains the existing check, migration-drift
and migration validation; it is not represented as a full PostgreSQL regression run.

CI-only MD5 fixture hashing lives under `.github`, which is excluded from production
images. The production hasher list remains available after the fast preferred fixture
hasher so existing encoded fixtures remain verifiable. No production settings
changed. A separate focused contract uses the real
production hashers to verify PBKDF2 encoding and correct/incorrect-password checks.
Test ID preservation and fixture speed do not substitute for production hashing.

The initial shard balancing is by test count, not measured duration. Per-test timing
is saved during normal future runs for a later reviewed rebalance. No benchmark or
full local regression run was performed for this implementation.

## Immutable inputs and validation receipts

requirements.lock freezes exactly the 15 distributions observed in v1.1.7 build job
161485232798, for both architectures. The nine direct application requirements did
not change. Hashes cover release wheels; pip requires hashes. PyYAML is separate
hash-locked CI tooling and is not installed in the application image.

Python 3.13.18 and its multi-platform Docker base, PostgreSQL 17's observed image,
Buildx v0.39.1 and BuildKit v0.35.2 are pinned to observed versions/digests. Buildx,
actionlint and the provenance-verifying GitHub CLI have explicit binary checksums.
Release-workflow actions use full commit SHAs. Validation refuses a dirty checkout. The
release build uses an explicit Git context at the merge SHA, not the mutable job
workspace, and supplies no Git-auth token to the public build context. Node checks use exact 22.23.5. Image updates
and dependency updates require explicit reviewed input/lock changes; there is no
implicit dependency-upgrade path. BuildKit's cache is written only on trusted main;
PR dependency caches contain no approval state or secrets.

A receipt binds:

- Complete Git tree and CI policy file hashes, including the reviewed inventory.
- Full discovered inventory and deterministic shard assignment.
- Dependency lock hash and installed versions, Python/SQLite/libc/platform values,
  runner image identity and relevant non-secret environment settings.
- Declared immutable image/tool inputs, test settings and four-shard policy.
- Validation source SHA, official PR base when applicable, canonical run ID/attempt
  and the required job outcomes checked independently through GitHub's API.

A JSON artifact is **not** a trusted authorization token. Main recomputes identity
and checks GitHub repository/workflow identity, same-repository source, exact tree,
latest attempt/run, every required successful job and unchanged official-base CI
policy. Removed policy files are changes too. Fork evidence is never reused.
Artifacts are size-bounded, read without extraction, and downloaded without forwarding
GitHub credentials to signed storage URLs. Missing, expired, corrupt, failed,
cancelled, superseded, changed-policy or changed-input evidence causes fresh main
validation. Other validation failures cannot be turned into success by finding an
older green run. The pipeline never polls or waits for another workflow's result.

Every independent validation runner and the sealing/build runner must match the
preflight fingerprint. An unexpected runner rollout during one workflow fails
closed rather than silently combining environments.

## Candidate provenance and promotion

A signed candidate binds source/merge SHA, source tree, release version, OCI index
digest, validation identity/origin and build run/attempt. Both normal SLSA build
provenance and a custom release-candidate predicate are generated by the trusted
main-only build job. GitHub CLI verification pins repository, signer workflow,
source commit, main source ref, predicate type and subject digest. Registry inspection
checks both architectures, revision/version labels and runtime NORTHBOUND_VERSION.
Promotion also checks live origin/build run outcomes and supersession.

The complete regression suite and image build are absent from the tag/publication
paths. Existing unproven candidates, missing signatures, incomplete build runs and
conflicting version tags are rejected rather than overwritten or rebuilt. An orphaned
image from a failed pre-attestation build requires separately reviewed recovery;
this workflow does not bless it based on labels. Legacy promotion CLI writes are
disabled; the old policy functions remain covered as low-level compatibility helpers.

Tag binding is serialized per version. Automatic promotion and manual channel
operations share one serialized group. Promotion requires the live GitHub latest
stable release and the newest stable publication, rejects semantic/hotfix downgrades,
and verifies source tag immutability. Both floating tag writes use the attested digest;
there is no rebuild or label rewriting. Equality is checked again after writing.

Registry tag changes and GitHub release metadata cannot form a cross-service atomic
transaction. An interrupted operation is reported as incomplete, preserves a before/
target operation artifact, and requires explicit recovery with observed state. A
newer release appearing during promotion causes final authority verification to fail;
its separately authorized promotion can reconcile the channels.

## Development, release and hotfix procedure

Development image publication remains the independent existing manual workflow on
`dev`. It neither reads release receipts nor promotes stable channels. Its shared
Dockerfile now uses the frozen application inputs; no Dev deployment is automatic.

After local acceptance and explicit release-preparation authorization:

1. Prepare stable VERSION, approved notes and the intended release changes.
2. Commit/push/open the PR only with authorization. Require `Release ready` and inspect
   inventory reconciliation, PostgreSQL/file-lane results and helper checks.
3. After merge authorization, merge and let main reuse validation or validate freshly.
   Wait for main to finish successfully **before** creating a release tag.
4. Record the immutable candidate digest and verify its signed identity. Create an
   annotated version tag at the actual merge commit, then allow lightweight binding.
5. After binding succeeds and publication is authorized, publish the approved GitHub
   release notes, marking the release latest. Its single publication workflow performs
   verified promotion. Verify vX.Y.Z/latest/stable parity and release metadata.
6. Production deployment remains a separate explicit authorization and operation.

Letter-suffix hotfixes such as `v1.1.8a` are supported and ordered after the base
version; numeric patch versions remain supported. Use a new version for changed
runtime source. Never move a published tag or overwrite a versioned image.
Prereleases never auto-promote. A later prerelease-to-stable conversion can use
explicit `recover` after the stable release is marked latest and all evidence passes;
this avoids reinstating duplicate `published`/`released` subscriptions.

## Explicit recovery and rollback

Only actors listed in reviewed ci-inputs.json (initially repository owner `yetti7`)
may use these main-only workflow_dispatch operations. Both require version, nonempty
reason, exact confirmation and independently observed current latest/stable digests.
Use the explicit word `absent` only when a channel tag is confirmed missing; empty
values and wildcards are not accepted.
No input is interpolated into shell source.

- **Recover:** select the existing published stable version already marked GitHub
  latest; provide `RECOVER vX.Y.Z`, reason and each observed digest. It can finish
  partially applied promotion or rollback, including unequal current channel tags.
  It cannot choose a non-latest release or change GitHub release authority itself.
- **Rollback:** select a previous signed, validated version; provide
  `ROLLBACK vX.Y.Z`, reason and both current digests. It first marks that release
  GitHub latest, then moves both channels to its existing digest and verifies parity.
  This authority change prevents delayed events for the newer release from undoing
  the rollback. A later newly published, approved stable release can advance again.

No container rebuild, regression rerun, Production deployment or database restoration
is part of channel recovery/rollback. Older releases without this pipeline's trusted
attestation are intentionally not auto-approved; legacy rollback needs separate review.
Long-term artifact/run retention affects evidence availability and must be planned.
If required evidence expires, fail closed rather than accept an unsigned substitute.

## Permissions and repository protections awaiting separate approval

All validation defaults to contents:read; PR jobs have no package/attestation signing
permissions and checkout does not persist credentials. Only the main build can publish
candidates/sign provenance. Tag/publication jobs check out main control code rather
than PR/tag application code. Only explicit recovery/rollback receives contents:write
for the GitHub latest marker; registry writes remain restricted to trusted jobs.

The accepted architecture trusts maintainer-approved main. This task did not change
repository settings. Before treating publication as enforced governance, separately
approve:

- Main PR protection with the stable `Release ready` check, required current-head
  checks, no force-push/deletion, and constrained/logged bypass policy.
- Review ownership for `.github/**`, Dockerfile, dependency locks and release controls.
  Required independent review needs an available second reviewer; a sole maintainer
  cannot approve their own GitHub PR. Decide that policy explicitly.
- Restricted `v*` tag creation and prohibition of tag updates/deletions; trusted release
  operator/bot only. Annotation/commit provenance is also checked by the binder.
- Read-only default Actions tokens, controlled allowed actions and optional approval
  protection for publication/channel changes. No environment setting was created here.

Workflow/source review is a trust boundary: an actor able to replace trusted workflow
code or unprotected refs can change controls. Old published tags retain their historical
workflow definitions; do not re-trigger those workflows to bypass the new process.

## Local validation and first GitHub run

Local checks are static or focused only. Validation passed 69 focused helper/policy
tests plus the existing image-policy Django test. Actionlint passed for both workflow
files; Python syntax, navigation classification, system checks and migration drift
passed. Collection reconciled the complete 2,877-test inventory without running it.
Compose/runtime/Docker/OIDC/registry integration still requires the first approved
GitHub run; Docker is not installed in this local environment. The helper tests use synthetic/mocked GitHub
and registry data; printed test digests are synthetic, not published-image verification.
No local Docker build, service deployment, full regression run or profiling occurred.

After separate commit/push/PR authorization, the first recommended GitHub run is a
normal PR run including the accepted v1.1.8 app correction and this pipeline. Keep
VERSION at its development value for an initial nonpublishing rehearsal if desired.
Confirm 2,877 tests plus any subsequently added cases, shard disjointness, the two
approved skips, the exact 33-case file repetition, native runtime fingerprints,
PostgreSQL migration checks and `Release ready`. Inspect saved timings rather than
claiming an unmeasured speedup. Then authorize the first main rollout separately;
bootstrap policy changes require fresh main validation. Exercise the first real
multi-architecture build and OIDC/registry path only with the next release approval.

A normal four-shard lifecycle is estimated at roughly 10–18 automated minutes from
the historical 25–42-minute serial suite and 2–3-minute build. Approximately 15 minutes
is a target, not a guarantee. Runner capacity, class imbalance, fingerprint rollouts,
cache state and network/attestation services have not been measured with this pipeline.

## Changed-file summary

Release orchestration is in `.github/workflows/container.yml`; the independent
`development.yml` is byte-for-byte unchanged. New `.github/scripts/ci_*.py` files
cover immutable input identity, inventory/runner reconciliation, preflight, receipts,
attestation/registry policy, checksum-pinned tooling and disposable smoke checks.
ci-inputs.json, ci_settings.py, requirements-tools.lock and regression-inventory.json
make inputs and expected coverage reviewable. New helper tests supplement all
existing release policy tests. The legacy release_channels CLI no longer permits
unguarded promotion. requirements.lock and Dockerfile pin the existing runtime.
README and this document explain maintenance procedures.

The existing `ImageTagPolicyTests` assertions were updated for the new architecture;
its test ID and coverage of guarded image publication remain, with stronger graph,
provenance and immutable-binding checks in the focused helper tests. No inherited
tests were removed or renamed. All six accepted application-change hashes still
match their pre-pipeline values.

Exact pipeline change list (21 files; accepted application files excluded):

- `.github/ci-inputs.json`
- `.github/ci_settings.py`
- `.github/regression-inventory.json`
- `.github/requirements-tools.lock`
- `.github/scripts/ci_bootstrap.py`
- `.github/scripts/ci_common.py`
- `.github/scripts/ci_environment.py`
- `.github/scripts/ci_inventory.py`
- `.github/scripts/ci_pipeline.py`
- `.github/scripts/ci_preflight.py`
- `.github/scripts/ci_receipts.py`
- `.github/scripts/ci_smoke.py`
- `.github/scripts/release_channels.py`
- `.github/tests/test_pipeline.py`
- `.github/tests/test_release_channels.py`
- `.github/workflows/container.yml`
- `Dockerfile`
- `README.md`
- `core/test_fresh_install_polish.py`
- `docs/RELEASE_PIPELINE.md`
- `requirements.lock`

Small focused-test and inventory evidence is retained at `/private/tmp/northbound-pipeline-local/` for the pending live-integration review. Disposable tool environments and binaries were removed; sources and locks can recreate them.
