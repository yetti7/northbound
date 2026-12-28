# Northbound v1.1.8

## More reliable checkpoint acknowledgements

Checkpoint acknowledgements now handle temporary SQLite write contention with bounded retries. If the database remains busy, moderators receive a clear retry message instead of an unexpected server error.

- Individual and bulk acknowledgements retain authorization and challenge-scope checks on every retry.
- Bulk requests commit as a whole, with acknowledgements and their audit records saved together.
- Repeated and overlapping requests preserve acknowledgement uniqueness and avoid duplicate audit records.
- Acknowledgements are reported as successful only after the transaction commits.

Reading progress, Approved Pages, points, challenge goals, reward eligibility and notification behavior remain unchanged.

## Faster, verified release pipeline

- Run the complete Django regression inventory across four isolated test shards, alongside PostgreSQL checks and file-backed SQLite contention validation.
- Catch structural, navigation, migration and workflow errors before expensive validation.
- Bind validation evidence to the exact source tree, dependency and environment inputs, test inventory and workflow policy.
- Build a single AMD64/ARM64 release candidate on trusted main, then promote its verified immutable digest without rebuilding or repeating the regression suite.
- Use signed provenance, immutable version tags and guarded promotion and recovery procedures to protect release integrity.

## Upgrade notes

No new database migrations are required when upgrading from v1.1.7. Existing database, media, configuration and integration settings are retained. Production deployment remains a separate authorized operation.
