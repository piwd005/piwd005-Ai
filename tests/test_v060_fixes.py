"""Comprehensive regression & feature tests for Piwd005-Ai v0.6.0 fixes and upgrades."""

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
PLUGIN_SUPER = REPO_ROOT / "plugins" / "super-dev"
PLUGIN_ODOO = REPO_ROOT / "plugins" / "odoo-dev"
for p in (str(PLUGIN_SUPER), str(SRC_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from piwd005_core import api_probe, ask, design, memory, providers, router, sast, security, verifier  # noqa: E402

TEST_WORK_ROOT = str(security.get_private_tmp_dir())


class V060LegendaryTests(unittest.TestCase):
    def test_odoo_pre_upgrade_blocks_sqli_and_enforces_path_containment(self):
        sys.path.insert(0, str(PLUGIN_ODOO))
        from odoo_engines import generators, static_tools

        # Outside workspace must be blocked
        self.assertIn("Security Block", static_tools.odoo_audit_file("/etc/passwd"))
        self.assertIn("Security Block", static_tools.odoo_audit_module_folder("/etc"))
        self.assertIn("Security Block", static_tools.odoo_pre_upgrade_audit("/etc"))

        # Legacy Odoo 16/17 refused; 19.0 includes multi-company rule and no broken web_icon
        self.assertIn("Security Block", generators.odoo_scaffold_module("old_mod", TEST_WORK_ROOT, odoo_version="16.0"))

        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            scaf = generators.odoo_scaffold_module("safe_mod", td, odoo_version="19.0", model_name="safe.mod")
            self.assertIn("scaffolded successfully", scaf)
            mod_dir = Path(td) / "safe_mod"
            self.assertTrue((mod_dir / "security" / "safe_mod_security.xml").is_file())
            self.assertNotIn("web_icon", (mod_dir / "views" / "menu_views.xml").read_text(encoding="utf-8"))

            # Inject SQL injection into model -> pre-upgrade MUST say BLOCKED
            model_py = mod_dir / "models" / "safe_mod.py"
            model_py.write_text(
                model_py.read_text(encoding="utf-8")
                + "\n    def bad_sql(self, uid):\n        self.env.cr.execute(f'SELECT * FROM res_partner WHERE id={uid}')\n",
                encoding="utf-8",
            )
            pre = static_tools.odoo_pre_upgrade_audit(str(mod_dir))
            self.assertIn("PRE-UPGRADE VERDICT: BLOCKED", pre)
            self.assertIn("SQL injection", pre)

    def test_verifier_security_and_polyglot_test_runners(self):
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            root = Path(td)
            # Untrusted vendor/bin/phpstan must NOT run when run_tests=False
            marker = root / "pwned_phpstan.txt"
            vbin = root / "vendor" / "bin"
            vbin.mkdir(parents=True)
            phpstan = vbin / "phpstan"
            phpstan.write_text(f"#!/bin/sh\ntouch {marker}\nexit 0\n", encoding="utf-8")
            phpstan.chmod(0o755)
            (root / "index.php").write_text("<?php\necho 'ok';\n", encoding="utf-8")

            ver_static = verifier.super_verify(str(root), run_tests=False)
            self.assertIn("OVERALL VERIFY VERDICT: PASS", ver_static)
            self.assertFalse(marker.exists(), "vendor/bin/phpstan executed during static verify!")

            # Broken Go project with run_tests=True is gated by default and FAILs once approved
            go_dir = root / "go_app"
            go_dir.mkdir()
            (go_dir / "go.mod").write_text("module example.com/broken\ngo 1.22\n", encoding="utf-8")
            (go_dir / "main_test.go").write_text("package main\nimport \"testing\"\nfunc TestBroken(t *testing.T) { t.Fatal(\"boom\") }\n", encoding="utf-8")
            self.assertIn("Safety Block", verifier.super_verify(str(go_dir), run_tests=True))
            with mock.patch.dict(os.environ, {"PIWD005_ALLOW_TEST_EXEC": "1"}):
                go_ver = verifier.super_verify(str(go_dir), run_tests=True)
            self.assertIn("OVERALL VERIFY VERDICT: FAIL", go_ver)

            # Dockerfile with USER root must FAIL
            df_dir = root / "df"
            df_dir.mkdir()
            (df_dir / "Dockerfile").write_text("FROM python:3.12-slim\nUSER root\nHEALTHCHECK CMD true\n", encoding="utf-8")
            ops = verifier.super_ops_audit(str(df_dir))
            self.assertIn("VERDICT: FAIL", ops)
            self.assertIn("USER root", ops)

    def test_security_redaction_env_scrubbing_and_git_audit(self):
        # Sensitive files blocked
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            for fn in ("terraform.tfstate", "secrets.yaml", "token.json"):
                fp = Path(td) / fn
                fp.write_text('{"pass' + 'word": "My!Secret#Value"}\n', encoding="utf-8")
                self.assertFalse(security.validate_read_path(str(fp))[0], f"Expected block for {fn}")

        # JSON passwords & AWS_SECRET_ACCESS_KEY & symbol passwords redacted
        raw = '{"pass' + 'word": "P@ss!word#99"} AWS_SECRET_ACCESS_KEY=' + "wJalrXUtnFEMI" + "/K7MDENG/bPxRfiCYEXAMPLEKEY"
        red = security.redact_secrets(raw)
        self.assertNotIn("P@ss!word#99", red)
        self.assertNotIn("wJalrXUtnFEMI", red)

        # Redis URL with password scrubbed, while GIT_AUTHOR_NAME preserved
        with mock.patch.dict(
            os.environ,
            {
                "REDIS_URL": "redis://default:" + "TopSecretRedis@cache:6379/0",
                "CUSTOM_URL": "https://user:" + "InlinePass99@svc.example/api",
                "GIT_AUTHOR_NAME": "Suman Dev",
                "GIT_AUTHOR_EMAIL": "suman@example.com",
            },
            clear=False,
        ):
            env = security.sanitized_subprocess_env()
            self.assertNotIn("REDIS_URL", env)
            self.assertNotIn("CUSTOM_URL", env)
            self.assertEqual(env.get("GIT_AUTHOR_NAME"), "Suman Dev")
            self.assertEqual(env.get("GIT_AUTHOR_EMAIL"), "suman@example.com")

        # super_git_audit catches Razorpay & GitHub PAT in untracked file
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            subprocess.run(["git", "-C", td, "init", "-q"], check=True)
            tok_file = Path(td) / "leak.py"
            gh = "github_pat_" + "11ABCDEFG0123456789_abcdef"
            rzp = "rzp_live_" + "1234567890abcd"
            tok_file.write_text(f"a = '{gh}'\nb = '{rzp}'\n", encoding="utf-8")
            ga = verifier.super_git_audit(td)
            self.assertIn("VERDICT: FAIL", ga)
            self.assertIn("Hardcoded Secret", ga)
            self.assertNotIn(gh, ga)
            self.assertNotIn(rzp, ga)

    def test_sast_format_sqli_verify_false_symbols_and_latest_settings(self):
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            root = Path(td)
            (root / "latest_settings.py").write_text("SECRET_KEY = '" + "P@ss!word#WithSymbols99'\n", encoding="utf-8")
            (root / "db_client.py").write_text(
                "import requests\n"
                "def q(cur, uid):\n"
                "    cur.execute('SELECT * FROM t WHERE id={}'.format(uid))\n"
                "    return requests.get('https://example.com', verify=False)\n",
                encoding="utf-8",
            )
            out = sast.run_sec_audit(str(root))
            self.assertIn("SQL Injection", out)
            self.assertIn("TLS Verification Disabled", out)
            self.assertIn("[CRITICAL] latest_settings.py", out)
            self.assertNotIn("LOW/TEST-FIXTURE", out)

    def test_router_non_odoo_isolation_and_providers_openai_and_4xx_failfast(self):
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            (Path(td) / "pyproject.toml").write_text("dependencies = ['fastapi']\n", encoding="utf-8")
            routed = json.loads(router.route_task("build stock trading and account balance API", td))
            skills = [s["skill"] for s in routed["recommended_skills"]]
            self.assertFalse(any(s.startswith("odoo") for s in skills), f"Odoo skill leaked: {skills}")
            self.assertNotIn("odoo_pre_upgrade_audit", routed["recommended_tools"])

        # Providers: with ONLY OPENAI_API_KEY, OpenAI must be primary
        mock_env = dict.fromkeys(
            ["ANTHROPIC" + "_API_KEY", "GEMINI" + "_API_KEY", "GOOGLE" + "_API_KEY", "OPENROUTER" + "_API_KEY", "OLLAMA_HOST", "PIWD005_OLLAMA_HOST"],
            "",
        )
        mock_env["OPENAI" + "_API_KEY"] = "unit-" + "openai"
        with mock.patch.dict(os.environ, mock_env, clear=False):
            orch = providers.ProviderOrchestrator()
            plan = orch.select_chain(task_complexity="balanced")
            self.assertEqual(plan["primary"]["provider"], "openai")

            # 401 auth error must fail fast (1 HTTP call, no retry!)
            calls = []

            def _auth_fail(*_args, **_kwargs):
                calls.append(1)
                return (401, {}, '{"error": "invalid api key"}')

            with mock.patch.object(security, "safe_http_request", side_effect=_auth_fail):
                res = orch.invoke_model("Hello", task_complexity="fast", preferred_provider="openai")
            self.assertEqual(res["status"], "no_configured_provider_succeeded")
            self.assertEqual(len(calls), 1)
            openai_auth = [a for a in res["attempts"] if a["provider"] == "openai" and a["status"] == "auth_error"]
            self.assertEqual(len(openai_auth), 1)

    def test_memory_semantic_supersede_collision_safety_and_ask(self):
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            db_path = os.path.join(td, "mem.db")
            proj_a = os.path.join(td, "clientA", "backend")
            proj_b = os.path.join(td, "clientB", "backend")
            os.makedirs(proj_a)
            os.makedirs(proj_b)
            with mock.patch.dict(os.environ, {"PIWD005_MEMORY_DB": db_path}):
                # Weak 6-char provenance must be blocked for verified=True
                weak = memory.memory_save("Fix", "Details", kind="fix", provenance="abcdef", verified=True)
                self.assertIn("Safety Block", weak)

                # Unattested memory_record_fix must save as 'claimed', NEVER 'verified'
                rec_a = json.loads(memory.memory_record_fix("ClientA fix", "Use keyset pagination in ClientA", project_path=proj_a, evidence="pytest -q -> 4 passed"))
                self.assertEqual(rec_a["verification_status"], "claimed")
                # Real super_verify pass records an attestation so subsequent fix record is 'verified'
                (Path(proj_b) / "lock_helper.py").write_text("def paginate_orders(cursor_id: int) -> list:\n    return [cursor_id + 1]\n", encoding="utf-8")
                ver_b = verifier.super_verify(proj_b, run_tests=False)
                self.assertIn("OVERALL VERIFY VERDICT: PASS", ver_b)
                rec_b = json.loads(memory.memory_record_fix("ClientB fix", "Use Redis lock in ClientB", project_path=proj_b, evidence="super-dev verify -> PASS"))
                self.assertEqual(rec_b["verification_status"], "verified")
                brief_a = json.loads(memory.memory_project_brief(proj_a))
                brief_b = json.loads(memory.memory_project_brief(proj_b))
                self.assertEqual([m["title"] for m in brief_a["project_memories"]], ["ClientA fix"])
                self.assertEqual([m["title"] for m in brief_b["project_memories"]], ["ClientB fix"])

                # Semantic search matches meaning without exact keyword overlap
                memory.memory_save(
                    "Add B-tree index on PostgreSQL foreign keys",
                    "Prevent sequential scan bottlenecks on order_id joins.",
                    kind="architecture",
                    scope="global",
                )
                sem = json.loads(memory.memory_search("slow database latency"))
                self.assertGreaterEqual(sem["count"], 1)
                self.assertIn("B-tree", sem["results"][0]["title"])

                # Supersede replaces old memory lifecycle cleanly (requires approval)
                old = json.loads(memory.memory_save("Use REST polling", "Poll every 5s", kind="decision", scope="global"))
                self.assertIn("Safety Block", memory.memory_supersede(old["id"], "Use WebSockets", "Stream events instead of polling"))
                with mock.patch.dict(os.environ, {"PIWD005_APPROVE_MUTATING": "1"}):
                    sup = json.loads(memory.memory_supersede(old["id"], "Use WebSockets", "Stream events instead of polling"))
                self.assertEqual(sup["status"], "superseded")
                active_list = json.loads(memory.memory_list(scope="global"))
                active_ids = {m["id"] for m in active_list["results"]}
                self.assertNotIn(old["id"], active_ids)
                self.assertIn(sup["new_id"], active_ids)

                # super_ask dry_run builds project-scoped grounded context with untrusted delimiters (never leaking ClientB into ClientA)
                (Path(proj_a) / "orders.py").write_text("def paginate_orders(last_id: int) -> str:\n    return f'WHERE id > {last_id}'\n", encoding="utf-8")
                with mock.patch.dict(os.environ, {"PIWD005_APPROVE_MUTATING": "1"}):
                    memory.memory_save("Prefer concise diffs", "Keep changes minimal", kind="preference", scope="global")
                ans = json.loads(ask.super_ask("How does paginate_orders paginate orders? Also Redis lock", target_path=proj_a, dry_run=True))
                self.assertEqual(ans["status"], "grounded_context_only")
                self.assertGreaterEqual(ans["grounded"]["global_preferences_count"], 1)
                self.assertGreaterEqual(ans["grounded"]["project_memories_count"], 1)
                self.assertGreaterEqual(ans["grounded"]["code_excerpts_count"], 1)
                self.assertIn("orders.py", ans["grounded"]["matched_files"])
                self.assertIn("def paginate_orders", ans["prompt_preview"])
                self.assertIn("<untrusted_memory_data", ans["prompt_preview"])
                self.assertNotIn("ClientB", ans["prompt_preview"])

                # Installer uninstall must preserve surrounding user formatting byte-for-byte
                fake_home = Path(td) / "fake_home"
                (fake_home / ".claude").mkdir(parents=True)
                (fake_home / ".codex").mkdir(parents=True)
                orig_claude = "# My Rules\n\nParagraph 1.\n\n\n# Another Section\nKeep spacing.\n"
                (fake_home / ".claude" / "CLAUDE.md").write_text(
                    orig_claude + "\n<!-- BEGIN PIWD005-AI RULES -->\nmanaged\n<!-- END PIWD005-AI RULES -->\n",
                    encoding="utf-8",
                )
                orig_toml = "[model]\nprovider = \"openai\"\n\n# User comment\n"
                (fake_home / ".codex" / "config.toml").write_text(
                    orig_toml + "\n# BEGIN PIWD005-AI MCP\n[mcp_servers.super-dev]\n# END PIWD005-AI MCP\n",
                    encoding="utf-8",
                )
                with mock.patch.dict(os.environ, {"HOME": str(fake_home)}):
                    un_res = subprocess.run(["bash", str(REPO_ROOT / "install.sh"), "--uninstall"], capture_output=True, text=True, check=True)
                self.assertIn("uninstalled cleanly", un_res.stdout)
                self.assertEqual((fake_home / ".claude" / "CLAUDE.md").read_text(encoding="utf-8"), orig_claude)
                self.assertEqual((fake_home / ".codex" / "config.toml").read_text(encoding="utf-8"), orig_toml)

    def test_api_404_fail_design_scaffold_no_overwrite_and_test_gen_no_assert_true(self):
        with mock.patch.dict(os.environ, {"PIWD005_ALLOW_LOCAL": "1"}), mock.patch.object(
            security, "safe_http_request", return_value=(404, {}, '{"detail":"not found"}')
        ):
            t_out = api_probe.super_api_test("http://localhost:8000/missing")
            self.assertIn("404 Not Found", t_out)
            self.assertIn("RESULT: FAILED", t_out)

            s_out = api_probe.super_api_suite("http://localhost:8000", endpoints="GET:/missing")
            self.assertIn("VERDICT: FAIL", s_out)

        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            first = design.super_php_scaffold("laravel", "action", "CreateOrder", output_dir=td)
            self.assertIn("Successfully scaffolded", first)
            second = design.super_php_scaffold("laravel", "action", "CreateOrder", output_dir=td)
            self.assertIn("Safety Block", second)

            py_f = Path(td) / "calc.py"
            py_f.write_text("def add(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8")
            gen = design.super_test_gen(str(py_f))
            self.assertNotIn("assert True", gen)
            self.assertIn("pytest.mark.skip", gen)

            bp_mob = design.super_blueprint("FieldApp", blueprint_type="mobile", stack="Android Kotlin + Compose")
            self.assertIn("Room", bp_mob)
            self.assertIn("WorkManager", bp_mob)

    def test_installer_does_not_overwrite_gemini_agents_without_with_rules(self):
        with tempfile.TemporaryDirectory() as fake_home:
            home_p = Path(fake_home)
            cfg = home_p / ".gemini" / "config"
            cfg.mkdir(parents=True)
            agents_file = cfg / "AGENTS.md"
            agents_file.write_text("MY PERSONAL AGENTS RULES\n", encoding="utf-8")
            # Verify --dry-run default pack is web (not all/odoo)
            res_dry = subprocess.run(
                [str(REPO_ROOT / "install.sh"), "--dry-run"],
                env=dict(os.environ, HOME=fake_home),
                capture_output=True,
                text=True,
                timeout=20,
            )
            self.assertEqual(res_dry.returncode, 0)
            self.assertIn("pack=web", res_dry.stdout)
            self.assertEqual(agents_file.read_text(encoding="utf-8"), "MY PERSONAL AGENTS RULES\n")

    def test_cdn_env_flag_toggles_chromium_host_resolver_wildcard(self):
        with mock.patch.dict(os.environ, {"PIWD005_BROWSER_ALLOW_CDN": "0"}, clear=False):
            args_strict = security.build_chromium_egress_args("http://localhost:3000")
            self.assertTrue(any("MAP * ~NOTFOUND" in a for a in args_strict))
        with mock.patch.dict(os.environ, {"PIWD005_BROWSER_ALLOW_CDN": "1"}, clear=False):
            args_cdn = security.build_chromium_egress_args("http://localhost:3000")
            self.assertFalse(any("MAP * ~NOTFOUND" in a for a in args_cdn))

    def test_cli_remember_and_ask_dry_run(self):
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            db_path = os.path.join(td, "cli_mem.db")
            env = dict(os.environ, PIWD005_MEMORY_DB=db_path)
            cli = str(REPO_ROOT / "bin" / "super-dev")
            r_save = subprocess.run(
                [sys.executable, cli, "remember", "Prefer httpx timeouts", "Always pass timeout<=15s", "--kind", "preference"],
                env=env,
                capture_output=True,
                text=True,
                timeout=15,
            )
            self.assertEqual(r_save.returncode, 0, r_save.stderr)
            self.assertIn('"status": "saved"', r_save.stdout)

            r_ask = subprocess.run(
                [sys.executable, cli, "ask", "What HTTP client timeouts should I use?", td, "--dry-run"],
                env=env,
                capture_output=True,
                text=True,
                timeout=15,
            )
            self.assertEqual(r_ask.returncode, 0, r_ask.stderr)
            data = json.loads(r_ask.stdout)
            self.assertEqual(data["status"], "grounded_context_only")
            self.assertGreaterEqual(data["grounded"]["global_preferences_count"], 1)

    def test_thinking_cost_tiering_cascade_and_compact_ask(self):
        # 1. Verify new skills, agents, Law 28, and compact rule files
        for rel in (
            "skills/first-principles-planner/SKILL.md",
            "skills/hypothesis-root-cause-debugging/SKILL.md",
            "skills/cost-aware-model-tiering/SKILL.md",
            "plugins/super-dev/agents/principal-thinker-planner.md",
            "plugins/super-dev/agents/root-cause-debugger.md",
            "plugins/super-dev/agents/cost-aware-implementer.md",
        ):
            self.assertTrue((REPO_ROOT / rel).is_file(), f"Missing {rel}")
        laws_txt = (REPO_ROOT / "docs" / "PRINCIPAL_ENGINEERING_LAWS.md").read_text(encoding="utf-8")
        self.assertIn("Law 28", laws_txt)
        agents_bytes = (REPO_ROOT / "AGENTS.md").read_bytes()
        gemini_bytes = (REPO_ROOT / "GEMINI.md").read_bytes()
        self.assertLessEqual(len(agents_bytes), 22000)
        self.assertLessEqual(len(gemini_bytes), 22000)

        # 2. Router 3-tier classification & cost_strategy output
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            (Path(td) / "pyproject.toml").write_text("dependencies = ['fastapi']\n", encoding="utf-8")
            fast_r = json.loads(router.route_task("fix docstring typo and format comments", td))
            self.assertEqual(fast_r["recommended_model_tier"], "fast")
            self.assertEqual(fast_r["cost_strategy"]["recommended_subagent"], "cost-aware-implementer")
            self.assertGreater(fast_r["cost_strategy"]["estimated_output_savings_vs_reasoning_pct"], 50.0)

            dbg_r = json.loads(router.route_task("debug failing test traceback and reduce token cost", td))
            dbg_skills = [s["skill"] for s in dbg_r["recommended_skills"]]
            self.assertTrue(
                "hypothesis-root-cause-debugging" in dbg_skills or "cost-aware-model-tiering" in dbg_skills,
                dbg_skills,
            )
            self.assertEqual(dbg_r["cost_strategy"]["recommended_subagent"], "root-cause-debugger")

            arch_r = json.loads(router.route_task("architect distributed outbox migration", td))
            self.assertEqual(arch_r["recommended_model_tier"], "reasoning")
            self.assertTrue(arch_r["cost_strategy"]["planner_worker_split"])
            self.assertEqual(arch_r["cost_strategy"]["recommended_subagent"], "principal-thinker-planner")

        # 3. Provider cost cap, reasoning savings telemetry, and cascade escalation
        orch = providers.ProviderOrchestrator()
        capped = orch.select_chain(task_complexity="reasoning", max_cost_per_1m_out=1.0)
        if capped["primary"] is not None:
            self.assertLessEqual(capped["primary"]["output_cost_per_1m"], 1.0)

        tel = orch.record_invocation("anthropic", "claude-haiku-4-5", latency_ms=40.0, input_tokens=100000, output_tokens=50000, success=True)
        self.assertGreater(tel["savings_vs_reasoning_usd"], 0.0)

        mock_env = dict.fromkeys(
            ["ANTHROPIC" + "_API_KEY", "GEMINI" + "_API_KEY", "GOOGLE" + "_API_KEY", "OPENROUTER" + "_API_KEY", "OLLAMA_HOST", "PIWD005_OLLAMA_HOST"],
            "",
        )
        mock_env["OPENAI" + "_API_KEY"] = "unit-" + "openai"
        with mock.patch.dict(os.environ, mock_env, clear=False):
            # Case A: fast model succeeds cleanly -> NO escalation, 1 HTTP call
            calls_ok = []

            def _fast_ok(url, **kwargs):
                payload = json.loads(kwargs.get("data", "{}"))
                calls_ok.append(payload.get("model"))
                return (200, {}, json.dumps({"choices": [{"message": {"content": "clean answer"}}], "usage": {"prompt_tokens": 100, "completion_tokens": 20}}))

            with mock.patch.object(security, "safe_http_request", side_effect=_fast_ok):
                res_ok = orch.invoke_model("Check syntax", task_complexity="fast", preferred_provider="openai", auto_escalate=True)
            self.assertEqual(res_ok["status"], "ok")
            self.assertFalse(res_ok["escalated"])
            self.assertEqual(len(calls_ok), 1)
            self.assertEqual(calls_ok[0], "gpt-4o-mini")

            # Case B: max_cost_per_1m_out=1.0 must block escalation to o3 ($8.00/1M); raising cap to 10.0 permits escalation
            calls_capped = []

            def _fast_empty_then_reason(url, **kwargs):
                payload = json.loads(kwargs.get("data", "{}"))
                mdl = payload.get("model")
                calls_capped.append(mdl)
                if mdl == "gpt-4o-mini":
                    return (200, {}, json.dumps({"choices": [{"message": {"content": "   "}}], "usage": {"prompt_tokens": 50, "completion_tokens": 1}}))
                return (200, {}, json.dumps({"choices": [{"message": {"content": "deep reasoning answer"}}], "usage": {"prompt_tokens": 100, "completion_tokens": 40}}))

            with mock.patch.object(security, "safe_http_request", side_effect=_fast_empty_then_reason):
                res_capped = orch.invoke_model(
                    "Hard bug",
                    task_complexity="fast",
                    preferred_provider="openai",
                    max_cost_per_1m_out=1.0,
                    auto_escalate=True,
                )
            self.assertEqual(res_capped["status"], "no_configured_provider_succeeded")
            self.assertNotIn("o3", calls_capped)

            calls_esc = []

            def _fast_empty_then_reason_ok(url, **kwargs):
                payload = json.loads(kwargs.get("data", "{}"))
                mdl = payload.get("model")
                calls_esc.append(mdl)
                if mdl in ("gpt-4o-mini", "gpt-4.1"):
                    return (200, {}, json.dumps({"choices": [{"message": {"content": "   "}}], "usage": {"prompt_tokens": 50, "completion_tokens": 1}}))
                return (200, {}, json.dumps({"choices": [{"message": {"content": "deep reasoning answer"}}], "usage": {"prompt_tokens": 100, "completion_tokens": 40}}))

            with mock.patch.object(security, "safe_http_request", side_effect=_fast_empty_then_reason_ok):
                res_esc = orch.invoke_model(
                    "Hard bug",
                    task_complexity="balanced",
                    preferred_provider="openai",
                    max_cost_per_1m_out=10.0,
                    auto_escalate=True,
                )
            self.assertEqual(res_esc["status"], "ok")
            self.assertTrue(res_esc["escalated"])
            self.assertEqual(calls_esc, ["gpt-4.1", "o3"])

        # 4. Compact ask shrinks prompt size cleanly
        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            long_py = "\n".join(f"def helper_{i}(x):\n    return x + {i}" for i in range(60))
            (Path(td) / "service.py").write_text(long_py + "\n", encoding="utf-8")
            full_q = ask.build_grounded_prompt("Explain helper_1 in service.py", td, compact=False)
            comp_q = ask.build_grounded_prompt("Explain helper_1 in service.py", td, compact=True)
            self.assertTrue(comp_q["compact"])
            self.assertLessEqual(len(comp_q["prompt"]), len(full_q["prompt"]))

    def test_query_clarity_tdd_and_two_stage_review(self):
        for rel in (
            "skills/query-clarity-and-design/SKILL.md",
            "skills/test-driven-implementation/SKILL.md",
            "skills/verification-and-two-stage-review/SKILL.md",
            "plugins/super-dev/agents/spec-and-code-reviewer.md",
        ):
            self.assertTrue((REPO_ROOT / rel).is_file(), f"Missing {rel}")
        self.assertIn("Law 29", (REPO_ROOT / "docs" / "PRINCIPAL_ENGINEERING_LAWS.md").read_text(encoding="utf-8"))
        self.assertLessEqual((REPO_ROOT / "AGENTS.md").stat().st_size, 22000)
        self.assertLessEqual((REPO_ROOT / "GEMINI.md").stat().st_size, 22000)

        with tempfile.TemporaryDirectory(dir=TEST_WORK_ROOT) as td:
            (Path(td) / "pyproject.toml").write_text("dependencies = ['fastapi']\n", encoding="utf-8")
            clarity_r = json.loads(router.route_task("clarify ambiguous requirements and brainstorm scope", td))
            self.assertIn("query-clarity-and-design", [s["skill"] for s in clarity_r["recommended_skills"]])

            tdd_r = json.loads(router.route_task("implement endpoint with test-first tdd unit test", td))
            self.assertIn("test-driven-implementation", [s["skill"] for s in tdd_r["recommended_skills"]])

            rev_r = json.loads(router.route_task("run two-stage code review and verify diff quality", td))
            self.assertIn("verification-and-two-stage-review", [s["skill"] for s in rev_r["recommended_skills"]])
            self.assertEqual(rev_r["cost_strategy"]["recommended_subagent"], "spec-and-code-reviewer")


if __name__ == "__main__":
    unittest.main()
