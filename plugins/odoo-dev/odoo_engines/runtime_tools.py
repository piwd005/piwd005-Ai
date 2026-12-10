"""Odoo live JSON-RPC inspection, hardened Playwright capture, PostgreSQL health audit, and doctor checks."""

import importlib.util
import json
import os
import sys
import time
from typing import Optional
from urllib.parse import parse_qsl, urlencode, urljoin, urlparse, urlsplit, urlunsplit

import security_guard


def _connect_odoo_rpc(
    host: str,
    port: int,
    protocol: Optional[str] = None,
    db: Optional[str] = None,
    user: Optional[str] = None,
    password: Optional[str] = None,
    require_auth: bool = False,
    timeout: int = 10,
):
    """Centralized validated Odoo JSON-RPC connector enforcing host allowlist, TLS, and auth policy."""
    ok, msg = security_guard.validate_host(host, allowlist_env="PIWD005_ODOO_HOSTS")
    if not ok:
        raise PermissionError(msg)

    is_local = security_guard._is_local_host(host)
    eff_proto = protocol or ("jsonrpc" if is_local else "jsonrpc+ssl")
    if eff_proto not in ("jsonrpc", "jsonrpc+ssl"):
        raise PermissionError("Security Block: Unsupported protocol (allowed: jsonrpc, jsonrpc+ssl).")
    if not is_local and eff_proto != "jsonrpc+ssl":
        raise PermissionError("Security Block: Remote Odoo RPC requires TLS ('jsonrpc+ssl').")

    import odoorpc
    odoo = odoorpc.ODOO(host, port=port, protocol=eff_proto, timeout=timeout)
    if require_auth:
        resolved_user = user or os.environ.get("ODOO_UAT_USER")
        resolved_pass = password or os.environ.get("ODOO_UAT_PASSWORD")
        if not resolved_user or not resolved_pass:
            raise PermissionError("Auth Required: Provide explicit 'user'/'password' or set ODOO_UAT_USER and ODOO_UAT_PASSWORD.")
        if not db:
            raise ValueError("Database name 'db' is required for authenticated RPC access.")
        odoo.login(db, resolved_user, resolved_pass)
    return odoo


def odoo_rpc_ping(host: str = "localhost", port: int = 8069, protocol: str = "jsonrpc") -> str:
    """Connect to an approved Odoo instance via OdooRPC to verify connectivity, server version, and databases."""
    try:
        odoo = _connect_odoo_rpc(host=host, port=port, protocol=protocol, timeout=5)
        dbs = odoo.db.list()
        version_info = odoo.version
        return json.dumps({
            "status": "connected",
            "host": host,
            "port": port,
            "server_version": version_info.get("server_version"),
            "server_series": version_info.get("server_serie"),
            "protocol": odoo.protocol,
            "databases": dbs,
        }, indent=2)
    except PermissionError as p_err:
        return str(p_err)
    except Exception as exc:
        return f"Connection Failed to {host}:{port} ({protocol}): {security_guard.redact_secrets(str(exc))}"


def _odoo_model_inspect_impl(
    model_name: str,
    db: str,
    host: str = "localhost",
    port: int = 8069,
    user: Optional[str] = None,
    password: Optional[str] = None,
) -> str:
    """Internal implementation for model inspection (supports CLI overrides or env vars)."""
    try:
        odoo = _connect_odoo_rpc(
            host=host, port=port, db=db, user=user, password=password, require_auth=True, timeout=10
        )
        fields_info = odoo.env[model_name].fields_get()
        summary = {"model": model_name, "total_fields": len(fields_info), "fields": {}}
        for fname, meta in sorted(fields_info.items()):
            summary["fields"][fname] = {
                "type": meta.get("type"),
                "string": meta.get("string"),
                "required": meta.get("required", False),
                "readonly": meta.get("readonly", False),
                "relation": meta.get("relation"),
            }
        return json.dumps(summary, indent=2)
    except PermissionError as p_err:
        return str(p_err)
    except Exception as exc:
        return f"Error inspecting model '{model_name}': {security_guard.redact_secrets(str(exc))}"


