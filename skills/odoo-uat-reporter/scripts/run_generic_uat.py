"""Turnkey Odoo UAT runner: static audit + menus + form/save probes + server log tail + mobile/tablet + .docx."""

import argparse
from datetime import date
import os
import re
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[2]
for p in (
    str(SCRIPT_DIR),
    str(REPO_ROOT / "plugins" / "odoo-dev"),
    os.path.expanduser("~/.gemini/config/plugins/odoo-dev"),
):
    if os.path.isdir(p) and p not in sys.path:
        sys.path.insert(0, p)

from discover_module import discover_module
from odoo_playwright_helper import OdooUATSession
from odoo_docx_builder import UATDocxReport
from verify_uat_output import verify_uat_output


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") or "item"


def extract_root_cause(err_text: str) -> str:
    files = re.findall(r'File "([^"]+)", line (\d+)', err_text)
    exc = re.findall(r"([A-Za-z_]+Error|Warning|Exception): ([^\n|]+)", err_text)
    loc = f"{files[-1][0]}:{files[-1][1]}" if files else "See technical details"
    msg = f"{exc[-1][0]}: {exc[-1][1].strip()}" if exc else err_text[:180]
    return f"{loc} -> {msg}"


def run_static_audit(module_path: str) -> tuple[str, str]:
    try:
        import mcp_server
        res = mcp_server.odoo_pre_upgrade_audit(os.path.abspath(module_path))
        status = "FAIL" if "PRE-UPGRADE VERDICT: BLOCKED" in res else "PASS"
        summary = " | ".join(line.strip() for line in res.splitlines() if line.strip())[:400]
        return status, summary
    except Exception as exc:
        return "INFO", f"Static audit skipped: {exc}"


def build_menu_paths(menus: list[dict]) -> tuple[str | None, list[tuple[str, str | None]]]:
    by_id = {m["id"]: m for m in menus if m.get("id")}
    roots = [m for m in menus if not m.get("parent")]
    app_name = roots[0]["name"] if roots and roots[0].get("name") else None

    targets: list[tuple[str, str | None]] = []
    for m in menus:
        if not m.get("action") or not m.get("name"):
            continue
        parent_id = m.get("parent", "").split(".")[-1]
        parent = by_id.get(parent_id)
        if parent and parent.get("parent") and parent.get("name"):
            targets.append((parent["name"], m["name"]))
        else:
            targets.append((m["name"], None))
    return app_name, targets


def try_fill_required_fields(page) -> None:
    """Best-effort non-destructive fill for visible required inputs during --test-save."""
    req_inputs = page.locator(".o_required_modifier input:not([type='hidden'])")
    count = min(req_inputs.count(), 5)
    for i in range(count):
        inp = req_inputs.nth(i)
        try:
            if not inp.is_visible() or not inp.is_editable():
                continue
            val = inp.input_value()
            if val:
                continue
            cls = inp.get_attribute("class") or ""
            if "o-autocomplete--input" in cls:
                inp.click()
                page.wait_for_timeout(450)
                opt = page.locator(".o-autocomplete--dropdown-item").first
                if opt.count() > 0 and opt.is_visible():
                    opt.click()
                    page.wait_for_timeout(250)
            else:
                inp.fill("UAT Probe")
                page.wait_for_timeout(150)
        except Exception:
            continue


