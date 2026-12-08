---
name: devops-docker-sre
description: "Principal DevOps, Docker & SRE Standard: multi-stage Dockerfiles, pinned base tags, non-root USER, HEALTHCHECK, graceful SIGTERM shutdown, Compose restart/resource limits, and CI/CD gates."
---

# DevOps, Docker & SRE Production Standard

1. **Hardened Dockerfiles**: Use multi-stage builds, pin explicit image versions (never `:latest`), run as a non-root `USER`, and define `HEALTHCHECK`.
2. **Twelve-Factor & Graceful Shutdown**: Inject config via environment variables, never commit `.env` files, log structured JSON to `stdout`/`stderr`, and handle `SIGTERM` cleanly.
3. **Compose & CI Gates**: Configure `restart: unless-stopped`, memory/CPU limits, and non-root volume permissions. Always audit with `super-dev ops-audit .` and `super-dev git-audit .`.
