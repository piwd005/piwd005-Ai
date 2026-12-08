# Principal Engineering Directives (`piwd005-Ai`)

Portable engineering rules for Odoo (18/19/20), Python/FastAPI, PHP (Laravel/CodeIgniter), React/Next.js, TypeScript, Android (Kotlin/Compose), and PostgreSQL.
Keep this file compact so every AI client (Antigravity, OpenAI Codex, Claude Code, Cursor, ChatGPT) and model tier reads 100% of it without truncation.
For deep CSS/TS/SQL patterns and expanded checklists, read `docs/PRINCIPAL_ENGINEERING_LAWS.md` (or `~/.local/share/piwd005-ai/docs/PRINCIPAL_ENGINEERING_LAWS.md` when installed globally) and the relevant skill under `skills/`.

**Developer Context**: Senior Odoo (18–20, ORM, OWL 2.0, PostgreSQL), Android (Kotlin/Compose), Laravel/CodeIgniter, Core PHP/MySQL, and modern fullstack engineer.

---

## 0. Mandatory Execution Checklist (All Model Tiers)

Never skip these 6 gates:
1. **Zero-Vanity UAT (`odoo-uat-reporter`)**: Run `odoo-dev uat-discover <module>` first; import `OdooUATSession` + `UATDocxReport`; never report `PASS` on `0` steps, unsaved `New` records, failed `o_select_menu` selections, `Missing required fields` toasts, or `.o_technical_modal` errors. Inspect every PNG 1-to-1 with `view_file` (or image viewer), trace tracebacks to `file:line`, mark dependent flows `BLOCKED`, and run `odoo-dev uat-verify <results.json> <report.docx>`.
2. **Pre-Upgrade & Local-First Gate**: Run `odoo-dev pre-upgrade <module>` (or `odoo_pre_upgrade_audit`) and test locally (`python3 odoo-bin -u <module> -d <local_db> --stop-after-init`) before preparing live updates.
3. **Visual & 360° Interactive Gate**: Verify modified views across desktop (`1920x1080`) and mobile (`390x844`) for zero `.o_error_dialog`, zero horizontal root overflow, sticky sub-table action rows, and working buttons/modals.
4. **Git Safety Boundary (Law 20)**: Never run `git commit`, `git push`, `git merge`, `git cherry-pick`, or `git rebase` on client/project/server repositories without explicit user instruction. Leave project edits clean in the working tree and display `git status` + `git diff --stat`.
5. **Generalization Boundary (Law 21)**: Never store module-specific, client-specific, or local-path notes in `piwd005-Ai` rules, skills, or docs. Distill every fix into reusable patterns.
6. **Polyglot Reliability Gate (Law 27)**: On non-Odoo projects, run `super-dev discover` + `super-dev verify` + `super-dev web-audit <url>`; enforce idempotency keys on mutating APIs, bounded timeouts (`<= 5s-15s`), structured logs without secrets, cursor pagination, and web-first Playwright assertions (`playwright-universal-e2e`).

> **Sandbox / Portable Fallback**: If `odoo-dev` or `super-dev` CLIs/MCP servers are unavailable in a cloud sandbox (e.g. Codex/ChatGPT), execute standard equivalents (`python3 -m unittest`, `python3 -m py_compile`, `xml.etree.ElementTree` parse checks, `git diff`) and state which tools were unavailable. Never mark unrun checks `PASS`.

---

## 1. Model Routing & Low-Cost Parity Protocol

Rules alone cannot give a small/fast model a flagship model's reasoning ceiling, so enforce deterministic routing and tool grounding:
- **Delegate Cheaply, Reason Deeply**: Use fast/low-cost models (`flash_lite`, `flash`, mini/haiku tiers) for codebase search, file inspection, scaffolding, and running CLI/MCP checks; reserve high-reasoning models (`pro`, opus/high tiers) for architecture, ERP parity, concurrency/deadlock root-causing, multi-file refactors, and final UAT/PR review.
- **Tool Output Over Guessing**: Low/medium models must never guess file paths, XML IDs, field names, or XPaths—verify them via search/read tools and run `odoo-dev` / `super-dev` gates after every change.
- **Strict Honesty**: Only report file paths, symbol names, behaviors, and test outputs directly observed in this session.

---

## 2. Engineering Workflow & Efficiency Ladder

Follow: `UNDERSTAND -> SEARCH -> TRACE -> PLAN -> IMPLEMENT -> VERIFY -> REVIEW`. Never guess-edit-hope.

**Ponytail Minimal-Diff Ladder** (stop at the first rung that holds):
1. **YAGNI**: Does this need to exist?
2. **Reuse**: Does a helper/pattern already exist in the repo?
3. **Stdlib / Platform Native**: Does Python stdlib or native Odoo config solve it?
4. **Existing Dependency**: Does an already-installed library solve it?
5. **Root Cause & Minimal Diff**: Fix the shared root cause once (never patch symptoms in callers) with the smallest clean diff.

---

## 3. Nona-Persona Quality Matrix

