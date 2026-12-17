---
name: fastapi-backend
description: "Senior FastAPI & Python Backend Architect: Pydantic v2 strict schemas, async SQLAlchemy 2.0, Alembic non-blocking migrations, dependency-injected auth/RBAC, idempotency keys, and pytest integration suites. Use when building FastAPI routes, Pydantic v2 schemas, or async SQLAlchemy services."
---

# Senior FastAPI & Async Python Production Standard

## 1. Boundary & Schema Discipline (Pydantic v2)
- Define explicit request/response DTOs per route; never return ORM models directly.
- Lock request schemas against mass-assignment/unknown fields with `model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)`.
- Return RFC 9457 Problem Details (`application/problem+json`: `type`, `title`, `status`, `detail`, `instance`) from centralized exception handlers; never leak stack traces or SQL errors in 5xx responses.
- Validate path/query bounds (`Annotated[int, Query(ge=1, le=100)]`) and reject unbounded `limit` parameters.

## 2. Async SQLAlchemy 2.0 & Transaction Safety
- Never mix blocking sync I/O (`requests`, `time.sleep`, sync `psycopg2`) inside `async def` endpoints; use `asyncpg`/`psycopg` async drivers and `httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=5.0))`.
- Eliminate N+1 queries with `selectinload()` (collections) and `joinedload()` (many-to-one) on `select(...)` statements.
- Enforce `expire_on_commit=False` on `async_sessionmaker` and wrap multi-step writes in `async with session.begin():`.
- Sort row IDs (`ORDER BY id`) before `with_for_update()` to prevent PostgreSQL deadlocks under concurrency.
- Use keyset/cursor pagination (`WHERE (created_at, id) < (:ts, :id) ORDER BY created_at DESC, id DESC LIMIT :limit`) instead of `OFFSET` on large tables.

## 3. Auth, RBAC & Idempotency
- Use dependency injection (`Depends(require_role("admin"))`) for authentication and object-level ownership checks (`where(Order.id == order_id, Order.owner_id == current_user.id)` — never query by ID alone and check later).
- Hash passwords with `pwdlib` / `argon2-cffi` (Argon2id) or `bcrypt` (`cost >= 12`); verify JWT `alg`, `exp`, `iss`, and `aud` explicitly (never `alg="none"`).
- Require `Idempotency-Key` on mutating endpoints (`POST`, `PATCH`) backed by a unique DB constraint `(scope, idempotency_key)` + payload hash check (`409 Conflict` on mismatch).
- Implement graceful lifespan shutdown (`@asynccontextmanager async def lifespan(app)`) closing DB pools, Redis, and HTTP clients cleanly.

## 4. Alembic & Zero-Downtime Migrations
- Autogenerate migrations, then review every `op.*` call manually:
  1. Never drop columns/tables in the same deploy as code removal (expand -> backfill -> switch -> contract).
  2. Create indexes concurrently (`with op.get_context().autocommit_block(): op.create_index(..., postgresql_concurrently=True)`).
  3. Add new `NOT NULL` columns as nullable first, backfill in batches, then add `CHECK (...) NOT VALID` + `VALIDATE CONSTRAINT`.

## 5. Verification Checklist
- Run `ruff check --select E9,F .`
- Run `super-dev sec .` (checks tainted SQLi, SSTI, `verify=False`, `.format()` SQL, secrets)
- Run `super-dev verify . --run-tests` (`pytest -q` with `httpx.ASGITransport` against real test DB transactions)
- Probe live routes with `super-dev api-suite http://127.0.0.1:8000` and `super-dev slo-probe http://127.0.0.1:8000/health`
