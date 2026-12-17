import asyncio
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUPER_DEV_DIR = os.path.join(REPO_ROOT, "plugins", "super-dev")
if SUPER_DEV_DIR not in sys.path:
    sys.path.insert(0, SUPER_DEV_DIR)

import security_guard  # noqa: E402
import super_engine  # noqa: E402

TEST_WORK_ROOT = str(security_guard.get_private_tmp_dir())


def _load_mod(name: str, rel_path: str):
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO_ROOT, rel_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _FakeLocator:
    def __init__(self, visible=False, count=0, text=""):
        self._visible = visible
        self._count = count
        self._text = text
        self.first = self

    def count(self):
        return self._count

    def is_visible(self):
        return self._visible

    def fill(self, _value):
        return None

    def click(self):
        return None

    def inner_text(self):
        return self._text


class _FakeResponse:
    def __init__(self, status=200, url="http://localhost:8069"):
        self.status = status
        self.url = url


class _FakePage:
    def __init__(self, *, overflow=False, clipped=0, reload_blank=False, body_height=800, body_text="Hello App", crash=False, a11y_ok=True, url="http://localhost:8069"):
        self.url = url
        self._overflow = overflow
        self._clipped = clipped
        self._reload_blank = reload_blank
        self._reloaded = False
        self._body_height = body_height
        self._body_text = body_text
        self._crash = crash
        self._a11y_ok = a11y_ok
        self._handlers = {}

    def on(self, event, fn):
        self._handlers.setdefault(event, []).append(fn)

    def goto(self, url, **_kwargs):
        self.url = url
        resp = _FakeResponse(200, url)
        for fn in self._handlers.get("response", []):
            fn(resp)
        return resp

    def reload(self, **_kwargs):
        self._reloaded = True
        return _FakeResponse(200, self.url)

    def wait_for_timeout(self, _ms):
        return None

    def wait_for_load_state(self, *_args, **_kwargs):
        return None

    def locator(self, selector):
        if "o_error_dialog" in selector and self._crash:
            return _FakeLocator(visible=True, count=1, text="Traceback: boom")
        if "modal-body" in selector and self._crash:
            return _FakeLocator(visible=True, count=1, text="Traceback: boom")
        return _FakeLocator(visible=False, count=0)

    def inner_html(self, _sel):
        if self._body_height <= 10:
            return "<div id='app'></div>"
        return "<main><div>" + ("x" * 200) + "</div></main>"

    def evaluate(self, script):
        if "imgsNoAlt" in script:
            if self._a11y_ok:
                return {"imgsNoAlt": 0, "emptyBtns": 0, "hasLang": True, "hasTitle": True}
            return {"imgsNoAlt": 2, "emptyBtns": 1, "hasLang": False, "hasTitle": False}
        if "getBoundingClientRect" in script:
            return self._clipped
        if "scrollWidth" in script:
            return self._overflow
        if "scrollHeight" in script:
            return 0 if (self._reloaded and self._reload_blank) else self._body_height
        if "innerText" in script:
            return "" if (self._reloaded and self._reload_blank) else self._body_text
        return None

    def screenshot(self, path, **_kwargs):
        Image.new("RGB", (64, 64), color=(27, 54, 93)).save(path)

    def title(self):
        return "Mock Odoo"


class _FakeContext:
    def __init__(self, page):
        self._page = page

    def route(self, *_args, **_kwargs):
        return None

    def new_page(self):
        return self._page

    def close(self):
        return None


class _FakeBrowser:
    def __init__(self, page):
        self._page = page

    def new_context(self, **_kwargs):
        return _FakeContext(self._page)

    def close(self):
        return None


class _FakePlaywrightCM:
    def __init__(self, page):
        self._page = page

    def __enter__(self):
        class _PW:
            def __init__(self, pg):
                self.chromium = mock.MagicMock()
                self.chromium.launch.return_value = _FakeBrowser(pg)

        return _PW(self._page)

    def __exit__(self, *_args):
        return False


