# Northbound v1.1.7 upgrade notes

Status: prepared, unpublished. This document does not authorize a deployment.

Upgrading from v1.1.6 requires `core.0099_checkpoint_acknowledgement`. The
migration adds a shared acknowledgement table with a unique link to each stored
checkpoint result, actor and timestamp. It does not rewrite existing participant,
challenge, submission or scoring records. Django also adds the new model's content
type and standard permission metadata; existing application role capabilities
remain unchanged. Existing missed checkpoints start unacknowledged.

For a separately authorized deployment, preserve a consistent database backup,
media, configuration, encryption material and the existing image reference.
Quiesce application writes and background workers, apply migrations before starting
the new application, and verify health and data preservation. Follow the existing
single-container supervisor arrangement and retain all integration preferences.
No scoring reconciliation or checkpoint re-evaluation is required by this update.

Acknowledgements are shared administrative notification state. They leave checkpoint
achievement, pages, points, goals, completion and rewards unchanged. Checkpoint
access remains limited to existing Platform Administrator/Host scope, including
restricted Host teams. Discord behavior is unchanged.

Acknowledgements belong to individual stored evaluation results. Later checkpoints
and other challenges or months remain independent. Evaluated configuration remains
locked. Team reassignment preserves acknowledgement of the original result. Existing
Tier 3 recovery deletes the full evaluation and linked acknowledgements while audit
events remain; re-evaluation produces new results and notifications.

The schema change is additive. An authorized source/image rollback can retain the
new table, but the old application will again show below-threshold checkpoint
notifications because it does not filter acknowledgements. Do not reverse the
migration or restore an older database over newer activity without a reviewed
recovery decision: doing so can discard acknowledgement or subsequent user data.
Keep compatible recovery material and preserve any failed state before recovery.

SQLite migration rehearsal and Dev cutover preserved every preexisting row across
76 tables and all 52 media files. See the [accepted Dev validation](V1_1_7_DEV_VALIDATION.md).
Publication, image promotion and Production deployment remain separately authorized
operations. They have not been performed during release preparation.
