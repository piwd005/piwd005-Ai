# Piwd005-Ai — Universal Personal Engineering Intelligence

[![CI](https://github.com/piwd005/piwd005-Ai/actions/workflows/ci.yml/badge.svg)](https://github.com/piwd005/piwd005-Ai/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A modular, model-independent engineering intelligence platform, rules system, and verification suite for AI coding assistants (**Claude Code, OpenAI Codex, Antigravity, Cursor, ChatGPT, and local Ollama workflows**).

Built around a lightweight core package ([`src/piwd005_core/`](src/piwd005_core/)) covering **Python (FastAPI/Django/AI-ML), TypeScript/React/Next.js/Vue/Angular, PHP (Laravel/CodeIgniter/Symfony), Android (Kotlin/Compose), Flutter/Dart, Go, Rust, Java/Spring Boot, C/C++, C#/.NET, Ruby/Rails, PostgreSQL/MySQL/SQLite/Redis/MongoDB, Docker/Kubernetes/Terraform**, and optional scoped **Odoo (18/19/20)** tooling when working inside Odoo repositories.

---

## 🚀 Quick Install (Preview First with `--dry-run`)

```bash
# 1. Clone the repository
git clone https://github.com/piwd005/piwd005-Ai.git ~/piwd005-Ai
cd ~/piwd005-Ai

# 2. Preview what will be installed (non-destructive)
./install.sh --dry-run

# 3. Install lightweight core, web (default), or full Odoo ERP pack:
./install.sh --pack core   # Minimal core: piwd005_core, SAST, project intelligence, router, memory
./install.sh               # Web pack (default): Core + Playwright Visual QA & docx/PDF inspection (no Odoo)
./install.sh --pack odoo   # Core + Web + Odoo ERP domain pack (or --pack all)

# Or install the core Python package directly with pip / pipx:
pip install -e ".[web,db]"

# Optional: merge managed rule blocks (--with-rules) & register Codex/Claude MCP (--with-mcp-clients)
./install.sh --with-rules --with-mcp-clients

# Cleanly back up, restore pre-install rules, and remove managed components:
./install.sh --uninstall
```

**Python Compatibility**: Verified in CI on **Python 3.12 and 3.13** (`pyproject.toml` extras + `requirements-core.txt` / `requirements.txt` / `requirements-dev.txt` + `requirements.lock`).

---

## 🏗 Modular Architecture

### 1. Core Engine (`src/piwd005_core/`)
- **`security.py` & `audit_log.py`**: Canonical workspace & MCP root containment, libpq `parse_dsn` validation, thread-safe `ContextVar` DNS pinning, Chromium network-stack `--host-resolver-rules` + `--disable-quic` egress pinning (`PIWD005_BROWSER_ALLOW_CDN=1` opt-in for external HTTPS CDNs), `sanitized_subprocess_env()` credential/Redis/DB scrubbing (preserving Git identity vars), `safe_git_run()`, 18+ secret redaction patterns (including JSON & AWS keys), and redacted `~/.local/share/piwd005-ai/audit.jsonl` telemetry.
- **`providers.py` & `ask.py`**: Provider-independent orchestrator & live HTTPS adapters (`anthropic`, `openai`, `gemini`, `ollama`, `openrouter`) prioritizing configured credentials, fail-fast on 4xx auth errors, exponential-backoff retries on transient 429/5xx, and `super_ask` grounded in memory + project intelligence.
- **`intelligence.py`**: Incremental `(mtime_ns, size)` indexer discovering languages/frameworks, AST/signature symbol maps (`symbol_index` with `file:line`), API endpoints, DB models, dependency graphs, infra configs, and security boundaries.
- **`memory.py`**: Collision-safe project-scoped SQLite (`FTS5` + hybrid concept/trigram semantic similarity) knowledge store tracking `provenance`, `evidence_type`, `confidence`, `lifecycle` (`memory_supersede`, `memory_record_fix`), and strict verification gates.
- **`sast.py` & `router.py`**: Polyglot AST + intra-procedural Python taint analyzer (`.format()`/f-string/`%` SQLi, SSTI, `verify=False`, `torch.load`, Go/C/Dart/Kotlin/PHP/JS/K8s/Terraform) + stack-scoped skill/tool/model router (zero Odoo bleed into non-Odoo projects).
- **`verifier.py`, `web_qa.py`, `api_probe.py`, `design.py`, & `docx_report.py`**: Modular verification (`go test`, `cargo test`, `npm test`, `mvn test`, `flutter test`, `dotnet test`, `pytest`, `artisan test`, `gradlew`), secret-scrubbed test execution, multi-viewport Playwright QA, SSRF-safe SLO/404-aware API probing, stack-aware C4 blueprints, non-clobbering PHP/test scaffolding, and core `.docx` audit report builders.

### 2. Zero-Truncation Directives (`AGENTS.md`, `GEMINI.md` & `docs/PRINCIPAL_ENGINEERING_LAWS.md`)
- **`AGENTS.md` (~8.5 KB) & `GEMINI.md` (~5.5 KB)**: Compact core directives (`<= 22 KB` enforced by tests) instructing session-start `memory_project_brief` loading and post-fix memory recording, with Odoo rules scoped strictly to Odoo repos (`__manifest__.py` / `odoo-bin`).
- **`docs/PRINCIPAL_ENGINEERING_LAWS.md`**: Deep reference loaded on demand.

### 3. Universal Engineering CLI & MCP Server (`bin/super-dev` & `plugins/super-dev/`)
21 MCP tools and CLI subcommands for any codebase backed by slim facades delegating to `src/piwd005_core/`:
```bash
super-dev doctor                                  # Host runtime, scanners & tool readiness check
super-dev ask "how is auth wired?" /path/to/repo  # Memory + codebase-grounded engineering Q&A
super-dev remember "Use keyset pagination" "..." --kind decision --path /path/to/repo
super-dev intelligence /path/to/project           # Incremental endpoints, DB models, AST symbols, dep graph, boundaries
super-dev route "add FastAPI JWT auth" /path/repo # Recommend top skills, tools, and model tier
super-dev model-route --complexity reasoning --privacy standard [--prompt "..." --execute]
super-dev context /path/to/project                # Enriched repo map: symbols, git state, endpoints, project memories
super-dev discover /path/to/project               # Language, DB, and infra detection
super-dev verify /path/to/project --run-tests     # SAST + syntax + ruff/gitleaks/semgrep + scrubbed/bwrap tests
super-dev sec /path/to/project                    # Polyglot AST, taint & pattern SAST scan
super-dev web-audit http://localhost:3000 --out Web_QA.docx
super-dev git-audit /path/to/repo                 # Pre-review diff & secret scan (hook-safe git)
super-dev diff-risk /path/to/repo                 # Blast-radius risk scoring
super-dev slo-probe http://localhost:8000/health --requests 20 --p95-budget 200
super-dev api-suite http://localhost:8000 --endpoints GET:/health,GET:/api/items
PIWD005_DB_DSN="postgresql://..." super-dev db-check
super-dev ops-audit /path/to/project              # Dockerfile (non-root USER), Compose, .env hygiene check
super-dev audit-report /path/to/project --out Audit.docx
super-dev test-gen /path/to/service.py            # Python / PHP / TS starter test generator
super-dev blueprint OrderService --type fullstack --stack "FastAPI + React + PostgreSQL" --target .
```

### 4. Personal Engineering Memory MCP Server (`plugins/memory-dev/`)
8 SQLite FTS5 + semantic tools (`memory_save`, `memory_promote_verified`, `memory_supersede`, `memory_record_fix`, `memory_search`, `memory_list`, `memory_delete`, `memory_project_brief`) with secret redaction, collision-safe project scopes, source provenance, and verification gates.

### 5. Scoped Odoo Domain Pack (`bin/odoo-dev`, `plugins/odoo-dev/` & `odoo_engines/`)
16 MCP tools (`static_tools.py`, `runtime_tools.py`, `generators.py`) with env-var-only auth (`ODOO_UAT_USER`, `ODOO_UAT_PASSWORD`, `ODOO_DB_USER`, `ODOO_DB_PASSWORD`) and CLI utilities for Odoo 18/19/20.

### 6. Security, Schemas, Evals & Verification
- **Security Boundaries**: Read [`docs/SECURITY_NOTES.md`](docs/SECURITY_NOTES.md).
- **45 Live-Verified MCP Schemas (`mcp-schemas/`)**: Enforced on Python 3.12 and 3.13 via `python3 scripts/build_mcp_schemas.py --check`.
- **Tests, Golden Evals & Security Mutation Probe**:
  ```bash
  python3 -m unittest discover -s tests -v
  python3 scripts/run_evals.py --strict
  python3 scripts/mutation_check.py
  python3 scripts/build_mcp_schemas.py --check
  ruff check --select E9,F .
  ```

---

## 🔄 Multi-Workstation Sync

```bash
cd ~/piwd005-Ai
git pull origin main
./install.sh --dry-run
./install.sh --with-rules --with-mcp-clients
super-dev doctor && odoo-dev doctor
```

**Scope & Limitations**: `piwd005-Ai` provides deterministic verification, project intelligence, memory provenance, and provider routing; it orchestrates your chosen AI client (Claude Code, Codex, Gemini/Antigravity, Ollama) rather than embedding its own LLM weights, and relies on external tools (`ruff`, `semgrep`, `gitleaks`, `bwrap`) when installed for deeper inter-procedural SAST or OS container sandboxing.

---

## 📄 License
Licensed under the [MIT License](LICENSE). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for third-party MIT notices.
