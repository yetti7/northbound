# Northbound v1.1.6 development tracker

## Scope and baseline

- Branch: `codex/v1.1.6`, based on published v1.1.5 (`e98303b987affc3d94e55a439ffd1dc5674d520b`).
- Fix reward eligibility to exclude only active Floaters in the selected Challenge, sharing the predicate between the initial dropdown and backend while preserving locking, permissions and direct Team rewards.
- Add the approved Required/Optional photo guidance, Copy Message Link instructions beneath the field and attachment-specific errors without changing accepted URL formats or policies.
- Show associated book titles and authorized workspace links in shared Reader/staff prompt progress. Suppress redundant zero prompt points while preserving meaningful values, statuses, history and board bonuses.
- No model changes, migrations, reward redistribution or unrelated refactoring.

## Acceptance and validation

The owner accepted all three changes and generated UI previews on December 11, 2026, then authorized release preparation, commit/push, PR/CI integration, annotated tag, GitHub release and container publication. Production deployment remains excluded.

- 130 focused tests passed; after the final Reader help-placement adjustment, two targeted tests passed (131 distinct tests, one repeated). No full local suite rerun requested or performed for release preparation.
- Isolated test containers used no network/shared database mounts; temporary fixture data and preview artifacts are outside the checkout and excluded from the commit/image.
- Desktop/mobile and light/dark visual checks passed, including long titles and the final instructions beneath the input.
- Existing pagination/query-count coverage passed; no per-row title/link queries added.
- Fixed eligibility verified against read-only application records: expected Reader selection restored without account-specific exceptions, reward changes or permission changes.
- Dev deployed as `v1.1.6-dev`; health HTTP 200, two workers, all 898 source/test files verified against the accepted checkout.
- Accepted source/test manifest SHA-256: `9557672cb375d0a4a1de706261d124b6e402c96bb3911bdb58525f836520548c`.
- Dev database and 52 media files preserved byte-for-byte. Integrations and schedulers remain disabled. No additional Dev change is needed for publication.
- Production container/service, application records and rewards remain unchanged.

## Release preparation

Release preparation complete: `VERSION` and the production Docker build default are v1.1.6; owner-supplied release notes, README and release index updated. Final application diff matches the accepted 898-file source/test manifest exactly.

Release-specific checks passed: 20 release-channel policy tests, version/release-body consistency, Python syntax, whitespace and isolated `makemigrations --check --dry-run` (No changes detected). The prior 131 distinct focused tests are reused; no additional local full-suite run. Exact commit allowlist excludes secrets, application/development databases, generated fixture data and temporary preview artifacts. Maintained automated regression-test code remains included; it contains no copied application records.

Publication follows the existing PR → CI → merge to `main` → annotated `v1.1.6` tag → successful versioned image checks → published stable GitHub release → verified `latest`/`stable` promotion flow. Existing CI gates remain unchanged. Record final publication evidence below or in the release handoff once available; never infer success from a tag alone.

## Production boundary

Do not pull the release image on deepnorth, restart/recreate production, alter configuration/data/rewards/accounts, send notifications or perform Hardcover writebacks. Guild Wars staff independently decide any reward redistribution after a separately authorized deployment.
