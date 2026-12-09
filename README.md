# piwd005-Ai: Polyglot AI Coding Rules, Skills & QA Tooling

[![CI](https://github.com/piwd005/piwd005-Ai/actions/workflows/ci.yml/badge.svg)](https://github.com/piwd005/piwd005-Ai/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A portable engineering rules, skills, and QA verification toolkit for AI coding assistants (**Antigravity, OpenAI Codex, Claude Code, Cursor, ChatGPT**).

Built for **polyglot fullstack development**—Python/FastAPI, TypeScript/React 19/Next.js, PHP (Laravel & CodeIgniter), Android (Kotlin/Compose), PostgreSQL/SQLite, Docker/CI, and AppSec—plus optional scoped tooling and skills for **Odoo (18, 19, 20)** when working in Odoo repositories.

---

## 🚀 Quick Install (Preview First with `--dry-run`)

```bash
# 1. Clone the repository
git clone https://github.com/piwd005/piwd005-Ai.git ~/piwd005-Ai
cd ~/piwd005-Ai

# 2. Preview what will be installed (non-destructive)
./install.sh --dry-run

# 3. Install full pack, or lightweight non-Odoo packs:
./install.sh --pack core   # Minimal core: MCP runtime, polyglot SAST, router, SQLite memory
./install.sh --pack web    # Core + Playwright Visual QA & docx/PDF inspection
./install.sh               # Full pack (default): Core + Web + Odoo ERP suite

# Optional: merge managed rule blocks (--with-rules) & register Codex/Claude MCP (--with-mcp-clients)
./install.sh --with-rules --with-mcp-clients

# Cleanly back up and remove managed components:
./install.sh --uninstall
```

**Python Compatibility**: Verified in CI on **Python 3.12 and 3.13** (`pyproject.toml` extras + `requirements-core.txt` / `requirements.txt` / `requirements-dev.txt`).

---

## 🏗 Components

### 1. Two-Tier Zero-Truncation Directives (`AGENTS.md`, `GEMINI.md` & `docs/PRINCIPAL_ENGINEERING_LAWS.md`)
- **`AGENTS.md` (~8 KB) & `GEMINI.md` (~5 KB)**: Compact, polyglot-first core rules (`<= 22 KB` enforced by CI) that fit untruncated in OpenAI Codex, Antigravity, and Claude Code. Odoo-specific rules are scoped to trigger only in Odoo repos (`__manifest__.py` / `odoo-bin`).
- **`docs/PRINCIPAL_ENGINEERING_LAWS.md`**: On-demand deep reference for detailed CSS/TypeScript/SQL patterns and 4-stage Odoo pre-upgrade checklists.

### 2. Universal Polyglot CLI & MCP Server (`bin/super-dev` & `plugins/super-dev/`)
18 MCP tools and CLI subcommands for any codebase (Python, Node/React/Next.js, PHP/Laravel/CI, Android Kotlin/Java, Go, Rust, Ruby, .NET, Flutter, Terraform, Docker, PostgreSQL/SQLite):
```bash
super-dev doctor                                  # Host runtime & tool readiness check
super-dev route "add FastAPI JWT auth" /path/repo # Recommend top 5 skills & tools for task
super-dev context /path/to/project                # Stack, entrypoints & config discovery
super-dev discover /path/to/project               # Language/framework detection
super-dev verify /path/to/project --run-tests     # SAST + syntax + ruff/gitleaks/semgrep + tests
super-dev sec /path/to/project                    # AST + pattern SAST scan (Python/JS/PHP/Kotlin/Java/Terraform)
super-dev web-audit http://localhost:3000 --out Web_QA.docx
super-dev git-audit /path/to/repo                 # Pre-review diff & secret scan
super-dev diff-risk /path/to/repo                 # Blast-radius risk scoring
super-dev slo-probe http://localhost:8000/health --requests 20 --p95-budget 200
super-dev api-suite http://localhost:8000 --endpoints GET:/health,GET:/api/items
PIWD005_DB_DSN="postgresql://..." super-dev db-check
super-dev ops-audit /path/to/project              # Dockerfile/Compose/.env hygiene check
super-dev audit-report /path/to/project --out Audit.docx
super-dev test-gen /path/to/service.py            # Python / PHP / TS starter test generator
super-dev blueprint OrderService --type fullstack --stack "FastAPI + React + PostgreSQL"
```

### 3. Personal Local Memory MCP Server (`plugins/memory-dev/`)
5 zero-dependency SQLite FTS5 tools (`memory_save`, `memory_search`, `memory_list`, `memory_delete`, `memory_project_brief`) for persistent personal preferences, architecture decisions, and verified bug fixes, with automatic secret redaction before storage.

### 4. Scoped Odoo CLI & MCP Server (`bin/odoo-dev` & `plugins/odoo-dev/`)
16 MCP tools (using env-var-only credentials `ODOO_UAT_USER`, `ODOO_UAT_PASSWORD`, `ODOO_DB_USER`, `ODOO_DB_PASSWORD`—never plaintext password tool args) and CLI utilities for Odoo 18/19/20:
```bash
odoo-dev doctor
odoo-dev pre-upgrade /path/to/addon
odoo-dev full-audit /path/to/addon --target-version 20.0
odoo-dev uat-discover /path/to/addon
odoo-dev uat-run /path/to/addon --test-save --out UAT_Report.docx
odoo-dev uat-verify uat_results.json UAT_Report.docx
odoo-dev db-audit <dbname> --host localhost
odoo-dev blueprint custom.maintenance
odoo-dev scaffold custom_module --version 19.0 --model custom.module
```

### 5. Skills Library (`skills/` — 58 Specialized Skills)
58 modular skills covering Polyglot Architecture, FastAPI, React 19/Next.js, Laravel/CodeIgniter, Android Kotlin/Compose, PostgreSQL DBA, OWASP AppSec, DevOps/Docker, Playwright E2E, UI/UX & Responsive Design, Ponytail Anti-Bloat, and Odoo development workflows.

### 6. Security, Schemas, Golden Evals & Automated Verification
- **Security Architecture**: Read [`docs/SECURITY_NOTES.md`](docs/SECURITY_NOTES.md) for workspace containment, thread-safe DNS-rebinding IP pinning, libpq DSN host/hostaddr validation, SSRF/redirect guards, env-var-only MCP credentials, and secret redaction.
- **39 Live-Verified MCP Schemas (`mcp-schemas/`)**: Enforced across Python 3.12 and 3.13 via `python3 scripts/build_mcp_schemas.py --check`.
- **Golden Eval Suite & Unit/Integration Tests (`evals/` & `tests/`)**:
  ```bash
  python3 -m unittest discover -s tests -v
  python3 scripts/run_evals.py --strict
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

**Model Routing Note**: Deterministic CLI/MCP tools catch syntax, security, schema, and layout bugs reliably across all model tiers, while complex architectural design and multi-file root-cause debugging still benefit from flagship reasoning models.

---

## 📄 License
Licensed under the [MIT License](LICENSE). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for third-party MIT notices.
