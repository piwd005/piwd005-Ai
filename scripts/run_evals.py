#!/usr/bin/env python3
"""Run deterministic golden evaluations against piwd005-Ai router, SAST, DSN guard, and secret redaction."""

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUPER_DEV_DIR = ROOT / "plugins" / "super-dev"
if str(SUPER_DEV_DIR) not in sys.path:
    sys.path.insert(0, str(SUPER_DEV_DIR))


def run_evals(eval_file: Path) -> tuple[int, int, list[dict]]:
    tasks = json.loads(eval_file.read_text(encoding="utf-8"))
    priv_root = tempfile.mkdtemp(prefix="piwd005_eval_")
    old_roots = os.environ.get("PIWD005_ALLOWED_ROOTS", "")
    os.environ["PIWD005_ALLOWED_ROOTS"] = priv_root

    import security_guard  # noqa: E402
    import super_engine  # noqa: E402

    results = []
    passed = 0
    try:
        for task in tasks:
            tid = task["id"]
            ttype = task["type"]
            ok = True
            detail = "ok"

            if ttype == "route":
                with tempfile.TemporaryDirectory(dir=priv_root) as td:
                    for fn in task.get("stack_files", []):
                        (Path(td) / fn).write_text("", encoding="utf-8")
                    out = json.loads(super_engine.super_route(task["task"], td))
                    skills = [s["skill"] for s in out.get("recommended_skills", [])]
                    tools = out.get("recommended_tools", [])
                    exp_skills = task.get("expect_any_skill", [])
                    if exp_skills and not any(s in skills for s in exp_skills):
                        ok = False
                        detail = f"Expected one of {exp_skills}, got {skills}"
                    for req_tool in task.get("expect_tools", []):
                        if req_tool not in tools:
                            ok = False
                            detail = f"Missing expected tool '{req_tool}' in {tools}"
                    forbid = task.get("forbid_skill_prefix")
                    if forbid and any(s.startswith(forbid) for s in skills):
                        ok = False
                        detail = f"Forbidden prefix '{forbid}' appeared in {skills}"
                    for ftool in task.get("forbid_tools", []):
                        if ftool in tools:
                            ok = False
                            detail = f"Forbidden tool '{ftool}' appeared in {tools}"
                    exp_tier = task.get("expect_tier")
                    if exp_tier and out.get("recommended_model_tier") != exp_tier:
                        ok = False
                        detail = f"Expected tier '{exp_tier}', got '{out.get('recommended_model_tier')}'"

            elif ttype == "sast":
                with tempfile.TemporaryDirectory(dir=priv_root) as td:
                    fpath = Path(td) / task["filename"]
                    fpath.write_text(task["content"], encoding="utf-8")
                    out = super_engine.super_sec_audit(td)
                    for expected in task.get("expect_in_output", []):
                        if expected not in out:
                            ok = False
                            detail = f"Missing '{expected}' in SAST output"
                            break

            elif ttype == "dsn":
                dsn_ok, dsn_msg, _ = security_guard.validate_pg_dsn(task["dsn"])
                if dsn_ok != task["expect_ok"]:
                    ok = False
                    detail = f"Expected ok={task['expect_ok']}, got ok={dsn_ok} ({dsn_msg})"

            elif ttype == "redact":
                for sample in task["samples"]:
                    red = security_guard.redact_secrets(sample)
                    if sample in red or "[REDACTED" not in red:
                        ok = False
                        detail = f"Secret leaked or unredacted for sample starting '{sample[:6]}...'"
                        break

            elif ttype == "memory_semantic":
                with tempfile.TemporaryDirectory(dir=str(security_guard.get_private_tmp_dir())) as td:
                    old_mem = os.environ.get("PIWD005_MEMORY_DB")
                    os.environ["PIWD005_MEMORY_DB"] = os.path.join(td, "eval_mem.db")
                    try:
                        super_engine.memory.memory_save(task["save_title"], task["save_content"], kind="architecture", scope="eval")
                        found = json.loads(super_engine.memory.memory_search(task["query"], scope="eval"))
                        if found.get("count", 0) < task.get("expect_min_hits", 1):
                            ok = False
                            detail = f"Semantic search for '{task['query']}' returned {found.get('count', 0)} hits"
                    finally:
                        if old_mem is None:
                            os.environ.pop("PIWD005_MEMORY_DB", None)
                        else:
                            os.environ["PIWD005_MEMORY_DB"] = old_mem

            elif ttype == "ops":
                with tempfile.TemporaryDirectory(dir=priv_root) as td:
                    (Path(td) / task["filename"]).write_text(task["content"], encoding="utf-8")
                    out = super_engine.super_ops_audit(td)
                    for expected in task.get("expect_in_output", []):
                        if expected not in out:
                            ok = False
                            detail = f"Missing '{expected}' in ops audit output"
                            break
            else:
                ok = False
                detail = f"Unknown eval type: {ttype}"

            if ok:
                passed += 1
            results.append({"id": tid, "passed": ok, "detail": detail})
    finally:
        os.environ["PIWD005_ALLOWED_ROOTS"] = old_roots
        import shutil
        shutil.rmtree(priv_root, ignore_errors=True)

    return passed, len(tasks), results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true", help="Exit 1 if any eval fails")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    args = parser.parse_args()

    passed, total, results = run_evals(ROOT / "evals" / "golden_tasks.json")
    if args.json:
        print(json.dumps({"passed": passed, "total": total, "results": results}, indent=2))
    else:
        for r in results:
            mark = "PASS" if r["passed"] else "FAIL"
            print(f"[{mark}] {r['id']}: {r['detail']}")
        print(f"EVAL SCOREBOARD: {passed}/{total} ({round((passed / total) * 100, 1) if total else 0}%)")
    if args.strict and passed != total:
        sys.exit(1)


if __name__ == "__main__":
    main()
