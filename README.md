# Piwd005-Ai — Modular Engineering Toolkit for AI Coding Assistants

[![CI](https://github.com/piwd005/piwd005-Ai/actions/workflows/ci.yml/badge.svg)](https://github.com/piwd005/piwd005-Ai/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A language-neutral core paired with pluggable language, domain, and platform packs ([`packs/`](packs/)) for AI coding assistants (**Claude Code, OpenAI Codex, Antigravity, Cursor, and local Ollama workflows**).

The core package ([`src/piwd005_core/`](src/piwd005_core/)) handles security boundaries, audit approvals, provenance memory, AST/Tree-sitter code intelligence, progressive routing (top 2–3 relevant skills), and modular verification adapters across **Python, TypeScript/JS, Go, Rust, Java, PHP, C#/.NET, Ruby, C/C++, Kotlin/Dart, Terraform/Docker**, with **Odoo (18/19/20)** isolated inside [`packs/platform-odoo/`](packs/platform-odoo/).

---

## 🚀 Quick Install (Preview First with `--dry-run`)

```bash
# 1. Clone the repository
git clone https://github.com/piwd005/piwd005-Ai.git ~/piwd005-Ai
cd ~/piwd005-Ai

# 2. Preview what will be installed (non-destructive)
./install.sh --dry-run

# 3. Install lightweight core, web (default), or full Odoo ERP pack:
./install.sh --pack core   # Minimal core: piwd005_core, packs, SAST, intelligence, router, memory
./install.sh               # Web pack (default): Core + Playwright Visual QA & docx/PDF inspection (no Odoo)
./install.sh --pack odoo   # Core + Web + Odoo ERP platform pack (or --pack all)

# Or install directly as a CLI package with pip / pipx:
pip install -e ".[treesitter,web,db]"

# Optional: merge managed rule blocks (--with-rules) & register Codex/Claude MCP (--with-mcp-clients)
./install.sh --with-rules --with-mcp-clients

# Cleanly back up, restore pre-install rules, and remove managed components
# (removes venv, plugins, packs, skills, docs, MCP schemas/entries, and managed PATH lines;
#  intentionally preserves ~/.local/share/piwd005-ai/{memory.db,audit.jsonl,backups}):
./install.sh --uninstall
```

> **Installer Side Effects**: `install.sh` installs `piwd`, `super-dev`, and `odoo-dev` to `~/.local/bin/` and appends `export PATH="$HOME/.local/bin:$PATH"  # Added by piwd005-Ai` to `~/.bashrc` / `~/.zshrc` if missing (removed cleanly on `--uninstall`).

**Python Compatibility**: Verified in CI on **Python 3.12 and 3.13** (`pyproject.toml` extras + `requirements-core.txt` / `requirements.txt` / `requirements-dev.txt` + `requirements.lock`).

---

## 🏗 Core + Pluggable Packs Architecture

### 1. Language-Neutral Core Engine (`src/piwd005_core/`)
- **`packs.py` & `adapters.py`**: Schema-validated pack loader ([`packs/`](packs/)) and modular `LanguageAdapter` registry implementing `detect()`, `build_commands()`, `lint_commands()`, `typecheck_commands()`, `test_commands()`, and `audit_deps_commands()` across Python, TypeScript/JS, Go, Rust, Java, PHP, C#, Ruby, C/C++, Kotlin/Dart, and Terraform, plus `platform-odoo` isolated from core.
- **`ast_intel.py` & `intelligence.py`**: Incremental `(mtime_ns, size)` indexer using Python `ast`, optional `tree-sitter` CST parsing (`[treesitter]`), clean multi-language structural fallback, and bounded LSP server probing (`pyright-langserver`, `typescript-language-server`, `gopls`, `rust-analyzer`, `clangd`).
- **`security.py` & `audit_log.py`**: Canonical workspace & MCP root containment, libpq `parse_dsn` validation, thread-safe `ContextVar` DNS pinning, proxy-disabled `safe_http_request()` (with `PIWD005_ALLOW_LOCAL=0` localhost-off default; opt-in via `PIWD005_ALLOW_LOCAL=1` or `PIWD005_LOCAL_PORTS`), Chromium network-stack `--host-resolver-rules` + `--disable-quic` egress pinning (`PIWD005_BROWSER_ALLOW_CDN=1`), `sanitized_subprocess_env()` scrubbing, `safe_git_run()`, `require_approval()` gates (`PIWD005_APPROVE_MUTATING=1`, `PIWD005_APPROVE_DESTRUCTIVE=1`, `PIWD005_ALLOW_TEST_EXEC=1`), secret redaction, and `~/.local/share/piwd005-ai/audit.jsonl`.
- **`providers.py` & `ask.py`**: Provider orchestrator (`anthropic`, `openai`, `gemini`, `ollama`, `openrouter`) backed by [`models.json`](src/piwd005_core/models.json) with catalog staleness checks, persistent SQLite telemetry, fail-fast on 4xx, retry backoff, and `super_ask` wrapped with `<untrusted_memory_data>` boundaries.
- **`memory.py`**: Project-scoped SQLite (`FTS5` + cached semantic similarity) store tracking `provenance`, `evidence_type`, `confidence`, `lifecycle` (`memory_supersede`, `memory_record_fix`), strict project-matched execution attestation, and approval-gated `global` preferences & deletes.
- **`sast.py`, `verifier.py`, & `router.py`**: Polyglot AST/taint SAST, offline Semgrep rules (`--metrics=off`), Gitleaks/Bandit integration, native dependency auditors (`pip-audit`, `npm audit`, `cargo audit`, `govulncheck`, `composer audit`, `bundle-audit`), approval-gated bwrap/scrubbed test runner, and pack-scoped progressive routing (top 3 skills max by default).

### 2. Compact Directives & 16 Pluggable Packs
- **`AGENTS.md` (~10.3 KB) & `GEMINI.md` (~7.5 KB)**: Compact core directives (`<= 22 KB` enforced by tests) instructing session-start `memory_project_brief` loading (treated as untrusted data) and manual git commits/pushes, with Odoo rules scoped strictly to Odoo repos (`__manifest__.py` / `odoo-bin`).
- **16 Pluggable Language, Domain & Platform Packs (`packs/`)**: Validated via `piwd pack validate`, auto-activated from repo signals (or overridden in `.piwd/config.json`), and scaffoldable via `piwd pack new <id>`.

### 3. Modular CLI (`piwd` / `super-dev`) & Core MCP Server
21 MCP tools and unified CLI subcommands (`bin/piwd` + backward-compatible `bin/super-dev`):
```bash
piwd init /path/to/repo [--write]                 # Detect active packs & optionally persist .piwd/config.json
piwd doctor                                       # Check Python, packs, Tree-sitter, LSP, scanners & runtimes
piwd explain /path/to/repo --query "..."          # Inspect active packs, adapters, AST symbols, endpoints & top 3 skills
piwd verify /path/to/repo [--deps] [--run-tests --yes] # SAST + linters + offline Semgrep/Gitleaks/Bandit + dep audit + gated tests
piwd pack list | validate | new <id>              # Manage & validate pluggable language/domain/platform packs
piwd route "add Go outbox service" /path/to/repo  # Progressive <=3 skill routing, MCP tools & model tier
piwd ask "how is auth wired?" /path/to/repo       # Project-scoped memory + AST-grounded Q&A
piwd sec /path/to/repo                            # Polyglot AST, taint & pattern SAST scan
piwd git-audit /path/to/repo                      # Pre-review diff & secret scan
piwd diff-risk /path/to/repo                      # Blast-radius risk scoring
piwd ops /path/to/repo                            # Dockerfile (non-root USER), Compose, .env hygiene check
PIWD005_DB_DSN="postgresql://..." piwd db-check   # Read-only PostgreSQL/SQLite FK & lock audit
super-dev web-audit http://localhost:3000 --out Web_QA.docx
super-dev slo-probe http://localhost:8000/health --requests 20 --p95-budget 200
super-dev blueprint OrderService --type fullstack --stack "FastAPI + React + PostgreSQL" --target .
```

### 4. Personal Engineering Memory MCP Server (`plugins/memory-dev/`)
8 SQLite FTS5 + semantic tools (`memory_save`, `memory_promote_verified`, `memory_supersede`, `memory_record_fix`, `memory_search`, `memory_list`, `memory_delete`, `memory_project_brief`) with secret redaction, collision-safe project scopes, source provenance, approval gates, and verification gates.

### 5. Optional Odoo ERP Platform Pack (`packs/platform-odoo/`, `bin/odoo-dev`, `plugins/odoo-dev/`)
16 MCP tools (`static_tools.py`, `runtime_tools.py`, `generators.py`) with env-var-only auth (`ODOO_UAT_USER`, `ODOO_UAT_PASSWORD`, `ODOO_DB_USER`, `ODOO_DB_PASSWORD`) and CLI utilities for Odoo 18/19/20, loaded only when Odoo markers are present or explicitly installed.

### 6. Security, Schemas, Benchmarks & Verification
- **Security Boundaries**: Read [`docs/SECURITY_NOTES.md`](docs/SECURITY_NOTES.md).
- **45 Live-Verified MCP Schemas (`mcp-schemas/`)**: Enforced via `python3 scripts/build_mcp_schemas.py --check`.
- **Tests, Multi-Language Benchmark, Golden Evals & Security Mutation Probe**:
  ```bash
  python3 -m unittest discover -s tests -v
  python3 scripts/run_benchmark.py --strict
  python3 scripts/run_evals.py --strict
  python3 scripts/rules_ablation_eval.py --strict
  python3 scripts/mutation_check.py
  python3 scripts/build_mcp_schemas.py --check
  python3 scripts/sync_docs.py --check
  ruff check --select E9,F .
  ```

---

## 🔄 Multi-Workstation Sync

```bash
cd ~/piwd005-Ai
git pull origin main
./install.sh --dry-run
./install.sh --with-rules --with-mcp-clients
piwd doctor
```

**Scope & Limitations**: `piwd005-Ai` provides deterministic verification, pack-based adapters, AST project intelligence, memory provenance, and provider routing; it orchestrates external AI clients rather than embedding LLM weights, and leverages optional host tools (`tree-sitter`, `ruff`, `semgrep`, `gitleaks`, `bandit`, `pip-audit`, `govulncheck`, `cargo-audit`, `bwrap`) when installed.

---

## 📄 License
Licensed under the [MIT License](LICENSE). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for third-party MIT notices.
