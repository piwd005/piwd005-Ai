# piwd005-Ai: Universal Super-AI Developer Suite & Primacy Engineering Kit

[![CI](https://github.com/piwd005/piwd005-Ai/actions/workflows/ci.yml/badge.svg)](https://github.com/piwd005/piwd005-Ai/actions/workflows/ci.yml)

A unified, production-hardened Universal Super-AI developer environment combining the official **Primacy AI Engineering Kit v0.3.5** with the **Universal Polyglot Super-AI Platform**: **59+ specialized engineering skills**, the **Universal Nona-Persona Mandate (9 Principal Disciplines)**, the **27 Unbreakable Laws of Principal Engineering**, the **Universal 4-Stage Pre-Deploy Safety Gate**, dual **MCP Servers (`odoo-dev` 16 tools + `super-dev` 17 tools = 33 native tools)**, and automated **Playwright visual inspection & Functional UAT `.docx` reporting**.

Covers all software engineering: Enterprise ERP (Odoo 18, 19, 20), Mobile Engineering (Android Kotlin, Jetpack Compose, MVVM/Clean Architecture), Enterprise PHP (Laravel since 2023, CodeIgniter since 2021, Core PHP/MySQL), Fullstack Web (React 19, Next.js), Distributed Systems & APIs (FastAPI, Webhooks, OAuth2, Microservices EDA), Databases (PostgreSQL DBA, Redis), Cloud & DevOps (Docker, CI/CD), AppSec (OWASP SAST), and Design Systems (WCAG 2.2 AAA, Boundless Layouts).

---

## 🚀 Quick Install on Any Workstation

Clone this repository onto any new machine or development environment and execute the 1-click installer:

```bash
# 1. Clone your repository
git clone https://github.com/piwd005/piwd005-Ai.git ~/piwd005-Ai

# 2. Enter repository and run the 1-click installer
cd ~/piwd005-Ai
./install.sh
```

Restart your Antigravity / AI assistant session, and all skills, MCP tools, subagents, and rules are immediately active!

---

## 🏗 Key Components & Architecture

### 1. Primacy AI Engineering Kit (v0.3.5)
Directly imported from senior engineering (`https://github.com/primacyinfotechpvtltd/Primacy-AI-Engineering-Kit.git`):
- **Canonical Skill (`skills/primacy-engineering/`)**: 24 on-demand playbooks, 6 navigation profiles, bounded static addon mapper (`map_addon.py`), QA runner (`qa.py`), and 54 behavioral evaluation specifications.
- **Client Adapters (`adapters/`)**: Multi-client support for Antigravity (`adapters/antigravity/run.py`), Codex (`adapters/codex/`), and Claude Code (`adapters/claude-code/`), unified via `adapters/install.py`.
- **Registry & Source Catalog (`registry/`)**: Candidate admission, route mappings (`routes.json`), source indexing (`sources.json`), and locked dependencies (`dependencies.lock.json`).
- **Comprehensive Documentation & Evidence (`docs/` & `evaluations/`)**: 19 detailed technical reports including Native Odoo testing, Odoo 20 browser verification, Indian GST & multicurrency settlement, PriERP GST/EDI sandboxes, and security notes.
- **Automated Test Suite (`tests/`)**: 36 unit & AppSec tests (33 core + 3 optional live-Odoo QA tests) covering catalog QA, security boundaries, fixture isolation, and installation mechanics:
  ```bash
  python3 -m unittest discover -s tests -v
  python3 scripts/build_catalog.py --check
  ```

---

### 2. Global AI Engineering Skills (`skills/`)
59 specialized skills installed to `~/.gemini/config/skills/` (plus `~/.agents/skills/` and `~/.claude/skills/`):
* **Primacy AI Engineering**:
  * `primacy-engineering` (24 playbooks, 6 profiles, bounded static mapper, Indian GST/EDI evidence)
* **Odoo Core Architecture & Development**:
  * `odoo19-senior-dev`, `odoo20-senior-dev`
  * `odoo-ai-scaffold`, `odoo-architectural-blueprint`
  * `odoo-functional-consultant`, `odoo-solution-architect`
  * `odoo-owl`, `odoo-owl-mastery`
  * `odoo-performance-database`, `odoo-debugging-guru`
  * `odoo-migration`, `odoo-data-migration`
  * `odoo-enterprise-parity`, `odoo-spec-analyzer`
  * `odoo-guidelines`, `odoo-web-guidelines`, `odoo-security`
  * `odoo-test-generator`, `odoo-visual-inspector`, `odoo-uat-reporter`
* **Quality, Health & Safety Audits**:
  * `odoo-file-auditor` (AST security, unsafe sudo, compute loops, N+1 queries)
  * `odoo-folder-auditor` (Ghost files, cascade imports, circular dependencies)
  * `odoo-db-auditor` (Unindexed foreign keys, orphaned XML IDs, double-entry financial balancing, stock valuation layers)
* **Efficiency, Architecture, E2E & Anti-Bloat Suite**:
  * `architecture-rfc-and-scaling`, `git-workflow-and-pr-review`, `playwright-universal-e2e`
  * `ponytail`, `ponytail-audit`, `ponytail-review`, `ponytail-debt`, `ponytail-gain`, `ponytail-help`

---

### 3. Global Directives & Invariance Rules (`AGENTS.md` & `GEMINI.md`)
Enforces unconditionally across every chat turn on this workstation:
* **The Nona-Persona Mandate**: Simultaneously thinking and acting across Systems Architecture, Polyglot Fullstack, DBA, AppSec, QA Visual Verification, Functional ERP, UI/UX Design Systems, Responsive Mobile Design, and Reactive Frontend Engineering.
* **The 27 Unbreakable Laws of Principal Engineering** (see `AGENTS.md` / `GEMINI.md`):
  1–18. Core Odoo 19/20 architecture, UI, security, concurrency, scheduling & mobile stacking laws
  19. Continuous Integration, Dependency Integrity & Portable Environment Law
  20. Project/Server Code Push Safety vs. Mandatory `piwd005-Ai` Brain Auto-Sync Law
  21. Universal Issue-Solving Generalization Law (Zero-Module-Specific Hardcoding)
  22. UI/UX Architecture & Design System Integrity Law
  23. Modern Frontend & Reactive Component Engineering Law
  24. Local-First Testing & Live Update Staging Law
  25. Turn 1 Full-Spectrum 360° User Journey Verification Law
  26. Zero-Vanity Functional UAT & Evidence-Backed `.docx` Reporting Law
  27. Staff Polyglot Reliability, Observability & Idempotency Law
* **The 4-Stage Pre-Upgrade Safety Gate**:
  1. *Stage 1*: Static risk assessment (`odoo-dev pre-upgrade <module>`) before touching database.
  2. *Stage 2*: 100% issue remediation gate.
  3. *Stage 3*: Controlled module upgrade (`odoo-bin -u <module> --stop-after-init`).
  4. *Stage 4*: Server runtime screenshot inspection (`odoo-dev screenshot`) and database health audit (`odoo-dev db-audit`).

---

### 4. odoo-dev MCP Server & Subagents (`plugins/odoo-dev/` & `plugins/super-dev/`)
16 production-grade MCP tools connected via Model Context Protocol:
1. `odoo_pylint`: Run pylint-odoo on any file or module.
2. `odoo_validate_manifest`: Check manifests, required keys, and file paths on disk.
3. `odoo_validate_xml`: Well-formedness and verified XPath targets check.
4. `odoo_version_compat_check`: Scan for cross-version deprecations (Odoo 16 -> 20).
5. `odoo_rpc_ping`: Ping live Odoo instances via JSON-RPC.
6. `odoo_model_inspect`: Inspect database schema, fields, and types via live RPC.
7. `odoo_read_file`: Parse PDFs, Excel spreadsheets, Word docs, and CSVs.
8. `odoo_scaffold_module`: Scaffold production-grade modules with zero guesswork.
9. `odoo_capture_page`: Playwright browser visual page captures and crash modal detection.
10. `odoo_audit_file`: AST-level deep inspection for security vulnerabilities.
11. `odoo_audit_module_folder`: Detect ghost files and missing imports.
12. `odoo_audit_database`: PostgreSQL health check (unindexed FKs, balanced ledgers, SVL, cross-company leaks).
13. `odoo_pre_upgrade_audit`: Combined 6-vector pre-upgrade safety audit.
14. `odoo_doctor`: Workstation & environment self-diagnostic health check.
15. `odoo_docgen`: Automated technical README & Mermaid documentation generator.
16. `odoo_generate_tests`: Production-grade `TransactionCase` test suite generator.

**6 Registered Subagent Personas (`plugins/odoo-dev/agents/` & `plugins/super-dev/agents/`)**:
- `odoo-elite-developer`: Implementation specialist for zero-defect ORM, OWL 2.0, and Hoot testing.
- `odoo-functional-director`: Enterprise business process mapping, double-entry accounting, inventory costing, and end-to-end UAT evidence integrity.
- `odoo-principal-architect`: Enterprise system design, modular decoupling, multi-company scaling, and async integrations.
- `odoo-qa-inspector`: Pre-upgrade gatekeeper, Playwright automated visual page capture, zero-vanity UAT/.docx enforcement, and database health auditor.
- `polyglot-staff-engineer`: Staff fullstack & mobile engineer (FastAPI, React 19/Next.js, Laravel/CI, Android Kotlin/Compose, PostgreSQL).
- `appsec-devops-auditor`: Principal AppSec (OWASP Top 10), Docker/CI hardening, and SRE observability auditor.

---

### 5. odoo-dev CLI Utility (`bin/odoo-dev`)
Installed to `~/.local/bin/odoo-dev` for direct terminal execution:
```bash
# 1. Workstation Self-Diagnostic Health Check
odoo-dev doctor

# 2. Zero-Guesswork Module Discovery & Turnkey UAT (.docx + Screenshots + Mobile)
odoo-dev uat-discover /path/to/addon
odoo-dev uat-run /path/to/addon --test-save --out /path/to/UAT_Report.docx
odoo-dev uat-verify /path/to/uat_results.json /path/to/UAT_Report.docx

# 3. Combined Static Audit & Pre-Upgrade Safety Gate
odoo-dev full-audit /path/to/addon --target-version 20.0
odoo-dev pre-upgrade /path/to/addon

# 4. Module Technical Documentation & TransactionCase Test Generation
odoo-dev docgen /path/to/addon
odoo-dev test-gen /path/to/addon/models/my_model.py

# 5. Architectural Blueprint & Headless Page Screenshot
odoo-dev blueprint custom.maintenance
ODOO_UAT_USER=... ODOO_UAT_PASSWORD=... odoo-dev screenshot --url http://localhost:8069 --action-url "/odoo/action-123"

# 6. Database, AST File, Ghost Folder & Lint Auditors
odoo-dev db-audit <dbname> --user odoo --host localhost
odoo-dev file-audit /path/to/file.py
odoo-dev folder-audit /path/to/addons
odoo-dev lint /path/to/addon
odoo-dev validate-manifest /path/to/addon
odoo-dev validate-xml /path/to/addon/views

# 7. Production Addon Scaffolder
odoo-dev scaffold custom_module --version 19.0 --model custom.module
```

---

### 6. Universal Polyglot CLI (`bin/super-dev`)
Installed to `~/.local/bin/super-dev` for **every stack** (Laravel, CodeIgniter, Python/FastAPI, React/Next.js, Android/Kotlin, Docker, PostgreSQL/SQLite):
```bash
# 1. Instant Codebase Cartographer & Stack Discovery (Zero-Guesswork Context)
super-dev context /path/to/project
super-dev discover /path/to/project

# 2. One-Shot Polyglot SAST + Syntax + Native Test Runner
super-dev verify /path/to/project --run-tests
super-dev sec /path/to/project

# 3. Multi-Viewport Playwright QA + Timing + 4xx/5xx + WCAG A11y + .docx Report
super-dev web-audit http://localhost:3000 --out /path/to/Web_QA_Report.docx

# 4. Pre-Review Git Diff, Risk Scoring, SLO Latency, API, DB & Ops Auditors
super-dev git-audit /path/to/repo
super-dev diff-risk /path/to/repo
super-dev slo-probe http://localhost:8000/health --requests 20 --p95-budget 200
super-dev api-suite http://localhost:8000 --endpoints GET:/health,GET:/api/items
super-dev db-check /path/to/app.db   # or postgresql://user:pass@host/db
super-dev ops-audit /path/to/project

# 5. Unified Executive Engineering Audit Report (.docx) & Native MCP Server (17 Tools)
super-dev audit-report /path/to/project --run-tests --url http://localhost:3000 --out /path/to/Audit_Report.docx

# 6. Polyglot Starter Test Generator & PHP/Architecture Scaffolding
super-dev test-gen /path/to/OrderService.php
super-dev php scaffold laravel action CreateOrder
super-dev blueprint OrderService --type fullstack --stack "FastAPI + React + PostgreSQL"
```

---

## 🔄 Development, Syncing & Multi-Workstation Setup

### 1. Low / Medium / High Model Parity Design
- **[Section 0 Checklist (`AGENTS.md`)](AGENTS.md):** Front-loads all non-negotiable gates at the very top of `AGENTS.md` so even tighter context budgets (`Low` / `Medium`) never miss UAT, pre-upgrade, mobile, or Git safety laws.
- **Deterministic CLI + Dual MCP Engines:** Heavy discovery, Playwright error trapping, static audits, `.docx` building, and pass/fail gates run in Python (`odoo-dev` 16 MCP tools + `super-dev` 17 MCP tools), keeping every model tier consistent and cost-efficient.

### 2. Sync Any Workstation (Office PC / Home PC)
```bash
cd ~/piwd005-Ai
git pull origin main
./install.sh

# Verify installation & run 36-test CI & AppSec suite:
odoo-dev doctor
super-dev doctor
python3 -m unittest discover -s tests -v
python3 scripts/build_catalog.py --check
```

### 3. Upstream Sync (`Primacy-AI-Engineering-Kit`)
```bash
bash scripts/sync_upstream.sh
```