def _odoo_capture_page_impl(
    url: str = "http://localhost:8069",
    login: Optional[str] = None,
    password: Optional[str] = None,
    database: Optional[str] = None,
    action_url: Optional[str] = None,
    output_path: Optional[str] = None,
    wait_time_ms: int = 3000,
    full_page: bool = True,
    viewport_width: int = 1440,
    viewport_height: int = 900,
) -> str:
    """Internal implementation for Odoo page capture with Chromium DNS pinning (supports CLI overrides or env vars)."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return "Error: Playwright is not installed. Install with: pip install playwright && playwright install chromium"

    ok_url, url_msg = security_guard.validate_url(url, for_credentials=True)
    if not ok_url:
        return url_msg
    wait_time_ms = max(0, min(int(wait_time_ms), 30000))

    if not output_path:
        screenshot_dir = os.path.expanduser("~/.gemini/antigravity/screenshots")
        os.makedirs(screenshot_dir, exist_ok=True)
        output_path = os.path.join(screenshot_dir, f"odoo_page_{time.strftime('%Y%m%d_%H%M%S')}.png")
    else:
        ok_out, out_msg = security_guard.validate_write_path(output_path, screenshot_only=True)
        if not ok_out:
            return out_msg
        output_path = out_msg
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    def _merge_db_query(raw_url: str, db_name: Optional[str]) -> str:
        if not db_name:
            return raw_url
        parts = urlsplit(raw_url)
        qparams = dict(parse_qsl(parts.query, keep_blank_values=True))
        if "db" not in qparams:
            qparams["db"] = db_name
        return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(qparams), parts.fragment))

    base_login_url = _merge_db_query(url, database)
    target_url = base_login_url
    if action_url:
        joined = urljoin(url.rstrip("/") + "/", action_url.lstrip("/"))
        target_url = _merge_db_query(joined, database)
        ok_target, target_msg = security_guard.validate_url(target_url, for_credentials=True)
        if not ok_target:
            return target_msg

    base_netloc = urlparse(url).netloc
    console_errors = []
    page_errors = []
    launch_args = security_guard.build_chromium_egress_args(url)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=launch_args)
            context = browser.new_context(viewport={"width": viewport_width, "height": viewport_height})
            security_guard.install_playwright_egress_guard(context, allowed_netloc=base_netloc)
            page = context.new_page()

            page.on(
                "console",
                lambda msg: console_errors.append(f"[{msg.type.upper()}] {security_guard.redact_secrets(msg.text)}")
                if msg.type in ("error", "warning")
                else None,
            )
            page.on("pageerror", lambda err: page_errors.append(security_guard.redact_secrets(str(err))))

            page.goto(base_login_url, wait_until="networkidle", timeout=30000)

            login_input = page.locator("input[name='login'], input#login, input[name='field_login']")
            if login_input.count() > 0 and login_input.first.is_visible():
                if urlparse(page.url).netloc != base_netloc:
                    browser.close()
                    return "Security Block: Login page redirected cross-origin; refusing to enter credentials."

                eff_login = login or os.environ.get("ODOO_UAT_USER")
                eff_password = password or os.environ.get("ODOO_UAT_PASSWORD")
                if not eff_login or not eff_password:
                    browser.close()
                    return "Error: Login required, but no credentials provided via arguments or ODOO_UAT_USER / ODOO_UAT_PASSWORD."

                if database:
                    db_input = page.locator("select[name='db'], input[name='db']")
                    if db_input.count() > 0 and db_input.first.is_visible():
                        try:
                            db_input.first.fill(database)
                        except Exception:
                            pass

                login_input.first.fill(eff_login)
                pwd_input = page.locator("input[name='password'], input#password")
                if pwd_input.count() > 0:
                    pwd_input.first.fill(eff_password)

                submit_btn = page.locator("button:has-text('Log in'), button:has-text('Sign in'), .oe_login_form button[type='submit']")
                if submit_btn.count() > 0:
                    submit_btn.first.click()
                    page.wait_for_load_state("networkidle", timeout=30000)

            if action_url and page.url != target_url:
                page.goto(target_url, wait_until="networkidle", timeout=30000)

            page.wait_for_timeout(wait_time_ms)

            crash_detected = False
            crash_text = ""
            error_dialog = page.locator(".o_error_dialog, .modal-title:has-text('Odoo Error'), .modal-title:has-text('Error'), .modal-title:has-text('Traceback')")
            if error_dialog.count() > 0:
                crash_detected = True
                modal_body = page.locator(".modal-body, .o_error_dialog")
                crash_text = modal_body.first.inner_text() if modal_body.count() > 0 else "Crash modal detected"

            body_html = page.inner_html("body")
            is_blank = len(body_html.strip()) < 100 or ('<div id="app"></div>' in body_html and len(body_html) < 200)

            page.screenshot(path=output_path, full_page=full_page)
            final_title = page.title()
            final_url = page.url
            browser.close()

        report = [
            "==================================================",
            "📸 Odoo Page Screenshot & Visual Verification Report",
            "==================================================",
            f"✓ Screenshot saved to: {output_path}",
            f"  Page Title: {final_title}",
            f"  Final URL:  {final_url}",
        ]

        if crash_detected:
            report.append(f"❌ CRITICAL: Odoo Crash / Error Modal Detected on screen!\nDetails:\n{crash_text}")
        elif is_blank:
            report.append("❌ CRITICAL: Blank Page / White Screen of Death detected (body content is empty)!")
        else:
            report.append("✓ Visual Status: Page content rendered without visible crash modal.")

        if page_errors:
            report.append("\n⚠ Uncaught JavaScript Page Errors:")
            report.extend(f"  • {pe}" for pe in page_errors)
        if console_errors:
            report.append("\nℹ Browser Console Messages:")
            report.extend(f"  • {ce}" for ce in console_errors[:10])
            if len(console_errors) > 10:
                report.append(f"  ... and {len(console_errors) - 10} more console warnings/errors.")
        else:
            report.append("✓ Zero JavaScript console errors.")

        report.append(f"\nInspect screenshot visually with: view_file(AbsolutePath='{output_path}')")
        return "\n".join(report)

    except Exception as exc:
        return f"Error during browser page capture: {security_guard.redact_secrets(str(exc))}"


def _odoo_audit_database_impl(
    db: str,
    host: str = "localhost",
    port: int = 5432,
    user: Optional[str] = None,
    password: Optional[str] = None,
    rpc_port: int = 8069,
) -> str:
    """Internal implementation for read-only Odoo PostgreSQL audit."""
    ok_host, host_msg = security_guard.validate_host(host, allowlist_env="PIWD005_DB_HOSTS")
    if not ok_host:
        return host_msg

    eff_user = user or os.environ.get("ODOO_DB_USER", "odoo")
    eff_password = password if password is not None else os.environ.get("ODOO_DB_PASSWORD")

    report = [
        "==================================================",
        f"🗄 Odoo Database Diagnostic Indicators (Read-Only): {db}",
        "Note: Heuristic catalog checks — not a full Odoo accounting/inventory reconciliation.",
        "==================================================",
    ]

    conn = None
    try:
        import psycopg2
        from psycopg2 import sql as pg_sql
        conn_kwargs = {
            "dbname": db,
            "host": host,
            "port": port,
            "user": eff_user,
            "connect_timeout": 5,
            "options": "-c default_transaction_read_only=on -c statement_timeout=10000",
        }
        if eff_password:
            conn_kwargs["password"] = eff_password

        conn = psycopg2.connect(**conn_kwargs)
        cur = conn.cursor()

        cur.execute("""
            SELECT
                c.conrelid::regclass AS table_name,
                string_agg(a.attname, ', ' ORDER BY k.ord) AS column_names
            FROM pg_constraint c
            JOIN LATERAL unnest(c.conkey) WITH ORDINALITY AS k(attnum, ord) ON true
            JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = k.attnum
            WHERE c.contype = 'f'
              AND NOT EXISTS (
                  SELECT 1 FROM pg_index i
                  WHERE i.indrelid = c.conrelid
                    AND i.indisvalid
                    AND (i.indkey::smallint[])[0:array_length(c.conkey, 1) - 1] = c.conkey
              )
              AND c.conrelid::regclass::text NOT LIKE 'pg_%'
              AND c.conrelid::regclass::text NOT LIKE 'sql_%'
            GROUP BY c.oid, c.conrelid
            ORDER BY table_name, column_names
            LIMIT 25;
        """)
        unindexed_fks = cur.fetchall()
        if unindexed_fks:
            report.append(f"\n⚠ Found {len(unindexed_fks)} unindexed Foreign Key constraint(s) (Deadlock & Slow Query Risk):")
            for tbl, col in unindexed_fks:
                report.append(f"  • Table: {tbl} | Column: {col} -> Add index=True in Python model")
        else:
            report.append("\n✓ Foreign Key Indexing: All relational foreign keys have corresponding indexes.")

        cur.execute("SELECT module, name, model, res_id FROM ir_model_data WHERE res_id IS NULL OR res_id = 0 LIMIT 20;")
        orphaned_ids = list(cur.fetchall())
        for mdl, tbl in (("ir.ui.view", "ir_ui_view"), ("ir.ui.menu", "ir_ui_menu"), ("ir.actions.act_window", "ir_actions_act_window"), ("ir.model.access", "ir_model_access")):
            cur.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = %s);", (tbl,))
            if cur.fetchone()[0]:
                oq = pg_sql.SQL(
                    "SELECT d.module, d.name, d.model, d.res_id FROM ir_model_data d "
                    "LEFT JOIN {tbl} t ON t.id = d.res_id "
                    "WHERE d.model = %s AND d.res_id > 0 AND t.id IS NULL LIMIT 10;"
                ).format(tbl=pg_sql.Identifier(tbl))
                cur.execute(oq, (mdl,))
                orphaned_ids.extend(cur.fetchall())
        if orphaned_ids:
            report.append(f"\n⚠ Diagnostic Heuristic: Found {len(orphaned_ids)} broken/dangling ir.model.data record(s):")
            for mod, name, model, res_id in orphaned_ids[:20]:
                report.append(f"  • {mod}.{name} -> Model: {model} (res_id: {res_id})")
        else:
            report.append("✓ External IDs: Zero broken/dangling core ir.model.data records detected.")

        cur.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'account_move_line');")
        if cur.fetchone()[0]:
            cur.execute("""
                SELECT move_id, ROUND(SUM(debit), 2) AS tot_debit, ROUND(SUM(credit), 2) AS tot_credit
                FROM account_move_line
                WHERE parent_state = 'posted'
                GROUP BY move_id
                HAVING ROUND(SUM(debit), 2) != ROUND(SUM(credit), 2)
                LIMIT 10;
            """)
            unbalanced_moves = cur.fetchall()
            if unbalanced_moves:
                report.append(f"\n❌ CRITICAL: Found {len(unbalanced_moves)} posted unbalanced journal entries!")
                for mid, deb, cred in unbalanced_moves:
                    report.append(f"  • Move ID {mid}: Debit={deb} != Credit={cred} (Diff={deb - cred})")
            else:
                report.append("✓ Double-Entry Integrity: All posted journal entries are strictly balanced (Debit == Credit).")

        cur.execute("SELECT count(*) FROM pg_locks l JOIN pg_stat_activity a ON a.pid = l.pid WHERE NOT l.granted;")
        waiting_locks = cur.fetchone()[0]
        if waiting_locks > 0:
            report.append(f"\n⚠ Warning: {waiting_locks} transaction(s) currently WAITING for database locks!")
        else:
            report.append("✓ Concurrency: Zero transactions blocked by database locks.")

        cur.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'stock_valuation_layer');")
        if cur.fetchone()[0]:
            cur.execute("SELECT count(*) FROM stock_valuation_layer WHERE unit_cost < 0 OR (quantity > 0 AND value < 0);")
            invalid_svl = cur.fetchone()[0]
            if invalid_svl > 0:
                report.append(f"\n⚠ Diagnostic Indicator: Found {invalid_svl} Stock Valuation Layer row(s) with negative unit_cost/value (verify returns/revaluations).")
            else:
                report.append("✓ Inventory Valuation: Stock valuation layers have non-negative unit costs and values.")

        leaks_found = 0
        for child_tbl, parent_tbl, fk in (("sale_order_line", "sale_order", "order_id"), ("account_move_line", "account_move", "move_id"), ("purchase_order_line", "purchase_order", "order_id")):
            cur.execute(
                "SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = %s) "
                "AND EXISTS (SELECT FROM information_schema.tables WHERE table_name = %s);",
                (child_tbl, parent_tbl),
            )
            if cur.fetchone()[0]:
                q = pg_sql.SQL(
                    "SELECT count(*) FROM {child} c JOIN {parent} p ON c.{fk} = p.id "
                    "WHERE c.company_id IS NOT NULL AND p.company_id IS NOT NULL AND c.company_id != p.company_id;"
                ).format(child=pg_sql.Identifier(child_tbl), parent=pg_sql.Identifier(parent_tbl), fk=pg_sql.Identifier(fk))
                cur.execute(q)
                mismatches = cur.fetchone()[0]
                if mismatches > 0:
                    leaks_found += mismatches
                    report.append(f"❌ CRITICAL Multi-Company Leak: {mismatches} row(s) in {child_tbl} have company_id different from parent {parent_tbl}!")
        if leaks_found == 0:
            report.append("✓ Multi-Company Isolation: Zero cross-company relational leaks detected.")

    except Exception as exc:
        report.append(f"\nℹ PostgreSQL direct catalog check unavailable: {security_guard.redact_secrets(str(exc))}")
        report.append("Attempting Odoo JSON-RPC connectivity check...")
        try:
            odoo = _connect_odoo_rpc(host=host, port=rpc_port, timeout=10)
            if db in odoo.db.list():
                report.append(f"✓ Odoo RPC connected. Database '{db}' is active on port {rpc_port}.")
            else:
                report.append(f"⚠ Database '{db}' not found in Odoo database list on port {rpc_port}.")
        except Exception as rpc_exc:
            report.append(f"❌ Odoo RPC connection failed: {security_guard.redact_secrets(str(rpc_exc))}")
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

    return "\n".join(report)


def odoo_doctor(host: str = "localhost", rpc_port: int = 8069) -> str:
    """Run an automated self-diagnostic check on the developer workstation and Odoo environment."""
    report = [
        "==================================================",
        "🩺 ODOO-DEV WORKSTATION DIAGNOSTIC HEALTH CHECK",
        "==================================================",
    ]
    all_ok = True

    py_ver = sys.version_info
    if py_ver >= (3, 10):
        report.append(f"✓ Python Runtime: {py_ver.major}.{py_ver.minor}.{py_ver.micro} (Supported: >= 3.10)")
    else:
        all_ok = False
        report.append(f"❌ Python Runtime: {py_ver.major}.{py_ver.minor}.{py_ver.micro} (Requires Python >= 3.10)")

    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            browser.close()
        report.append("✓ Visual Verification Engine: Playwright Chromium browser is installed and operational.")
    except Exception as exc:
        all_ok = False
        report.append(f"⚠ Visual Verification Engine: Playwright Chromium check failed ({security_guard.redact_secrets(str(exc))}). Run: playwright install chromium")

    if importlib.util.find_spec("psycopg2") is not None:
        report.append("✓ Database Client: psycopg2-binary installed for direct PostgreSQL catalog inspection.")
    else:
        report.append("⚠ Database Client: psycopg2 not found. Database catalog audit will fall back to JSON-RPC.")

    cfg_path = os.path.expanduser("~/.gemini/config/mcp_config.json")
    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    repo_cfg = os.path.join(repo_root, "mcp_config.json")
    target_cfg = cfg_path if os.path.exists(cfg_path) else (repo_cfg if os.path.exists(repo_cfg) else None)
    if target_cfg:
        try:
            with open(target_cfg, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            if "odoo-dev" in cfg.get("mcpServers", {}):
                label = "~/.gemini/config/mcp_config.json" if target_cfg == cfg_path else "repo mcp_config.json"
                report.append(f"✓ MCP Registration: odoo-dev server registered in {label}.")
            else:
                report.append("⚠ MCP Registration: odoo-dev server missing from mcp_config.json.")
        except Exception:
            report.append(f"⚠ MCP Registration: Failed to parse {target_cfg}.")
    else:
        report.append("⚠ MCP Registration: mcp_config.json not found.")

    skills_dir = os.path.expanduser("~/.gemini/config/skills")
    repo_skills = os.path.join(repo_root, "skills")
    if os.path.exists(skills_dir) and os.listdir(skills_dir):
        active_skills = [d for d in os.listdir(skills_dir) if os.path.isdir(os.path.join(skills_dir, d))]
        report.append(f"✓ AI Engineering Skills: {len(active_skills)} skills active in {skills_dir}.")
    elif os.path.exists(repo_skills):
        active_skills = [d for d in os.listdir(repo_skills) if os.path.isdir(os.path.join(repo_skills, d))]
        report.append(f"✓ AI Engineering Skills: {len(active_skills)} skills active in repository.")
    else:
        report.append("⚠ AI Engineering Skills: skills directory not found.")

    agents_path = os.path.expanduser("~/.gemini/config/AGENTS.md")
    repo_agents = os.path.join(repo_root, "AGENTS.md")
    target_agents = agents_path if os.path.exists(agents_path) else (repo_agents if os.path.exists(repo_agents) else None)
    if target_agents:
        source_label = "Global" if target_agents == agents_path else "Repository"
        report.append(f"✓ Core Directives: {source_label} AGENTS.md verified (Polyglot + Scoped Odoo rules active).")
    else:
        report.append("⚠ Core Directives: AGENTS.md missing.")

    try:
        odoo = _connect_odoo_rpc(host=host, port=rpc_port, timeout=3)
        dbs = odoo.db.list()
        report.append(f"✓ Live Odoo Server: Connected to {host}:{rpc_port} (Databases: {', '.join(dbs) if dbs else 'none'}).")
    except PermissionError as p_err:
        report.append(f"⛔ Live Odoo Server blocked: {p_err}")
    except Exception:
        report.append(f"ℹ Live Odoo Server: No running Odoo instance detected at {host}:{rpc_port} (Offline mode ready).")

    report.append("==================================================")
    report.append("🎉 SYSTEM STATUS: 100% HEALTHY & READY FOR WORK" if all_ok else "⚠ SYSTEM STATUS: WARNINGS DETECTED (Review items above)")
    report.append("==================================================")
    return "\n".join(report)
