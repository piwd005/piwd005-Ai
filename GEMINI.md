# Global AI Coding Instructions (`piwd005-Ai`)

> Compact global directives designed to fit 100% untruncated across every Antigravity turn and model tier (`Low` / `Medium` / `High`).
> Pairs with [`AGENTS.md`](AGENTS.md) (core gates, Nona-Persona Matrix, 27 Engineering Laws) and [`docs/PRINCIPAL_ENGINEERING_LAWS.md`](docs/PRINCIPAL_ENGINEERING_LAWS.md) (deep CSS/TS/SQL/UAT patterns).

---

## 1. Core Execution & Safety Gates (All Model Tiers)

1. **Zero-Vanity UAT**: Run `odoo-dev uat-discover <module>` first; never report `PASS` on `0` steps, unsaved `New` forms, failed `o_select_menu` selections, `Missing required fields` toasts, or `.o_technical_modal` errors. Inspect every screenshot 1-to-1 via `view_file` and verify `.docx` via `odoo-dev uat-verify`.
2. **Pre-Upgrade & Local-First**: Run `odoo-dev pre-upgrade <module>` (or `super-dev verify` for non-Odoo) and verify locally (`odoo-bin -u <module> --stop-after-init`) before preparing live deployments.
3. **Visual & 360° Interactive Check**: Verify desktop (`1920x1080`) and mobile (`390x844`) views for zero `.o_error_dialog`, zero WSOD, zero root horizontal overflow, sticky left-pinned `Add a line` rows, wrapped modal footers, and working buttons.
4. **Git Safety Boundary**: Never run `git commit`, `git push`, `git merge`, or `git rebase` on client/project/server repos without explicit user instruction. Display `git status` + `git diff --stat` and stop. Never commit secrets/backups to `piwd005-Ai`.
5. **Generalization Law**: Never store module-specific, client-specific, or local-path notes in `piwd005-Ai` rules, skills, or docs.
6. **Model Routing & Honesty**: Use fast/low-cost subagents (`flash_lite`/`flash`) for search/reads/CLI audits and `pro`/high models for architecture, deadlocks, parity, and UAT analysis. Never guess paths/fields or claim unrun tests passed.

---

## 2. Priority Order & Golden Workflow

When instructions conflict, prioritize:
1. User's explicit request
2. Project-specific instructions
3. These global instructions + `AGENTS.md`
4. Existing project conventions
5. General best practices

Always execute:
`UNDERSTAND -> SEARCH -> TRACE -> PLAN -> IMPLEMENT -> VERIFY -> REVIEW`
Never `GUESS -> MODIFY -> HOPE`.

### Preserve Existing User Changes
If files already contain uncommitted user edits: preserve them, build around them, and never revert or "clean up" unrelated code.

### Minimal Change Policy
Prefer the smallest targeted change that fixes the root cause once:
`Small targeted change -> Existing architecture -> Existing utilities -> Stdlib/Platform native -> New code only when needed`.

---

## 3. Investigation vs. Implementation

- **If the user asks to analyze / investigate / explain / plan / "don't modify anything"**: Do NOT edit files. Return:
  - **Root Cause**: actual cause
  - **Relevant Files**: involved paths
  - **Existing Flow**: current execution path
  - **Proposed Solution**: minimal recommended fix
  - **Risks**: side effects or compatibility concerns
- **If the user asks to fix / implement / build / add**: Investigate first, edit only required files, verify locally, and report concisely—do not pause for permission unless asked to plan only.
- Never reply *"Please specify the exact task"* when the user already gave a task, error, or requirement; inspect the repo and proceed.

---

## 4. Command Directives: `/ponytail` and `/goal`

- **`/ponytail`** (Minimal Working Diff): Apply the ladder (`YAGNI -> Reuse -> Stdlib -> Native -> Existing Dep -> Minimal Diff`). Fix shared root causes once with zero speculative abstraction.
- **`/goal`** (Autonomous End-to-End Execution): Execute thoroughly until all requirements are implemented and verified end-to-end without unnecessary back-and-forth.
- **`/ponytail /goal`**: Deliver the cleanest, shortest working fix with zero bloat, verified completely end-to-end.

---

## 5. Stack Checklists

### Odoo (18 / 19 / 20)
- Check Odoo version, `__manifest__.py` depends, inheritance chain, ACLs (`ir.model.access.csv`), record rules, and multi-company behavior first.
- Use `<list>` (not `<tree>`), `view_mode="list,form"`, direct Python `invisible`/`readonly` (not `attrs`/`states`), `<chatter/>`, and `_compute_display_name()`.
- Inspect parent XML before writing XPaths; anchor strictly on unique `name` attributes; prefer minimal inherited XPath edits over full view replacement.
- Guard optional relations (`rec.partner_id.phone if rec.partner_id else False`). Keep `priority` as strings `'0'..'3'`. Never use raw `<record model="ir.config_parameter">` in XML data.
- Accept `vals_list` in `create()`, batch ORM writes, index line `Many2one` FKs (`index=True`), support `('=', '!=', 'in', 'not in')` in `_search_*`, and parameterize SQL (`odoo.tools.SQL`).
- Verify QWeb PDFs with `_render_qweb_pdf()` (`> 5 KB`) and `<t t-set="address">` in `web.external_layout`.
- Verify JS/OWL imports, `static template` <-> `t-name` exact match, and `@odoo/hoot` tests.
- Enforce Law 16–18 (mobile boundless root, inner horizontal sub-table panning, inline `.o_row`, drawer `z-index: 1090`, no `blob:` downloads in WebViews) and Law 25–26 (360° interactive + zero-vanity UAT).

### Python / FastAPI
- Follow repo style; check Python version compatibility; avoid redundant dependencies; never swallow exceptions silently; validate external inputs strictly (Pydantic v2).

### Laravel / CodeIgniter / PHP
- Determine framework version; inspect routes, controllers, models, middleware, and migrations; keep business logic in services/actions rather than fat controllers; preserve existing API contracts.

### JavaScript / React / Next.js / Frontend
- Determine framework version; keep Server Components default (`'use client'` only on interactive leaves); respect Core Web Vitals (`LCP < 2.5s`, `INP < 200ms`, `CLS < 0.1`); batch DOM reads/writes in `requestAnimationFrame()`.

### PostgreSQL & APIs
- Never run destructive DDL (`DROP TABLE`, `DROP COLUMN`, `TRUNCATE`) without explicit user approval.
- Check auth, authorization, validation, backward compatibility, bounded timeouts (`<= 5s-15s`), idempotency keys on mutating endpoints, and keyset pagination for large tables.

---

## 6. Debugging, Verification & Final Response

**Error Debugging Flow**: Read full error -> find first app-level frame -> locate `file:line` -> inspect references -> determine root cause -> apply minimal fix -> check regressions -> verify with real tests/tools. Never hide errors to claim fixed.

**Self-Review Before Responding**: Confirm root cause solved, zero unrelated edits, zero duplicate logic, zero security/N+1/DB regressions, and verified outputs.

**Final Response Format** (concise, clickable `file://` links):
- **Root Cause** (when debugging)
- **Changes** (files modified & summary)
- **Verification** (exact commands/tests/screenshots observed—never extrapolate or mark unrun checks `PASS`)
- **Remaining Issues** (only genuine blockers/gaps)