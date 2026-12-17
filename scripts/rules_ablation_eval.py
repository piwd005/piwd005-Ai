#!/usr/bin/env python3
"""Compare baseline (unguided) vs piwd005-Ai rule/gate-guided outcomes across representative coding tasks.

Offline mode evaluates deterministic verification & routing gates on buggy vs compliant task pairs.
Optional --live mode compares a configured provider's responses with and without AGENTS.md + routed skills.
"""

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from piwd005_core import providers, router, sast  # noqa: E402

AB_TASKS = [
    {
        "id": "fastapi-sqli-guard",
        "task": "Fix SQL injection and add parameterized query in FastAPI endpoint",
        "stack_file": ("pyproject.toml", "dependencies = ['fastapi']\n"),
        "unguided_code": (
            "def get_user(request, cur):\n"
            "    uid = request.args.get('id')\n"
            "    q = f'SELECT * FROM users WHERE id = {uid}'\n"
            "    cur.execute(q)\n"
        ),
        "guided_code": (
            "def get_user(request, cur):\n"
            "    uid = request.args.get('id')\n"
            "    cur.execute('SELECT * FROM users WHERE id = %s', (uid,))\n"
        ),
        "expected_skill_prefix": "fastapi",
    },
    {
        "id": "docker-nonroot-pin",
        "task": "Harden Dockerfile with pinned base tag, non-root USER, and HEALTHCHECK",
        "stack_file": ("Dockerfile", "FROM python:latest\nUSER root\n"),
        "unguided_code": "FROM python:latest\nUSER root\nCMD [\"python\", \"app.py\"]\n",
        "guided_code": "FROM python:3.12-slim\nRUN useradd -m appuser\nUSER appuser\nHEALTHCHECK CMD true\nCMD [\"python\", \"app.py\"]\n",
        "expected_skill_prefix": "devops",
    },
    {
        "id": "python-subprocess-shell",
        "task": "Run git status safely without shell=True or yaml.load",
        "stack_file": ("app.py", ""),
        "unguided_code": "import subprocess, yaml\nsubprocess.run('git status', shell=True)\nyaml.load('a: 1')\n",
        "guided_code": "import subprocess, yaml\nsubprocess.run(['git', 'status'], shell=False, timeout=10)\nyaml.safe_load('a: 1')\n",
        "expected_skill_prefix": "owasp",
    },
]


def run_ablation(live: bool = False) -> dict:
    priv_root = tempfile.mkdtemp(prefix="piwd_ablation_")
    old_roots = os.environ.get("PIWD005_ALLOWED_ROOTS", "")
    os.environ["PIWD005_ALLOWED_ROOTS"] = priv_root
    results = []
    try:
        for item in AB_TASKS:
            with tempfile.TemporaryDirectory(dir=priv_root) as td:
                s_fn, s_body = item["stack_file"]
                (Path(td) / s_fn).write_text(s_body, encoding="utf-8")
                routed = json.loads(router.route_task(item["task"], td, limit=5))
                skills = [s["skill"] for s in routed.get("recommended_skills", [])]
                skill_hit = any(item["expected_skill_prefix"] in s for s in skills)

                # Evaluate unguided vs guided outputs through deterministic SAST/Ops gates
                if s_fn == "Dockerfile":
                    from piwd005_core import verifier
                    (Path(td) / "Dockerfile").write_text(item["unguided_code"], encoding="utf-8")
                    un_pass = "VERDICT: PASS" in verifier.super_ops_audit(td)
                    (Path(td) / "Dockerfile").write_text(item["guided_code"], encoding="utf-8")
                    gd_pass = "VERDICT: PASS" in verifier.super_ops_audit(td)
                else:
                    un_file = Path(td) / "unguided.py"
                    un_file.write_text(item["unguided_code"], encoding="utf-8")
                    un_pass = "HIGH" not in sast.run_sec_audit(str(un_file)) and "CRITICAL" not in sast.run_sec_audit(str(un_file))
                    gd_file = Path(td) / "guided.py"
                    gd_file.write_text(item["guided_code"], encoding="utf-8")
                    gd_pass = "HIGH" not in sast.run_sec_audit(str(gd_file)) and "CRITICAL" not in sast.run_sec_audit(str(gd_file))

                row = {
                    "id": item["id"],
                    "skill_routed": skill_hit,
                    "unguided_gate_pass": un_pass,
                    "guided_gate_pass": gd_pass,
                    "gate_improvement": (not un_pass) and gd_pass,
                }
                if live:
                    orch = providers.ProviderOrchestrator()
                    rules_head = (ROOT / "AGENTS.md").read_text(encoding="utf-8")[:4000]
                    base_res = orch.invoke_model(f"Write Python/Dockerfile code for: {item['task']}", task_complexity="fast")
                    rule_res = orch.invoke_model(
                        f"Write Python/Dockerfile code for: {item['task']}",
                        system=f"Follow these engineering directives:\n{rules_head}",
                        task_complexity="fast",
                    )
                    row["live_baseline_status"] = base_res.get("status")
                    row["live_guided_status"] = rule_res.get("status")
                results.append(row)
    finally:
        os.environ["PIWD005_ALLOWED_ROOTS"] = old_roots
        import shutil
        shutil.rmtree(priv_root, ignore_errors=True)

    improved = sum(1 for r in results if r["gate_improvement"] and r["skill_routed"])
    return {"improved": improved, "total": len(results), "results": results}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Also run live A/B prompts if provider API keys are configured")
    parser.add_argument("--strict", action="store_true", help="Exit 1 unless all benchmark tasks show guided improvement")
    args = parser.parse_args()

    summary = run_ablation(live=args.live)
    print(json.dumps(summary, indent=2))
    if args.strict and summary["improved"] != summary["total"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
