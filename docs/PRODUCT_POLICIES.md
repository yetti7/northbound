# Northbound product policies

Approved by the product owner on December 1, 2026 (America/New_York).

**Trust the user. Empower the staff. Protect the data. Keep it simple.**

Northbound is a reading challenge management platform, not a cheating prevention
system. Competitive honesty is the community’s responsibility. Product decisions
serve usability, accurate scoring, appropriate permissions and data integrity.

## Authority and implementation status

These approved policies supersede conflicting earlier design recommendations and
workflow policies. They are requirements, not a claim that every capability is
implemented. Existing implementation and historical validation remain evidence of
the behavior at that checkpoint. See the
[v1.1.5 development tracker](V1_1_5_DEVELOPMENT_TRACKER.md) for implementation status,
phase authorization and unresolved design details. Policy approval alone does not
authorize implementation, release preparation, publication or deployment.

## Approved behavior

1. **Reader Book Corrections.** Readers may directly edit non-scoring information
   on approved books when identity and qualification eligibility remain unaffected.
   Changes affecting scoring or qualifications require review. Existing approved
   credit remains intact until a correction is approved.
2. **Reader TBR Locking.** Retain D1. Readers may edit selections until the
   configured Challenge start timestamp or earlier Active transition, regardless
   of registration closure. Authorized staff may make subsequent corrections.
   Registration confirmation remains independent of TBR editing. Enforce the
   boundary server-side, including stale forms and delayed lifecycle activation,
   using the existing authoritative timezone and lifecycle mechanisms.
3. **Bingo/TBR Exclusivity.** Make exclusivity configurable per Challenge. Preserve
   existing behavior by default. Do not retroactively reinterpret earned credit.
4. **Historical Corrections.** Authorized staff may correct Active, Finalizing and
   Completed Challenges through ordinary management, subject to existing role and
   scope boundaries. Archived Challenge corrections require Platform Administrator
   authority. Do not reopen historical Challenges for Reader participation.
5. **Completion Awards.** Explicit qualification corrections may automatically
   revoke or restore associated completion bonuses within the same transaction.
   Preserve original earned award amounts, historical attribution and scoring
   history. Never silently recalculate historical awards from changed configuration.
6. **Scavenger Hunt Photo Evidence.** Make external evidence requirements
   configurable per Challenge. Preserve existing requirements by default. Remove
   redundant attestation checkboxes. Native photo uploads are outside scope.
7. **Referenced and Completed TBR Entries.** Authorized staff may edit, replace or
   remove entries directly through ordinary TBR management. Automatically reconcile
   affected qualifications and completion bonuses. Preserve original submissions,
   unrelated qualifications, historical identities and scoring history. Preserve
   stable positions and unrelated entry identities; routine management must not
   require destructive list reconstruction.

## Application-wide interaction standards

- Routine correction reasons are optional. Automatic actor attribution and change
  history remain; staff actions must never impersonate the Reader.
- Remove redundant acknowledgments and confirmation stages.
- Score-neutral edits require no scoring preview.
- Consequential credit changes use one concise impact summary and confirmation.
- Destructive and security-sensitive operations retain appropriate safeguards.
- Recovery is reserved for actual data repair.
- Preserve authorization, atomicity, stale-state validation, duplicate-credit
  prevention and structural integrity.
- Retain configured Theme and Immersive eligibility rules and independent review
  decisions. Ordinary book approval must not implicitly approve qualifications.
- Remove arbitrary qualification suggestion limits and provide correction-request
  paths after previous decisions.
- Prefer concise, contextual, action-oriented interfaces.

## Historical integrity

Protection means preserving evidence and applying explicit, attributable changes;
it does not mean making legitimate staff corrections impossible. Previous blanket
restrictions on frozen completion-award changes and referenced TBR entry operations
are superseded by the explicit correction policies above. Their approved transactional replacements are implemented through G5A/G4A and the
ordinary correction services. Missing or inconsistent earning evidence still fails
closed to data repair. Do not bypass these services or rewrite earned snapshots.

Changing Challenge configuration must not retroactively reinterpret existing
credit. Reader correction requests preserve current approved credit while pending.
Scoring effects must remain isolated to the approved correction and its actual
completion dependencies.

## Implementation references and integrity requirements

- Define score-neutral fields by their actual dependencies, not field names alone;
  title, author, format and dates can affect matching or eligibility.
