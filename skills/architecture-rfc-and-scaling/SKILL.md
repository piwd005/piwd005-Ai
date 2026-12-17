---
name: architecture-rfc-and-scaling
description: "Staff/Principal Systems Architecture, RFC/ADR authoring, and high-scale distributed backend design: caching strategies, idempotency keys, rate limiting, read replicas, async queues, circuit breakers, SLOs/SLIs, and trade-off matrices. Use when writing RFCs/ADRs or designing high-scale distributed backends."
---

# Staff Systems Architecture, RFCs & High-Scale Patterns

Use this skill when designing new services, scaling bottlenecks, evaluating architectural trade-offs, or writing technical RFCs / ADRs across any stack (Python/FastAPI, Odoo, Laravel, Node/Next.js, PostgreSQL).

---

## 1. Lightweight Architecture Decision Record (ADR / RFC) Template

Before major refactors or new distributed components, document:
1. **Context & Problem Statement**: Current latency/throughput/reliability constraint and measurable target (e.g., p95 < 150ms at 500 RPS).
2. **Options Considered**: At least 2 concrete alternatives (e.g., Monolith async worker vs. separate microservice) with explicit pros, cons, and operational cost.
3. **Decision & Boundaries**: Chosen architecture, C4 container/component diagram (Mermaid), data ownership boundaries, and failure modes.
4. **Rollback & Migration Plan**: Feature flags, dual-write/shadow-read path, and non-blocking DDL steps.

---

## 2. Reliability & High-Throughput Patterns

| Pattern | When to Use | Implementation Rule |
| :--- | :--- | :--- |
| **Idempotency Keys** | Payments, webhooks, order creation, retries | Require `Idempotency-Key` header/column with unique index; store response payload + status for safe replay. |
| **Transactional Outbox** | DB write + event/webhook publish | Write outbox row in same DB transaction as domain state; background relay publishes with exponential backoff + DLQ. |
| **Cache-Aside + Stampede Guard** | Hot read queries, catalog/config lookups | Set explicit TTL + jitter; use singleflight/lock or stale-while-revalidate to prevent thundering herds. |
| **Token Bucket Rate Limiting** | Public APIs, login/OTP, expensive exports | Enforce per-IP and per-tenant limits in Redis/gateway; return `429 Too Many Requests` with `Retry-After`. |
| **Circuit Breaker & Timeouts** | External HTTP/ERP/payment gateways | Always set connect + read timeouts (`<= 5s-15s`); trip breaker on consecutive 5xx/timeouts and degrade gracefully. |
| **Cursor Pagination** | Large tables (`> 10k` rows), feeds, APIs | Replace `OFFSET` with keyset/cursor pagination `(created_at, id)` backed by composite B-tree index. |

---

## 3. Observability & SLO Discipline

- **Structured JSON Logging**: Include `timestamp`, `level`, `service`, `request_id` / `trace_id`, `user_id` (never PII/secrets), `duration_ms`, and `status_code`.
- **Golden Signals**: Track Latency (p50/p95/p99), Traffic (RPS), Errors (5xx rate), and Saturation (DB pool utilization, worker queue depth, CPU/RAM).
- **Database Protection**: Never allow unbounded `SELECT *`, unindexed foreign keys, or missing connection pool limits (`PgBouncer` / SQLAlchemy pool caps).
