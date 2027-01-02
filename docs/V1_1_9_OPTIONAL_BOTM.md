# Northbound v1.1.9 — Optional BOTM entries

Release source: v1.1.9. Dev deployment and focused acceptance passed. Production
deployment remains a separate explicitly authorized operation.
Baseline: released v1.1.8. This document records the accepted optional BOTM feature. Expanded optional Bingo/Scavenger functionality is described in the v1.1.9 release notes.

## Configuration and behavior

`BotmBook.is_optional` defaults false. All existing entries remain required.
Challenge-wide Hosts and Platform Owners can choose Optional when adding an entry,
including during an Active Challenge. Per-entry bonus pages remain configurable;
no book identity or reward amount is hardcoded.

Existing entries cannot change classification after the Challenge becomes Active
(or later), or after match, Reader-selection or frozen completion history exists.
The form disables the field and model/service validation independently enforces
that restriction. Unused Draft/Upcoming entries remain editable. Existing lifecycle,
identity, bonus locks, nine-entry limits and configuration auditing still apply.

Matching includes both classes. Completion fingerprints and frozen children use
only active required entries, and qualifying matches are filtered to those entries.
Optional matches cannot block or replace required completion. The fingerprint
format, existing award identities, amounts, provenance and effective dates remain
unchanged when optional entries are added. Optional-only lists award no completion
bonus. New optional entries can qualify earlier eligible approved submissions
through existing reconciliation, without resubmission.

Individual rewards retain existing unique qualifying-match and provenance controls:
one active bonus per Reader/entry, with retained revocation/restoration history.
Authoritative score aggregation, Team attribution, Game reward eligibility and
historical checkpoint results are unchanged. Ordinary approved book pages and
independently eligible bonuses retain their existing behavior.

Reader pages show Optional badges and separate required/optional progress. Roster
completion filters and sorting use required progress. Optional-only progress says
“No required BOTM selections”. Matching suggestions, moderation, corrections,
histories and recovery show classification wherever entries are identified.
Recaps retain inclusive BOTM qualification counts and identify required completion.
Discord retains existing event categories, review counts and score-reporting rules.

Acceptance and Reader-intent evidence capture classification; correction/review
staleness checks include it. Late approval compares only required completion
snapshots, interpreting missing classification in older evidence as required.

## Migration and rollback

Migration `0100_botm_optional_entries` adds one Boolean field with default false.
There is no award data migration, recalculation, manual SQL or historical backfill.
Django 5.2.17's generated SQLite SQL rebuilds `core_botmbook`, copies existing
columns and primary keys with `is_optional=0`, and recreates its constraints and
indexes inside a transaction. Existing foreign keys must pass validation afterward.
Migration cost and lock duration depend on the actual installation and must be
measured in Dev on a consistent representative copy before Production approval.

Before deployment, verify the running version/schema and create a consistent
SQLite backup plus media/configuration backup using the established procedure.
Inspect the migration plan and verify health and foreign keys after migration.
Do not reset the challenge or edit existing teams, submissions or awards.

An older image ignores classification and can treat an optional entry as required
on reconciliation. Therefore switching back to v1.1.8 while optional entries exist
is NOT a safe rollback. Reversing the schema migration also discards classification.
Prefer a reviewed forward fix; if rollback is required, restore a consistent
pre-upgrade database backup with the matching previous image/configuration, and
explicitly account for any activity since that backup. No automatic rollback or
live restoration is authorized by this implementation.

## Local validation and release boundary

Focused coverage is in `core/test_optional_botm.py`, supplemented by affected
existing BOTM, approval, correction, reporting, scoring, checkpoint and Discord
modules. Generated logs, SQL, databases, temporary settings and the locked test
environment live under `/private/tmp/northbound-v119-*`, outside application source.
Detailed executed commands and outcomes are recorded in the local implementation
report. The complete application suite remains a normal PR CI gate; no workflow,
release gate or score aggregator is changed.

Publication uses the existing v1.1.8 candidate build, validation receipt, immutable
tag binding and digest promotion workflow. Production requires its own authorization.
No live January configuration was changed during development or Dev acceptance.

## Dev acceptance

The approved source was deployed through the existing Dev live-source mode, using
the unchanged pinned runtime/dependencies. Migration 0100 completed in 0.285 seconds.
Pre-existing database records and media were preserved; integrity and foreign-key
checks passed. Isolated Dev scenarios verified the required/optional completion
matrix, existing award preservation, automatic qualification, exact modifier/Team
deltas, zero bonus impact on Base pages, duplicate prevention, moderation,
classification permissions, optional-only behavior and the shared nine-entry cap.
Both a required and an optional tenth active entry were rejected. Desktop/mobile
configuration and Reader progress were inspected; no functional correction was
needed. Discord integration gates stayed disabled and no test notifications were
queued or sent. Detailed environment-specific backup paths and screenshots remain
in the private Dev acceptance handoff, outside application source.

The earlier 409-test evidence was reused. One additional focused cap regression
passed; the full suite was not repeated locally. Publication retains the normal
complete v1.1.8 CI release gates.
