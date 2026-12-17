---
name: devops-docker-sre
description: "Principal DevOps, Docker & SRE Standard: multi-stage Dockerfiles, pinned base tags, non-root USER, HEALTHCHECK, graceful SIGTERM shutdown, Compose restart/resource limits, and CI/CD gates. Use when writing multi-stage Dockerfiles, Compose stacks, or CI/CD gates."
---

# DevOps, Docker & SRE Production Standard

## 1. Hardened Multi-Stage Dockerfiles
- Use multi-stage builds (`builder` -> minimal `distroless`/`slim`/`alpine` runtime) so compilers, dev headers, and `.git` never ship in production images.
- Pin explicit base image tags and digests (`FROM python:3.12.8-slim` — NEVER `:latest`).
- Create and switch to a dedicated non-root user (`USER appuser` or numeric `USER 10001:10001`); verify the FINAL `USER` instruction is never `root`/`0`.
- Define an explicit `HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD ...` probing an unauthenticated `/healthz` or `/readyz` endpoint.
- Copy dependency manifests (`requirements.lock`, `package-lock.json`, `go.sum`) before source code to maximize layer cache hits, and include a strict `.dockerignore` (`.git`, `.env*`, `tests`, `__pycache__`, `node_modules`).

## 2. Twelve-Factor Config & Graceful Shutdown
- Inject all runtime config and secrets via environment variables or secret mounts; never bake `.env`, SSH keys, or tokens into image layers (`ARG`/`ENV` persists in `docker history`!).
- Log structured JSON (`timestamp`, `level`, `request_id`, `duration_ms`, redacted errors) to `stdout`/`stderr` only.
- Use exec-form `ENTRYPOINT`/`CMD` (`["uvicorn", "app.main:app", "--host", "0.0.0.0"]`) so PID 1 receives `SIGTERM` directly (shell form swallows signals!).
- Separate `/healthz` (liveness: process alive) from `/readyz` (readiness: DB/Redis reachable, drains cleanly on `SIGTERM`).

## 3. Compose, Kubernetes & CI/CD Gates
- In `docker-compose.yml`: never use `privileged: true`; set `restart: unless-stopped`, `read_only: true` (with `tmpfs` for `/tmp`), `cap_drop: ["ALL"]`, `mem_limit`/`cpus`, and healthcheck-gated `depends_on: { db: { condition: service_healthy } }`.
- In Kubernetes: enforce `runAsNonRoot: true`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem: true`, `resources.requests/limits`, and PodDisruptionBudgets.
- Pin GitHub Actions by commit SHA or explicit major version, enforce least-privilege `permissions: contents: read`, and run `super-dev ops-audit .`, `super-dev git-audit .`, and `super-dev verify . --run-tests` in CI.
