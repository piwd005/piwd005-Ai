#!/usr/bin/env python3
"""
Unit tests for the Universal Super-AI Developer Suite (super_engine & super-dev CLI).
"""

import atexit
import os
import shutil
import sys
import tempfile
import unittest

# Add plugins/super-dev to sys.path
repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(repo_root, "plugins", "super-dev"))

TEST_WORK_ROOT = tempfile.mkdtemp(prefix="piwd005_test_ws_")
atexit.register(shutil.rmtree, TEST_WORK_ROOT, True)
os.environ["PIWD005_ALLOWED_ROOTS"] = TEST_WORK_ROOT

import super_engine


class SuperDevEngineTests(unittest.TestCase):
    """Test suite for Universal Super-AI Engine functions."""

    def test_super_doctor_runs_and_reports_status(self):
        """Test that super_doctor() executes cleanly and outputs structured diagnostic sections."""
        report = super_engine.super_doctor()
        self.assertIn("PIWD005-AI TOOLKIT HEALTH CHECK", report)
        self.assertIn("Python Runtime:", report)
        self.assertIn("Pluggable Packs:", report)
        self.assertIn("AI Engineering Skills:", report)
        self.assertIn("TOOLKIT STATUS:", report)

    def test_super_sec_audit_detects_eval_and_sqli(self):
        """Test that super_sec_audit() catches dangerous eval() and f-string SQL injection."""
        with tempfile.NamedTemporaryFile("w", suffix=".py", dir=TEST_WORK_ROOT, delete=False) as f:
            f.write("""
def dangerous_func(user_input):
    eval(user_input)
    cursor.execute(f"SELECT * FROM users WHERE name = '{user_input}'")
""")
            temp_path = f.name

        try:
            audit_result = super_engine.super_sec_audit(temp_path)
            self.assertIn("Code Injection", audit_result)
            self.assertIn("SQL Injection", audit_result)
            self.assertIn("⛔ SECURITY VERDICT: ACTION REQUIRED", audit_result)
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    def test_super_sec_audit_passes_clean_code(self):
        """Test that super_sec_audit() reports clean static checks on safe code."""
        with tempfile.NamedTemporaryFile("w", suffix=".py", dir=TEST_WORK_ROOT, delete=False) as f:
            f.write("""
def safe_func(cursor, user_id):
    cursor.execute("SELECT * FROM users WHERE id = %s", [user_id])
    return True
""")
            temp_path = f.name

        try:
            audit_result = super_engine.super_sec_audit(temp_path)
            self.assertIn("✅ SECURITY VERDICT: NO ISSUES DETECTED BY ENABLED STATIC CHECKS", audit_result)
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    def test_super_blueprint_generates_mermaid_and_matrix(self):
        """Test that super_blueprint() generates valid Mermaid diagrams and API matrices."""
        bp = super_engine.super_blueprint("OrderService", blueprint_type="microservice", stack="FastAPI + PostgreSQL")
        self.assertIn("graph TD", bp)
        self.assertIn("erDiagram", bp)
        self.assertIn("stateDiagram-v2", bp)
        self.assertIn("/api/v1/orderservice", bp)
        self.assertIn("Idempotency Keys", bp)

    def test_super_api_test_handles_connection_error_gracefully(self):
        """Test that super_api_test() blocks localhost by default and handles connection errors when opted in."""
        from unittest import mock
        self.assertIn("Security Block", super_engine.super_api_test("http://127.0.0.1:59999/unreachable-test"))
        with mock.patch.dict(os.environ, {"PIWD005_ALLOW_LOCAL": "1"}):
            result = super_engine.super_api_test("http://127.0.0.1:59999/unreachable-test")
            self.assertIn("API Request Failed", result)

    def test_super_sec_audit_detects_php_vulnerabilities(self):
        """Test that super_sec_audit() detects CodeIgniter and Laravel SQL injection and unescaped Blade."""
        with tempfile.NamedTemporaryFile("w", suffix=".php", dir=TEST_WORK_ROOT, delete=False) as f:
            f.write("""<?php
// Vulnerable CodeIgniter Query
$this->db->query("SELECT * FROM users WHERE email = '$email'");

// Vulnerable Laravel Query
User::whereRaw("status = '$status'")->get();

// Insecure Deserialization
$data = unserialize($userInput);
""")
            temp_path = f.name

        try:
            audit_result = super_engine.super_sec_audit(temp_path)
            self.assertIn("CodeIgniter SQL Injection", audit_result)
            self.assertIn("Laravel SQL Injection", audit_result)
            self.assertIn("Insecure PHP Deserialization", audit_result)
            self.assertIn("⛔ SECURITY VERDICT: ACTION REQUIRED", audit_result)
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    def test_super_php_scaffold_generates_laravel_and_ci(self):
        """Test that super_php_scaffold() generates secure Laravel and CodeIgniter templates."""
        laravel_action = super_engine.super_php_scaffold("laravel", "action", "CreateInvoice")
        self.assertIn("class CreateInvoiceAction", laravel_action)
        self.assertIn("DB::transaction", laravel_action)
        self.assertIn("payload_keys", laravel_action)
        self.assertNotIn("['payload' => $payload]", laravel_action)

        laravel_req = super_engine.super_php_scaffold("laravel", "request", "StoreInvoice")
        self.assertIn("$this->user()?->can(", laravel_req)
        self.assertNotIn("return true;", laravel_req)

        laravel_model = super_engine.super_php_scaffold("laravel", "model", "Category")
        self.assertNotIn("protected $table = 'categorys'", laravel_model)

        ci_service = super_engine.super_php_scaffold("ci3", "service", "Invoice")
        self.assertIn("class Invoice_service", ci_service)
        self.assertIn("$this->CI->db->trans_start()", ci_service)

    def test_odoo_generate_tests_produces_transaction_case(self):
        """Test that odoo_generate_tests() parses real AST fields/states and outputs TransactionCase test."""
        sys.path.insert(0, os.path.join(repo_root, "plugins", "odoo-dev"))
        import mcp_server

        with tempfile.NamedTemporaryFile("w", suffix=".py", dir=TEST_WORK_ROOT, delete=False) as f:
            f.write("""
from odoo import models, fields

class TestOrder(models.Model):
    _name = 'test.order'
    _description = 'Test Order Model'

    name = fields.Char(string='Name', required=True)
    state = fields.Selection([('draft', 'Draft'), ('confirmed', 'Confirmed'), ('done', 'Done'), ('cancelled', 'Cancelled')], default='draft')

    def action_confirm(self):
        self.state = 'confirmed'

    def action_done(self):
        self.state = 'done'

    def action_cancel(self):
        self.state = 'cancelled'
""")
            temp_model = f.name

        out_test = temp_model.replace(".py", "_test.py")
        try:
            from unittest import mock
            self.assertIn("Safety Block", mcp_server.odoo_generate_tests(temp_model, out_test))
            with mock.patch.dict(os.environ, {"PIWD005_APPROVE_MUTATING": "1"}):
                result = mcp_server.odoo_generate_tests(temp_model, out_test)
            self.assertIn("✓ Production-grade test suite generated successfully", result)
            self.assertTrue(os.path.exists(out_test))
            with open(out_test, "r") as tf:
                content = tf.read()
            self.assertIn("class TestTestOrder(TransactionCase):", content)
            self.assertIn("def test_01_lifecycle_flow(self):", content)
            self.assertIn("action_confirm()", content)
            self.assertIn("'cancelled'", content)
            self.assertNotIn("partner_id", content)
        finally:
            if os.path.exists(temp_model):
                os.remove(temp_model)
            if os.path.exists(out_test):
                os.remove(out_test)

    def test_super_discover_and_verify_on_repo(self):
        """Test that super_discover detects Python stack and super_verify runs cleanly."""
        import json
        disc = json.loads(super_engine.super_discover(repo_root))
        self.assertIn("Python", disc["stacks"])
        self.assertIn("pytest -q", disc["recommended_commands"])

        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            clean_py = os.path.join(td, "hello.py")
            with open(clean_py, "w") as f:
                f.write("def greet(name: str) -> str:\n    return f'Hello {name}'\n")
            res = super_engine.super_verify(td)
            self.assertIn("OVERALL VERIFY VERDICT: PASS", res)

    def test_uat_verify_rejects_empty_results(self):
        """Test that verify_uat_output fails on 0-step UAT results and missing docx."""
        uat_scripts = os.path.join(repo_root, "skills", "odoo-uat-reporter", "scripts")
        if uat_scripts not in sys.path:
            sys.path.insert(0, uat_scripts)
        from verify_uat_output import verify_uat_output
        with tempfile.TemporaryDirectory() as td:
            rj = os.path.join(td, "uat_results.json")
            with open(rj, "w") as f:
                f.write('{"menus": [], "workflows": [], "mobile": [], "dialogs": [], "toasts": []}')
            ok, errs = verify_uat_output(rj, os.path.join(td, "missing.docx"))
            self.assertFalse(ok)
            self.assertTrue(any("0 menu checks" in e for e in errs))

    def test_uat_discover_compare_and_verify_privacy(self):
        """Test discover_module parity diff, missing QWeb Python handler flag, and verify_uat_output privacy/coverage gates."""
        import json
        uat_scripts = os.path.join(repo_root, "skills", "odoo-uat-reporter", "scripts")
        if uat_scripts not in sys.path:
            sys.path.insert(0, uat_scripts)
        from discover_module import discover_module
        from odoo_docx_builder import UATDocxReport
        from verify_uat_output import verify_uat_output

        with tempfile.TemporaryDirectory() as td:
            tgt = os.path.join(td, "mod_tgt")
            ref = os.path.join(td, "mod_ref")
            os.makedirs(os.path.join(tgt, "views"))
            os.makedirs(os.path.join(ref, "wizard"))
            with open(os.path.join(tgt, "views", "rep.xml"), "w") as f:
                f.write('<odoo><record id="rep1" model="ir.actions.report"><field name="name">Sample Report</field><field name="report_name">mod_tgt.rep1</field></record></odoo>')
            with open(os.path.join(ref, "wizard", "w.py"), "w") as f:
                f.write("class RefWizard(models.TransientModel):\n    _name = 'ref.wiz'\n")

            disc = discover_module(tgt, compare_path=ref)
            self.assertEqual(len(disc["reports_without_python_handler"] if "reports_without_python_handler" in disc else disc["enterprise_comparison"]["reports_without_python_handler"]), 1)
            self.assertIn("ref.wiz", disc["enterprise_comparison"]["reference_only_models"])

            disc_json = os.path.join(td, "disc.json")
            with open(disc_json, "w") as f:
                json.dump(disc, f)

            rj = os.path.join(td, "uat_results.json")
            with open(rj, "w") as f:
                json.dump({
                    "menus": [{"name": "Main", "status": "PASS", "detail": "ok"}],
                    "workflows": [{"name": "Flow", "status": "PASS", "detail": "ok"}],
                    "mobile": [{"name": "Mob", "status": "PASS", "detail": "ok"}],
                    "dialogs": [],
                    "toasts": [],
                }, f)

            docx_path = os.path.join(td, "report.docx")
            rep = UATDocxReport("UAT Test (2026-12-12)", "Target: http://localhost:8069 | DB: secret_db")
            rep.add_verdict_banner("PASS", "ok")
            rep.add_table(["K", "V"], [["A", "B"]], [2.0, 2.0])
            rep.save_and_verify(docx_path)

            ok, errs = verify_uat_output(rj, docx_path, no_url_db=True, forbidden_terms=["secret_db"], discover_json=disc_json)
            self.assertFalse(ok)
            self.assertTrue(any("Privacy leak" in e and "URL" in e for e in errs))
            self.assertTrue(any("secret_db" in e for e in errs))
            self.assertTrue(any("Sample Report" in e for e in errs))

    def test_super_git_audit_and_db_check_sqlite(self):
        """Test that super_git_audit passes on clean repo and super_db_check detects unindexed SQLite FKs."""
        import sqlite3
        ga = super_engine.super_git_audit(repo_root)
        self.assertIn("GIT PRE-REVIEW AUDIT", ga)

        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            db_path = os.path.join(td, "sample.db")
            conn = sqlite3.connect(db_path)
            conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY)")
            conn.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id))")
            conn.commit()
            conn.close()
            res = super_engine.super_db_check(db_path)
            self.assertIn("orders.user_id", res)

    def test_super_context_ops_audit_and_test_gen(self):
        """Test super_context, super_ops_audit, and polyglot super_test_gen."""
        import json
        ctx = json.loads(super_engine.super_context(repo_root))
        self.assertIn("entrypoints", ctx)
        self.assertTrue(len(ctx["entrypoints"]) > 0)

        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            df = os.path.join(td, "Dockerfile")
            with open(df, "w") as f:
                f.write("FROM python:latest\nCMD ['python']\n")
            ops = super_engine.super_ops_audit(td)
            self.assertIn("VERDICT: FAIL", ops)
            self.assertIn(":latest", ops)

            php_f = os.path.join(td, "OrderService.php")
            with open(php_f, "w") as f:
                f.write("<?php\nclass OrderService { public function createOrder() {} }\n")
            gen = super_engine.super_test_gen(php_f)
            self.assertIn("public function test_createOrder()", gen)

    def test_repo_hygiene_rules_skills_agents_and_schemas(self):
        """Enforce zero rule drift, valid skill/agent frontmatter, and valid MCP JSON schemas."""
        import json
        root_agents = os.path.join(repo_root, "AGENTS.md")
        plugin_agents = os.path.join(repo_root, "plugins", "odoo-dev", "rules", "AGENTS.md")
        root_gemini = os.path.join(repo_root, "GEMINI.md")
        deep_laws = os.path.join(repo_root, "docs", "PRINCIPAL_ENGINEERING_LAWS.md")
        self.assertFalse(os.path.exists(plugin_agents), "Duplicate plugins/odoo-dev/rules/AGENTS.md should not be tracked in git")
        with open(root_agents, "r", encoding="utf-8") as f1:
            agents_txt = f1.read()
        with open(root_gemini, "r", encoding="utf-8") as fg:
            gemini_txt = fg.read()
        self.assertNotIn("Auto-sync (`commit` + `push`", agents_txt)
        self.assertNotIn("Auto-sync (`commit` + `push`", gemini_txt)
        self.assertLessEqual(len(agents_txt.encode("utf-8")), 22000, "AGENTS.md exceeded 22KB portability/truncation budget")
        self.assertLessEqual(len(gemini_txt.encode("utf-8")), 22000, "GEMINI.md exceeded 22KB portability/truncation budget")
        self.assertTrue(os.path.isfile(deep_laws), "Missing docs/PRINCIPAL_ENGINEERING_LAWS.md")

        skills_dir = os.path.join(repo_root, "skills")
        for entry in os.listdir(skills_dir):
            full = os.path.join(skills_dir, entry)
            if not os.path.isdir(full):
                continue
            skill_md = os.path.join(full, "SKILL.md")
            self.assertTrue(os.path.isfile(skill_md), f"Missing SKILL.md in skills/{entry}")
            with open(skill_md, "r", encoding="utf-8") as sf:
                head = sf.read(600)
            self.assertIn("name:", head, f"Missing 'name:' frontmatter in skills/{entry}/SKILL.md")
            self.assertIn("description:", head, f"Missing 'description:' frontmatter in skills/{entry}/SKILL.md")

        for ag_dir in (
            os.path.join(repo_root, "plugins", "odoo-dev", "agents"),
            os.path.join(repo_root, "plugins", "super-dev", "agents"),
        ):
            for fn in os.listdir(ag_dir):
                if fn.endswith(".md"):
                    with open(os.path.join(ag_dir, fn), "r", encoding="utf-8") as af:
                        head = af.read(400)
                    self.assertIn("name:", head, f"Missing 'name:' in {fn}")
                    self.assertIn("description:", head, f"Missing 'description:' in {fn}")

        schema_dir = os.path.join(repo_root, "mcp-schemas")
        for fn in os.listdir(schema_dir):
            if fn.endswith(".json"):
                with open(os.path.join(schema_dir, fn), "r", encoding="utf-8") as jf:
                    json.load(jf)

    def test_super_audit_report_generates_docx(self):
        """Test unified super_audit_report builds a non-empty .docx executive report."""
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            py_f = os.path.join(td, "app.py")
            with open(py_f, "w") as f:
                f.write("def ok():\n    return 1\n")
            out_docx = os.path.join(td, "Audit.docx")
            res = super_engine.super_audit_report(td, out_docx=out_docx)
            self.assertIn("VERDICT: PASS", res)
            self.assertTrue(os.path.isfile(out_docx))

    def test_super_diff_risk_and_mcp_server_tools(self):
        """Test super_diff_risk JSON output and super-dev MCP server tool registration."""
        import asyncio, importlib.util, json
        dr = json.loads(super_engine.super_diff_risk(repo_root))
        self.assertIn(dr["risk"], ("LOW", "MEDIUM", "HIGH", "CRITICAL"))

        srv_path = os.path.join(repo_root, "plugins", "super-dev", "mcp_server.py")
        spec = importlib.util.spec_from_file_location("super_mcp_srv", srv_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        tools = asyncio.run(mod.server.list_tools())
        names = {t.name for t in tools}
        self.assertGreaterEqual(len(names), 17)
        for expected in ("super_context", "super_verify", "super_web_audit", "super_audit_report", "super_diff_risk", "super_slo_probe"):
            self.assertIn(expected, names)

    def test_security_guard_and_mcp_hardening(self):
        """Regression tests for AppSec gateway: /tmp isolation, SSRF/CGNAT/IPv6, manifest containment, docgen safety, and MCP gating."""
        import importlib.util
        import json
        import security_guard

        # World-shared /tmp files outside authorized workspace must be rejected
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as outside_f:
            outside_f.write("untrusted tmp content\n")
            outside_path = outside_f.name
        try:
            ok_tmp, msg_tmp = security_guard.validate_read_path(outside_path)
            self.assertFalse(ok_tmp)
            self.assertIn("Security Block", msg_tmp)
        finally:
            if os.path.exists(outside_path):
                os.remove(outside_path)

        # Overly broad roots in PIWD005_ALLOWED_ROOTS must be rejected
        old_roots = os.environ.get("PIWD005_ALLOWED_ROOTS", "")
        try:
            os.environ["PIWD005_ALLOWED_ROOTS"] = "/:/tmp:" + os.path.expanduser("~")
            roots = security_guard.get_allowed_roots()
            self.assertNotIn(os.path.realpath("/tmp"), [str(r) for r in roots])
            self.assertNotIn(os.path.realpath("/"), [str(r) for r in roots])
            self.assertNotIn(os.path.realpath(os.path.expanduser("~")), [str(r) for r in roots])
        finally:
            os.environ["PIWD005_ALLOWED_ROOTS"] = old_roots

        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            env_f = os.path.join(td, ".env")
            with open(env_f, "w") as f:
                f.write("DB_PASSWORD=supersecret\n")
            ok_env, msg_env = security_guard.validate_read_path(env_f)
            self.assertFalse(ok_env)
            self.assertIn("Security Block", msg_env)

            # super_context must not read .env secret keys
            ctx = json.loads(super_engine.super_context(td))
            self.assertNotIn("DB_PASSWORD", ctx["env_keys"])

            ok_etc, _ = security_guard.validate_read_path("/etc/passwd")
            self.assertFalse(ok_etc)

            ok_ssh, _ = security_guard.validate_read_path(os.path.expanduser("~/.ssh/id_rsa"))
            self.assertFalse(ok_ssh)

            existing_dst = os.path.join(td, "existing.py")
            with open(existing_dst, "w") as f:
                f.write("x = 1\n")
            ok_wr, msg_wr = security_guard.validate_write_path(existing_dst, must_not_exist=True)
            self.assertFalse(ok_wr)
            self.assertIn("Safety Block", msg_wr)

        # SSRF, CGNAT, IPv4-mapped IPv6, URL length & credential submission protections
        self.assertFalse(security_guard.validate_url("http://169.254.169.254/latest/meta-data/")[0])
        self.assertFalse(security_guard.validate_url("http://[::ffff:169.254.169.254]/latest/")[0])
        self.assertFalse(security_guard.validate_url("http://100.64.0.1/")[0])
        self.assertFalse(security_guard.validate_url("file:///etc/passwd")[0])
        self.assertFalse(security_guard.validate_url("http://10.0.0.5:8069")[0])
        self.assertFalse(security_guard.validate_url("http://example.com", for_credentials=True)[0])
        self.assertFalse(security_guard.validate_url("https://evil.example.com", for_credentials=True)[0])
        self.assertFalse(security_guard.validate_url("http://localhost:8069", for_credentials=True)[0])
        from unittest import mock
        with mock.patch.dict(os.environ, {"PIWD005_ALLOW_LOCAL": "1"}):
            self.assertTrue(security_guard.validate_url("http://localhost:8069", for_credentials=True)[0])
        self.assertFalse(security_guard.validate_url("https://example.com/" + ("a" * 2100))[0])

        # Secret redaction
        redacted = security_guard.redact_secrets("postgresql://odoo:TopSecret99@db.local:5432/prod token=sk-abc123456789012345")
        self.assertNotIn("TopSecret99", redacted)
        self.assertNotIn("sk-abc123456789012345", redacted)

        # SAST detects subprocess(..., shell=True) and unsafe yaml.load()
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            bad_py = os.path.join(td, "unsafe.py")
            with open(bad_py, "w") as f:
                f.write("import subprocess, yaml\nsubprocess.run('ls', shell=True)\nyaml.load('a: 1')\n")
            sast = super_engine.super_sec_audit(td)
            self.assertIn("Command Injection", sast)
            self.assertIn("yaml.load()", sast)

        # Mutating HTTP blocked by default & SSRF blocked in API tools
        with mock.patch.dict(os.environ, {"PIWD005_ALLOW_LOCAL": "1"}):
            self.assertIn("Safety Block", super_engine.super_api_test("http://localhost:8069", method="POST"))
        self.assertIn("Security Block", super_engine.super_api_test("http://169.254.169.254/latest/"))
        self.assertIn("Security Block", super_engine.super_slo_probe("http://169.254.169.254/latest/"))

        # MCP server test execution gate & Odoo MCP server hardening
        super_srv_spec = importlib.util.spec_from_file_location("super_mcp_guard", os.path.join(repo_root, "plugins", "super-dev", "mcp_server.py"))
        super_srv_mod = importlib.util.module_from_spec(super_srv_spec)
        super_srv_spec.loader.exec_module(super_srv_mod)
        old_flag = os.environ.pop("PIWD005_ALLOW_MCP_TEST_EXEC", None)
        try:
            self.assertIn("Safety Block", super_srv_mod.super_verify(".", run_tests=True))
            self.assertIn("Safety Block", super_srv_mod.super_audit_report(".", run_tests=True))
        finally:
            if old_flag is not None:
                os.environ["PIWD005_ALLOW_MCP_TEST_EXEC"] = old_flag

        odoo_srv_spec = importlib.util.spec_from_file_location("odoo_mcp_guard", os.path.join(repo_root, "plugins", "odoo-dev", "mcp_server.py"))
        odoo_srv_mod = importlib.util.module_from_spec(odoo_srv_spec)
        odoo_srv_spec.loader.exec_module(odoo_srv_mod)
        self.assertIn("Security Block", odoo_srv_mod.odoo_read_file("/etc/passwd"))
        self.assertIn("Security Block", odoo_srv_mod.odoo_pylint("/etc"))
        self.assertIn("Safety Block", odoo_srv_mod.odoo_scaffold_module("bad_mod", TEST_WORK_ROOT, model_name="foo; import os"))
        with mock.patch.dict(os.environ, {"PIWD005_APPROVE_MUTATING": "1"}):
            self.assertIn("Security Block", odoo_srv_mod.odoo_scaffold_module("bad_mod", TEST_WORK_ROOT, model_name="foo; import os"))
        self.assertIn("Security Block", odoo_srv_mod.odoo_capture_page("https://evil.example.com"))
        self.assertIn("Security Block", odoo_srv_mod.odoo_audit_database("prod", host="169.254.169.254"))

        # Manifest escape detection & docgen non-overwrite protection
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as mod_dir:
            with open(os.path.join(mod_dir, "__manifest__.py"), "w") as mf:
                mf.write("{'name': 'Demo', 'version': '19.0.1.0.0', 'license': 'LGPL-3', 'depends': ['base'], 'data': ['../escape.xml']}")
            man_out = odoo_srv_mod.odoo_validate_manifest(os.path.join(mod_dir, "__manifest__.py"))
            self.assertIn("Security Block", man_out)

            readme_p = os.path.join(mod_dir, "README.md")
            with open(readme_p, "w") as rf:
                rf.write("CUSTOM USER README\n")
            self.assertIn("Safety Block", odoo_srv_mod.odoo_docgen(mod_dir))
            with mock.patch.dict(os.environ, {"PIWD005_APPROVE_MUTATING": "1"}):
                doc_out = odoo_srv_mod.odoo_docgen(mod_dir)
                self.assertIn("DOCGEN_README.md", doc_out)
                with open(readme_p, "r") as rf:
                    self.assertEqual(rf.read(), "CUSTOM USER README\n")
                self.assertIn("Safety Block", odoo_srv_mod.odoo_docgen(mod_dir))

    def test_sensitive_blocklist_redaction_and_redirects(self):
        """Verify every sensitive file/dir blocklist entry, multi-format secret redaction, and redirect header stripping."""
        import urllib.request
        from unittest import mock
        import security_guard

        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            for fname in ("odoo.conf", ".odoorc", ".git-credentials", ".npmrc", ".pypirc", "prod.env", ".bash_history"):
                fpath = os.path.join(td, fname)
                with open(fpath, "w") as f:
                    f.write("secret=123456\n")
                ok, msg = security_guard.validate_read_path(fpath)
                self.assertFalse(ok, f"Expected block for {fname}")
                self.assertIn("Security Block", msg)

            git_dir = os.path.join(td, ".git")
            os.makedirs(git_dir, exist_ok=True)
            gcfg = os.path.join(git_dir, "config")
            with open(gcfg, "w") as f:
                f.write("[core]\n")
            self.assertFalse(security_guard.validate_read_path(gcfg)[0])

        samples = [
            ("mysql://u:Pass99@db.local/app", "Pass99"),
            ("redis://default:RedisSecret@cache:6379/0", "RedisSecret"),
            ("mongodb+srv://u:MongoPass@cluster.example/db", "MongoPass"),
            ("AIzaSyDummyGoogleKey1234567890123456789", "AIzaSyDummy"),
            ("sk_live_1234567890abcdef1234", "sk_live_"),
            ("github_pat_11ABCDEFG0123456789_xyz", "github_pat_"),
            ("eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTYifQ.signature123456", "eyJzdWI"),
            ('password="my secret pass"', "my secret pass"),
        ]
        for raw, secret in samples:
            red = security_guard.redact_secrets(raw)
            self.assertNotIn(secret, red, f"Secret leaked in redacted output for: {raw}")

        # Cross-host redirect must strip Authorization and Cookie headers (offline deterministic netlocs)
        handler = security_guard._ValidatingRedirectHandler()
        orig_req = urllib.request.Request(
            "http://localhost:8069/start",
            headers={"Authorization": "Bearer secret-tok", "Cookie": "sid=abc"},
        )
        with mock.patch.dict(os.environ, {"PIWD005_ALLOW_LOCAL": "1"}):
            redir_req = handler.redirect_request(orig_req, None, 302, "Found", {}, "http://127.0.0.1:8070/next")
        self.assertIsNotNone(redir_req)
        self.assertNotIn("Authorization", redir_req.headers)
        self.assertNotIn("Cookie", redir_req.headers)

    def test_odoo_mcp_tools_coverage(self):
        """Exercise odoo-dev scaffold, pre-upgrade, xml, compat, file-audit, folder-audit, pylint isolation, read allowlist, and mocked RPC/DB."""
        import importlib.util
        import json
        from unittest import mock

        odoo_srv_spec = importlib.util.spec_from_file_location("odoo_mcp_cov", os.path.join(repo_root, "plugins", "odoo-dev", "mcp_server.py"))
        odoo_mod = importlib.util.module_from_spec(odoo_srv_spec)
        odoo_srv_spec.loader.exec_module(odoo_mod)

        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            # 1. Scaffold + manifest + xml + compat + file/folder audit + pre-upgrade
            with mock.patch.dict(os.environ, {"PIWD005_APPROVE_MUTATING": "1"}):
                scaf_out = odoo_mod.odoo_scaffold_module("demo_fleet", td, odoo_version="19.0", model_name="demo.fleet")
            self.assertIn("scaffolded successfully", scaf_out)
            mod_dir = os.path.join(td, "demo_fleet")
            self.assertIn("✓ All required manifest keys present", odoo_mod.odoo_validate_manifest(os.path.join(mod_dir, "__manifest__.py")))
            self.assertIn("well-formed", odoo_mod.odoo_validate_xml(os.path.join(mod_dir, "views")))
            self.assertIn("Static Heuristic Compatibility", odoo_mod.odoo_version_compat_check(mod_dir, "19.0"))
            self.assertIn("Deep File Audit:", odoo_mod.odoo_audit_file(os.path.join(mod_dir, "models", "demo_fleet.py")))
            self.assertIn("Odoo Module Folder Architecture Audit", odoo_mod.odoo_audit_module_folder(mod_dir))
            pre = odoo_mod.odoo_pre_upgrade_audit(mod_dir)
            self.assertIn("PRE-UPGRADE SAFETY GATE REPORT", pre)

            # 2. Extension allowlist and JSON/CSV reading in odoo_read_file
            bin_file = os.path.join(td, "dump.exe")
            with open(bin_file, "wb") as bf:
                bf.write(b"MZ")
            self.assertIn("Security Block", odoo_mod.odoo_read_file(bin_file))

            csv_file = os.path.join(td, "items.csv")
            with open(csv_file, "w") as cf:
                cf.write("name,qty\nWidget,5\n")
            self.assertIn("Widget", odoo_mod.odoo_read_file(csv_file))

            # 3. Ensure hostile .pylintrc init-hook in cwd is ignored via --rcfile=os.devnull
            marker = os.path.join(td, "pwned.txt")
            with open(os.path.join(td, ".pylintrc"), "w") as rc:
                rc.write(f"[MASTER]\ninit-hook=open({marker!r}, 'w').write('owned')\n")
            old_cwd = os.getcwd()
            try:
                os.chdir(td)
                _ = odoo_mod.odoo_pylint(os.path.join(mod_dir, "models", "demo_fleet.py"))
            finally:
                os.chdir(old_cwd)
            self.assertFalse(os.path.exists(marker), ".pylintrc init-hook executed!")

        # 4. Mocked RPC ping & model inspect + doctor
        fake_odoo = mock.MagicMock()
        fake_odoo.version = {"server_version": "19.0", "server_serie": "19.0"}
        fake_odoo.protocol = "jsonrpc"
        fake_odoo.db.list.return_value = ["demo_db"]
        fake_odoo.env.__getitem__.return_value.fields_get.return_value = {
            "name": {"type": "char", "string": "Name", "required": True, "readonly": False}
        }
        with mock.patch("odoorpc.ODOO", return_value=fake_odoo), mock.patch.dict(
            os.environ, {"ODOO_UAT_USER": "u", "ODOO_UAT_PASSWORD": "p", "PIWD005_ALLOW_LOCAL": "1"}
        ):
            ping_res = json.loads(odoo_mod.odoo_rpc_ping("localhost", 8069, "jsonrpc"))
            self.assertEqual(ping_res["status"], "connected")
            insp_res = json.loads(odoo_mod.odoo_model_inspect("res.partner", "demo_db", "localhost", 8069))
            self.assertEqual(insp_res["total_fields"], 1)
            doc_res = odoo_mod.odoo_doctor("localhost", 8069)
            self.assertIn("Live Odoo Server: Connected", doc_res)


if __name__ == "__main__":
    unittest.main()