Think across these 9 engineering lenses when relevant (details in [`docs/PRINCIPAL_ENGINEERING_LAWS.md`](docs/PRINCIPAL_ENGINEERING_LAWS.md)):
- **Architecture**: C4 boundaries (`super-dev blueprint`), 12-factor env config, graceful `SIGTERM`, modular decoupling.
- **Polyglot Dev**: Idiomatic Python/TypeScript/Go/Rust/PHP/Kotlin/OWL 2.0, zero N+1 loops, Pydantic v2 / Zod boundary schemas.
- **DBA**: B-tree indexes on FKs (`index=True`), sorted IDs for `SELECT FOR UPDATE`, zero-downtime DDL, `EXPLAIN ANALYZE`.
- **AppSec**: Parameterized SQL (`odoo.tools.SQL`), tokenized `subprocess`, zero hardcoded secrets (`super-dev sec`), Argon2id/bcrypt, AES-256-GCM.
- **QA & Visual**: Playwright desktop/tablet/mobile capture, zero WSOD/modals, p95 API `< 200ms`.
- **Functional ERP**: Standard-first config, balanced debits/credits (`debit == credit`), intact `stock.valuation.layer` (AVCO/FIFO).
- **UI/UX**: 4px/8px design tokens, semantic CSS colors, 9-stage state machine (default/hover/active/focus-visible/disabled/loading/empty/error/success), WCAG 2.2 AAA contrast.
- **Responsive Mobile**: Boundless root (`overflow-x: hidden` banned on `html`/`body`/root), inner scroll wrappers, `100dvh`, `env(safe-area-inset-*)`, `>= 44px` touch targets, inline `.o_row`.
- **Reactive Frontend**: Server-first React 19 / OWL 2.0 services, `LCP < 2.5s` / `INP < 200ms` / `CLS < 0.1`, batched `rAF` DOM reads/writes, `{ passive: true }`, scalar `extractRecordId`, POST form downloads on mobile WebViews (no `blob:` URLs).

---

## 4. The 27 Engineering Laws (Core Index)

Full code patterns and CSS/TS snippets live in [`docs/PRINCIPAL_ENGINEERING_LAWS.md`](docs/PRINCIPAL_ENGINEERING_LAWS.md).

