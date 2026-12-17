"""Tests for pluggable packs, LanguageAdapter registry, AST intelligence, progressive routing, piwd CLI, and benchmark."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from piwd005_core import adapters, ast_intel, cli, intelligence, packs, router, security  # noqa: E402
import run_benchmark  # noqa: E402

WORK_ROOT = str(security.get_private_tmp_dir())


class TestPacksAdaptersAndCLI(unittest.TestCase):
    def test_all_builtin_packs_validate(self):
        res = packs.validate_all_packs(ROOT / "packs")
        self.assertTrue(res["ok"], res)
        self.assertGreaterEqual(res["packs_checked"], 16)
        loaded = packs.load_packs(ROOT / "packs")
        ids = {p["id"] for p in loaded}
        self.assertIn("lang-python", ids)
        self.assertIn("lang-go", ids)
        self.assertIn("lang-rust", ids)
        self.assertIn("platform-odoo", ids)

    def test_pack_manifest_validation_and_scaffold(self):
        bad_errs = packs.validate_pack_manifest({"schema_version": 2, "id": "BAD ID", "category": "invalid"})
        self.assertGreaterEqual(len(bad_errs), 4)
        with tempfile.TemporaryDirectory(dir=WORK_ROOT) as td:
            created = packs.scaffold_pack("lang-zig", category="language", packs_dir=Path(td))
            self.assertTrue((created / "pack.json").is_file())
            val = packs.validate_all_packs(Path(td))
            self.assertTrue(val["ok"], val)

    def test_language_adapters_across_ecosystems(self):
        fixtures = [
            ("py", {"pyproject.toml": "[project]\ndependencies=['fastapi']\n", "tests/test_a.py": "def test_x(): pass\n"}, "Python", "lang-python"),
            ("ts", {"package.json": "{\"scripts\":{\"test\":\"jest\",\"build\":\"tsc\"}}", "tsconfig.json": "{}"}, "TypeScript / JavaScript", "lang-typescript"),
            ("go", {"go.mod": "module example.com/app\n"}, "Go", "lang-go"),
            ("rs", {"Cargo.toml": "[package]\nname='x'\n"}, "Rust", "lang-rust"),
            ("java", {"pom.xml": "<project></project>"}, "Java / JVM", "lang-java"),
            ("php", {"artisan": "", "composer.json": "{\"require\":{\"laravel/framework\":\"^11.0\"}}"}, "PHP", "lang-php"),
            ("cs", {"App.csproj": "<Project></Project>"}, "C# / .NET", "lang-csharp"),
            ("rb", {"Gemfile": "gem 'rails'\n"}, "Ruby", "lang-ruby"),
            ("cpp", {"CMakeLists.txt": "project(a)\n", "main.cpp": "int main(){return 0;}"}, "C / C++", "lang-cpp"),
            ("dart", {"pubspec.yaml": "name: app\n"}, "Flutter / Dart", "lang-kotlin-dart"),
            ("tf", {"main.tf": "resource \"aws_s3_bucket\" \"b\" {}\n"}, "Terraform", "domain-devops-iac"),
        ]
        with tempfile.TemporaryDirectory(dir=WORK_ROOT) as td:
            for slug, files, expected_lang, expected_pack in fixtures:
                proj = Path(td) / slug
                for rel, body in files.items():
                    fp = proj / rel
                    fp.parent.mkdir(parents=True, exist_ok=True)
                    fp.write_text(body, encoding="utf-8")
                disc = intelligence.discover_project(str(proj))
                self.assertIn(expected_pack, disc["active_packs"], (slug, disc))
                self.assertNotIn("platform-odoo", disc["active_packs"])
                found_langs = {a.language for a in adapters.detect_adapters(str(proj))}
                self.assertIn(expected_lang, found_langs, (slug, found_langs))

    def test_ast_intel_extracts_multilang_symbols_without_noise(self):
        go_meta = ast_intel.extract_symbols_and_graph(
            "api.go",
            "package api\nimport \"net/http\"\ntype Server struct{}\nfunc HandleHealth() {}\n",
        )
        self.assertTrue(any("HandleHealth" in s for s in go_meta["symbols"]))
        self.assertIn("net/http", go_meta["imports"])

        cpp_meta = ast_intel.extract_symbols_and_graph(
            "parser.cpp",
            "#include <string>\nint decode(int n) { if (n > 0) { return n; } return 0; }\n",
        )
        self.assertTrue(any("decode" in s for s in cpp_meta["symbols"]))
        self.assertFalse(any(s.endswith(" if") for s in cpp_meta["symbols"]))
        self.assertIn("string", cpp_meta["imports"])

    def test_progressive_routing_max3_and_pack_isolation(self):
        with tempfile.TemporaryDirectory(dir=WORK_ROOT) as td:
            p = Path(td)
            (p / "go.mod").write_text("module example.com/svc\n", encoding="utf-8")
            routed = json.loads(router.route_task("architect distributed Go API with PostgreSQL schema", str(p)))
            self.assertEqual(routed["progressive_load_limit"], 3)
            self.assertLessEqual(len(routed["recommended_skills"]), 3)
            self.assertIn("lang-go", routed["active_packs"])
            self.assertFalse(any(s["skill"].startswith("odoo") for s in routed["recommended_skills"]))
            self.assertFalse(any(s["skill"].startswith("laravel") for s in routed["recommended_skills"]))

    def test_piwd_cli_end_to_end(self):
        with tempfile.TemporaryDirectory(dir=WORK_ROOT) as td:
            p = Path(td)
            (p / "pyproject.toml").write_text("[project]\nname='demo'\ndependencies=['fastapi']\n", encoding="utf-8")
            (p / "main.py").write_text("def hello():\n    return 'world'\n", encoding="utf-8")

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc_init = cli.main(["init", str(p), "--write"])
            self.assertEqual(rc_init, 0)
            self.assertTrue((p / ".piwd" / "config.json").is_file())

            buf_doc = io.StringIO()
            with contextlib.redirect_stdout(buf_doc):
                rc_doc = cli.main(["doctor", str(p), "--json"])
            self.assertEqual(rc_doc, 0)
            doc_json = json.loads(buf_doc.getvalue())
            self.assertTrue(doc_json["packs"]["ok"])
            self.assertIn("lang-python", doc_json["active_packs"])

            buf_exp = io.StringIO()
            with contextlib.redirect_stdout(buf_exp):
                rc_exp = cli.main(["explain", str(p), "--query", "inspect hello", "--json"])
            self.assertEqual(rc_exp, 0)
            exp_json = json.loads(buf_exp.getvalue())
            self.assertIn("lang-python", exp_json["intelligence"]["active_packs"])
            self.assertLessEqual(len(exp_json["routing"]["recommended_skills"]), 3)

            buf_pack = io.StringIO()
            with contextlib.redirect_stdout(buf_pack):
                rc_pack = cli.main(["pack", "validate"])
            self.assertEqual(rc_pack, 0)

            buf_new = io.StringIO()
            custom_packs = p / "custom_packs"
            with contextlib.redirect_stdout(buf_new):
                rc_new = cli.main(["pack", "new", "lang-elixir", "--category", "language", "--dir", str(custom_packs)])
            self.assertEqual(rc_new, 0)
            self.assertTrue((custom_packs / "lang-elixir" / "pack.json").is_file())

            buf_ver = io.StringIO()
            with contextlib.redirect_stdout(buf_ver):
                rc_ver = cli.main(["verify", str(p)])
            self.assertEqual(rc_ver, 0)
            self.assertIn("Active Packs: lang-python", buf_ver.getvalue())

    def test_multilang_benchmark_passes_100pct(self):
        summary = run_benchmark.run_benchmark(ROOT / "evals" / "multilang_benchmark.json")
        self.assertEqual(summary["passed"], summary["total"], summary)
        self.assertGreaterEqual(len(summary["by_language"]), 10)


if __name__ == "__main__":
    unittest.main()
