---
name: fullstack-architect
description: "Principal Fullstack Systems Architect: end-to-end API contracts (OpenAPI/TypeScript), auth/RBAC boundaries, relational schema design, async queues, responsive UI, and E2E verification across backend + frontend. Use when designing end-to-end API contracts, schemas, and fullstack flows."
---

# Principal Fullstack Architect Standard

## 1. Contract-First System Boundaries
- Start every non-trivial feature with `super-dev blueprint <Name> --type <type> --stack "<stack>" --target .` to map container topology, ER model, state machine, and API matrix before writing code.
- Derive frontend TypeScript types directly from the backend OpenAPI schema (`openapi-typescript`) or shared Zod/JSON Schema contracts so payload drift fails at compile time.
- Standardize API error shapes (`application/problem+json` or `{ error: { code, message, field_errors } }`) and map HTTP codes consistently (`400`/`422` validation, `401` unauthenticated, `403` forbidden, `404` missing, `409` conflict/idempotency mismatch, `429` rate-limited).

## 2. End-to-End Reliability & Data Integrity
- **Database**: Index every foreign key, wrap multi-entity mutations in single ACID transactions, use keyset/cursor pagination (`limit + next_cursor`) on all list endpoints, and isolate long-running work (emails, PDFs, webhooks) to async workers via Transactional Outbox.
- **API Security**: Enforce server-side auth/RBAC on every endpoint (zero client-only checks), validate `Idempotency-Key` on creates/payments, and bound all outbound HTTP/DB timeouts (`<= 5s-15s`).
- **Frontend State**: Represent async UI explicitly across all states (loading skeleton, empty with CTA, error with retry, optimistic/disabled submit during mutation) with zero unhandled promise rejections.

## 3. Multi-Layer Verification Gate
1. **Static & Security**: `super-dev verify . --run-tests` (SAST + compiler/typecheck + unit/integration tests).
2. **Database**: `super-dev db-check` (confirm zero unindexed foreign keys or lock contention).
3. **API & Latency**: `super-dev api-suite http://127.0.0.1:<port>` + `super-dev slo-probe http://127.0.0.1:<port>/health`.
4. **Visual & Responsive UI**: `super-dev web-audit http://127.0.0.1:<port>` (verify Desktop `1440x900`, Tablet `768x1024`, Mobile `390x844` have zero WSOD, zero console/page errors, zero horizontal root overflow, and passing a11y checks).
