---
name: fastapi-backend
description: "Senior FastAPI & Python Backend Architect: Pydantic v2 strict schemas, async SQLAlchemy 2.0, Alembic non-blocking migrations, dependency-injected auth/RBAC, idempotency keys, and pytest integration suites."
---

# Senior FastAPI & Async Python Standard

1. **Strict Boundaries**: Validate all request/response payloads with Pydantic v2 (`ConfigDict(extra="forbid")`); return structured Problem Details (`RFC 9457`) on 4xx/5xx.
2. **Database & Performance**: Use SQLAlchemy 2.0 `selectinload`/`joinedload` to prevent N+1 queries, index all foreign keys, use cursor pagination, and manage schema via Alembic migrations.
3. **Reliability & Testing**: Enforce `Idempotency-Key` on mutating endpoints, explicit `httpx.AsyncClient(timeout=10.0)` timeouts, and verify via `super-dev api-suite` + `pytest -q`.
