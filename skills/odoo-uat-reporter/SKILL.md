---
name: odoo-uat-reporter
description: "Principal-grade End-to-End Functional UAT & Verification Report Generator for Odoo 18, 19, and 20. Executes real Playwright UI workflows across desktop and mobile (390x844), enforces zero-vanity defect detection (.o_technical_modal, Missing required fields, post-save assertions), inspects every screenshot 1-to-1, traces root causes to file:line, and builds clean, submission-ready .docx reports. Use when running Playwright Odoo UAT workflows and building .docx QA reports."
---

# Odoo Functional UAT & Evidence-Backed Report Standard

> **ZERO-VANITY UAT LAW**:
> Never mark any UAT step `PASS`, never embed a screenshot, and never declare a `.docx` report "ready for submission" unless the step actually executed (`steps > 0`), the saved state and field values were verified post-save, and the screenshot was physically inspected via `view_file` to match its caption 1-to-1.

---

## 1. Pre-UAT Discovery (Static Inventory Before Browser Launch)

Before writing or running any Playwright UAT script:
1. **Run `odoo-dev uat-discover <module_path>` FIRST** (plus `--compare <enterprise_module_path>` whenever an Enterprise reference is provided):
   - Inventory **100%** of `<menuitem>` entries, unexposed `ir.actions.act_window` / `ir.actions.client` actions (flag unexposed window actions as `INFO`), `<button type="object|action">` handlers, `<page>` notebook tabs, `res.config.settings` fields/buttons, `TransientModel` wizards, inherited smart buttons (`inherit_id`), `ir.cron` / `mail.template`, `controllers/*.py` HTTP/portal routes, and `ir.actions.report` entries.
   - Inspect `reports_without_python_handler`: any QWeb report lacking an `AbstractModel` (`report.<report_name>`) or dynamic data binding is high-risk for printing hardcoded dummy values.
2. **Mandatory 6-Dimension Enterprise Parity Inventory (When Reference Is Provided)**:
   - Compare Models, Wizards, HTTP/Portal Routes, Reports, Buttons/Tabs, Settings, and Frontend OWL/JS capabilities against the Enterprise reference (including running live checks on the Enterprise instance if configured). Never wait for the user to point out missing Enterprise capabilities.
3. **Verify Target Environment**: Confirm the running URL, database name, login credentials, and run `-u <module>` cleanly (`--stop-after-init`) before testing.

---

## 2. Playwright E2E Execution Rules (Odoo 18 / 19 / 20)

Every Playwright UAT script MUST implement these defensive patterns:

### A. Comprehensive UI & Console Error Traps
Attach listeners and run a unified error checker after **every** navigation, click, and save:
- **Page & Console Listeners**: Record `page.on("pageerror", ...)` and `page.on("console", ...)` for `error` messages.
- **Modal Error Trap**: Check `.o_error_dialog, .o_technical_modal, .modal-dialog:has-text('Oops!'), .modal-dialog:has-text('Odoo Server Error'), .modal-dialog:has(.o_dialog_error)`.
  - If visible, automatically click `See technical details` (if present), capture the full traceback text (`inner_text`), take an error screenshot, and close the modal cleanly so subsequent isolated tests can still run.
- **Validation Toast Trap**: Check `.o_notification.border-danger, .o_notification.bg-danger, .o_notification:has-text('Missing required fields')`.
  - Never ignore a red validation toast or treat an unsaved `New` record as `PASS`.

### B. Full-Surface, Multi-Variant & Post-Save Verification
- **Never Stop at a Single Happy Path**: Every UAT run MUST exercise:
  1. **100% of Discovered UI Surfaces**: Every menu/submenu, view switcher (`list`, `kanban`, `pivot`, `graph`, `form`), notebook `<page>` tab, **every `<button type="object|action">`**, Settings toggles/buttons, wizards, inherited smart buttons, and HTTP/portal routes (`/my/*`, public links, terms).
  2. **Multi-Variant Inputs & Edge Cases**: Test multiple file types on uploaders (1-page valid doc, multi-page doc, **and invalid `.txt`/`.png` files** to verify rejection), multiple records/documents, and **all field/widget types** both in the configuration/editor AND on the end-user/public form (not just one signature mode).
  3. **Multi-Actor & State Lifecycles**: Test sequential order enforcement (subsequent actor blocked while pending), parallel flows, share links **actually opened by an anonymous visitor** (not just link generation), reminders/expiry, cancel/refuse/decline flows, and negative validations (missing required fields, invalid emails).
  4. **Dynamic Print & Report Verification**: Enable `accept_downloads=True` and verify both non-empty bytes (`> 0` / `> 5 KB` for QWeb PDFs) **AND** that printed QWeb PDF/HTML outputs contain real record-specific values (flag hardcoded/dummy fallback numbers as `FAIL`).