- G3B defines durable request/decision history and conflicting-request handling;
  approval requires fresh current state and scoring impact. See
  [Reader submission management](READER_SUBMISSIONS.md) for the implemented workflow.
- G4A retention and revised-list completion decisions are approved below. Further
  consequential schema or historical-policy changes require separate approval.
- G5A distinguishes original award identities from genuinely new earning: new awards
  use the applicable configured amount; restoration retains the original captured
  amount, attribution and history. Configuration changes never rewrite earned awards.
- Required/Optional external photo evidence is implemented per G6B approval;
  the current setting governs validation without automatically changing submissions
  or review decisions. Required remains the default.
- Historical permission predicates must distinguish ordinary lifecycle blocking
  from role/scope authority; this policy does not grant general correction powers
  to a role that lacks the corresponding domain authority.

## Approved G3B request and page review decisions

A dedicated durable correction-request model and additive migration are approved.
Preserve original book/qualification records, requested changes, Reader and reviewer
attribution, statuses and decision history; do not reuse qualification review records
as the pending request. Existing credit stays intact until approval.

Recorded Pages and Approved Pages remain independent. If their current values match,
suggest the requested Recorded Pages as proposed Approved Pages. If they differ,
preserve Approved Pages by default. Staff may explicitly adjust Approved Pages.
Display current/proposed values with scoring impact and approve through one action.
A suggested value is not applied until the reviewer approves it.

## Approved G4A retention and revised-list completion decisions

History-bearing TBR entries are retired when staff replace or remove them. Retain
original IDs, submission/Reader references, match decisions and earning evidence.
Replacements receive new IDs at the same position; unrelated entries keep their IDs
and positions. Retired entries do not occupy current capacity or appear in current
selection, suggestion or completion progress. Preserve retirement attribution and
supersession links. Descriptive edits use display fields without changing earned
identity evidence or credit. Ordinary Edit, Replace and Remove handle this internally.

Each Personal TBR list has one completion bonus entitlement. A correction that
invalidates completion revokes it atomically with affected TBR qualification credit.
When the revised current list meets completion requirements again, restore the
original award amount, effective date and attribution. Preserve its original frozen
earning set separately from current completion evidence; never create a second bonus
or reinterpret an old amount using changed Challenge configuration. A list with no
previous earned entitlement uses existing configured new-award rules.

Routine notes remain optional. Scoring changes require one concise signed impact
confirmation; score-neutral edits need no scoring confirmation. Reader locks and
existing role, scope and lifecycle restrictions remain unchanged in G4A.

## Historical correction implementation boundary

G5B-1 applies the existing domain correction authorities through Completed, with
Archived corrections restricted to Platform Administrators. Reader submission,
registration, participation and TBR editing windows remain separate and unchanged.
Existing earning evidence, captured rates and original completion entitlements are
retained; missing or contradictory evidence requires repair rather than inferred
history. Existing initial book approval/acceptance safeguards remain separate from
ordinary historical corrections. See the development tracker for validation and
remaining phase boundaries.

## Approved G6A exclusivity transitions

Exclusive remains the default for new and existing Challenges. Non-exclusive permits
independent Bingo and Personal TBR qualifications, subject to each domain’s existing
eligibility and duplicate-credit rules. Returning to Exclusive preserves earned dual
qualifications and permits restoration of the same previously earned relationships
using historical evidence. New or different relationships use the current setting.
Pending, unearned qualifications are evaluated under the current setting, without
automatically changing their review status. Changing the setting alone must never
revoke credit, recalculate awards or change qualification decisions.


## G6B photo evidence configuration

Scavenger Hunt configuration offers Required (default for existing and new
Challenges) or Optional external evidence. Existing Discord message-link validation
remains in force whenever a link is supplied; native uploads and other evidence
providers are outside G6B. Required needs a link for new submissions, initial
approvals and evidence/qualification edits. Optional permits a blank link.
Configuration saves do not change submissions, pending or finalized review decisions,
evidence, credit or completion awards. Original earned credit remains restorable
using its existing receipts, without reinterpreting evidence under a later setting.
Reader attestation is no longer required or requested. Historical attestation values
and acceptance evidence remain immutable; new forms do not invent an attestation.
Existing reviewer verification, authorization and captured scoring rules remain.


## H1 Game visibility

