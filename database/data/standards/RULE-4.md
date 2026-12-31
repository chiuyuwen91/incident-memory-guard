# RULE-4: Migrations on large tables must not block traffic

A table is large when it has more than 1 million rows. On a large table:

1. Build indexes with the concurrent option (`CREATE INDEX CONCURRENTLY` in Postgres).
2. Set a lock timeout of 5 seconds or less, so the migration gives up instead of queueing behind traffic.
3. Change existing rows in batches of at most 5,000, with one transaction per batch and a pause between batches.

Smaller tables may be changed in one statement. Large tables may too, during an announced maintenance window when the service is offline.
