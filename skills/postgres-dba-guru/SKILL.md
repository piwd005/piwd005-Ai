---
name: postgres-dba-guru
description: "Principal PostgreSQL DBA: foreign-key B-tree indexing, composite/partial indexes, EXPLAIN (ANALYZE, BUFFERS) tuning, deadlock-safe SELECT FOR UPDATE ordering, keyset pagination, and zero-downtime DDL."
---

# Principal PostgreSQL DBA Standard

1. **Mandatory Indexing**: Every foreign key column MUST have a supporting B-tree index; audit with `super-dev db-check <dsn>` or `odoo-dev db-audit`.
2. **Query & Lock Tuning**: Diagnose slow queries with `EXPLAIN (ANALYZE, BUFFERS)`; replace `OFFSET` with cursor/keyset pagination; sort IDs before `SELECT ... FOR UPDATE` to prevent deadlocks.
3. **Zero-Downtime Migrations**: Use `CREATE INDEX CONCURRENTLY`, staged nullable -> backfill -> `NOT VALID` -> `VALIDATE CONSTRAINT` instead of blocking table rewrites.
