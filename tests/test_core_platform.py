import json
import os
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

from piwd005_core import audit_log, intelligence, memory, providers, router, sast, security  # noqa: E402

TEST_WORK_ROOT = str(security.get_private_tmp_dir())


class CorePlatformTests(unittest.TestCase):
    def test_provider_orchestration_routing_privacy_and_telemetry(self):
        orch = providers.ProviderOrchestrator(persist_telemetry=False)
        plan_reason = orch.select_chain(task_complexity="reasoning", preferred_provider="anthropic", min_context=100000)
        self.assertEqual(plan_reason["primary"]["provider"], "anthropic")
        self.assertGreaterEqual(len(plan_reason["fallbacks"]), 1)

        plan_local = orch.select_chain(task_complexity="balanced", privacy_mode="local_only")
        self.assertIsNotNone(plan_local["primary"])
        self.assertTrue(plan_local["primary"]["local_only"])
        self.assertEqual(plan_local["primary"]["provider"], "ollama")

        stat = orch.record_invocation("anthropic", "claude-haiku-4-5", latency_ms=120.5, input_tokens=1000, output_tokens=500, success=True)
        self.assertEqual(stat["calls"], 1)
        self.assertGreater(stat["total_cost_usd"], 0.0)

    def test_deep_project_intelligence_and_incremental_cache(self):
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            root = Path(td)
            (root / "pyproject.toml").write_text("dependencies = ['fastapi', 'torch', 'psycopg2-binary', 'redis']\n", encoding="utf-8")
            (root / "Dockerfile").write_text("FROM python:3.12-slim\nUSER app\n", encoding="utf-8")
            (root / "api.py").write_text(
                "from fastapi import FastAPI\n"
                "app = FastAPI()\n"
                "@app.get('/v1/orders')\n"
                "def list_orders(): return []\n",
                encoding="utf-8",
            )
            (root / "models.py").write_text(
                "class Order(Base):\n    pass\n",
                encoding="utf-8",
            )
            (root / "auth_guard.py").write_text("def check(): pass\n", encoding="utf-8")

            intel_1 = intelligence.analyze_project_intelligence(td)
            self.assertIn("FastAPI", intel_1["stacks"])
            self.assertIn("AI/ML", intel_1["stacks"])
            self.assertIn("PostgreSQL", intel_1["databases"])
            self.assertIn("Redis", intel_1["databases"])
            self.assertIn("Docker", intel_1["cloud_infra"])
            self.assertTrue(any("GET /v1/orders" in ep for ep in intel_1["api_endpoints"]))
            self.assertTrue(any("Order" in m for m in intel_1["db_models"]))
            self.assertIn("auth_guard.py", intel_1["security_boundaries"])
            self.assertEqual(intel_1["index_stats"]["cache_hits"], 0)

            intel_2 = intelligence.analyze_project_intelligence(td)
            self.assertEqual(intel_2["index_stats"]["cache_hits"], intel_2["index_stats"]["files_indexed"])

    def test_memory_provenance_and_verification_gate(self):
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            db = os.path.join(td, "eng_mem.db")
            with mock.patch.dict(os.environ, {"PIWD005_MEMORY_DB": db}):
                # Must block unverified suggestion from claiming verified=True
                blocked = memory.memory_save("Try cache", "Maybe Redis", kind="suggestion", provenance="chat", verified=True)
                self.assertIn("Safety Block", blocked)

                # Must block provenance-free verified write
                blocked2 = memory.memory_save("Fix lock", "Sort IDs", kind="fix", provenance="", verified=True)
                self.assertIn("Safety Block", blocked2)

                saved = json.loads(
                    memory.memory_save(
                        title="Sort IDs before FOR UPDATE",
                        content="Always sort record IDs to avoid PostgreSQL deadlocks.",
                        kind="fix",
                        scope="erp_core",
                        provenance="tests/test_lock.py",
                        confidence=0.8,
                        verified=False,
                    )
                )
                self.assertEqual(saved["verification_status"], "unverified")

                # Empty or unattested text-only evidence cannot promote to verified
                bad_prom = memory.memory_promote_verified(saved["id"], "ok")
                self.assertIn("Safety Block", bad_prom)
                unattested_prom = memory.memory_promote_verified(saved["id"], "pytest tests/test_lock.py -> 5 passed")
                self.assertIn("Safety Block", unattested_prom)

                # Once an actual passing execution attestation is recorded, promotion succeeds
                memory.record_execution_attestation("pytest tests/test_lock.py", exit_code=0, output_excerpt="5 passed", tool_name="pytest")
                good_prom = json.loads(memory.memory_promote_verified(saved["id"], "pytest tests/test_lock.py -> 5 passed"))
                self.assertEqual(good_prom["verification_status"], "verified")
                self.assertEqual(good_prom["evidence_type"], "tool_attested")

                res = json.loads(memory.memory_search("deadlocks", scope="erp_core"))
                self.assertEqual(res["count"], 1)
                self.assertEqual(res["results"][0]["verification_status"], "verified")

    def test_audit_log_redacts_and_records_events(self):
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            log_file = os.path.join(td, "audit.jsonl")
            with mock.patch.dict(os.environ, {"PIWD005_AUDIT_LOG": log_file, "PIWD005_DISABLE_AUDIT_LOG": "0"}):
                out = audit_log.audited_call(
                    "super_api_test",
                    "network",
                    lambda u: "ok",
                    "https://example.com/?token=xoxb-1234567890-abcdef123456",
                    target="https://example.com/?token=xoxb-1234567890-abcdef123456",
                )
                self.assertEqual(out, "ok")
            lines = Path(log_file).read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(lines), 1)
            rec = json.loads(lines[0])
            self.assertEqual(rec["tool"], "super_api_test")
            self.assertEqual(rec["tier"], "network")
            self.assertNotIn("xoxb-1234567890-abcdef123456", rec["target"])
            self.assertIn("Safety Block", audit_log.require_approval("drop_db"))

    def test_polyglot_sast_extended_and_router_model_plan(self):
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            root = Path(td)
            (root / "CMakeLists.txt").write_text("project(demo C)\n", encoding="utf-8")
            (root / "buf.c").write_text("void f(char *a, char *b){ gets(a); }\n", encoding="utf-8")
            (root / "srv.go").write_text('package main\nfunc f(){ exec.Command("sh", "-c", x); fmt.Sprintf("SELECT * FROM t") }\n', encoding="utf-8")
            (root / "net.dart").write_text('const u = "http://api.example.com/v1";\n', encoding="utf-8")
            (root / "ml.py").write_text("import torch\nm = torch.load('w.pt')\nDEBUG = True\n", encoding="utf-8")
            (root / "k8s.yaml").write_text("apiVersion: v1\nkind: Pod\nspec:\n  containers:\n  - securityContext:\n      privileged: true\n", encoding="utf-8")

            out = sast.run_sec_audit(td)
            for expected in (
                "C/C++ Unsafe Buffer Function",
                "Go Shell Command Injection",
                "Go SQL String Formatting",
                "Dart/Flutter Cleartext HTTP",
                "AI/ML Unsafe Model Load",
                "Django Debug Enabled",
                "Kubernetes Privileged Container",
            ):
                self.assertIn(expected, out)

            routed = json.loads(router.route_task("audit architecture security deadlock", td))
            self.assertEqual(routed["recommended_model_tier"], "reasoning")
            self.assertIsNotNone(routed["primary_model"])

    def test_installer_managed_block_install_and_uninstall_roundtrip(self):
        with tempfile.TemporaryDirectory() as fake_home:
            home_p = Path(fake_home)
            (home_p / ".claude").mkdir(parents=True)
            claude_md = home_p / ".claude" / "CLAUDE.md"
            claude_md.write_text("# Personal Custom Rules\nKeep my custom rule safe.\n", encoding="utf-8")

            env = dict(os.environ, HOME=fake_home, PIWD005_ALLOW_SYSTEM_PIP="1")
            # Simulate pre-installed core pieces + rules/uninstall script execution on isolated HOME
            # Test managed rule block & uninstall cleanup via install.sh --uninstall
            with mock.patch.dict(os.environ, env):
                # Install only rule/MCP/plugin paths quickly by creating dummy venv python symlink so install.sh uses current python without pip download
                venv_bin = home_p / ".local" / "share" / "piwd005-ai" / "venv" / "bin"
                venv_bin.mkdir(parents=True)
                os.symlink(sys.executable, venv_bin / "python3")

            # Use a fake pip-free python wrapper or test uninstall directly after copying
            res_dry = subprocess.run(
                [str(REPO_ROOT / "install.sh"), "--dry-run", "--pack", "core", "--with-rules", "--with-mcp-clients"],
                env=env,
                capture_output=True,
                text=True,
                timeout=20,
            )
            self.assertEqual(res_dry.returncode, 0, res_dry.stderr)
            self.assertIn("pack=core", res_dry.stdout)

            # Verify --uninstall cleans managed blocks while preserving personal notes in CLAUDE.md
            claude_md.write_text(
                "# Personal Custom Rules\nKeep my custom rule safe.\n\n"
                "<!-- BEGIN PIWD005-AI RULES -->\ntemp rule\n<!-- END PIWD005-AI RULES -->\n",
                encoding="utf-8",
            )
            res_un = subprocess.run(
                [str(REPO_ROOT / "install.sh"), "--uninstall"],
                env=env,
                capture_output=True,
                text=True,
                timeout=20,
            )
            self.assertEqual(res_un.returncode, 0, res_un.stderr)
            final_claude = claude_md.read_text(encoding="utf-8")
            self.assertIn("Keep my custom rule safe.", final_claude)
            self.assertNotIn("BEGIN PIWD005-AI RULES", final_claude)

    def test_mutation_probe_passes(self):
        proc = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "mutation_check.py")],
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("MUTATION PROBE SCORE: 6/6", proc.stdout)

    def test_live_provider_invocation_failover_and_mcp_gate(self):
        orch = providers.ProviderOrchestrator()
        dry = orch.invoke_model("Explain idempotency", task_complexity="fast", dry_run=True)
        self.assertEqual(dry["status"], "dry_run")
        self.assertTrue(dry["candidates"])

        # Failover test: first configured provider returns 500, second (gemini) succeeds
        fake_env = {"OPENAI_API_KEY": "unit-" + "openai-val", "GEMINI_API_KEY": "unit-" + "gemini-val"}
        call_urls = []

        def _fake_http(url, method="GET", headers=None, data=None, timeout=15, allow_mutating=False):
            call_urls.append(url)
            if "openai.com" in url:
                return (500, {}, '{"error": "overloaded"}')
            if "generativelanguage.googleapis.com" in url:
                return (200, {}, json.dumps({
                    "candidates": [{"content": {"parts": [{"text": "Use an Idempotency-Key header."}]}}],
                    "usageMetadata": {"promptTokenCount": 12, "candidatesTokenCount": 8},
                }))
            return (404, {}, "{}")

        with mock.patch.dict(os.environ, fake_env, clear=False):
            with mock.patch.object(security, "safe_http_request", side_effect=_fake_http):
                res = orch.invoke_model("Explain idempotency", task_complexity="fast", preferred_provider="openai")
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["provider"], "gemini")
        self.assertIn("Idempotency-Key", res["content"])
        self.assertGreaterEqual(len(call_urls), 2)

        # MCP super_model_route blocks remote billed invoke unless PIWD005_ALLOW_MODEL_EXEC=1
        import importlib.util
        spec = importlib.util.spec_from_file_location("test_super_mcp", str(REPO_ROOT / "plugins" / "super-dev" / "mcp_server.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        blocked = mod.super_model_route(prompt="Hello", execute=True, privacy_mode="standard")
        self.assertIn("Safety Block", blocked)

    def test_chromium_dns_pinning_env_scrubbing_taint_sast_and_symbols(self):
        import socket
        with mock.patch.object(
            security,
            "_ORIG_GETADDRINFO",
            return_value=[(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", ("93.184.216.34", 0))],
        ):
            args = security.build_chromium_egress_args("https://example.com/app")
        self.assertIn("--disable-quic", args)
        self.assertTrue(any("--host-resolver-rules=MAP example.com 93.184.216.34,MAP * ~NOTFOUND" == a for a in args))

        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "sk-secret", "PGPASSWORD": "dbpw", "PATH": os.environ.get("PATH", "")}):
            scrubbed = security.sanitized_subprocess_env()
        self.assertNotIn("OPENAI_API_KEY", scrubbed)
        self.assertNotIn("PGPASSWORD", scrubbed)
        self.assertIn("PATH", scrubbed)

        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            bad_py = Path(td) / "taint_app.py"
            bad_py.write_text(
                "def handler(request, cur, flask):\n"
                "    uid = request.args.get('id')\n"
                "    q = f'SELECT * FROM users WHERE id = {uid}'\n"
                "    cur.execute(q)\n"
                "    tpl = request.form['name']\n"
                "    return flask.render_template_string(tpl)\n\n"
                "class AuditTarget:\n"
                "    pass\n",
                encoding="utf-8",
            )
            audit_out = sast.run_sec_audit(str(bad_py))
            self.assertIn("Tainted SQL Injection", audit_out)
            self.assertIn("Template Injection (SSTI)", audit_out)

            intel = intelligence.analyze_project_intelligence(td)
            self.assertTrue(any("def handler(request, cur, flask)" in s for s in intel["symbol_index"]))
            self.assertTrue(any("class AuditTarget" in s for s in intel["symbol_index"]))


if __name__ == "__main__":
    unittest.main()
