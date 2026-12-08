"""Turnkey Odoo UAT runner: static audit + 100% menus + form probes + traceback root-cause + mobile + .docx."""

import argparse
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


def run_uat(
    module_path: str,
    url: str | None = None,
    db: str | None = None,
    login: str = "admin",
    password: str = "admin",
    app_name: str | None = None,
    out_docx: str | None = None,
    work_dir: str | None = None,
) -> int:
    info = discover_module(module_path)
    ws = info["workspace"]
    target_url = (url or ws.get("url") or "http://localhost:8069").rstrip("/")
    target_db = db or ws.get("db_name") or ""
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
                    if err:
                        defects.append(["P1", label, extract_root_cause(err)])
                        continue

                    # Non-destructive Form New probe on up to 5 list/kanban views
                    new_btn = page.locator("button.o_list_button_add, button.o-kanban-button-new").first
                    if probed_forms < 5 and new_btn.count() > 0 and new_btn.is_visible():
                        probed_forms += 1
                        p_shot = f"form_{probed_forms:02d}_{slugify(label)}.png"
                        new_btn.click()
                        page.wait_for_timeout(900)
                        f_err = sess.check_ui_errors(f"Form Open ({label})", p_shot)
                        sess.shot(p_shot)
                        sess.log("workflows", f"Form Open ({label})", "FAIL" if f_err else "PASS", f_err or "Form opened cleanly", p_shot)
                        if f_err:
                            defects.append(["P1", f"Form Open ({label})", extract_root_cause(f_err)])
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

            # Mobile 390x844 check
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(800)
            m_err = sess.check_ui_errors("Mobile 390x844", "99_mobile_390x844.png")
            overflow = sess.check_mobile_overflow()
            sess.shot("99_mobile_390x844.png")
            m_status = "FAIL" if (m_err or overflow) else "PASS"
            m_detail = m_err or f"horizontal_overflow={overflow}"
            sess.log("mobile", f"{target_app} Mobile (390x844)", m_status, m_detail, "99_mobile_390x844.png")
            if m_status == "FAIL":
                defects.append(["P1", f"Mobile 390x844 ({target_app})", m_detail])

        sess.write_results()
        browser.close()

    all_items = sess.results["menus"] + sess.results["workflows"] + sess.results["mobile"]
    has_fail = any(i["status"] == "FAIL" for i in all_items)
    verdict = "FAIL" if has_fail else "PASS"

    rep = UATDocxReport(
        f"Functional UAT Report — {info['module']}",
        f"Target: {target_url} | DB: {target_db or '(auto)'} | Verdict: {verdict}",
    )
    rep.add_heading("1. Executive Summary")
    rep.add_table(
        ["Attribute", "Value"],
        [
            ["Module", info["module"]],
            ["Target URL", target_url],
            ["Static Pre-Upgrade Audit", f"{static_status} — {static_summary[:140]}"],
            ["Menus Checked", str(len(sess.results["menus"]))],
            ["Workflows & Forms Checked", str(len(sess.results["workflows"]))],
            ["Mobile Checks (390x844)", str(len(sess.results["mobile"]))],
            ["Console / Page Errors", f"{len(sess.results['console_errors'])} / {len(sess.results['page_errors'])}"],
            ["Overall Verdict", verdict],
        ],
        [2.4, 4.8],
    )

    rep.add_heading("2. Menu & Navigation Coverage")
    rep.add_table(
        ["Menu / Action", "Status", "Observed Detail"],
        [[m["name"], m["status"], m["detail"]] for m in sess.results["menus"]],
        [2.4, 1.0, 3.8],
        status_col=1,
    )

    rep.add_heading("3. Workflow, Form Probe & Mobile Checks")
    wf_rows = [[w["name"], w["status"], w["detail"]] for w in sess.results["workflows"] + sess.results["mobile"]]
    rep.add_table(["Check", "Status", "Observed Detail"], wf_rows, [2.4, 1.0, 3.8], status_col=1)

    if defects:
        rep.add_heading("4. Defects & Root Cause Analysis")
        rep.add_table(["Severity", "Failing Path", "Root Cause (file:line / Error)"], defects, [0.9, 2.2, 4.1])

    rep.add_heading("5. Visually Verified Evidence" if defects else "4. Visually Verified Evidence")
    for item in all_items:
        if item.get("screenshot"):
            sp = shot_dir / item["screenshot"]
            if sp.is_file():
                rep.add_evidence(str(sp), f"[{item['status']}] {item['name']} — {item['detail'][:120]}")

    rep.save_and_verify(str(docx_path))
    ok, errs = verify_uat_output(str(results_path), str(docx_path), str(shot_dir))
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
    args = parser.parse_args()
    sys.exit(run_uat(args.module_path, args.url, args.db, args.login, args.password, args.app, args.out, args.work_dir))
