# Reader submission management

The Reader's existing Challenge book list now links to an owned submission page
with Qualifications and, when eligible, Edit Submission and Request Correction. Staff correction pages,
review scopes and ordinary-book self-approval permissions are unchanged.

## Correction requests

Readers can request Recorded Pages, completion-date, Theme, Immersive, BOTM, TBR,
Bingo and Scavenger Hunt book-prompt corrections for their eligible approved books.
Use Request Correction, choose the change and submit it. BOTM/TBR selections have
Reader-scoped title/author search without an arbitrary candidate-count cutoff.
Prior decisions do not prevent a new correction request. Photos remain separate.

A request does not change approval, existing qualifications or earned credit.
One pending request per correction type prevents conflicting proposals. Readers may
withdraw an undecided request and submit a replacement; prior requests and decisions
are retained. A pending TBR target is included in stale-state and correction checks; authorized
staff corrections preserve the request and original reference history.

Staff review requests on the book's existing Review Queue / Book Audit entry.
Current/proposed Recorded Pages and Approved Pages appear with the impact summary.
When current Recorded Pages and Approved Pages match, suggested Approved Pages use
the requested Recorded Pages; otherwise Approved Pages stay unchanged by default.
Staff may adjust that value explicitly. The summary refreshes automatically before
the single Approve action. Reject Request leaves credit unchanged; routine notes
are optional. Without JavaScript, Update Impact refreshes adjusted values first.

Requests preserve original proposals, Reader/reviewer attribution and decision
history in a dedicated model. Stale approval tokens fail; staff can refresh a current
impact review without forcing the Reader to repeat an unchanged request. Permission,
participation, eligibility, duplicate-credit and historical safeguards still apply.
Authorized qualification corrections now reconcile associated completion bonuses
atomically. Restored bonuses retain original amounts and earning evidence; genuinely
new awards use applicable configured amounts. Missing or inconsistent earning evidence
requires repair. Existing identity and historical authority restrictions still apply.

The migration adds a request table without converting or rewriting existing match
or qualification records. Legacy pending-submission matching requests and their
review services remain compatible. Approved-book Reader HTTP requests use the new
durable request workflow.

## Approved-book details

Eligible Readers can use the same Edit Submission route for their own approved
books in Active or Finalizing Challenges. Notes, reference links and valid start
dates save directly without a reason, scoring preview or staff approval. Approval,
Approved Pages, review attribution, catalog associations and existing credit remain
unchanged. Changes are automatically attributed to the Reader in the existing
submission history.

Title/author corrections must preserve normalized identity or correct text to the
unchanged canonical catalog work, without changing existing match fingerprints or
prompt identity evidence. Manual format changes are allowed where no existing
Theme, Immersive or prompt qualification could be affected. Verified-edition formats
and protected identity fields are read-only with contextual explanations.

Completion-date changes require review because scoring totals and reward evidence
are dated. Identity-changing edits, qualification changes and page corrections also
require review. Request Correction handles pages, completion dates and qualifications;
ask staff for other identity changes. Reader access to completed/historical Challenges
is not expanded.

The approved-details save checks current ownership, participation, lifecycle,
permitted fields and signed state under the existing Challenge/book locks. It does
not run matching or scoring reconciliation. Failed validation or audit writes roll
back the entire change. Stored acceptance, qualifications, completion awards and
scoring history are retained.

## Pending edits

An active Reader with an eligible enrollment may edit only their own unremoved
Pending book in an Active or Finalizing Challenge. Late/restored historical credit,
reviewed Theme evidence, existing provenance and awarded qualification/Immersive/
prompt credit fail closed to staff correction. Approved books use the separate
descriptive edit behavior above; Rejected books cannot use the Pending editor. Group, ownership, enrollment, Floater and lifecycle
checks are repeated under the Challenge/submission locks using freshly loaded users.

Title, author, format, pages, completion date and applicable Themes reuse
BookSubmissionForm validation. Start date and notes remain unchanged; only verified
catalog selection may update its reference link. Signed Hardcover selections reuse the
existing work/scoring-edition consistency validation. The subclass always clears
creation-time approval and Approved Pages before model validation: edits remain
Pending with manual review required. Existing catalog associations and provider
metadata are retained unless explicitly removed or replaced; new selections use
verified catalog metadata. Removing an association does not refresh provider data.

Original acceptance snapshots, original BOTM/TBR intent, owner, Challenge, Team,
review attribution and audits are never replaced. Theme removals retain claim
history. New/changed qualification selections create review requests. Removing an
unreviewed current selection records Reader withdrawal on its relationship and a
separate audit, preserving original intent. Withdrawn/rejected targets cannot be
reopened through this Reader path. Reviewed decisions require staff correction.

Signed actor/submission versions expire after 30 minutes and cover submission,
qualification, Theme, participation, Team and lifecycle state plus audit revision.
The locked save checks the version before constructing updates. Duplicate/no-op
replays and reviewer/request/Team changes invalidate old forms. Failed saves roll
back fields, claims, matching, audits and observed Discord outbox records together.
No provider network call or approved correction engine is introduced into this save.

## Qualification requests and staff decisions

Pending-book BOTM/TBR matching requests retain their existing records and immutable
Reader intent. Approved-book requests use the dedicated correction-request model.
Searchable eligible selections have no arbitrary three-candidate limit. Prior decisions
allow subsequent correction requests; only conflicting pending requests are blocked.
The current Challenge exclusivity setting applies to unearned choices, with earned
history and supported restoration preserved.

Staff decide Reader requests inside Book Audit independently of unrelated pending
qualifications. Initial review decisions default to Leave unchanged. Consequential
approved-credit changes use a single current/proposed scoring impact and confirmation.
Stale actor/relationship/identity state fails safely; an unchanged proposal can be
refreshed rather than forcing the Reader to submit it again. Approved credit remains
intact until the correction is applied.

Related completion bonuses reconcile in the same transaction. Restored awards retain
original amounts and attribution; configuration changes do not recalculate historical
credit. No Reader request grants historical participation or expands staff scope.
See [Book workspace](SUBMISSION_WORKSPACE.md) for navigation and staff correction actions.
