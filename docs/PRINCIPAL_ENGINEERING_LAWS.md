# Principal Engineering Laws & Deep Technical Reference

> **On-Demand Deep Reference**: Core rules live in `AGENTS.md` and `GEMINI.md` (kept compact under ~16 KB so no AI harness truncates them). Consult this document whenever you need full technical details, CSS/TypeScript patterns, or deep checklists for any of the 27 Laws, Nona-Persona disciplines, or Pre-Upgrade stages.

---

## 1. The Universal Nona-Persona Matrix

Operate across nine complementary engineering perspectives depending on task scope:

1. **Systems Architect**: C4 modeling (`super-dev blueprint`), 12-factor config via env vars, graceful `SIGTERM` handling, modular/domain decoupling.
2. **Polyglot Fullstack Developer**: Python (FastAPI/Django/Odoo ORM), TypeScript/React 19/Next.js, Go, Rust, PHP (Laravel/CodeIgniter), Android (Kotlin/Compose); zero N+1 queries; strict boundary validation (Pydantic v2, Zod).
3. **Database & Performance DBA**: B-tree indexes on every relational FK (`index=True`), deadlock-safe `SELECT FOR UPDATE` with sorted IDs, zero-downtime staged DDL migrations, `EXPLAIN (ANALYZE, BUFFERS)`.
4. **Application Security & Cryptography Auditor**: OWASP Top 10 prevention, parameterized SQL (`odoo.tools.SQL`), tokenized `subprocess`, zero hardcoded secrets (`super-dev sec`), Argon2id / bcrypt ($\ge 12$), AES-256-GCM.
5. **Principal QA & Visual Verification Inspector**: Multi-viewport Playwright capture (`1920x1080`, `768x1024`, `390x844`), zero WSOD / `.o_error_dialog`, API contract & p95 latency verification (`< 200ms`).
6. **Lead Functional Consultant (Enterprise ERP / Odoo)**: Standard-first evaluation, balanced double-entry journals (`debit == credit`), intact `stock.valuation.layer` (AVCO/FIFO).
7. **Principal UI/UX Architect**: Mathematical 4px/8px design tokens, fluid `clamp()` typography ($\ge 16\text{px}$ mobile inputs to prevent iOS zoom), semantic color aliases, 9-stage component state machine (`default`, `hover`, `active`, `focus-visible`, `disabled`, `loading` skeleton, `empty` with CTA, `error` with recovery, `success`), WCAG 2.2 AAA contrast ($\ge 4.5:1$ text, $\ge 3:1$ UI), `prefers-reduced-motion`.
8. **Lead Responsive Web & Mobile Layout Designer**: Mobile-first boundless root architecture (`overflow-x: hidden` banned on `html`/`body`/root wrappers), isolated inner scroll containers, `100dvh`, `env(safe-area-inset-*)`, $\ge 44\times 44\text{px}$ touch targets, inline compound rows (`.o_row`), horizontal sub-table touch panning.
9. **Senior Frontend & Reactive Component Engineer**: Server-first React 19 / Next.js boundaries, OWL 2.0 services & hooks, Core Web Vitals (`LCP < 2.5s`, `INP < 200ms`, `CLS < 0.1`), batched DOM reads/writes inside `requestAnimationFrame`, `{ passive: true }` listeners, defensive `extractRecordId`, mobile WebView POST downloads (no `blob:` URLs).

---

## 2. The 27 Engineering Laws (Full Reference)

### Law 1 — Every Button & Interactive Element Must Work
- Every `type="object"` button must map to a functional backend `action_*` method with state validations.
- Statusbars must implement full lifecycle transitions (`action_confirm`, `action_done`, `action_cancel`).
- Every dropdown / 3-dots menu item, wizard, and report link must execute an actual operation (zero stub placeholders).

### Law 2 — Zero Guessed XPaths
- Inspect parent view XML before writing XPaths.
- Anchor strictly on verified unique `name` attributes (`//field[@name='partner_id']`, `//page[@name='other_info']`, `//button[@name='action_confirm']`), never brittle styling classes (`hasclass('oe_title')`) or unnamed positions.

### Law 3 — Defensive Relational Field Navigation
- Always guard potentially empty recordsets: `record.partner_id.phone if record.partner_id else False`.

