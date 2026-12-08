---
name: odoo-uat-reporter
description: "Principal-grade End-to-End Functional UAT & Verification Report Generator for Odoo 18, 19, and 20. Executes real Playwright UI workflows across desktop and mobile (390x844), enforces zero-vanity defect detection (.o_technical_modal, Missing required fields, post-save assertions), inspects every screenshot 1-to-1, traces root causes to file:line, and builds clean, submission-ready .docx reports."
---

# Odoo Functional UAT & Evidence-Backed Report Standard

> **ZERO-VANITY UAT LAW**:
> Never mark any UAT step `PASS`, never embed a screenshot, and never declare a `.docx` report "ready for submission" unless the step actually executed (`steps > 0`), the saved state and field values were verified post-save, and the screenshot was physically inspected via `view_file` to match its caption 1-to-1.

---

## 1. Pre-UAT Discovery (Static Inventory Before Browser Launch)

Before writing or running any Playwright UAT script:
1. **Map All Menus & Actions**: Inspect the target module's `views/*_menu*.xml` and action XML files to list **100%** of exposed `<menuitem>` entries and window/report actions.
   - Note any defined `ir.actions.act_window` without a `<menuitem>` as an `INFO` finding in the report.
2. **Map Core Workflows & Cross-Module Triggers**: Identify:
   - Master data & configuration records (tags, stages, teams, points, templates).
   - Main transactional records & full statusbar/stage lifecycles.
   - Cross-module triggers (e.g., Inventory Receipts/Deliveries, Manufacturing Orders, Sales/Purchase, Accounting entries, Wizards).
   - Smart buttons, dashboards/overviews, pivot/graph reporting views, and QWeb/PDF report downloads.
3. **Verify Target Environment**: Confirm the running URL, database name, login credentials, and that the target module is installed/upgraded cleanly.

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

### B. Reliable Odoo 20 Widget & Post-Save Verification
- **App Switcher & Menus**: Wait for OWL hydration after clicking `.o_navbar_apps_menu button` or `.o_menu_sections` entries.
- **Selection (`o_select_menu`) & Many2one (`.o-autocomplete--dropdown-item`)**:
  - Do not assume a click or `fill()` selected the right item.
  - After saving (`Save` / `.o_form_button_save`), **re-read the persisted DOM value** (record title/sequence, selected `Type`, `Stage`, `Team`, etc.) and assert it matches what the test intended.
- **Workflow Isolation**: Wrap independent test blocks in `try/except` so a P0 blocker in one workflow does not cause the rest of the suite to silently abort with `Steps: 0`.
- **Root-Cause & `BLOCKED` Discipline**:
  - If an operation triggers an `Odoo Server Error` or traceback, inspect the module's Python/XML source files to pinpoint the exact `file:line` root cause.
  - Mark the failing trigger `FAIL`, and explicitly mark strictly dependent downstream workflows `BLOCKED` (never `PASS` or omitted).
- **Downloads & Mobile Viewport**:
  - Enable `accept_downloads=True` when testing PDF/report exports and assert non-empty downloaded bytes (`> 0`).
  - Test key dashboards and **saved** form views at mobile viewport `390x844`, checking `document.documentElement.scrollWidth <= window.innerWidth` (`horizontal_overflow == False`) and zero overlapping tooltips or modals.

---

## 3. Mandatory 1-to-1 Visual Screenshot Gate

Before building or updating the final report:
1. Run `view_file` on **every** screenshot that will be embedded in the `.docx` report.
2. Verify each image against all 5 checks:
   - Matches the exact view, record name, and state described in its caption.
   - No `New` unsaved breadcrumb when claiming a saved record.
   - No red required-field borders or `Missing required fields` toast banners.
   - No unintended hover tooltips (e.g., `Discard all changes`) covering action buttons.
   - No `.o_error_dialog` / `.o_technical_modal` unless it is specifically documenting a `FAIL` defect.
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

### Required Report Sections
1. **Title & Metadata Summary Table**: Module, Version, Test URL & DB, Date, Scope, and **Overall UAT Verdict** (`PASS` / `FAIL` / `BLOCKED`).
2. **Menu & Navigation Coverage Matrix**: Every exposed menu item tested (`PASS` / `FAIL` / `INFO`) with observed URL/view type.
3. **End-to-End Functional & Integration Results Table**: Every workflow step, expected vs. actual result, and honest status (`PASS` / `FAIL` / `BLOCKED`).
4. **Defects & Root Cause Analysis**: For every `FAIL`/`BLOCKED` item — Severity (`P0`/`P1`/`P2`), failing path, exact `file:line` root cause, traceback snippet, and impacted downstream workflows.
5. **Mobile Responsiveness (`390x844`) Verification**: Tested screens, `scrollWidth <= innerWidth` check, and layout/touch observations.
6. **Visually Verified Evidence Gallery**: Embedded screenshots (`~6.2"` width) with descriptive, 1-to-1 verified captions.

---

## 5. Post-Build `.docx` Freshness Verification

Never report a `.docx` file as finalized without verifying on disk after the last generator run:
1. Check `ls -lh <report.docx>` to confirm the file timestamp is current and size reflects embedded images.
2. Inspect the zip manifest (`python3 -m zipfile -l <report.docx>`) or `python-docx` paragraph/table/media count to confirm all expected tables and `word/media/image*.png` files are freshly embedded.
3. State exact verified counts (menus passed/info, workflows passed/failed/blocked, screenshots embedded, console/page errors) in the final summary.

---

## 6. Reusable Token-Saving Helper Modules & Mandatory CLI Gates (`scripts/`)

To avoid rewriting boilerplate and guarantee High-grade accuracy even on `Low`/`Medium` models:
1. **Run `odoo-dev uat-discover <module_path>` FIRST**: Auto-discovers workspace DB/port config plus 100% of `<menuitem>` entries, actions, and reports in one JSON output (zero manual guesswork).
2. **Run `odoo-dev uat-run <module_path> --out <report.docx>` for Baseline Coverage**: Automatically tests 100% of discovered menus, `390x844` mobile overflow, console/modal errors, captures PNGs, and builds the styled baseline `.docx`.
3. **Import `OdooUATSession` (`scripts/odoo_playwright_helper.py`)**: Add module-specific create/save/workflow/wizard/cross-module tests on top of the baseline (handles `o_select_menu`, `.o_technical_modal` + `See technical details`, `Missing required fields` toasts).
4. **Import `UATDocxReport` (`scripts/odoo_docx_builder.py`)**: Rebuild final `.docx` with all workflow results, root-cause `file:line` analysis, and `view_file`-verified pictures via `add_evidence` + `save_and_verify`.
5. **Run `odoo-dev uat-verify <results.json> <report.docx>` LAST**: Automated gatekeeper that fails (`exit 1`) on `0`-step runs, missing screenshots, masked dialog/toast errors, stale `.docx` timestamps, or empty `word/media/`. Never report done if `uat-verify` fails.