- **App Switcher & Menus**: Wait for OWL hydration after clicking `.o_navbar_apps_menu button` or `.o_menu_sections` entries.
- **Selection (`o_select_menu`) & Many2one (`.o-autocomplete--dropdown-item`)**:
  - Do not assume a click or `fill()` selected the right item. After saving (`Save` / `.o_form_button_save`), **re-read the persisted DOM value** and assert it matches what the test intended.
- **F5 Reload & URL Hygiene (`assert_reload_persists`)**: On every created/opened record, wizard, or custom OWL client action/editor, execute `page.reload()` (`F5`) and verify state/IDs survive without blank screens or duplicated `/action-X/.../action-X/` URL segments.
- **Workflow Isolation & `BLOCKED` Discipline**:
  - Wrap independent test blocks in `try/except` so a P0 blocker does not abort the suite with `Steps: 0`.
  - Pinpoint server tracebacks to exact `file:line`; mark the failing trigger `FAIL` and strictly dependent downstream flows `BLOCKED`.
- **Zero Silent Skipping on Parity / Fix Tasks**: When fixing issues or implementing Enterprise parity, never silently skip documented parity gaps; fix 100% of requested gaps and re-run the full regression suite + `.docx` rebuild after final edits.
- **Desktop (`1280x720` / `1440x900`) & Mobile (`390x844`) Clipping**:
  - Test key dashboards/lists, **saved** form views, custom editors, and **public/portal pages** across desktop and `390x844`, checking both `document.documentElement.scrollWidth <= window.innerWidth` AND `check_container_clipping()` on sidebars/panels/headers so no grid buttons clip or `⋮` popovers trap behind scrollbars.

---

## 3. Mandatory 1-to-1 Visual Screenshot & Privacy Gate

Before building or updating the final report:
1. Run `view_file` on **every** screenshot that will be embedded in the `.docx` report (and compare key UI screens side-by-side against reference Enterprise screenshots for icon semantics, button labels, and menu actions).
2. Verify each image against all 6 checks:
   - Matches the **exact failure/state** described in its caption (e.g., an out-of-order public-access bug must show the **public page**, not an unrelated backend or list screen).
   - No `New` unsaved breadcrumb when claiming a saved record.
   - No red required-field borders or `Missing required fields` toast banners unless documenting that validation.
   - No unintended hover tooltips (e.g., `Discard all changes`) covering action buttons.
   - No `.o_error_dialog` / `.o_technical_modal` unless it is specifically documenting a `FAIL` defect.
   - **Privacy check**: If the user requested omitting DB/URL details, verify no URL (`http://...`, `localhost:...`) or DB name appears in text, tables, captions, **or visible inside embedded screenshots** (crop/blur or capture the error region cleanly).
3. If any screenshot fails inspection, fix the Playwright step, re-run, and re-inspect the new PNG before continuing.

---

## 4. Submission-Ready `.docx` Report Architecture (`python-docx`)

Generate clean, executive-ready `.docx` reports with consistent typography and styling:

### Design Palette & Table Standards
- **Font**: `Calibri`, `10pt` body (`#1E293B`), `13pt` bold Navy (`#1B365D`) section headings, `18pt` bold Navy title banner.
- **Margins**: `0.65"` on all sides (`autofit = False`, explicit column widths).
- **Table Headers**: Solid `#1B365D` background, white bold `9.5pt` text, `100/120` dxa cell padding.
- **Alternating Rows**: `#FFFFFF` and `#F8FAFC` with `75/110` dxa cell padding.
- **Color-Coded Status Badges** (centered, bold `9pt`):
  - `PASS`: `#DCFCE7` fill / `#166534` text
  - `FAIL`: `#FEE2E2` fill / `#991B1B` text
  - `BLOCKED`: `#FEF3C7` fill / `#92400E` text
  - `INFO`: `#DBEAFE` fill / `#1E40AF` text

