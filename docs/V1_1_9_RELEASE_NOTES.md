# Northbound v1.1.9

## Optional Book of the Month selections

Challenge hosts can mark a BOTM entry **Optional — Exclude from BOTM completion requirements**.
Optional selections award their configured individual bonus after approved qualification,
while completion of all required selections continues to earn the existing BOTM completion bonus.

- Existing BOTM entries remain required by default.
- Add optional selections to an Active Challenge without resetting it or requiring eligible Readers to resubmit books.
- Optional selections cannot replace required selections. Adding one preserves the unchanged required-set completion award.
- Required and optional progress display separately, with Optional badges in applicable Reader, moderation and recovery views.
- Each entry contributes at most one active individual bonus per Reader, preserving existing revocation, restoration and provenance history.
- Required/optional classification is locked once the Challenge is Active or relevant entry history exists.
- Required and optional entries share the existing limit of nine active BOTM selections.
- Optional-only lists award individual bonuses without a BOTM completion bonus.

Ordinary approved book pages, independently eligible bonuses, Team attribution and reward eligibility retain their existing rules.

## Upgrade notes

Upgrading from v1.1.8 requires migration **0100_botm_optional_entries**. The migration adds a default-false Boolean field; it does not recalculate historical awards or modify existing required sets.

Back up the database, media and configuration before upgrading. SQLite rebuilds the BOTM table during this migration, so allow for the migration's write lock and verify database integrity afterward.

Once optional entries exist, an image-only downgrade to v1.1.8 is unsafe: older code can treat them as required. Prefer a reviewed forward fix, or restore the matching consistent pre-upgrade database/media backup with the previous application version. See [migration and rollback guidance](https://github.com/yetti7/northbound/blob/v1.1.9/docs/V1_1_9_OPTIONAL_BOTM.md#migration-and-rollback).

The 410 focused tests and isolated Dev acceptance evidence were completed before release preparation. Publication follows the existing complete CI validation and verified candidate-image promotion gates. Production deployment is a separate operation.