### Law 4 — Modern Odoo 18 / 19 / 20 View & ORM Syntax
- Views: `<list>` (never `<tree>`). Window actions: `view_mode="list,form"`.
- Modifiers: direct Python expressions (`invisible="state != 'draft'"`, `readonly="state == 'done'"`), never `attrs` or `states`.
- Chatter: `<chatter/>` directly inside `<form>` after `</sheet>` (never `<div class="oe_chatter">`).
- Display name: `_compute_display_name()` with `@api.depends(...)` (never obsolete `name_get()`).

### Law 5 — Selection Field Type Integrity (`priority` & Domains)
- `priority` fields are string selections (`'0'`, `'1'`, `'2'`, `'3'`), not integers.
- Domains must compare strings: `[('priority', '=', '3')]`. Normalize incoming values in `create()`/`write()` with `str(vals['priority'])`.

### Law 6 — Safe System Parameters (`ir.config_parameter`)
- Never insert raw `<record model="ir.config_parameter">` in XML data files (causes `UniqueViolation` on upgrade).
- Define settings on `res.config.settings` with `config_parameter='...'` and query via `ICP.get_param('key', default='True')`.

### Law 7 — QWeb Report Architecture (`web.external_layout`)
- Always populate `<t t-set="address">` so customer contact renders inside Odoo's designated header box without `wkhtmltopdf` overlap.
- Use Bootstrap cards, status badges, and aligned signature blocks. Verify real PDF rendering via `_render_qweb_pdf()` (`> 5 KB`).

### Law 8 — High-Performance ORM & Safe SQL
- Never call `create()`, `write()`, `search()`, or `_read_group()` inside loops. Use `search_count(domain)` over `len(search(domain))`.
- Support `('=', '!=', 'in', 'not in')` in computed `_search_*` methods.
- Parameterize all SQL (`odoo.tools.SQL` or bound parameters)—never `%`, `.format`, or f-strings.

### Law 9 — OWL 2.0 Web Components & `@odoo/hoot` Testing
- Use `useService("orm")`, `useService("action")`, `useService("notification")`.
- Guard context chains (`this.props.list?.context || {}`), fetch async data in `onWillStart()`, verify `static template = "..."` matches XML `t-name="..."` exactly, and write frontend unit tests under `static/tests/` with `@odoo/hoot`.

### Law 10 — Complete Interactive Lifecycle for Template/Checklist Models
- Implement `@api.onchange('template_id')`, an explicit manual reload button (`action_load_template_items`), automatic line initialization in `create()`, and practical `noupdate="1"` default master data.

### Law 11 — Concurrency & Deadlock Prevention
- Sort record IDs before `SELECT FOR UPDATE` locking; avoid holding DB row locks during slow external I/O.

### Law 12 — Systematic 6-Dimension Parity & Zero Duplicate Fields
- Compare across all 6 dimensions before editing: (1) Models, (2) Fields (never add synonymous duplicates like `is_favorite` vs `is_user_favorite`), (3) Views (`form`, `list`, `search`, `kanban`, `pivot`, `graph`), (4) Menus & Actions, (5) Security (`ir.model.access.csv` + record rules), (6) Frontend Assets.

### Law 13 — Architectural Pre-Flight Blueprint
- Before major new models/workflows, define: State Machine (`mermaid stateDiagram-v2`), ER Model (`mermaid erDiagram` with `ondelete` & company boundaries), Accounting/Stock Valuation impact, and Interactive Button Matrix (`odoo-dev blueprint <model>` / `super-dev blueprint`).

### Law 14 — Strict Batch ORM & Line Indexing
- `create(self, vals_list)` overrides must strictly accept batch lists. Collect dicts for batch `create(vals_list)` and recordsets for batch `write(vals)`. Declare `index=True` on every `Many2one` FK in high-volume line/move models.

### Law 15 — Modern Odoo 20 Constraints, Indexes & Typing
- Prefer declarative `models.Constraint`, `UniqueIndex`, and `Index` over legacy `_sql_constraints`.
- Use typed `res.config.settings` getters/setters, `BinaryBytes`/`.content`/`.to_base64()`, `compute_sql` for DB-level sortable/searchable computes, one model per file in `models/`, and explicit XML IDs.

