# Northbound v1.1.9

## Optional Book of the Month selections

Challenge hosts can mark a BOTM entry **Optional — Exclude from completion bonus requirements**.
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

## Optional Bingo and Scavenger Hunt prompts

Bingo and book/photo Scavenger Hunt prompts independently support active/retired availability and optional classification. Optional prompts retain their individual bonus and normal approval/evidence rules, but cannot substitute for required prompts or prevent required completion. Required and optional progress display separately. Optional-only categories award no completion bonus.

New optional prompts may be added to an Active Challenge without changing its frozen required set or earned completion awards. Existing numbering remains 1–30 per category, including retired prompts. Classification locks protect Active Challenges and historical activity. Existing TBR behavior and Bingo/TBR exclusivity remain unchanged.

### Supported retired-prompt recovery

Challenge-wide configuration staff can preview and confirm restoration of explicitly selected retired prompts as active optional prompts in category settings. A reason is required. The operation rejects required-set membership, any claim history, award dependencies, unauthorized scope and stale previews. Audit evidence records identities, dependency checks and before/after state. It neither unfreezes categories nor reconciles scores. January Production recovery is a separate authorized operation, never a migration side effect.

### CI compatibility

Runner image revision is retained as provenance rather than an execution-compatibility requirement. Compatibility still binds source, inventory, policy, locks, installed dependencies, Python, SQLite, libc, architecture and selected settings; it additionally measures the interpreter, loaded native library payloads, image codecs, libpq, OpenSSL and SQLite compile options in a fresh probe process. Field-level diagnostics identify mismatches. All lanes, receipt/run-attempt checks and single-build digest promotion remain required.

## Upgrade notes

Upgrading from v1.1.8 requires migrations **0100_botm_optional_entries** and **0101_prompt_optional**. These migrations add default-false Boolean fields; they do not recalculate historical awards, restore retired prompts or modify existing required sets.

Back up the database, media and configuration before upgrading. SQLite reconstructs the BOTM table in migration 0100 and the prompt table in 0101, so allow for the migration write locks and verify database integrity afterward. Both SQLite table reconstructions preserve AUTOINCREMENT high-water marks, including identifiers of deleted records. Existing primary keys, foreign keys, frozen awards and scoring evidence remain intact.

Once optional entries exist, an image-only downgrade to v1.1.8 is unsafe: older code can treat them as required. Prefer a reviewed forward fix, or restore the matching consistent pre-upgrade database/media backup with the previous application version. See [migration and rollback guidance](https://github.com/yetti7/northbound/blob/v1.1.9/docs/V1_1_9_OPTIONAL_BOTM.md#migration-and-rollback).

The accepted BOTM implementation retains its 410-test baseline. Expanded validation covered 330 distinct Django regressions and 79 CI/script tests, with targeted validation of interface corrections. Expanded Dev acceptance passed, including migration 0101, historical record/media preservation, scoring, recovery and desktop/mobile views. Publication follows the existing complete CI validation and verified candidate-image promotion gates. Production deployment is a separate operation.