### Required Report Sections & User Privacy/Size Rules
1. **Title, Date & Overall UAT Verdict**: Include the reporting date (`YYYY-MM-DD`) in the main heading (and filename when requested), and place **Overall UAT Verdict** (`PASS` / `FAIL` / `BLOCKED`) immediately after the heading (`report.add_verdict_banner(...)`).
   - *Privacy rule*: When asked to omit database/URL details, **never** include DB names or URLs anywhere in the report.
2. **Metadata Summary & Scope Table**: Module, Version, Date, Scope, and Verdict.
3. **Menu, Route & Navigation Coverage Matrix**: Every exposed menu item, view switcher, smart button, and HTTP/portal route tested (`PASS` / `FAIL` / `INFO`).
4. **End-to-End Functional, Edge-Case & Integration Results Table**: Every workflow step, negative validation, wizard, and report export (`PASS` / `FAIL` / `BLOCKED`).
5. **Enterprise Parity Comparison** *(when Enterprise reference is provided)*: 6-dimension comparison against standard Odoo Enterprise.
6. **Defects & Root Cause Analysis**: For every `FAIL`/`BLOCKED` item — Severity (`P0`/`P1`/`P2`), failing path, exact `file:line` root cause, traceback snippet, and impacted downstream workflows.
7. **Mobile Responsiveness (`390x844`) Verification**: Tested list, saved form, and public/portal screens, `scrollWidth <= innerWidth` check, and layout/touch observations.
8. **Visually Verified Evidence Gallery**: Embedded screenshots (`~6.2"` width) with descriptive, 1-to-1 verified captions. When **issue-only images** are requested, embed screenshots **only** for `FAIL`/`BLOCKED` defects (omit `PASS` screenshots to keep file size small).

---

## 5. Post-Build `.docx` Freshness Verification

Never report a `.docx` file as finalized without verifying on disk after the last generator run:
1. Check `ls -lh <report.docx>` to confirm the file timestamp is current and size reflects embedded images.
2. Inspect the zip manifest (`python3 -m zipfile -l <report.docx>`) or `python-docx` paragraph/table/media count to confirm all expected tables and `word/media/image*.png` files are freshly embedded.
3. State exact verified counts (menus passed/info, workflows passed/failed/blocked, screenshots embedded, console/page errors) in the final summary.

---

## 6. Reusable Token-Saving Helper Modules & Mandatory CLI Gates (`scripts/`)

To avoid rewriting boilerplate and guarantee High-grade accuracy even on `Low`/`Medium` models:
1. **Run `odoo-dev uat-discover <module_path> [--compare <enterprise_path>]` FIRST**: Auto-discovers workspace DB/port config plus 100% of `<menuitem>` entries, actions, buttons, routes, wizards, settings, reports (flagging missing Python handlers), and optional 6-dimension parity diff.
2. **Run `odoo-dev uat-run <module_path> --out <report.docx> [--no-url-db] [--issues-only]` for Baseline Coverage**: Automatically tests 100% of discovered menus, `390x844` mobile overflow, console/modal errors, captures PNGs, and builds the styled baseline `.docx`.
3. **Import `OdooUATSession` (`scripts/odoo_playwright_helper.py`)**: Add module-specific multi-variant, multi-actor, wizard, report-data, and route tests on top of the baseline (handles `o_select_menu`, `.o_technical_modal` + `See technical details`, `Missing required fields` toasts).
4. **Import `UATDocxReport` (`scripts/odoo_docx_builder.py`)**: Rebuild final `.docx` with `add_verdict_banner()`, all workflow results, root-cause `file:line` analysis, and `view_file`-verified pictures via `add_evidence` + `save_and_verify`.
5. **Run `odoo-dev uat-verify <results.json> <report.docx> [--no-url-db] [--forbid <db>] [--discover <discover.json>]` LAST**: Automated gatekeeper that fails (`exit 1`) on `0`-step runs, missing/small screenshots, masked dialog/toast errors, stale `.docx` timestamps, missing defect media, leaked URLs/DB names, or uncovered reports/wizards. Never report done if `uat-verify` fails.
