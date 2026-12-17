#!/usr/bin/env python3
"""Deterministic multi-language benchmark harness across 11 languages and pack adapters."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from piwd005_core import adapters, ast_intel, packs, router, sast, security  # noqa: E402


def run_benchmark(bench_path: Path) -> dict:
    tasks = json.loads(bench_path.read_text(encoding="utf-8"))
    results = []
    by_lang: dict[str, dict[str, int]] = {}
    t0 = time.monotonic()

    work_root = security.get_private_tmp_dir()
    with tempfile.TemporaryDirectory(dir=str(work_root)) as tmp:
        for item in tasks:
            tid = item["id"]
            cat = item["category"]
            lang = item.get("language", "unknown")
            by_lang.setdefault(lang, {"total": 0, "passed": 0})
            by_lang[lang]["total"] += 1

            ok = True
            detail = "ok"
            case_t0 = time.monotonic()

            if cat == "pack_adapter":
                pdir = Path(tmp) / tid
                for rel, content in item.get("files", {}).items():
                    fp = pdir / rel
                    fp.parent.mkdir(parents=True, exist_ok=True)
                    fp.write_text(content, encoding="utf-8")
                active = {p["id"] for p in packs.detect_active_packs(str(pdir))}
                found_adapters = {a.language for a in adapters.detect_adapters(str(pdir))}
                missing_p = [p for p in item.get("expect_packs", []) if p not in active]
                bad_p = [p for p in item.get("forbid_packs", []) if p in active]
                exp_ad = item.get("expect_adapter")
                if missing_p:
                    ok = False
                    detail = f"Missing packs {missing_p}, got {sorted(active)}"
                elif bad_p:
                    ok = False
                    detail = f"Forbidden packs active {bad_p}"
                elif exp_ad and exp_ad not in found_adapters:
                    ok = False
                    detail = f"Missing adapter '{exp_ad}', got {sorted(found_adapters)}"

            elif cat == "ast":
                res = ast_intel.extract_symbols_and_graph(item["filename"], item["content"])
                syms = " ".join(res.get("symbols", []))
                imps = " ".join(res.get("imports", []))
                eps = " ".join(res.get("endpoints", []))
                for s in item.get("expect_symbols", []):
                    if s not in syms:
                        ok = False
                        detail = f"Missing symbol '{s}' in {res.get('symbols')}"
                        break
                for imp in item.get("expect_imports", []):
                    if ok and imp not in imps:
                        ok = False
                        detail = f"Missing import '{imp}' in {res.get('imports')}"
                        break
                for ep in item.get("expect_endpoints", []):
                    if ok and ep not in eps:
                        ok = False
                        detail = f"Missing endpoint '{ep}' in {res.get('endpoints')}"
                        break
                for fb in item.get("forbid_symbols", []):
                    if ok and any(sym.endswith(f" {fb}") or sym.endswith(f" {fb}(") for sym in res.get("symbols", [])):
                        ok = False
                        detail = f"Forbidden symbol '{fb}' in {res.get('symbols')}"
                        break

            elif cat == "sast":
                sdir = Path(tmp) / tid
                sdir.mkdir(parents=True, exist_ok=True)
                fpath = sdir / item["filename"]
                fpath.parent.mkdir(parents=True, exist_ok=True)
                fpath.write_text(item["content"], encoding="utf-8")
                out = sast.run_sec_audit(str(fpath))
                for tok in item.get("expect_in_output", []):
                    if tok not in out:
                        ok = False
                        detail = f"Expected '{tok}' in SAST output"
                        break

            elif cat == "route":
                rdir = Path(tmp) / tid
                for rel, content in item.get("files", {}).items():
                    fp = rdir / rel
                    fp.parent.mkdir(parents=True, exist_ok=True)
                    fp.write_text(content, encoding="utf-8")
                out = json.loads(router.route_task(item["task"], str(rdir)))
                skills = [s["skill"] for s in out.get("recommended_skills", [])]
                max_s = int(item.get("max_skills", 3))
                exp_any = item.get("expect_any_skill", [])
                forbid_pref = item.get("forbid_skill_prefix", "")
                if len(skills) > max_s:
                    ok = False
                    detail = f"Expected <= {max_s} progressive skills, got {len(skills)}: {skills}"
                elif exp_any and not any(s in skills for s in exp_any):
                    ok = False
                    detail = f"Expected one of {exp_any}, got {skills}"
                elif forbid_pref and any(s.startswith(forbid_pref) for s in skills):
                    ok = False
                    detail = f"Forbidden prefix '{forbid_pref}' in {skills}"

            ms = round((time.monotonic() - case_t0) * 1000.0, 2)
            if ok:
                by_lang[lang]["passed"] += 1
            results.append({"id": tid, "category": cat, "language": lang, "ok": ok, "detail": detail, "ms": ms})

    total_ms = round((time.monotonic() - t0) * 1000.0, 2)
    passed = sum(1 for r in results if r["ok"])
    return {
        "total": len(results),
        "passed": passed,
        "pass_rate_pct": round((passed / len(results)) * 100.0, 1) if results else 0.0,
        "elapsed_ms": total_ms,
        "treesitter": ast_intel.has_treesitter(),
        "by_language": by_lang,
        "results": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on any failure")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    args = parser.parse_args()

    os.environ["PIWD005_OFFLINE_EVAL"] = "1"
    summary = run_benchmark(ROOT / "evals" / "multilang_benchmark.json")
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(
            f"Multi-Language Benchmark: {summary['passed']}/{summary['total']} passed "
            f"({summary['pass_rate_pct']}%) in {summary['elapsed_ms']}ms"
        )
        for lang, counts in sorted(summary["by_language"].items()):
            print(f"  - {lang}: {counts['passed']}/{counts['total']}")
        for r in summary["results"]:
            if not r["ok"]:
                print(f"  FAIL [{r['id']}] ({r['language']}): {r['detail']}")
    return 1 if (args.strict and summary["passed"] != summary["total"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