Each Game has independent Hide Until Opening and Hide After Closing settings,
both disabled by default. With both enabled, Reader visibility is the half-open
interval [starts_at, ends_at): visible exactly at opening and hidden exactly at
closing. Either setting can be used alone. Use existing Game timestamps, aware
instant comparisons and Group-timezone entry/display rules, including DST.
Apply the same visibility to Reader lists, Challenge previews/counts and direct
Game URLs (hidden Games return 404). Existing authorized Game managers retain
access; do not grant new Game management or hidden-Game access to other staff.
These settings affect presentation only. Challenge access, participation rules,
retirement behavior, reward eligibility, scoring and historical awards are unchanged.


## H2 Game award assignments and historical correction

Four options are supported: Assign to Team (new direct Team credit), Assign to Team
Members (existing stored `team` behavior), Assign to Challenge Members (existing
`challenge` behavior), and Assign to Individual (existing `reader` behavior). Existing
records are not converted. Direct awards use dedicated Team credit receipts, award
the specified points once to the Team, and never create personal Reader credit.
Multiple intentional awards are allowed; replay/conflicting requests must not create
duplicates. Empty Teams may receive awards. Archived Teams cannot receive new ordinary
awards; their historical credit remains preserved. Direct credit stays with its
original Team regardless of Reader transfers.

Include direct Team credit in competitive Team totals/standings, using its effective
award date for period reporting. Show it separately from reading and individual
contributions in applicable reports, Chronicle and Wrapped. Exclude it from Reader
rankings, Reader Rumble, personal history and individual Wrapped statistics.
Ordinary award correction, removal and restoration preserve original records,
amounts, dates, actor attribution and scoring history. Apply approved historical
correction lifecycle rules without broadening existing Game operator role/scope.
Corrections retain the original target/frozen recipients rather than using today's
roster. A correction replaces an incorrect award atomically and records the explicit
new amount, preserving the original receipt and effective award date. Restore must
not activate both an original and its correction. Routine correction notes remain
optional; consequential credit changes require one concise impact confirmation.


H2 implementation uses immutable `TeamGameCredit` receipts and linked replacement
applications for amount corrections. Team reports extend their default/selectable
range to recorded direct award dates so Finalizing awards are visible; explicit date
filters still use effective award dates. Ordinary removal and restoration share the
same frozen-receipt checks with Recovery. Missing or inconsistent earning evidence
blocks routine changes rather than inventing history. No existing Game award target
codes or recipient records are converted.


## H3A Team Discord preferences and connectivity tests

Team notification configuration is independent from Community/Moderator destinations
and other Teams. Platform Administrators may configure all Teams; Hosts and Floaters
are limited to their assigned Challenge, restricted Hosts to their Team, and Team
Leaders to their Team. Reader membership alone grants no configuration access.

Defaults: notifications and schedule disabled; 20 Reader Rumble slots (existing
5/10/15/20/25 choices); Base included; Bonus and zero-score inclusion off; previous
report deletion on. At least one scoring category must be selected. Schedules reuse
existing choices, validation and Group timezone. Webhooks are encrypted, never
redisplayed and never copied into audit/status records. Saving settings does not
activate automated delivery. H3A exposes only guarded connectivity tests, requiring
a saved/enabled Team destination and existing global/Dev master controls. Tests do
not send Reader data, replace reports or delete messages. Automated/manual Rumble
delivery and its format remain separate H3B work.


## H4A/H4B Participant roster management

Challenge Participants uses a compact Reader/avatar, Team, Registration and Actions
layout. Authorized staff stage individual Team changes inline; search, Reader/Team
sorting and Team filters do not discard pending changes. Both Save Changes actions
submit the complete pending set, including hidden Readers. Show the unsaved count,
disable unchanged saves and warn before abandoning edits.

Apply each bulk save atomically through existing assignment/transfer services.
Score-neutral assignments save directly; consequential credit changes receive one
combined, signed impact confirmation. Preserve staffing side effects (including ending
Team Leader appointments), historical assignment identities, personal scores and
Reader correction requests. Direct Team Game awards remain with their original Team.
Recheck actor, scope, eligibility, lifecycle and stale scoring/assignment state;
duplicate submissions must not reapply changes. Ordinary assignment authority and its
Draft/Upcoming/Active window remain unchanged, including existing restricted-Host
cross-Team behavior and self-transfer restriction. This does not authorize historical
roster transfers or expand Team Leader permissions.

