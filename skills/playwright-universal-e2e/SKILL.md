---
name: playwright-universal-e2e
description: "Cross-stack Playwright E2E engineering (React/Next.js, Laravel, FastAPI, Odoo): deterministic locators, Page Object Model, network/API assertions, flaky-test elimination, trace debugging, and multi-viewport visual/a11y checks. Use when writing or debugging cross-stack Playwright E2E browser tests."
---

# Universal Playwright E2E Engineering Standard

Use this skill when writing or debugging Playwright end-to-end tests for any web application (Next.js, React, Laravel, FastAPI, or Odoo). For Odoo `.docx` UAT reports, pair with `odoo-uat-reporter`.

---

## 1. Zero-Flake Locator & Waiting Rules

- **Prefer User-Facing Locators**: `get_by_role()`, `get_by_label()`, `get_by_text()`, `get_by_test_id()` over brittle CSS/XPath chains.
- **Ban Arbitrary `sleep` Calls**: Use web-first assertions (`expect(locator).to_be_visible()`, `expect(page).to_have_url(...)`, `wait_for_response(...)`) instead of blind `wait_for_timeout()`.
- **Isolate Browser Contexts**: Each test gets a fresh `browser.new_context()` (or authenticated `storage_state`) so cookies/localStorage never leak across tests.

---

## 2. Mandatory Runtime Error & Network Traps

Attach these traps in every E2E fixture:
1. **`pageerror` & `console.error` Listeners**: Fail immediately on uncaught exceptions or fatal console errors.
2. **HTTP `5xx` Response Trap**: Record any `response.status >= 500` on XHR/Fetch/document requests.
3. **Layout & Overflow Assertion**: Across desktop (`1440x900` / `1920x1080`), tablet (`768x1024`), and mobile (`390x844`), assert:
   ```python
   overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
   assert not overflow, "Horizontal overflow detected"
   ```

---

## 3. Trace Debugging & Artifacts on Failure

- Enable Playwright tracing on failure (`context.tracing.start(screenshots=True, snapshots=True, sources=True)` -> save `trace.zip` on error).
- Capture full-page screenshots and DOM snapshots when an assertion fails so root causes are diagnosed in one pass without guessing.

---

## 4. Full-Surface, Multi-Variant & Dynamic Output Verification (All Web Stacks)

Never stop at a single happy-path form submit:
1. **100% Interactive Surface Coverage**: Exercise every discovered route, menu, view switcher, tab, modal/wizard, action button, and public/portal endpoint.
2. **Multi-Variant & Negative Inputs**: Test valid and invalid file uploads (wrong extension/MIME/magic bytes), multiple items/pages, all widget/field types (inputs, checkboxes, radios, selects, dates, signatures/rich editors), and negative validations (missing required fields, invalid emails) to confirm clean user errors instead of `500` crashes.
3. **Multi-Actor & Authorization Boundaries**: Test sequential/RBAC ordering (block out-of-order or unauthorized actors), and actually open and submit generated public/share/magic links as an anonymous visitor.
4. **Dynamic Export / Print Data Integrity**: Never mark a PDF, CSV, Excel, or HTML report `PASS` on HTTP 200 or `bytes > 0` alone — parse or inspect the rendered output to confirm real record-specific dynamic values (flag hardcoded/dummy fallback templates as `FAIL`).
5. **1-to-1 Evidence & Privacy Discipline**: Every defect screenshot must depict the exact failing screen/state described in its caption; when URL/DB omission is requested, verify zero URLs or database names appear in text, tables, or visible screenshot bars.
6. **Browser Refresh (`F5`) & URL Hygiene**: Run `page.reload()` on every created/opened detail view, custom client action, or editor to verify active IDs/state persist via URL query/path params + `sessionStorage` fallback (zero blank screens or `"Failed to load"` errors) and URLs never accumulate duplicated route segments.
7. **Inner-Container & Control Clipping Check**: Beyond root `documentElement.scrollWidth`, assert sidebars/headers/cards/modals have `scrollWidth <= clientWidth + 2` and zero clipped child buttons (`childRect.right <= parentRect.right + 2`), and verify `⋮` / action popovers are not clipped by parent `overflow: hidden`.
8. **Zero Silent Skipping & Full Post-Fix Regression**: When asked to fix all issues and reference parity gaps, never silently omit documented gaps; compare icon semantics, button labels, and layout side-by-side via `view_file`, and re-run the full E2E suite after final edits.

---

## 5. Reusable Polyglot UAT Helper & `.docx` Verification Gate

- Import `UniversalUATSession` (`scripts/universal_playwright_helper.py`) for any web stack (React/Next.js, Laravel, CodeIgniter, FastAPI, Django) to get automatic `pageerror`/`console.error`/`http_5xx` traps, `check_container_clipping()`, `assert_reload_persists()`, and `verify_download_dynamic()`.
- Build executive `.docx` reports using `DocxReport` (`piwd005_core.docx_report`) with `add_verdict_banner()`, reporting date in title/filename, and issue-only `add_evidence()` screenshots inspected 1-to-1 via `view_file`.
- Run `super-dev uat-verify <results.json> <report.docx> [--no-url-db] [--forbid <db>]` before finishing.
