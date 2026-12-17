#!/usr/bin/env python3
"""Targeted regression tests for security boundaries, attestation integrity, verifier resilience, provider telemetry, and doc sync."""

import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from piwd005_core import memory, providers, security, verifier  # noqa: E402

TEST_WORK_ROOT = Path(os.path.expanduser("~/.local/share/piwd005-ai/test_runs"))
TEST_WORK_ROOT.mkdir(parents=True, exist_ok=True)


class SecurityAndRegressionTests(unittest.TestCase):
    def test_cross_project_attestation_and_empty_suite_blocked(self):
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            db = os.path.join(td, "mem.db")
            proj_a = os.path.join(td, "proj_a")
            proj_b = os.path.join(td, "proj_b")
            os.makedirs(proj_a)
            os.makedirs(proj_b)
            (Path(proj_b) / "notes.txt").write_text("no tests here\n", encoding="utf-8")

            with mock.patch.dict(
                os.environ,
                {"PIWD005_MEMORY_DB": db, "PIWD005_ALLOW_TEST_EXEC": "1", "PIWD005_ALLOWED_ROOTS": str(TEST_WORK_ROOT)},
            ):
                # Passing pytest in proj_a must NEVER verify a claim in proj_b
                memory.record_execution_attestation("pytest tests/test_auth.py", exit_code=0, project_path=proj_a, output_excerpt="4 passed", tool_name="pytest")
                rec_b = json.loads(memory.memory_record_fix("Auth fix", "Validate JWT", project_path=proj_b, evidence="pytest tests/test_auth.py -> passed"))
                self.assertEqual(rec_b["verification_status"], "claimed")

                # super_verify --run-tests with NO runnable test suite must NOT attest --run-tests=True
                ver_empty = verifier.super_verify(proj_b, run_tests=True)
                self.assertIn("No runnable test suite detected", ver_empty)
                with memory.open_db(db) as (conn, _):
                    rows = conn.execute("SELECT command FROM execution_attestations ORDER BY id DESC").fetchall()
                    cmds = [r["command"] for r in rows]
                self.assertFalse(any("--run-tests=True" in c for c in cmds), cmds)

    def test_verifier_scanner_timeout_sqlite_uri_quoting_and_bwrap_binds(self):
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td, mock.patch.dict(
            os.environ, {"PIWD005_ALLOWED_ROOTS": str(TEST_WORK_ROOT)}
        ):
            py_f = Path(td) / "ok.py"
            py_f.write_text("def add(x: int) -> int:\n    return x + 1\n", encoding="utf-8")

            with mock.patch.object(verifier, "_find_tool", side_effect=lambda name: "/usr/bin/ruff" if name == "ruff" else None), mock.patch.object(
                subprocess, "run", side_effect=subprocess.TimeoutExpired(cmd="ruff", timeout=30)
            ):
                out = verifier.super_verify(td, run_tests=False)
                self.assertIn("ruff: FAIL (timed out after 30s)", out)
                self.assertIn("OVERALL VERIFY VERDICT: FAIL", out)

            # SQLite path containing ?, #, and % must work with read-only URI quoting
            tricky_db = Path(td) / "my?db#1%test.sqlite"
            conn = sqlite3.connect(str(tricky_db))
            conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY)")
            conn.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id))")
            conn.commit()
            conn.close()
            db_res = verifier.super_db_check(str(tricky_db))
            self.assertIn("Unindexed FKs: ['orders.user_id']", db_res)

            # bwrap command must include sys.prefix so venvs under ~/.local work
            bcmd = verifier._build_bwrap_cmd(td, ["pytest", "-q"])
            self.assertIn("bwrap", bcmd)
            self.assertIn(sys.prefix, bcmd)

    def test_security_pwd_preserved_proxy_disabled_and_ssrf_redirects(self):
        # PWD preserved, *_PWD and API keys stripped
        with mock.patch.dict(os.environ, {"PWD": "/home/demo/app", "DB_PWD": "secret123", "OPENAI_API_KEY": "sk-test123"}, clear=False):
            env = security.sanitized_subprocess_env()
            self.assertEqual(env.get("PWD"), "/home/demo/app")
            self.assertNotIn("DB_PWD", env)
            self.assertNotIn("OPENAI_API_KEY", env)

        # Path traversal and symlink outside approved roots blocked
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            self.assertFalse(security.validate_read_path(os.path.join(td, "..", "..", "etc", "passwd"))[0])
            link_p = os.path.join(td, "sym_shadow")
            os.symlink("/etc/shadow", link_p)
            self.assertFalse(security.validate_read_path(link_p)[0])

        # Localhost blocked by default; PIWD005_LOCAL_PORTS allows only listed port
        self.assertFalse(security.validate_url("http://127.0.0.1:8080/admin")[0])
        with mock.patch.dict(os.environ, {"PIWD005_LOCAL_PORTS": "8000"}):
            self.assertTrue(security.validate_url("http://127.0.0.1:8000/health")[0])
            self.assertFalse(security.validate_url("http://127.0.0.1:8080/admin")[0])

        # safe_http_request disables ProxyHandler and blocks redirect to metadata IP
        seen_handlers = []

        class _FakeResp:
            status = 200
            headers = {"Content-Type": "application/json"}

            def read(self, _n):
                return b'{"ok":true}'

            def __enter__(self):
                return self

            def __exit__(self, *_a):
                return False

        class _FakeOpener:
            def open(self, _req, timeout=15):
                return _FakeResp()

        def _fake_build_opener(*handlers):
            seen_handlers.extend(handlers)
            return _FakeOpener()

        import urllib.request
        with mock.patch.dict(os.environ, {"HTTP_PROXY": "http://169.254.169.254:8080"}), mock.patch.object(
            security, "_ORIG_GETADDRINFO", return_value=[(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", ("93.184.216.34", 0))]
        ), mock.patch.object(urllib.request, "build_opener", side_effect=_fake_build_opener):
            st, _, _ = security.safe_http_request("https://example.com/")
            self.assertEqual(st, 200)
        self.assertTrue(any(isinstance(h, urllib.request.ProxyHandler) and h.proxies == {} for h in seen_handlers))

        # Redirect to metadata IP must be blocked
        redir = security._ValidatingRedirectHandler()
        orig = urllib.request.Request("https://example.com/")
        with self.assertRaises(urllib.error.URLError):
            redir.redirect_request(orig, None, 302, "Found", {}, "http://169.254.169.254/latest/meta-data/")

    def test_provider_telemetry_persistence_backoff_and_stale_catalog_warning(self):
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            db = os.path.join(td, "tel.db")
            stale_cfg = Path(td) / "stale_models.json"
            stale_cfg.write_text(
                json.dumps(
                    {
                        "catalog_updated": "2020-01-01",
                        "max_age_days": 30,
                        "models": [
                            {
                                "provider": "openai",
                                "model": "gpt-4o-mini",
                                "tier": "fast",
                                "context_window": 128000,
                                "input_cost_per_1m": 0.15,
                                "output_cost_per_1m": 0.6,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            with mock.patch.dict(os.environ, {"PIWD005_MEMORY_DB": db, "PIWD005_PROVIDER_CONFIG": str(stale_cfg)}):
                orch1 = providers.ProviderOrchestrator()
                plan = orch1.select_chain(task_complexity="fast")
                self.assertTrue(plan.get("catalog_warnings"))
                self.assertEqual(plan["policy"]["retry_policy"]["base_delay_s"], providers.RETRY_BASE_DELAY_S)
                self.assertEqual(plan["policy"]["retry_policy"]["max_delay_s"], providers.RETRY_MAX_DELAY_S)
                orch1.record_invocation("openai", "gpt-4o-mini", latency_ms=25.0, input_tokens=1000, output_tokens=500, success=True)

                # New instance must restore persisted telemetry
                orch2 = providers.ProviderOrchestrator()
                self.assertIn("openai:gpt-4o-mini", orch2.telemetry)
                self.assertEqual(orch2.telemetry["openai:gpt-4o-mini"].calls, 1)
                self.assertGreater(orch2.telemetry["openai:gpt-4o-mini"].total_cost_usd, 0.0)

    def test_installer_uninstall_cleans_path_venv_and_docs_and_sync_docs_passes(self):
        with tempfile.TemporaryDirectory() as fake_home:
            hp = Path(fake_home)
            bashrc = hp / ".bashrc"
            bashrc.write_text('export PATH="$HOME/custom:$PATH"\nexport PATH="$HOME/.local/bin:$PATH"  # Added by piwd005-Ai\n', encoding="utf-8")
            (hp / ".local" / "share" / "piwd005-ai" / "venv").mkdir(parents=True)
            (hp / ".local" / "share" / "piwd005-ai" / "docs").mkdir(parents=True)
            (hp / ".gemini" / "config" / "docs").mkdir(parents=True)
            (hp / ".gemini" / "config" / "docs" / "PRINCIPAL_ENGINEERING_LAWS.md").write_text("laws\n", encoding="utf-8")
            (hp / ".gemini" / "antigravity" / "mcp" / "super-dev").mkdir(parents=True)
            (hp / ".codex").mkdir(parents=True)
            (hp / ".codex" / "mcp_servers.piwd005.toml").write_text("[mcp_servers.super-dev]\n", encoding="utf-8")

            with mock.patch.dict(os.environ, {"HOME": fake_home}):
                res = subprocess.run(["bash", str(REPO_ROOT / "install.sh"), "--uninstall"], capture_output=True, text=True, check=True)
            self.assertIn("Preserved intentionally", res.stdout)
            self.assertEqual(bashrc.read_text(encoding="utf-8"), 'export PATH="$HOME/custom:$PATH"\n')
            self.assertFalse((hp / ".local" / "share" / "piwd005-ai" / "venv").exists())
            self.assertFalse((hp / ".local" / "share" / "piwd005-ai" / "docs").exists())
            self.assertFalse((hp / ".gemini" / "antigravity" / "mcp" / "super-dev").exists())
            self.assertFalse((hp / ".codex" / "mcp_servers.piwd005.toml").exists())

        doc_chk = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_docs.py"), "--check"], capture_output=True, text=True, timeout=20)
        self.assertEqual(doc_chk.returncode, 0, doc_chk.stdout + doc_chk.stderr)


if __name__ == "__main__":
    unittest.main()