### Law 16 — Mobile Responsiveness & Boundless Root Architecture (Odoo Webclient)
- **Zero Root Overflow Masking**: Avoid `overflow-x: hidden` or `overflow: hidden` on `html`, `body`, `.o_action_manager`, `.o_content`, `.o_view_controller`, `#root`, or `#__next` (it breaks sticky headers and momentum touch scrolling).
- **Isolated Inner Scroll Containers**: Apply `overflow-x: auto; -webkit-overflow-scrolling: touch;` on `.o_list_renderer`, `.o_kanban_renderer.o_kanban_grouped`, `.o_gantt_renderer`, `.o_notebook .nav-tabs`, `.o_form_statusbar .o_statusbar_status`.
- **Responsive Control Panel & Form Stacking ($\le 768\text{px}$)**: Allow `.o_control_panel_main` to wrap (`flex-wrap: wrap;`), stack `.o_form_statusbar` vertically, wrap `.oe_button_box` (2-col mobile, 1-col $\le 360\text{px}$), and stack `.o_group` / `.o_inner_group` vertically. Scope module SCSS strictly to parent view containers rather than using blanket `!important` overrides.
- **Sub-Table Horizontal Touch Panning**: `.o_field_x2many .o_list_renderer` uses `touch-action: pan-x pan-y;`, `table.o_list_table { min-width: 680px; table-layout: auto; }`, and readable column min-widths (`200px` descriptions, `80px-105px` qty/uom).
- **Compound Row Anti-Stacking (`.o_row`, `.oe_row`)**: Use `display: inline-flex; flex-wrap: wrap; align-items: center; gap: 0.25rem 0.4rem;`, keep inner items `flex: 0 0 auto; width: auto;`, constrain numeric fields (`50px–90px`) and UoM selects (`60px–110px`).
- **Empty Bottom Sheet & Phantom Trigger Suppression**: Suppress empty 3-dots adaptive triggers and hide empty bottom sheets (`.o_bottom_sheet:empty, .o_bottom_sheet:not(:has(:not(.d-none):not(.o_hidden):not(.visually-hidden))) { display: none; }`).
- **Mobile WebView Downloads**: Bypass `blob:` URLs (which crash native WebViews with `Bad state: Origin is only applicable schemes http and https: blob:...`) by submitting a hidden HTTPS POST form with CSRF token to a `Content-Disposition: attachment` endpoint.

### Law 17 — Manufacturing Scheduling & Gantt Timeline Integrity (Odoo MRP)
- Valid `mrp.workorder` states are strictly `('blocked', 'ready', 'progress', 'done', 'cancel')` (never `'waiting'` or `'pending'`).
- Sort operations topologically and call `self.env['resource.calendar.leaves'].flush_model()` before `_get_first_available_slot()`.
- Compute remaining duration dynamically: `max((wo.duration_expected or 0.0) - (wo.duration or 0.0), 10.0)` (no `duration_remaining`).
- Filter unscheduled operations (`date_start != False`) out of Gantt timeline lanes and surface unscheduled counts as a badge; enforce minimum cell widths (`55px/h`, `140px/d`, `48px/d`, `95px/m`).

### Law 18 — Mobile Navigation Drawer Z-Index & Full-Height Stacking (Odoo Webclient)
- `.o_app_menu_sidebar` should maintain `z-index: 1090` (above `.modal-backdrop` at `1050`), full height (`min-height: 100vh; height: 100dvh; top: 0; bottom: 0;`), inner scroll only on `.o_burger_menu_content` with `env(safe-area-inset-bottom, 24px)`, and preserve natural slide-in offsets without forcing `left: 0`.

### Law 19 — CI, Dependency Integrity & Portable Environment Fallbacks
- Pin all runtime/plugin dependencies in `requirements.txt`.
- CLI tools and MCP servers must fall back cleanly to repo-relative paths (`repo_root/plugins/...`, `repo_root/skills`) so CI runners and fresh clones work without `~/.gemini/config`.

### Law 20 — Git Safety Boundary on Protected Repositories
- **Protected Repositories** (all client, ERP, app, and server repos): NEVER run `git commit`, `git push`, `git merge`, `git cherry-pick`, or `git rebase` unless explicitly instructed by the user. Complete local edits/tests, display `git status` and `git diff --stat`, and stop.
- **Toolkit Repo (`piwd005-Ai`)**: Never commit credentials, workstation backups, or private configs; commit/push only when explicitly requested and after tests pass.

