---
name: postgres-dba-guru
description: "Principal PostgreSQL DBA: foreign-key B-tree indexing, composite/partial indexes, EXPLAIN (ANALYZE, BUFFERS) tuning, deadlock-safe SELECT FOR UPDATE ordering, keyset pagination, and zero-downtime DDL. Use when tuning PostgreSQL queries, FK indexes, keyset pagination, or deadlocks."
---

# Principal PostgreSQL DBA Standard

## 1. Indexing Architecture
- **Mandatory Foreign Key Indexes**: PostgreSQL automatically indexes `PRIMARY KEY` and `UNIQUE` constraints, NOT `FOREIGN KEY` columns. Every FK column (`order_id`, `user_id`, `company_id`) MUST have a supporting B-tree index to prevent sequential scans during joins and `DELETE` parent lock cascades.
- **Composite Index Column Order**: Place equality predicates first, sort/range columns last (`(tenant_id, status, created_at DESC)`).
- **Partial & Covering Indexes**:
  - Use partial indexes for skewed status queues (`CREATE INDEX CONCURRENTLY idx_jobs_pending ON jobs (scheduled_at) WHERE status = 'pending';`).
  - Use `INCLUDE (...)` for index-only scans on hot lookup tables.
  - Use `GIN` for JSONB (`jsonb_path_ops`) and full-text `tsvector`; never `LIKE '%term%'` without `pg_trgm` GIN index.
- Audit unindexed FKs & lock waits with `PIWD005_DB_DSN=... super-dev db-check`.

## 2. Query Tuning (`EXPLAIN (ANALYZE, BUFFERS)`)
- Always inspect real query plans with `EXPLAIN (ANALYZE, BUFFERS)`:
  - Watch for `Seq Scan` on tables > 10k rows, high `shared read` vs `shared hit`, `Sort Method: external merge Disk`, and large row-estimate mismatches (`actual rows` vs `rows`, fix with `ANALYZE` or extended statistics `CREATE STATISTICS`).
  - Replace `OFFSET N` pagination with keyset/cursor pagination:
    ```sql
    SELECT id, created_at, total FROM orders
    WHERE tenant_id = $1 AND (created_at, id) < ($2, $3)
    ORDER BY created_at DESC, id DESC LIMIT 50;
    ```
  - Avoid non-sargable predicates (`WHERE LOWER(email) = $1` -> index `LOWER(email)` or use `citext`; `WHERE created_at::date = $1` -> range `created_at >= $1 AND created_at < $1 + interval '1 day'`).

## 3. Concurrency, Locks & Deadlock Prevention
- **Deterministic Lock Ordering**: Whenever locking multiple rows (`SELECT ... FOR UPDATE`), always sort primary keys ascending in application code or via `ORDER BY id` before locking.
- Keep transactions short: NEVER hold a DB transaction open across external HTTP calls, file uploads, or email sends.
- Set defensive session/transaction timeouts (`lock_timeout = '3s'`, `statement_timeout = '15s'`, `idle_in_transaction_session_timeout = '30s'`) so one stuck worker cannot exhaust the connection pool.
- Use `SKIP LOCKED` (`SELECT ... FOR UPDATE SKIP LOCKED LIMIT 10`) for PostgreSQL job queues.

## 4. Zero-Downtime DDL Playbook
- **Adding an index**: `CREATE INDEX CONCURRENTLY idx_name ON tbl (col);` (never holds `SHARE` write lock).
- **Adding a NOT NULL / FK / CHECK constraint**:
  1. `ALTER TABLE tbl ADD CONSTRAINT fk_... FOREIGN KEY (...) REFERENCES ... NOT VALID;` (fast metadata lock only).
  2. `ALTER TABLE tbl VALIDATE CONSTRAINT fk_...;` (allows concurrent reads/writes while scanning).
- **Dropping/Renaming columns**: Never rename or drop live columns in one step; add new column -> dual-write -> backfill -> switch reads -> drop old column in next release.
- Never run `DROP TABLE`, `DROP COLUMN`, or `TRUNCATE` in production without explicit approval and verified backup.
