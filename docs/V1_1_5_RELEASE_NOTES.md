# Northbound v1.1.5

Northbound v1.1.5 simplifies everyday reading challenge management while preserving
scoped permissions, independent review decisions and historical scoring evidence.

## One book workspace

- Review and correct book information, then decide regular approval, Themes,
  Immersive Reading, Bingo and Scavenger Hunt book qualifications in one workspace.
- Review decisions default to Leave unchanged. Approving a book never implicitly
  approves its secondary qualifications. Scavenger Hunt photos remain separate.
- Add missed Immersive Reading qualifications with truthful staff attribution, including
  during an eligible pending-book approval. Existing requests retain captured rates.
- Change or remove BOTM/TBR qualifications atomically, using one impact confirmation
  for consequential credit changes. Score-neutral corrections save directly.
- Preserve pending Reader correction requests, unrelated decisions and queue-origin navigation.

## Reader corrections

- Edit eligible score-neutral details on approved books without staff approval.
- Request changes to Recorded Pages, completion dates and qualifications from the book
  workspace. Existing approval, Approved Pages and earned credit remain until approval.
- Keep Recorded Pages and Approved Pages independent, with clear current/proposed values.
- Search eligible BOTM/TBR selections without the former three-candidate limit and submit
  new correction requests after previous decisions.

## Personal TBR management

- Readers can Add, Edit, Replace and Remove entries until the configured Challenge start
  timestamp or an earlier transition to Active. Confirmation and registration closure
  do not independently lock the list.
- Staff and Platform Administrators use ordinary individual entry actions after Reader
  locking. Referenced or completed entries no longer require full-list reconstruction.
- Preserve unrelated IDs and positions, including gaps. History-bearing replaced/removed
  entries are retired; replacements receive new IDs at the same position.
- Reconcile affected qualifications and completion bonuses together. Restored completion
  awards retain original amounts and attribution; changed configuration never silently
  recalculates historical awards.

## Historical and configurable Challenge behavior

- Authorized staff can make ordinary corrections in Active, Finalizing and Completed
  Challenges. Archived corrections require Platform Administrator authority. Historical
  Challenges are not reopened for Reader participation.
- Choose Exclusive or Non-exclusive Bingo/Personal TBR qualification per Challenge.
  Exclusive remains the default. Setting changes preserve earned credit and decisions;
  pending/new qualifications follow the current setting, with evidenced restoration of
  the same previously earned qualification retained.
- Make external Scavenger Hunt photo evidence Required or Optional. Required remains
  the default; supplied links are validated and redundant Reader attestations are removed.
- Optionally hide individual Games until opening or after closing. Opening is inclusive;
  closing is exclusive. Reader listings and direct URLs respect the same visibility rules.

## Teams and participant management

- Assign Game awards directly to a Team, once per intentional application, without
  creating individual Reader credit. Team-member, Challenge-member and individual
  awards retain their existing meanings.
- Direct Team points remain with the original Team through Reader transfers. They
  appear separately in Team totals and applicable recaps, and never enter Reader
  rankings, Reader Rumble or individual Wrapped statistics.
- Manage multiple Team assignments with one atomic save, including changes hidden by
  search/filter controls. Consequential transfers use one combined impact confirmation.
- Export the entire saved enrollment list to Excel, including ordered registration
  answers and numeric historical Base and bonus-inclusive statistics. Private export
  authorization is enforced server-side.
- Historical planning includes eligible Completed and Archived Challenges cumulatively
  within the Group, with no selected-Challenge date cutoff. Stored checkpoints are preserved.

## Team Reader Rumble Discord notifications

- Configure an encrypted webhook, independent schedule, Top 5–25 slots, Base/Bonus
  selections, zero-score inclusion and optional previous-message deletion per Team.
- Publish PNG rankings through the existing scheduler during Active/Finalizing, or use
  Send Reader Rumble Now; authorized final rankings can be sent for Completed Challenges.
- Reuse the browser Canvas implementation inside the application container. Open-font
  fallbacks support the validated CJK/emoji samples while browser rendering is preserved.
- Use mention-safe formatted text when rendering fails. Ambiguous transport failures
  do not trigger a second-format delivery.
- Delete a previous Team message only after its replacement is confirmed. Delivery
  claims, destinations and cleanup history remain isolated per Team and webhook.
- Team enablement authorizes publishing Display Names, rankings and selected scores to
  that destination, including when Challenge score visibility is restricted. Configuration
  access alone does not grant score-view or manual-send authority. Global controls apply.

## Administration and reliability

Routine correction notes are optional and staff attribution is automatic. Consequential
credit changes retain concise confirmation, stale-state validation, atomicity and duplicate
prevention. Recovery remains available for exceptional repair and destructive operations.
SQLite migration safeguards preserve deleted-ID high-water marks during table rebuilds.

## Upgrade requirements

From v1.1.4, apply **core migrations 0091–0098**, ending at
`0098_team_rumble_cleanup_metadata`. Take and verify a consistent database backup,
matching media, configuration and encryption keys before upgrading. **An image-only
rollback is not compatible with these changes:** restore the matching pre-upgrade
v1.1.4 database/media/configuration and pinned old image. Do not reverse migrations
on a populated upgraded database to attempt routine rollback.

Existing and new Challenges default to Exclusive Bingo/TBR and Required photo evidence.
Game hide settings and Team Discord enablement default off; Team Delete Previous defaults
on. Migration does not create historical awards, convert existing Game applications,
backfill Immersive rates or recalculate stored scores/checkpoints. No extra container,
service or persistent worker is required. See [upgrade and rollback](V1_1_5_UPGRADE.md).