### Law 21 — Universal Issue-Solving Generalization
- Never hardcode module-specific, client-specific, or local-path notes into `piwd005-Ai` rules, skills, or docs. Distill every root-cause fix into a reusable engineering capability:
  - *Order-Independent Menu Action Binding*: Declare `<menuitem>` without `action` and bind `<field name="action" ref="..."/>` in the action file when files are separate.
  - *CHECK Constraint Fallbacks*: Always supply fallback chains (`user.email_formatted or company.email_formatted or 'noreply@...'`) when programmatic inserts hit DB `CHECK` constraints.
  - *OWL Relational ID Normalization*: Extract scalar IDs defensively before RPCs:
    ```typescript
    export function extractRecordId(val: unknown): number | false {
      if (!val) return false;
      if (typeof val === "number") return val;
      if (Array.isArray(val) && typeof val[0] === "number") return val[0];
      if (typeof val === "object" && "id" in val && typeof (val as any).id === "number") return (val as any).id;
      return false;
    }
    ```

### Law 22 — UI/UX Design Tokens, 9-Stage State Machine & WCAG 2.2 AAA
- Use 4px/8px mathematical spacing tokens and semantic CSS color variables (no arbitrary hex/px values).
- Handle all 9 states (`default`, `hover` via `@media (hover: hover)`, `active`, `focus-visible` with `outline-offset: 2px`, `disabled` with `aria-disabled="true"`, `loading` skeleton, `empty` with CTA, `error` with `aria-live="assertive"` + recovery, `success`).
- Enforce contrast $\ge 4.5:1$ (normal text) / $\ge 3:1$ (large/UI), semantic landmarks, and `@media (prefers-reduced-motion: reduce)`.

### Law 23 — Modern Frontend & Core Web Vitals
- Keep Server Components default in React 19 / Next.js (`'use client'` only on interactive leaves).
- Budgets: `LCP < 2.5s`, `INP < 200ms`, `CLS < 0.1` (explicit dimensions/`aspect-ratio`).
- Batch DOM reads before writes inside `requestAnimationFrame()`; attach scroll/touch listeners `{ passive: true }`.

### Law 24 — Local-First Testing & Live Staging Gate
1. Static audits (`odoo-dev pre-upgrade` / `super-dev verify`).
2. Controlled local upgrade (`python3 odoo-bin -u <module> -d <local_db> --stop-after-init`) with clean logs.
3. Runtime visual inspection (`odoo-dev screenshot` / `super-dev web-audit`).
4. DB/ledger audit (`odoo-dev db-audit` / `super-dev db-check`).
Only after 100% local pass, prepare migration scripts, diff summary, backup instructions, and live commands—never execute live deployment without explicit authorization.

### Law 25 — Turn 1 Full-Spectrum 360° Interactive Checklist
Never declare completion solely on zero tracebacks/WSOD. Verify across desktop (`1920x1080`), tablet (`768x1024`), and mobile (`390x844`):
1. Sticky left-pinning (`position: sticky; left: 0;`) on `.o_field_x2many` "Add a line" action rows.
2. Dialog/wizard `.modal-footer` wrapping with 100% desktop/mobile button parity.
3. Relational Many2one inline autocomplete dropdown (clamped `max-width: calc(100vw - 32px)`) without unintended `select_create` modal spam.
4. Touch pointer parity (`pointerdown`/`move`/`up` + `touch-action: none`) and zoom controls (`+`, `-`, `100%`, `Fit`) on canvas/visual editors.
5. Touch gesture isolation (inner horizontal pans never bleed to switch notebook tabs).
6. Dynamic suppression of phantom 3-dots triggers and empty `.o_bottom_sheet` containers.
7. Browser refresh (`F5`) & sidebar grid resilience: persist client-action/detail IDs in URL params + `sessionStorage` with non-recursive routes (`history.replaceState`), use `minmax(0, 1fr)` to prevent clipped sidebar buttons, and render `⋮` popouts with `position: fixed`.

### Law 26 — Zero-Vanity Functional UAT & `.docx` Verification
- Run `odoo-dev uat-discover <module>` first (with `--compare <enterprise_module>` when an Enterprise reference exists); inventory 100% of menus, views, tabs, buttons, wizards, settings, routes, and reports (flagging QWeb reports without Python handlers).
- Never stop at a single happy path: test multi-variant/invalid file inputs, all widget/field types, multi-actor sequential/parallel lifecycles, negative validations, dynamic record-specific QWeb report values, real `F5` (`page.reload()`) persistence, and inner-container clipping (`scrollWidth <= clientWidth`).
- Never report `PASS` on `0` executed steps, unsaved `New` forms, failed `o_select_menu` selections, `Missing required fields` toasts, or `.o_technical_modal` errors; never silently skip requested parity gaps on fix runs, and always re-run full regression + `.docx` rebuild after late edits.
- Isolate workflow blocks with `try/except`, trace tracebacks to `file:line`, mark dependent steps `BLOCKED`, inspect every PNG 1-to-1 via `view_file` (matching exact failure & respecting DB/URL privacy), and validate `.docx` output with `odoo-dev uat-verify <results.json> <report.docx> [--no-url-db]`.