def run_uat(
    module_path: str,
    url: str | None = None,
    db: str | None = None,
    login: str = "admin",
    password: str = "admin",
    app_name: str | None = None,
    out_docx: str | None = None,
    work_dir: str | None = None,
    test_save: bool = False,
    odoo_log: str | None = None,
    no_url_db: bool = False,
    issues_only: bool = False,
) -> int:
    info = discover_module(module_path)
    ws = info["workspace"]
    target_url = (url or ws.get("url") or "http://localhost:8069").rstrip("/")
    target_db = db or ws.get("db_name") or ""
    log_path_str = odoo_log or ws.get("logfile")
    log_offset = os.path.getsize(log_path_str) if log_path_str and os.path.isfile(log_path_str) else None

    detected_app, menu_targets = build_menu_paths(info["menus"])
    target_app = app_name or detected_app or info["module"]

    static_status, static_summary = run_static_audit(module_path)

    base_work = Path(work_dir or f"/tmp/uat_{info['module']}")
    shot_dir = base_work / "uat_shots"
    results_path = base_work / "uat_results.json"
    docx_path = Path(out_docx or (base_work / f"{info['module']}_UAT_Report.docx"))
    base_work.mkdir(parents=True, exist_ok=True)

    defects: list[list[str]] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        page = context.new_page()
        sess = OdooUATSession(page, str(shot_dir), str(results_path))
        sess.log("workflows", "Static Pre-Upgrade Audit", static_status, static_summary)

        sess.login(target_url, login, password)
        login_err = sess.check_ui_errors("Login", "00_login_err.png")
        if login_err:
            sess.log("workflows", "Odoo Login", "FAIL", login_err, "00_login_err.png")
            defects.append(["P0", "Odoo Login", extract_root_cause(login_err)])
        else:
            try:
                sess.open_app(target_app)
                app_err = sess.check_ui_errors(f"Open App {target_app}", "01_app_open.png")
                shot_name = sess.shot("01_app_open.png")
                sess.log("workflows", f"Open App ({target_app})", "FAIL" if app_err else "PASS", app_err or f"URL: {page.url}", shot_name)
                if app_err:
                    defects.append(["P0", f"Open App ({target_app})", extract_root_cause(app_err)])
            except Exception as exc:
                shot_name = sess.shot("01_app_open_err.png")
                sess.log("workflows", f"Open App ({target_app})", "FAIL", str(exc)[:300], shot_name)
                defects.append(["P0", f"Open App ({target_app})", str(exc)[:220]])

            probed_forms = 0
            first_menu_url = None
            for idx, (parent_lbl, child_lbl) in enumerate(menu_targets, start=1):
                label = f"{parent_lbl} > {child_lbl}" if child_lbl else parent_lbl
                fname = f"menu_{idx:02d}_{slugify(label)}.png"
                try:
                    ok = sess.click_menu(parent_lbl, child_lbl)
                    if not ok:
                        sess.log("menus", label, "FAIL", "Menu item not found in UI navbar")
                        continue
                    err = sess.check_ui_errors(label, fname)
                    sess.shot(fname)
                    sess.log("menus", label, "FAIL" if err else "PASS", err or f"Loaded cleanly ({page.url})", fname)
                    if not first_menu_url and not err:
                        first_menu_url = page.url
                    if err:
                        defects.append(["P1", label, extract_root_cause(err)])
                        continue

                    # Non-destructive Form New probe (plus optional --test-save) on up to 5 views
                    new_btn = page.locator("button.o_list_button_add, button.o-kanban-button-new").first
                    if probed_forms < 5 and new_btn.count() > 0 and new_btn.is_visible():
                        probed_forms += 1
                        p_shot = f"form_{probed_forms:02d}_{slugify(label)}.png"
                        new_btn.click()
                        page.wait_for_timeout(900)
                        f_err = sess.check_ui_errors(f"Form Open ({label})", p_shot)
                        if not f_err and test_save:
                            try_fill_required_fields(page)
                            s_err = sess.save_form()
                            if s_err:
                                f_err = s_err
                        sess.shot(p_shot)
                        step_title = f"Form {'Save' if test_save else 'Open'} ({label})"
                        sess.log("workflows", step_title, "FAIL" if f_err else "PASS", f_err or "Form operated cleanly", p_shot)
                        if f_err:
                            defects.append(["P1", step_title, extract_root_cause(f_err)])
                        disc = page.locator("button.o_form_button_cancel").first
                        if disc.count() > 0 and disc.is_visible():
                            disc.click()
                            page.wait_for_timeout(400)
                except Exception as exc:
                    sess.shot(fname)
                    sess.log("menus", label, "FAIL", str(exc)[:300], fname)
                    defects.append(["P1", label, str(exc)[:220]])

            for ua in info["unexposed_actions"]:
                sess.log("menus", f"Unexposed Action: {ua['name'] or ua['id']}", "INFO", f"Defined in {ua['file']} without <menuitem>")

            # Multi-viewport responsive & clipping checks: Mobile (390x844) + Tablet (768x1024)
            for vp_name, w, h, sname in [
                ("Mobile 390x844 (Current View)", 390, 844, "98_mobile_current_390x844.png"),
                ("Tablet 768x1024 (Current View)", 768, 1024, "99_tablet_current_768x1024.png"),
            ]:
                page.set_viewport_size({"width": w, "height": h})
                page.wait_for_timeout(700)
                v_err = sess.check_ui_errors(vp_name, sname)
                overflow = sess.check_mobile_overflow()
                clip = sess.check_container_clipping(".o_content")
                clipped = clip.get("clipped", []) if clip.get("found") else []
                sess.shot(sname)
                v_status = "FAIL" if (v_err or overflow or clipped) else "PASS"
                v_detail = v_err or f"horizontal_overflow={overflow} | clipped={len(clipped)}"
                sess.log("mobile", vp_name, v_status, v_detail, sname)
                if v_status == "FAIL":
                    defects.append(["P1", vp_name, v_detail])

            if first_menu_url:
                page.set_viewport_size({"width": 390, "height": 844})
                page.goto(first_menu_url, wait_until="domcontentloaded")
                page.wait_for_timeout(1000)
                fm_err = sess.check_ui_errors("Mobile 390x844 (Primary Menu)", "97_mobile_primary_390x844.png")
                fm_ov = sess.check_mobile_overflow()
                rel_err = sess.assert_reload_persists(".o_action_manager")
                sess.shot("97_mobile_primary_390x844.png")
                fm_status = "FAIL" if (fm_err or fm_ov or rel_err) else "PASS"
                fm_detail = fm_err or rel_err or f"horizontal_overflow={fm_ov} | F5_reload=PASS"
                sess.log("mobile", "Mobile 390x844 (Primary Menu)", fm_status, fm_detail, "97_mobile_primary_390x844.png")

        # Tail new Odoo server log errors generated during UAT
        if log_path_str and log_offset is not None and os.path.isfile(log_path_str):
            try:
                with open(log_path_str, "r", encoding="utf-8", errors="replace") as lf:
                    lf.seek(log_offset)
                    new_lines = lf.read().splitlines()
                err_lines = [ln for ln in new_lines if " ERROR " in ln or " CRITICAL " in ln or "Traceback" in ln]
                if err_lines:
                    snippet = " | ".join(err_lines[:6])[:450]
                    sess.log("workflows", "Server Log Inspection", "FAIL", f"{len(err_lines)} error/traceback lines: {snippet}")
                    defects.append(["P0", "Odoo Server Log", snippet])
                else:
                    sess.log("workflows", "Server Log Inspection", "PASS", f"0 ERROR/CRITICAL lines in {log_path_str}")
            except OSError:
                pass

        sess.write_results()
        browser.close()

    all_items = sess.results["menus"] + sess.results["workflows"] + sess.results["mobile"]
    has_fail = any(i["status"] == "FAIL" for i in all_items)
    verdict = "FAIL" if has_fail else "PASS"
    report_date = date.today().isoformat()

    subtitle = (
        f"Functional UAT Report | Reporting Date: {report_date}"
        if no_url_db
        else f"Target: {target_url} | DB: {target_db or '(auto)'} | Reporting Date: {report_date}"
    )
    rep = UATDocxReport(
        f"Functional UAT Report — {info['module']} ({report_date})",
        subtitle,
    )
    rep.add_verdict_banner(verdict)
    rep.add_heading("1. Executive Summary")
    summary_rows = [
        ["Module", info["module"]],
        ["Reporting Date", report_date],
    ]
    if not no_url_db:
        summary_rows.append(["Target URL", target_url])
    summary_rows.extend([
        ["Static Pre-Upgrade Audit", f"{static_status} — {static_summary[:140]}"],
        ["Menus Checked", str(len(sess.results["menus"]))],
        ["Workflows & Forms Checked", str(len(sess.results["workflows"]))],
        ["Mobile & Tablet Checks", str(len(sess.results["mobile"]))],
        ["Console / Page Errors", f"{len(sess.results['console_errors'])} / {len(sess.results['page_errors'])}"],
        ["Overall Verdict", verdict],
    ])
    rep.add_table(["Attribute", "Value"], summary_rows, [2.4, 4.8])

    rep.add_heading("2. Menu & Navigation Coverage")
    rep.add_table(
        ["Menu / Action", "Status", "Observed Detail"],
        [[m["name"], m["status"], m["detail"] if not no_url_db else re.sub(r"https?://\S+", "[redacted]", m["detail"])] for m in sess.results["menus"]],
        [2.4, 1.0, 3.8],
        status_col=1,
    )

    rep.add_heading("3. Workflow, Form Probe & Responsive Checks")
    wf_rows = [
        [w["name"], w["status"], w["detail"] if not no_url_db else re.sub(r"https?://\S+", "[redacted]", w["detail"])]
        for w in sess.results["workflows"] + sess.results["mobile"]
    ]
    rep.add_table(["Check", "Status", "Observed Detail"], wf_rows, [2.4, 1.0, 3.8], status_col=1)

    if defects:
        rep.add_heading("4. Defects & Root Cause Analysis")
        rep.add_table(["Severity", "Failing Path", "Root Cause (file:line / Error)"], defects, [0.9, 2.2, 4.1])

    rep.add_heading("5. Visually Verified Evidence" if defects else "4. Visually Verified Evidence")
    for item in all_items:
        if issues_only and item["status"] not in ("FAIL", "BLOCKED"):
            continue
        if item.get("screenshot"):
            sp = shot_dir / item["screenshot"]
            if sp.is_file():
                detail_txt = item["detail"] if not no_url_db else re.sub(r"https?://\S+", "[redacted]", item["detail"])
                rep.add_evidence(str(sp), f"[{item['status']}] {item['name']} — {detail_txt[:120]}")

    rep.save_and_verify(str(docx_path))
    forbid = [target_db] if (no_url_db and target_db) else []
    ok, errs = verify_uat_output(
        str(results_path),
        str(docx_path),
        str(shot_dir),
        no_url_db=no_url_db,
        forbidden_terms=forbid,
    )
    if not ok:
        print("UAT VERIFY FAILED:")
        for e in errs:
            print(f" - {e}")
        return 1
    print(f"UAT RUN COMPLETE: {docx_path} | Results: {results_path}")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run turnkey generic Odoo UAT and generate .docx report.")
    parser.add_argument("module_path", help="Path to Odoo module directory")
    parser.add_argument("--url", default=None)
    parser.add_argument("--db", default=None)
    parser.add_argument("--login", default="admin")
    parser.add_argument("--password", default="admin")
    parser.add_argument("--app", default=None, help="App switcher name override")
    parser.add_argument("--out", default=None, help="Output .docx path")
    parser.add_argument("--work-dir", default=None, help="Scratch directory for shots and JSON")
    parser.add_argument("--test-save", action="store_true", help="Attempt filling visible required fields and saving forms")
    parser.add_argument("--odoo-log", default=None, help="Optional Odoo server logfile path to tail for errors")
    parser.add_argument("--no-url-db", action="store_true", help="Omit target URL and database name from generated .docx report")
    parser.add_argument("--issues-only", action="store_true", help="Embed screenshots in .docx only for FAIL/BLOCKED items")
    args = parser.parse_args()
    sys.exit(
        run_uat(
            args.module_path,
            args.url,
            args.db,
            args.login,
            args.password,
            args.app,
            args.out,
            args.work_dir,
            args.test_save,
            args.odoo_log,
            no_url_db=args.no_url_db,
            issues_only=args.issues_only,
        )
    )