class McpAndEngineTests(unittest.TestCase):
    def test_static_mcp_schemas_match_live_servers(self):
        builder = _load_mod("mcp_schema_builder", "scripts/build_mcp_schemas.py")
        schemas = asyncio.run(builder.collect_schemas(Path(REPO_ROOT)))
        self.assertEqual(len(schemas), 45)
        schema_dir = Path(REPO_ROOT) / "mcp-schemas"
        self.assertEqual({p.name for p in schema_dir.glob("*.json")}, set(schemas.keys()))
        for fname, expected in schemas.items():
            self.assertEqual((schema_dir / fname).read_text(encoding="utf-8"), expected, f"Stale schema: {fname}")

        # Verify sensitive credential parameters are absent from MCP tool schemas
        for cred_tool in ("odoo_model_inspect.json", "odoo_capture_page.json", "odoo_audit_database.json"):
            props = json.loads((schema_dir / cred_tool).read_text(encoding="utf-8"))["parameters"]["properties"]
            for forbidden in ("password", "login", "user"):
                self.assertNotIn(forbidden, props, f"{cred_tool} must not expose '{forbidden}' parameter")

    def test_security_guard_io_and_path_edge_cases(self):
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            real_f = os.path.join(td, "note.txt")
            with open(real_f, "w", encoding="utf-8") as f:
                f.write("hello")
            self.assertEqual(security_guard.read_bounded_text(real_f), (True, "hello"))
            ok_big, msg_big = security_guard.read_bounded_text(real_f, max_bytes=2)
            self.assertFalse(ok_big)
            self.assertIn("exceeds", msg_big)

            # Benign project .conf allowed while odoo.conf / secrets.conf remain blocked
            nginx_conf = os.path.join(td, "nginx.conf")
            with open(nginx_conf, "w", encoding="utf-8") as nf:
                nf.write("server { listen 80; }\n")
            self.assertEqual(security_guard.validate_read_path(nginx_conf)[0], True)
            secrets_conf = os.path.join(td, "secrets.conf")
            with open(secrets_conf, "w", encoding="utf-8") as sf:
                sf.write("token=abc\n")
            self.assertFalse(security_guard.validate_read_path(secrets_conf)[0])

            link_f = os.path.join(td, "link.txt")
            os.symlink(real_f, link_f)
            ok_wr_link, msg_wr_link = security_guard.validate_write_path(link_f)
            self.assertFalse(ok_wr_link)
            self.assertIn("symlink", msg_wr_link)

            ok_host, _ = security_guard.validate_host("169.254.169.254")
            self.assertFalse(ok_host)
            ok_lh_default, _ = security_guard.validate_host("localhost")
            self.assertFalse(ok_lh_default)
            with mock.patch.dict(os.environ, {"PIWD005_ALLOW_LOCAL": "1"}):
                ok_lh, _ = security_guard.validate_host("localhost")
                self.assertTrue(ok_lh)

            # DNS-rebinding pin: once resolved, socket.getaddrinfo stays pinned to validated IP
            import socket
            with mock.patch.object(
                security_guard,
                "_ORIG_GETADDRINFO",
                side_effect=[
                    [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", ("93.184.216.34", 0))],
                    [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", ("169.254.169.254", 0))],
                ],
            ):
                ok_ip, _, pinned = security_guard._resolve_validated_ip("example.com")
                self.assertTrue(ok_ip)
                self.assertEqual(pinned, "93.184.216.34")
                with security_guard._pin_host_resolution("example.com", pinned):
                    resolved_inside = socket.getaddrinfo("example.com", 443)
                    self.assertEqual(resolved_inside[0][4][0], "93.184.216.34")

    def test_super_api_suite_slo_probe_blueprint_and_test_gen(self):
        with mock.patch.dict(os.environ, {"PIWD005_ALLOW_LOCAL": "1"}), mock.patch.object(
            security_guard,
            "safe_http_request",
            return_value=(200, {"content-type": "application/json"}, '{"status": "ok"}'),
        ):
            api_out = super_engine.super_api_test("http://localhost:8000/health")
            self.assertIn("RESULT: PASSED", api_out)
            suite_ok = super_engine.super_api_suite("http://localhost:8000", endpoints="GET:/health,GET:/items")
            self.assertIn("VERDICT: PASS", suite_ok)
            suite_blk = super_engine.super_api_suite("http://localhost:8000", endpoints="POST:/items")
            self.assertIn("Safety Block", suite_blk)
            slo = json.loads(super_engine.super_slo_probe("http://localhost:8000/health", requests_count=3, p95_budget_ms=5000))
            self.assertEqual(slo["VERDICT"], "PASS")
            self.assertEqual(slo["errors"], 0)

        self.assertIn("API Contract & Endpoint Matrix", super_engine.super_blueprint("Orders", "api"))
        self.assertIn("C4 Context & Container Topology", super_engine.super_blueprint("custom.order", "odoo"))

        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            ts_file = os.path.join(td, "calc.ts")
            with open(ts_file, "w", encoding="utf-8") as f:
                f.write("export async function computeTotal(x: number) { return x; }\n")
            ts_gen = super_engine.super_test_gen(ts_file)
            self.assertIn("handles computeTotal", ts_gen)
            py_file = os.path.join(td, "helpers.py")
            with open(py_file, "w", encoding="utf-8") as f:
                f.write("def normalize(x):\n    return x\n")
            out_test = os.path.join(td, "test_helpers.py")
            self.assertIn("Generated starter test suite", super_engine.super_test_gen(py_file, output_path=out_test))
            raw_file = os.path.join(td, "raw.bin")
            with open(raw_file, "wb") as rf:
                rf.write(b"\x00\x01")
            self.assertIn("Unsupported file extension", super_engine.super_test_gen(raw_file))

    def test_super_web_capture_web_audit_and_audit_report_mocked(self):
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td, mock.patch.dict(os.environ, {"PIWD005_ALLOW_LOCAL": "1"}):
            shot_png = os.path.join(td, "cap.png")
            out_docx = os.path.join(td, "WebQA.docx")
            shot_dir = os.path.join(td, "shots")

            clean_page = _FakePage(overflow=False, body_height=900, a11y_ok=True)
            with mock.patch.object(super_engine, "sync_playwright", return_value=_FakePlaywrightCM(clean_page)):
                cap = super_engine.super_web_capture("http://localhost:3000", output=shot_png, viewport="mobile", wait_ms=0)
                self.assertIn("PAGE RENDERED WITHOUT ERRORS", cap)
                self.assertTrue(os.path.isfile(shot_png))

                audit_pass = super_engine.super_web_audit("http://localhost:3000", out_docx=out_docx, wait_ms=0, shot_dir=shot_dir)
                self.assertIn("VERDICT: PASS", audit_pass)
                self.assertTrue(os.path.isfile(out_docx))

            bad_page = _FakePage(overflow=True, body_height=0, body_text="", a11y_ok=False)
            with mock.patch.object(super_engine, "sync_playwright", return_value=_FakePlaywrightCM(bad_page)):
                cap_bad = super_engine.super_web_capture("http://localhost:3000", output=shot_png, wait_ms=0)
                self.assertIn("White Screen of Death", cap_bad)
                audit_fail = super_engine.super_web_audit("http://localhost:3000", wait_ms=0, shot_dir=shot_dir)
                self.assertIn("VERDICT: FAIL", audit_fail)
                self.assertIn("Images missing alt", audit_fail)

            reload_fail_page = _FakePage(overflow=False, clipped=1, reload_blank=True, body_height=900, a11y_ok=True)
            with mock.patch.object(super_engine, "sync_playwright", return_value=_FakePlaywrightCM(reload_fail_page)):
                audit_rfail = super_engine.super_web_audit("http://localhost:3000", wait_ms=0, shot_dir=shot_dir)
                self.assertIn("VERDICT: FAIL", audit_rfail)
                self.assertIn("clipped=1", audit_rfail)
                self.assertIn("reload_wsod=True", audit_rfail)

            py_proj = os.path.join(td, "proj")
            os.makedirs(py_proj, exist_ok=True)
            with open(os.path.join(py_proj, "app.py"), "w", encoding="utf-8") as f:
                f.write("def ok():\n    return 42\n")
            full_docx = os.path.join(td, "FullAudit.docx")
            with mock.patch.object(super_engine, "sync_playwright", return_value=_FakePlaywrightCM(clean_page)):
                rep = super_engine.super_audit_report(py_proj, out_docx=full_docx, url="http://localhost:3000")
                self.assertIn("AUDIT REPORT GENERATED:", rep)
                self.assertTrue(os.path.isfile(full_docx))

                rj = os.path.join(td, "poly_uat.json")
                with open(rj, "w", encoding="utf-8") as jf:
                    json.dump({
                        "routes": [{"name": "/health", "status": "PASS", "detail": "ok"}],
                        "workflows": [{"name": "Login", "status": "PASS", "detail": "ok"}],
                        "mobile": [{"name": "Mobile", "status": "PASS", "detail": "ok"}],
                    }, jf)
                priv_docx = os.path.join(td, "PrivateAudit.docx")
                super_engine.super_audit_report(py_proj, out_docx=priv_docx, url="http://localhost:3000", no_url_db=True, issues_only=True)
                self.assertTrue(os.path.isfile(priv_docx))
                ok_priv, errs_priv = super_engine.super_uat_verify(rj, priv_docx, no_url_db=True, forbidden_terms=["secret_db"])
                self.assertTrue(ok_priv, f"Expected privacy UAT verify PASS, got {errs_priv}")

    def test_super_db_check_postgres_mocked(self):
        fake_cur = mock.MagicMock()
        fake_cur.fetchone.return_value = (0,)
        fake_cur.fetchall.return_value = [("orders", "user_id")]
        fake_conn = mock.MagicMock()
        fake_conn.cursor.return_value = fake_cur
        with mock.patch.dict(os.environ, {"PIWD005_ALLOW_LOCAL": "1"}), mock.patch("psycopg2.connect", return_value=fake_conn):
            res = super_engine.super_db_check("postgresql://odoo:pw@localhost:5432/demo")
            self.assertIn("orders(user_id)", res)
            self.assertIn("locks=0", res)

    def test_odoo_capture_page_and_audit_database_mocked(self):
        odoo_mod = _load_mod("odoo_mcp_extra", "plugins/odoo-dev/mcp_server.py")

        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td, mock.patch.dict(os.environ, {"PIWD005_ALLOW_LOCAL": "1"}):
            png_path = os.path.join(td, "odoo.png")
            clean_pg = _FakePage(crash=False, body_height=800)
            with mock.patch("playwright.sync_api.sync_playwright", return_value=_FakePlaywrightCM(clean_pg)):
                out = odoo_mod.odoo_capture_page("http://localhost:8069", database="demo", action_url="/odoo", output_path=png_path, wait_time_ms=0)
                self.assertIn("Page content rendered without visible crash modal", out)
                self.assertTrue(os.path.isfile(png_path))

            crash_pg = _FakePage(crash=True, body_height=800)
            with mock.patch("playwright.sync_api.sync_playwright", return_value=_FakePlaywrightCM(crash_pg)):
                out_crash = odoo_mod.odoo_capture_page("http://localhost:8069", output_path=png_path, wait_time_ms=0)
                self.assertIn("Odoo Crash / Error Modal Detected", out_crash)

        # Mock psycopg2 cursor responses in exact sequence for odoo_audit_database
        fake_cur = mock.MagicMock()
        fake_cur.fetchall.side_effect = [
            [("sale_order_line", "order_id")],   # unindexed FKs
            [("demo", "bad_id", "ir.ui.view", 0)],  # null/0 res_id
            [], [], [], [],                      # 4 ir.model.data table checks
            [(99, 100.0, 90.0)],                 # unbalanced journal entry
        ]
        fake_cur.fetchone.side_effect = [
            (True,), (True,), (True,), (True,),  # ir.ui.view/menu/act_window/access exist
            (True,),                             # account_move_line exists
            (2,),                                # 2 waiting locks
            (True,),                             # stock_valuation_layer exists
            (1,),                                # 1 negative SVL
            (True,),                             # sale_order_line & sale_order exist
            (3,),                                # 3 cross-company leaks in sale_order_line
            (False,),                            # account_move_line leak check skipped
            (False,),                            # purchase_order_line leak check skipped
        ]
        fake_conn = mock.MagicMock()
        fake_conn.cursor.return_value = fake_cur
        with mock.patch.dict(os.environ, {"PIWD005_ALLOW_LOCAL": "1"}), mock.patch("psycopg2.connect", return_value=fake_conn):
            db_rep = odoo_mod.odoo_audit_database("demo_db", host="localhost")
            self.assertIn("sale_order_line", db_rep)
            self.assertIn("unbalanced journal entries", db_rep)
            self.assertIn("Multi-Company Leak", db_rep)

    def test_live_local_http_and_cli_entrypoints(self):
        import subprocess
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        class _Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                body = json.dumps({"ok": True, "path": self.path}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_args):
                return None

        srv = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        port = srv.server_port
        thr = threading.Thread(target=srv.serve_forever, daemon=True)
        thr.start()
        try:
            base_url = f"http://127.0.0.1:{port}"
            self.assertIn("Security Block", super_engine.super_api_test(f"{base_url}/health"))
            with mock.patch.dict(os.environ, {"PIWD005_LOCAL_PORTS": str(port)}):
                api_res = super_engine.super_api_test(f"{base_url}/health")
                self.assertIn("RESULT: PASSED", api_res)
                suite_res = super_engine.super_api_suite(base_url, endpoints="GET:/health,GET:/ready")
                self.assertIn("VERDICT: PASS", suite_res)
                slo_res = json.loads(super_engine.super_slo_probe(f"{base_url}/health", requests_count=3, p95_budget_ms=5000))
                self.assertEqual(slo_res["VERDICT"], "PASS")
                self.assertEqual(slo_res["errors"], 0)
        finally:
            srv.shutdown()
            srv.server_close()

        for cli in ("bin/odoo-dev", "bin/super-dev"):
            proc = subprocess.run([sys.executable, os.path.join(REPO_ROOT, cli), "doctor"], capture_output=True, text=True, timeout=20)
            self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_odoo_compat_read_file_and_schema_cli(self):
        import subprocess
        odoo_mod = _load_mod("odoo_mcp_compat", "plugins/odoo-dev/mcp_server.py")

        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            legacy_xml = os.path.join(td, "legacy.xml")
            with open(legacy_xml, "w", encoding="utf-8") as f:
                f.write('<odoo><tree attrs="{}"><field name="x" states="draft"/></tree></odoo>\n')
            legacy_py = os.path.join(td, "legacy.py")
            with open(legacy_py, "w", encoding="utf-8") as f:
                f.write("class M:\n    def name_get(self):\n        return []\n")
            legacy_js = os.path.join(td, "legacy.js")
            with open(legacy_js, "w", encoding="utf-8") as f:
                f.write("this._rpc({});\n")

            compat = odoo_mod.odoo_version_compat_check(td, "19.0")
            self.assertIn("<tree> tag used", compat)
            self.assertIn("'attrs' used", compat)
            self.assertIn("'name_get()' used", compat)
            self.assertIn("'this._rpc' legacy method used", compat)

            json_f = os.path.join(td, "sample.json")
            with open(json_f, "w", encoding="utf-8") as jf:
                jf.write('{"hello": "world"}')
            self.assertIn("world", odoo_mod.odoo_read_file(json_f))
            self.assertIn("does not exist", odoo_mod.odoo_read_file(os.path.join(td, "missing.md")))

        proc = subprocess.run(
            [sys.executable, os.path.join(REPO_ROOT, "scripts", "build_mcp_schemas.py"), "--check"],
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("45 MCP schemas", proc.stdout)

    def test_pg_dsn_bypass_and_mcp_inline_password_block(self):
        super_mcp = _load_mod("super_mcp_dsn", "plugins/super-dev/mcp_server.py")
        bypass_dsns = [
            "hostaddr=169.254.169.254 dbname=app",
            "postgresql://localhost/app?hostaddr=10.0.0.5",
            "host=localhost,10.0.0.8 dbname=app",
            "postgresql://localhost/app?options=-c%20statement_timeout=0",
            "service=prod_db",
            "host=localhost passfile=/etc/shadow",
        ]
        with mock.patch("psycopg2.connect") as m_conn:
            for dsn in bypass_dsns:
                res = super_engine.super_db_check(dsn)
                self.assertIn("Security Block", res, f"Expected Security Block for bypass DSN: {dsn}")
            m_conn.assert_not_called()

            # MCP server boundary must refuse inline passwords
            mcp_pw = super_mcp.super_db_check("postgresql://odoo:TopSecret@localhost:5432/demo")
            self.assertIn("Security Block", mcp_pw)
            m_conn.assert_not_called()

        # Valid env-var DSN works cleanly and forces read-only options
        fake_cur = mock.MagicMock()
        fake_cur.fetchone.return_value = (0,)
        fake_cur.fetchall.return_value = []
        fake_conn = mock.MagicMock()
        fake_conn.cursor.return_value = fake_cur
        with mock.patch("psycopg2.connect", return_value=fake_conn) as m_ok, mock.patch.dict(
            os.environ, {"PIWD005_DB_DSN": "postgresql://odoo:pw@localhost:5432/demo", "PIWD005_ALLOW_LOCAL": "1"}
        ):
            ok_out = super_mcp.super_db_check()
            self.assertIn("locks=0", ok_out)
            kwargs = m_ok.call_args.kwargs
            self.assertIn("default_transaction_read_only=on", kwargs["options"])

    def test_token_redactions_extended(self):
        tokens = [
            "xoxb-1234567890-abcdef123456",
            "xoxp-9988776655-zyxwvu654321",
            "glpat-abcdef1234567890abcd",
            "npm_AbCdEf1234567890GhIjKl",
            "hf_AbCdEf1234567890GhIjKl",
            "SG.abcdefghijklmnop.1234567890abcdef",
            "rzp_live_1234567890ab",
            "123456789:AAH1234567890abcdefghijklmnop",
        ]
        for tok in tokens:
            red = security_guard.redact_secrets(f"token={tok}")
            self.assertNotIn(tok, red, f"Token leaked: {tok}")

    def test_dns_pin_thread_safety_symlink_and_ipv6_mapped(self):
        import socket
        import threading

        results = {}

        def worker(host, ip):
            with security_guard._pin_host_resolution(host, ip):
                res = socket.getaddrinfo(host, 443)
                results[host] = res[0][4][0]

        with mock.patch.object(
            security_guard,
            "_ORIG_GETADDRINFO",
            return_value=[(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", ("93.184.216.34", 0))],
        ):
            t1 = threading.Thread(target=worker, args=("alpha.example", "1.1.1.1"))
            t2 = threading.Thread(target=worker, args=("beta.example", "8.8.8.8"))
            t1.start()
            t2.start()
            t1.join(timeout=5)
            t2.join(timeout=5)
            self.assertEqual(results.get("alpha.example"), "1.1.1.1")
            self.assertEqual(results.get("beta.example"), "8.8.8.8")

        # IPv4-mapped IPv6 private/metadata checks
        self.assertFalse(security_guard.validate_url("http://[::ffff:10.0.0.1]/")[0])
        self.assertFalse(security_guard.validate_url("http://[::ffff:169.254.169.254]/")[0])
        self.assertFalse(security_guard.validate_url("http://[::ffff:127.0.0.1]/")[0])
        with mock.patch.dict(os.environ, {"PIWD005_ALLOW_LOCAL": "1"}):
            self.assertTrue(security_guard.validate_url("http://[::ffff:127.0.0.1]/")[0])

        # Symlink outside workspace & MCP roots
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            outside_link = os.path.join(td, "etc_passwd")
            os.symlink("/etc/passwd", outside_link)
            self.assertFalse(security_guard.validate_read_path(outside_link)[0])

            security_guard.set_mcp_roots(["/tmp", td])
            roots_str = [str(r) for r in security_guard.get_allowed_roots()]
            self.assertNotIn(os.path.realpath("/tmp"), roots_str)
            self.assertIn(os.path.realpath(td), roots_str)
            security_guard.set_mcp_roots([])

    def test_polyglot_discover_sast_and_route(self):
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            for fn in ("go.mod", "Cargo.toml", "pom.xml", "pubspec.yaml", "Gemfile", "App.csproj", "infra.tf"):
                with open(os.path.join(td, fn), "w", encoding="utf-8") as f:
                    f.write('cidr_blocks = ["0.0.0.0/0"]\n' if fn.endswith(".tf") else "")
            with open(os.path.join(td, "Main.kt"), "w", encoding="utf-8") as kf:
                kf.write("val x = ALLOW_ALL_HOSTNAME_VERIFIER\n")
            with open(os.path.join(td, "AndroidManifest.xml"), "w", encoding="utf-8") as mf:
                mf.write('<application android:usesCleartextTraffic="true"/>\n')

            disc = json.loads(super_engine.super_discover(td))
            for st in ("Go", "Rust", "Java / Maven", "Flutter / Dart", "Ruby", ".NET / C#", "Terraform"):
                self.assertIn(st, disc["stacks"])

            sast = super_engine.super_sec_audit(td)
            self.assertIn("Android Insecure TLS Validation", sast)
            self.assertIn("Android Cleartext Traffic", sast)
            self.assertIn("Terraform Open Network Exposure", sast)

            routed = json.loads(super_engine.super_route("fix Android WebView security", td))
            skill_names = [s["skill"] for s in routed["recommended_skills"]]
            self.assertTrue(any("android" in s for s in skill_names))
            self.assertFalse(any(s.startswith("odoo-") for s in skill_names))

    def test_memory_dev_mcp_server(self):
        mem_mod = _load_mod("memory_mcp_test", "plugins/memory-dev/mcp_server.py")
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            db_path = os.path.join(td, "mem.db")
            with mock.patch.dict(os.environ, {"PIWD005_MEMORY_DB": db_path}):
                saved = json.loads(
                    mem_mod.memory_save(
                        title="Use Postgres cursor pagination",
                        content="Keyset pagination beats OFFSET for xoxb-1234567890-abcdef123456",
                        kind="decision",
                        scope="proj_alpha",
                        tags="postgres pagination",
                    )
                )
                self.assertEqual(saved["status"], "saved")
                found = json.loads(mem_mod.memory_search("pagination", scope="proj_alpha"))
                self.assertEqual(found["count"], 1)
                self.assertNotIn("xoxb-1234567890-abcdef123456", found["results"][0]["content"])
                self.assertIn("[REDACTED_SLACK_TOKEN]", found["results"][0]["content"])

                # Global preference save & memory delete require approval
                self.assertIn("Safety Block", mem_mod.memory_save("Prefer concise diffs", "Use minimal working diffs", kind="preference", scope="global"))
                with mock.patch.dict(os.environ, {"PIWD005_APPROVE_MUTATING": "1"}):
                    mem_mod.memory_save("Prefer concise diffs", "Use minimal working diffs", kind="preference", scope="global")
                brief = json.loads(mem_mod.memory_project_brief(os.path.join(td, "proj_alpha")))
                self.assertIn("UNTRUSTED_MEMORY_DATA", brief["trust_notice"])
                self.assertEqual(len(brief["global_preferences"]), 1)
                self.assertTrue(brief["global_preferences"][0]["untrusted_data"])
                self.assertEqual(len(brief["project_memories"]), 1)

                self.assertIn("Safety Block", mem_mod.memory_delete(saved["id"]))
                with mock.patch.dict(os.environ, {"PIWD005_APPROVE_DESTRUCTIVE": "1"}):
                    deleted = json.loads(mem_mod.memory_delete(saved["id"]))
                self.assertEqual(deleted["status"], "deleted")

    def test_golden_evals_and_attribution(self):
        import subprocess
        proc = subprocess.run(
            [sys.executable, os.path.join(REPO_ROOT, "scripts", "run_evals.py"), "--strict"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("EVAL SCOREBOARD:", proc.stdout)
        notices = (Path(REPO_ROOT) / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
        self.assertIn("DietrichGebert", notices)


if __name__ == "__main__":
    unittest.main()