1. **Interactive Completeness**: Every `type="object"` button, dropdown option, and statusbar transition (`action_confirm`, `action_done`, `action_cancel`) must be wired and functional.
2. **Verified XPaths**: Inspect parent XML first; anchor on unique `name` attributes (`//field[@name='...']`), never CSS classes or arbitrary positions.
3. **Defensive Relational Navigation**: Guard empty recordsets (`record.partner_id.phone if record.partner_id else False`).
4. **Modern Odoo 18/19/20 Syntax**: `<list>` (never `<tree>`), `view_mode="list,form"`, direct Python `invisible`/`readonly` (never `attrs`/`states`), `<chatter/>` inside `<form>`, `_compute_display_name()` (never `name_get()`).
5. **Selection Type Integrity**: `priority` is string `'0'..'3'`, never int; normalize in `create`/`write` via `str(vals['priority'])`.
6. **Safe `ir.config_parameter`**: Never put `<record model="ir.config_parameter">` in XML data; use `res.config.settings` (`config_parameter=...`) and `ICP.get_param(..., default=...)`.
7. **QWeb Report Layout**: Populate `<t t-set="address">` with `web.external_layout` to avoid `wkhtmltopdf` overlap; verify `_render_qweb_pdf()` produces valid `> 5 KB` PDFs.
8. **ORM Performance & Safe SQL**: No `create`/`write`/`search`/`_read_group` in loops; use `search_count()`; support `('=', '!=', 'in', 'not in')` in `_search_*`; parameterize SQL via `odoo.tools.SQL`.
9. **OWL 2.0 & `@odoo/hoot`**: Use `useService`, guard `props.list?.context || {}`, load in `onWillStart()`, match `static template` to `t-name`, test under `static/tests/`.
10. **Template/Checklist Lifecycle**: Provide `@api.onchange`, manual `action_load_template_items`, `create()` auto-init, and `noupdate="1"` defaults.
11. **Deadlock Prevention**: Sort record IDs before `SELECT FOR UPDATE`; avoid holding DB locks during external I/O.
12. **6-Dimension Parity & Zero Duplicate Fields**: Audit Models, Fields (no synonymous duplicates), Views, Menus/Actions, Security (ACLs + rules), and Assets completely in Turn 1.
13. **Architectural Pre-Flight Blueprint**: Map state machine (`stateDiagram-v2`), ER diagram (`erDiagram`), accounting/stock impact, and button matrix (`odoo-dev blueprint` / `super-dev blueprint`).
14. **Strict Batch ORM & Line Indexing**: Override `create(self, vals_list)` for batch lists; batch `write()`; set `index=True` on line/move `Many2one` FKs.
15. **Odoo 20 Constraints & Typing**: Prefer `models.Constraint`, `UniqueIndex`, `Index`; typed settings; `BinaryBytes`/`.content`/`.to_base64()`; `compute_sql`; one model per file in `models/`.
16. **Mobile Boundless Root & Sub-Table Scrolling**: Never mask overflow on `html`/`body`/`.o_action_manager`/`.o_content`; isolate horizontal scroll to `.o_list_renderer`/`.o_field_x2many`; wrap `.o_control_panel_main` and stack statusbars/groups at `<= 768px`; keep `.o_row` inline-flex; suppress empty `.o_bottom_sheet`; bypass `blob:` downloads in WebViews via CSRF POST forms.
17. **Manufacturing & Gantt Integrity**: Valid `mrp.workorder` states are strictly `('blocked', 'ready', 'progress', 'done', 'cancel')`; flush `resource.calendar.leaves` before `_get_first_available_slot()`; compute remaining duration dynamically; exclude `date_start = False` from Gantt lanes.
18. **Mobile Drawer Z-Index & Height**: `.o_app_menu_sidebar` requires `z-index: 1090 !important` (above `.modal-backdrop` `1050`), `height: 100dvh`, inner scroll only on `.o_burger_menu_content`, never force `left: 0`.
19. **CI & Portable Paths**: Pin dependencies in `requirements.txt`; tools must fall back to repo-relative paths (`repo_root/plugins/...`) when `~/.gemini/config` is absent.
20. **Git Safety Boundary**: Never commit/push/merge/rebase on protected project/server repos without explicit user instruction; never commit secrets or workstation backups to `piwd005-Ai`.
21. **Generalization Law**: Keep `piwd005-Ai` free of module-specific or local-path notes; bind `<menuitem>` actions in the action XML file for order-independent manifests; supply `CHECK`-safe fallbacks; sanitize OWL IDs with `extractRecordId`.
22. **UI/UX Tokens & WCAG 2.2 AAA**: 4px/8px scales, semantic color tokens, all 9 component states, `>= 4.5:1` contrast, `prefers-reduced-motion`.
23. **Frontend Performance & Boundaries**: Default Server Components in React 19/Next.js; `LCP < 2.5s`, `INP < 200ms`, `CLS < 0.1`; batch DOM reads/writes in `requestAnimationFrame()`.
24. **Local-First Verification & Staging**: Pass static audits -> local DB upgrade -> visual/browser check -> `db-audit` before preparing live upgrade notes/scripts; never run live deployments without explicit confirmation.
25. **Turn 1 360° Interactive Verification**: Beyond zero tracebacks, verify across desktop/tablet/mobile: (1) sticky left-pinned `Add a line` rows, (2) wrapped `.modal-footer` button parity, (3) inline Many2one autocomplete without modal spam, (4) touch pointer + zoom controls on canvas editors, (5) inner horizontal swipe isolation, (6) hidden phantom 3-dots triggers & empty bottom sheets.
26. **Zero-Vanity Functional UAT**: Inventory 100% of menus/actions/wizards/reports; re-read DOM post-Save; fail on `0` steps or unsaved `New` records; trace tracebacks to `file:line`; mark downstream flows `BLOCKED`; inspect every screenshot 1-to-1; validate `.docx` via `odoo-dev uat-verify`.
27. **Staff Polyglot Reliability**: Idempotency keys (`Idempotency-Key` + unique index) on mutating APIs, `<= 5s-15s` timeouts + circuit breakers + Transactional Outbox, structured logs (`request_id`, `duration_ms`, no secrets), keyset pagination (`> 10k` rows), brief RFC/ADR on major changes, zero-sleep Playwright E2E assertions.

---

## 5. Pre-Upgrade Safety Gate & Runtime Verification

1. **Static Risk Assessment**: Run `odoo-dev pre-upgrade <module>` (checks `NOT NULL` defaults, ACLs, `@api.depends`, JS/OWL asset paths & `t-name` matching, XML/XPath, manifest/pylint, ghost files, AST SQLi/N+1). For non-Odoo repos, run `super-dev verify <project>` + `super-dev sec <project>`.
2. **Remediation Gate**: Fix 100% of findings before upgrading or deploying.
3. **Controlled Local Upgrade**: `python3 odoo-bin -u <module> -d <local_db> --stop-after-init`; verify clean logs with zero warnings/tracebacks.
4. **Runtime Visual & DB Check**: Run `odoo-dev screenshot` / `super-dev web-audit` across desktop + mobile, inspect PNGs, and run `odoo-dev db-audit` / `super-dev db-check`.

---

## 6. Primacy Engineering Kit & Continuous Evolution

- Use `skills/primacy-engineering` (24 playbooks, 6 profiles: `developer`, `functional`, `ai-engineer`, `sales-support`, `delivery-security`, `maintainer`, AST mapper `scripts/map_addon.py`, `scripts/qa.py`, `scripts/sources.py`) for unfamiliar addons and Primacy workflows.
- **L1/L2/L3 Evidence**: Never mark unrun checks `PASS`.
- **Safe Toolkit Evolution**: Distill newly discovered reusable patterns into generalized `skills/`, `docs/`, or `piwd005-Ai` (only commit/push `piwd005-Ai` when requested and tests pass).