Historical statistics correction and Excel export are separate H4C work; neither is
included here. Do not expose a placeholder export action.


## H4C-1 Cumulative historical Reader statistics

Historical planning statistics are cumulative within the current Group. Include
eligible Completed and Archived Challenge enrollment history, regardless of whether
its dates precede the selected Challenge. Exclude the selected Challenge itself.
Group-wide statistics without a selected Challenge include all eligible history.

Average Pages is the arithmetic mean of base Approved Pages totals across eligible
Challenges, including real zero-page participation. Last Challenge Pages is the
numeric base Approved Pages total of the latest eligible Challenge, ordered by
Challenge start date then ID. Sum only Approved, non-removed submissions; exclude
all modifiers, qualification/completion bonuses and Game credit. No history remains
missing (N/A in existing displays), distinct from a genuine zero.

Preserve existing participation eligibility: staff-Removed participation remains
eligible; Withdrawn participation is excluded. Do not add a current membership or
Team-assignment requirement to historical participation. Reuse this shared definition
in affected historical-statistics consumers and future previous-average checkpoint
evaluations. Existing stored checkpoint results are never automatically recalculated.
Reader profile history, Chronicle and Wrapped retain their separate, already-correct
calculations. The implemented Excel export extends this shared population as specified below.


## H4C-2 Participants Excel export

Export Participants is an immediate, private .xlsx download of the entire saved
Challenge enrollment list, including inactive enrollments. Search, sorting, Team
filters and unsaved inline Team proposals do not limit or change the file. Use
persisted current assignments and Reader Display Names, following the same public
name convention as the Participants interface.

Require existing full-Challenge registration-answer authority and Challenge access
server-side. Platform Administrators, Group management-capability holders and
unrestricted assigned Hosts retain their existing authority; restricted Hosts cannot
export the complete private list, even with a separate Group capability. Reader,
Team Leader and Floater roles alone grant no export authority. Export does not
expand registration-answer or Team-management permissions.

Columns: Reader Name; Last Base; Last With Bonuses; Total Base; Total With Bonuses;
Average Base; Average With Bonuses; Completed Challenges; Current Team; Registration
Status; then one answer column for each registration question in configured order.
All six statistics use exactly the H4C-1 eligible population: cumulative Group-scoped
Completed/Archived participation, selected Challenge excluded, no date cutoff;
staff-Removed and zero-page history included, Withdrawn excluded. Last values refer
to the same most recent eligible Challenge. Totals sum that population; averages
use its common eligible count. Base means Approved Pages. With Bonuses uses the
existing read-only authoritative individual-score service and saved active earning
receipts, including applicable individual Game awards. Exclude direct Team awards
and all exclusively Team credit; never regenerate historical rates or awards.

No eligible history: Last/Average cells blank; both Total cells and Completed
Challenges numeric zero. Real zero-page historical values remain numeric zero.
Registration Status is the persisted Active/Withdrawn/Removed enrollment status;
unanswered questions are blank. Preserve configured question order and readable
multiple-choice values; valid Number answers use numeric cells, other answers and
all names/headers use explicit text cells with no formula/hyperlink interpretation.

One Participants worksheet, numeric statistics, frozen header, native filters,
readable headers/widths, and a Group/Challenge filename. Use openpyxl (pinned 3.1.5,
et-xmlfile 2.0.0). No schema migration or change to base-only consumers, historical
credit or stored checkpoints. Native XLSX interoperability is subject to manual
export acceptance; no external spreadsheet service receives application data.


## H3B Team Reader Rumble publication

Authorized Team notification enablement permits publication of that Team’s Reader
Display Names, rankings and selected individual scores to its configured Discord
webhook, including when Challenge score visibility is restricted. Both scoped
configuration and individual-score access remain required; configuration permission
alone never grants score access. No individual publication preferences, consent
checkboxes or additional confirmations are required. Discord username privacy remains
unchanged; reports use Display Names, not Discord usernames.

Rank current active enrolled Team Readers using authoritative Base, Bonus-only or
combined individual scores. Preserve frozen credit, current transfer behavior, zero
filtering, deterministic ordering and configured slots. Direct Team Game awards are
excluded. PNG and eventual formatted-text delivery use the same authorized ranking
data. This policy does not itself enable scheduled or manual delivery.