### Law 27 — Staff Polyglot Reliability, Observability & Idempotency
- Require `Idempotency-Key` + unique DB index on state-mutating external APIs/webhooks.
- Enforce bounded connect/read timeouts (`<= 5s-15s`), circuit breakers, and Transactional Outbox for DB + external events.
- Emit structured JSON logs (`request_id`/`trace_id`, `duration_ms`, zero secrets/PII); use keyset/cursor pagination instead of deep `OFFSET` (`> 10k` rows).
- Write brief RFC/ADRs for major refactors (`architecture-rfc-and-scaling`) and ban arbitrary sleeps in Playwright tests (`playwright-universal-e2e`).

### Law 28 — Token-Disciplined Thinking, Spec-Driven Execution & 3-Strike Escalation
- **Tools Before Tokens**: Run `memory_project_brief`, `super_intelligence`, `super_context`, `super_sec_audit`, and `super_verify` before consuming paid reasoning tokens; read bounded line ranges (`<= 150 lines`) and use `super-dev ask --compact` on `fast` tiers.
- **Planner-Worker Split (`first-principles-planner` / `principal-thinker-planner`)**: Compress architectural thinking into a crisp `<10`-line Micro-Spec (`files + symbols`, `invariants`, `edge cases`, `exact verification command`) so `fast`/`balanced` executors (`cost-aware-implementer`) deliver flagship accuracy at a fraction of the cost.
- **3-Strike Root-Cause Gate (`hypothesis-root-cause-debugging` / `root-cause-debugger`)**: Never symptom-patch blindly. Test one falsifiable hypothesis at a time; after 2 failed attempts on the same issue, halt edits, run `super_diff_risk`, and escalate to `reasoning` tier (`super_model_route --auto-escalate`).

### Law 29 — Query Intent Lock, Test-First Verification & Isolated Two-Stage Review
- **No Silent Assumption Filling (`query-clarity-and-design`)**: Parse Objective, Scope, Non-Goals, Constraints, and Proof Signal from every prompt; inspect codebase + `memory_project_brief` first and ask 2–3 focused questions ONLY when business rules or architecture remain genuinely ambiguous.
- **Red -> Green -> Refactor (`test-driven-implementation`)**: Watch the targeted test or failure assertion fail first (`RED`) before implementing minimal production code (`GREEN`), then refactor while green.
- **Adversarial Pre-Mortem & Two-Stage Review (`verification-and-two-stage-review` / `spec-and-code-reviewer`)**: Run a fresh isolated review verifying (Stage 1) 100% Spec Compliance and (Stage 2) Security, N+1, null/concurrency guards, then execute the final verification command *after* the last edit.

---

## 3. 4-Stage Pre-Upgrade Safety Gate (Odoo Detail)

1. **Stage 1 — Static & DB Risk Assessment**: Run `odoo-dev pre-upgrade <module>` (or `odoo_pre_upgrade_audit`) checking:
   - `required=True` without `default` on existing models (`NOT NULL` crash prevention)
   - Relational co-models/inverse fields & ACLs in `ir.model.access.csv`
   - `@api.depends(...)` field existence
   - JS/OWL imports, asset paths in `__manifest__.py`, and `static template` <-> `t-name` matching
   - XML well-formedness & verified `name` XPaths (`odoo-dev validate-xml`)
   - Manifest keys & `pylint-odoo` (`odoo-dev validate-manifest`, `odoo-dev lint`)
   - Ghost files & `__init__.py` cascade imports (`odoo-dev folder-audit`)
   - AST SQLi, unsafe `.sudo()`, N+1 loops, and `create(self, vals_list)` (`odoo-dev file-audit`)
2. **Stage 2 — Remediation Gate**: Fix 100% of Stage 1 findings before touching any database.
3. **Stage 3 — Controlled Upgrade**: `python3 odoo-bin -u <module> -d <db> --stop-after-init`; verify zero `ERROR`/`CRITICAL`/registry warnings.
4. **Stage 4 — Runtime Visual & DB Inspection**: Capture desktop + mobile screenshots (`odoo-dev screenshot`), inspect every PNG with `view_file`, and run `odoo-dev db-audit`.
