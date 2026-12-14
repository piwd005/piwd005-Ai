"""Playwright headless Chromium inspection and multi-viewport QA engine."""

import os
import tempfile
import time
from typing import Callable, List, Optional
from urllib.parse import urlparse

from . import docx_report, security

try:
    from playwright.sync_api import sync_playwright as _default_sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    _default_sync_playwright = None
    PLAYWRIGHT_AVAILABLE = False


def _resolve_playwright(sync_playwright_fn: Optional[Callable] = None) -> Optional[Callable]:
    if sync_playwright_fn is not None:
        return sync_playwright_fn
    if _default_sync_playwright is not None:
        return _default_sync_playwright
    try:
        from playwright.sync_api import sync_playwright
        return sync_playwright
    except ImportError:
        return None


def super_web_capture(
    url: str,
    output: Optional[str] = None,
    viewport: str = "desktop",
    wait_ms: int = 3000,
    sync_playwright_fn: Optional[Callable] = None,
) -> str:
    """Inspect a live URL in headless Chromium with network-stack DNS pinning and WSOD checks."""
    pw_fn = _resolve_playwright(sync_playwright_fn)
    if pw_fn is None:
        return "Error: Playwright is not installed. Run 'pip install playwright && playwright install chromium'."

    ok_url, url_msg = security.validate_url(url)
    if not ok_url:
        return url_msg
    wait_ms = max(0, min(int(wait_ms), 30000))

    viewports = {
        "desktop": {"width": 1920, "height": 1080},
        "tablet": {"width": 768, "height": 1024},
        "mobile": {"width": 390, "height": 844},
    }
    vp = viewports.get(viewport.lower(), viewports["desktop"])

    if not output:
        priv_dir = security.get_private_tmp_dir()
        tmp_shot = tempfile.NamedTemporaryFile(prefix=f"super_web_{viewport}_", suffix=".png", dir=str(priv_dir), delete=False)
        output = tmp_shot.name
        tmp_shot.close()
        os.chmod(output, 0o600)
    else:
        ok_out, out_msg = security.validate_write_path(output, screenshot_only=True)
        if not ok_out:
            return out_msg
        output = out_msg
        os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)

    console_errors: List[str] = []
    page_errors: List[str] = []
    launch_args = security.build_chromium_egress_args(url)

    try:
        with pw_fn() as p:
            browser = p.chromium.launch(headless=True, args=launch_args)
            context = browser.new_context(
                viewport=vp,
                device_scale_factor=2,
                user_agent="Mozilla/5.0 (SuperAI-Inspector; Universal QA Engine)",
            )
            security.install_playwright_egress_guard(context, allowed_netloc=urlparse(url).netloc)
            page = context.new_page()

            page.on(
                "console",
                lambda msg: console_errors.append(f"[{msg.type}] {security.redact_secrets(msg.text)}")
                if msg.type in ("error", "warning")
                else None,
            )
            page.on("pageerror", lambda err: page_errors.append(security.redact_secrets(str(err))))

            response = page.goto(url, wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(wait_ms)

            body_height = page.evaluate("document.body ? document.body.scrollHeight : 0")
            body_text = page.evaluate("document.body ? document.body.innerText.trim() : ''")
            is_wsod = body_height <= 10 or len(body_text) == 0

            page.screenshot(path=output, full_page=True)
            browser.close()

        status_code = response.status if response else "Unknown"
        report = [
            "==================================================",
            "🌐 UNIVERSAL WEB INSPECTION REPORT",
            "==================================================",
            f"Target URL: {url}",
            f"HTTP Status: {status_code}",
            f"Viewport: {viewport} ({vp['width']}x{vp['height']})",
            f"Screenshot Saved: {output}",
            f"DOM Body Height: {body_height}px",
        ]

        if is_wsod:
            report.append("⛔ CRITICAL: White Screen of Death (WSOD) detected! The rendered DOM body is blank or 0px high.")
        if page_errors:
            report.append(f"\n❌ Uncaught JavaScript Exceptions ({len(page_errors)}):")
            for err in page_errors[:5]:
                report.append(f"   - {err}")
        if console_errors:
            report.append(f"\n⚠ Browser Console Logs ({len(console_errors)}):")
            for c_err in console_errors[:5]:
                report.append(f"   - {c_err}")

        if not is_wsod and not page_errors and not console_errors:
            report.append("\n✅ VISUAL VERDICT: PAGE RENDERED WITHOUT ERRORS")
        else:
            report.append("\n⛔ VISUAL VERDICT: DEFECTS DETECTED")
        report.append("==================================================")
        return "\n".join(report)
    except Exception as exc:
        return f"Error during web inspection of '{url}': {security.redact_secrets(str(exc))}"


def super_web_audit(
    url: str,
    out_docx: Optional[str] = None,
    wait_ms: int = 2000,
    shot_dir: Optional[str] = None,
    sync_playwright_fn: Optional[Callable] = None,
    no_url_db: bool = False,
    issues_only: bool = False,
) -> str:
    """Multi-viewport Playwright QA audit (Desktop 1440x900, Tablet 768x1024, Mobile 390x844) with optional .docx report."""
    pw_fn = _resolve_playwright(sync_playwright_fn)
    if pw_fn is None:
        return "Error: Playwright is not installed. Run 'pip install playwright && playwright install chromium'."

    ok_url, url_msg = security.validate_url(url)
    if not ok_url:
        return url_msg
    wait_ms = max(0, min(int(wait_ms), 30000))

    if out_docx:
        ok_doc, doc_msg = security.validate_write_path(out_docx)
        if not ok_doc:
            return doc_msg
        out_docx = doc_msg

    if shot_dir:
        ok_sd, sd_msg = security.validate_write_path(shot_dir, screenshot_only=True)
        if not ok_sd:
            return sd_msg
        work_shot_dir = sd_msg
        os.makedirs(work_shot_dir, exist_ok=True)
    else:
        work_shot_dir = tempfile.mkdtemp(prefix="super_audit_", dir=str(security.get_private_tmp_dir()))

    viewports = [
        ("Desktop", 1440, 900, os.path.join(work_shot_dir, "super_audit_desktop.png")),
        ("Tablet", 768, 1024, os.path.join(work_shot_dir, "super_audit_tablet.png")),
        ("Mobile", 390, 844, os.path.join(work_shot_dir, "super_audit_mobile.png")),
    ]
    rows = []
    page_errors: List[str] = []
    console_errors: List[str] = []
    http_5xx: List[str] = []
    broken_assets: List[str] = []
    a11y_issues: List[str] = []
    any_fail = False
    launch_args = security.build_chromium_egress_args(url)

    try:
        with pw_fn() as p:
            browser = p.chromium.launch(headless=True, args=launch_args)
            for label, w, h, shot_path in viewports:
                context = browser.new_context(viewport={"width": w, "height": h})
                security.install_playwright_egress_guard(context, allowed_netloc=urlparse(url).netloc)
                page = context.new_page()
                page.on("pageerror", lambda err, lbl=label: page_errors.append(f"[{lbl}] {security.redact_secrets(str(err))}"))
                page.on(
                    "console",
                    lambda msg, lbl=label: console_errors.append(f"[{lbl}] {security.redact_secrets(msg.text)}")
                    if msg.type == "error"
                    else None,
                )

                def _on_resp(r, lbl=label):
                    if r.status >= 500:
                        http_5xx.append(f"[{lbl}] {r.status} {r.url}")
                    elif r.status >= 400:
                        broken_assets.append(f"[{lbl}] {r.status} {r.url}")

                page.on("response", _on_resp)

                t0 = time.time()
                resp = page.goto(url, wait_until="domcontentloaded", timeout=30000)
                load_ms = int((time.time() - t0) * 1000)
                page.wait_for_timeout(wait_ms)
                overflow = bool(page.evaluate("document.documentElement.scrollWidth > window.innerWidth"))
                body_h = page.evaluate("document.body ? document.body.scrollHeight : 0")
                wsod = body_h <= 10
                clipped_cnt = int(page.evaluate("""() => {
                    let count = 0;
                    const boxes = document.querySelectorAll('aside, nav, header, [class*="sidebar"], [class*="panel"]');
                    for (const box of boxes) {
                        const br = box.getBoundingClientRect();
                        if (br.width < 20 || br.height < 20) continue;
                        const cs = getComputedStyle(box);
                        if ((cs.overflowX === 'hidden' || cs.overflowX === 'clip') && box.scrollWidth > box.clientWidth + 2) {
                            count++;
                        }
                        for (const ch of box.querySelectorAll('button, a, .btn')) {
                            const cr = ch.getBoundingClientRect();
                            if (cr.width > 0 && cr.height > 0 && (cr.right > br.right + 2 || cr.left < br.left - 2)) {
                                count++;
                            }
                        }
                    }
                    return count;
                }""") or 0)
                reload_wsod = False
                if label == "Desktop":
                    a11y = page.evaluate("""() => {
                        const imgsNoAlt = Array.from(document.querySelectorAll('img')).filter(i => !i.hasAttribute('alt')).length;
                        const emptyBtns = Array.from(document.querySelectorAll('button')).filter(b => !(b.innerText || b.getAttribute('aria-label') || b.getAttribute('title') || '').trim()).length;
                        const hasLang = Boolean(document.documentElement.getAttribute('lang'));
                        const hasTitle = Boolean((document.title || '').trim());
                        return {imgsNoAlt, emptyBtns, hasLang, hasTitle};
                    }""")
                    if a11y.get("imgsNoAlt"):
                        a11y_issues.append(f"Images missing alt: {a11y['imgsNoAlt']}")
                    if a11y.get("emptyBtns"):
                        a11y_issues.append(f"Buttons missing accessible text/aria-label: {a11y['emptyBtns']}")
                    if not a11y.get("hasLang"):
                        a11y_issues.append("Missing <html lang>")
                    if not a11y.get("hasTitle"):
                        a11y_issues.append("Missing <title>")
                    try:
                        page.reload(wait_until="domcontentloaded", timeout=15000)
                        page.wait_for_timeout(min(wait_ms, 800))
                        r_h = page.evaluate("document.body ? document.body.scrollHeight : 0")
                        r_txt = page.evaluate("document.body ? document.body.innerText.trim() : ''")
                        reload_wsod = (r_h <= 10 or len(r_txt) == 0)
                    except Exception:
                        reload_wsod = True

                page.screenshot(path=shot_path, full_page=False)
                status = "FAIL" if (wsod or reload_wsod or overflow or clipped_cnt > 0 or (resp and resp.status >= 500)) else "PASS"
                if status == "FAIL":
                    any_fail = True
                rows.append([
                    f"{label} ({w}x{h})",
                    status,
                    f"HTTP={resp.status if resp else '?'} | {load_ms}ms | overflow={overflow} | clipped={clipped_cnt} | wsod={wsod} | reload_wsod={reload_wsod}",
                    shot_path,
                ])
                context.close()
            browser.close()
    except Exception as exc:
        return f"Error during multi-viewport web audit of '{url}': {security.redact_secrets(str(exc))}"

    if page_errors or http_5xx or console_errors or broken_assets or a11y_issues:
        any_fail = True

    if out_docx:
        from datetime import date
        report_date = date.today().isoformat()
        verdict = "FAIL" if any_fail else "PASS"
        sub = f"Reporting Date: {report_date}" if no_url_db else f"Target: {url} | Reporting Date: {report_date}"
        rep = docx_report.DocxReport(f"Multi-Viewport Web QA Report ({report_date})", sub)
        rep.add_verdict_banner(verdict)
        rep.add_heading("1. Viewport, Timing & Overflow Checks")
        rep.add_table(
            ["Viewport", "Status", "Metrics"],
            [[r[0], r[1], r[2]] for r in rows],
            [2.0, 1.0, 4.2],
            status_col=1,
        )
        rep.add_heading("2. Runtime, Asset & Automated A11y Screening (not full WCAG certification)")
        rep.add_table(
            ["Category", "Count", "Details"],
            [
                ["Uncaught Page Errors", str(len(page_errors)), "; ".join(page_errors[:3]) or "None"],
                ["Console Errors", str(len(console_errors)), "; ".join(console_errors[:3]) or "None"],
                ["HTTP 5xx Responses", str(len(http_5xx)), "; ".join(http_5xx[:3]) or "None"],
                ["Broken 4xx Assets", str(len(broken_assets)), "; ".join(broken_assets[:3]) or "None"],
                ["A11y Screening Warnings", str(len(a11y_issues)), "; ".join(a11y_issues) or "None"],
            ],
            [2.0, 0.9, 4.3],
        )
        rep.add_heading("3. Visual Evidence")
        for r in rows:
            if issues_only and r[1] not in ("FAIL", "BLOCKED"):
                continue
            rep.add_evidence(r[3], f"[{r[1]}] {r[0]} — {r[2]}")
        rep.save_and_verify(out_docx)

    summary = [f"{r[0]}: {r[1]} ({r[2]})" for r in rows]
    summary.append(f"page_errors={len(page_errors)} console_errors={len(console_errors)} http_5xx={len(http_5xx)} broken_4xx={len(broken_assets)} a11y={len(a11y_issues)}")
    if a11y_issues:
        summary.append("a11y_details: " + "; ".join(a11y_issues))
    summary.append(f"VERDICT: {'FAIL' if any_fail else 'PASS'}")
    if out_docx:
        summary.append(f"DOCX: {out_docx}")
    return "\n".join(summary)


def super_uat_verify(
    results_json_path: str,
    docx_path: str,
    shot_dir: Optional[str] = None,
    no_url_db: bool = False,
    forbidden_terms: Optional[List[str]] = None,
) -> tuple[bool, list[str]]:
    """Universal polyglot gatekeeper verifying UAT JSON completeness, screenshot existence, freshness, and .docx privacy."""
    import json
    import zipfile
    from pathlib import Path
    from docx import Document

    errors: list[str] = []
    res_p = Path(results_json_path)
    doc_p = Path(docx_path)

    if not res_p.is_file():
        return False, [f"Missing UAT results JSON: {res_p}"]
    try:
        data = json.loads(res_p.read_text(encoding="utf-8"))
    except Exception as exc:
        return False, [f"Invalid JSON in {res_p}: {exc}"]

    routes = data.get("routes", data.get("menus", []))
    workflows = data.get("workflows", [])
    mobile = data.get("mobile", [])
    if len(routes) == 0:
        errors.append("0 route/menu checks executed")
    if len(workflows) == 0:
        errors.append("0 workflow steps executed")
    if len(mobile) == 0:
        errors.append("0 mobile (390x844) checks executed")

    base_shot = Path(shot_dir) if shot_dir else res_p.parent / "uat_shots"
    defect_shots = 0
    for bucket in (routes, workflows, mobile):
        for item in bucket:
            shot = item.get("screenshot")
            if shot:
                sp = Path(shot) if os.path.isabs(shot) else base_shot / shot
                if not sp.is_file():
                    errors.append(f"Missing screenshot for '{item.get('name')}': {sp}")
                elif sp.stat().st_size < 4096:
                    errors.append(f"Screenshot too small/blank (<4KB) for '{item.get('name')}': {sp}")
                elif item.get("status") in ("FAIL", "BLOCKED"):
                    defect_shots += 1

    if not doc_p.is_file():
        errors.append(f"Missing .docx report: {doc_p}")
    else:
        if doc_p.stat().st_mtime < res_p.stat().st_mtime:
            errors.append(f"Stale .docx report ({doc_p} older than {res_p})")
        try:
            doc = Document(str(doc_p))
            if len(doc.tables) == 0:
                errors.append(f".docx report has 0 formatted tables: {doc_p}")
            with zipfile.ZipFile(doc_p, "r") as zf:
                media = [n for n in zf.namelist() if n.startswith("word/media/")]
            defect_count = sum(1 for b in (routes, workflows, mobile) for it in b if it.get("status") in ("FAIL", "BLOCKED"))
            if len(media) == 0 and defect_count > 0:
                errors.append(f".docx report has 0 embedded pictures despite {defect_count} FAIL/BLOCKED items")
            elif defect_shots > 0 and len(media) < defect_shots:
                errors.append(f".docx embeds {len(media)} picture(s) while {defect_shots} FAIL/BLOCKED item(s) reference screenshots")
            if no_url_db or forbidden_terms:
                errors.extend(docx_report.DocxReport.check_privacy_leaks(str(doc_p), no_url_db=no_url_db, forbidden_terms=forbidden_terms))
        except Exception as exc:
            errors.append(f"Corrupt or unreadable .docx ({doc_p}): {exc}")

    return len(errors) == 0, errors