## H3B-2B Team Reader Rumble delivery

Enabled Team schedules publish PNG rankings during Active and Finalizing Challenges
through the existing Discord scheduler. Send Reader Rumble Now is available to actors
with both Team configuration and scoped Reader-score access during Active, Finalizing
and Completed Challenges. Draft, Upcoming and Archived Challenges are not reportable
through this operation. Completed reports are manual only.

Scheduled publication uses the saved configuring staff actor and rechecks current
configuration and score-view authority before publication. Lost access blocks delivery
until an authorized manager saves settings again. Every POST rechecks global/Dev gates,
Team destination/revision, Challenge lifecycle and scoped authority. Community/Moderator
opt-ins are independent and do not authorize or veto Team publication.

Reuse the existing timezone/DST schedule calculations and 90-second delivery grace;
do not backfill missed slots or publish slots preceding the last configuration save.
A Group timezone change resets to a fresh future schedule. Unique durable Team claims
prevent duplicate slot/request delivery. Claimed or uncertain outcomes are not
automatically reposted. Empty rankings are skipped; rendering failures send nothing.
PNG messages disable Discord mentions and capture message IDs in Team-isolated history.
No webhook credentials are exposed in history or failure messages.

Formatted-text fallback and previous-message cleanup remain H3B-2C. Existing saved
cleanup preferences remain intact, but no Team previous-message deletion is performed
in H3B-2B. No additional worker, service, dependency or container is introduced.


## H3B-2C Text fallback and Team report cleanup

If PNG generation fails before publication, send formatted text built from the exact
same authorized ranking payload. Preserve Team/Challenge labels, rank order, selected
metric, configured slots and Group timezone. Use existing UTF-16 embed/message budgets
and safe mention settings; split into bounded messages when necessary. Never expose
rendering errors or attempt text fallback after a PNG transport attempt that may have
been accepted. One delivery claim selects one format; confirmed text usage is recorded
in delivery diagnostics. A partial/uncertain multi-message text report is not reposted
and never supersedes the previous confirmed report.

Delete Previous remains enabled by default and applies consistently to manual and
scheduled Team reports. Mark older confirmed generations for cleanup only after the
entire replacement is confirmed and durably recorded. Scope message IDs to their Team
and saved webhook fingerprint; never discover channel messages or delete other Teams,
Community, Moderator or unrelated notifications. Failed replacements retain previous
messages. Already-deleted messages count as successfully cleaned.

Reuse the existing bounded cleanup claim, retry/backoff, 404/rate-limit handling and
status diagnostics. Pause cleanup when Team preference, destination, publication
authority or global/Dev gates no longer permit it. Manual successful delivery may clean
its previous reports without requiring scheduling activation; the existing scheduler
handles later cleanup retries when enabled. Five failed attempts stop automatic cleanup
and remain visible for inspection. No additional worker, service or dependency.

Migration 0098 adds only format/cleanup metadata to existing Team message generations,
with preserved defaults, captured IDs and SQLite identity sequences. It neither changes
scoring nor queues historical deletions merely by being applied. Dev backup is required
before application; older runtime rollback must preserve subsequent delivery history.


## v1.1.9 optional activity classification

BOTM, Bingo and book/photo Scavenger Hunt use independent optional classification
and availability. The common host label is “Optional — Exclude from completion
bonus requirements”. Existing entries default to required; retired prompts remain
retired after migration. Optional qualifications retain normal review, individual
points, duplicate protection, evidence and Team attribution, but cannot substitute
for required entries or prevent completion. Optional-only activities award no
completion bonus. Required and optional progress are reported separately.

Prompt categories freeze only active required identities, including an explicitly
empty set for optional-only activity. Existing frozen sets and completion-award
identities/evidence remain immutable. New optional prompts may be added to Active
Challenges within the existing 30 numbered slots (including retired records).
Classification is locked once Active or activity exists. Only the previewed,
audited recovery service may restore retired, unused prompts outside the frozen
required set as active optional prompts. Current challenge-wide configuration
authority, signed state, explicit identities, reason and dependency checks are
mandatory. No migration performs January Production recovery.

Individual TBR reductions are not included. Existing TBR records, award constraints,
Bingo/TBR exclusivity, reward rules and authoritative score aggregation remain.
