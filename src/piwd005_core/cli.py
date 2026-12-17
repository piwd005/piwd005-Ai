"""Unified piwd CLI entrypoint for core engine, packs, language adapters, AST/LSP, and verification."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from piwd005_core import (
    adapters,
    ask,
    ast_intel,
    intelligence,
    memory,
    packs,
    router,
    sast,
    security,
    verifier,
)


def _cmd_init(args: argparse.Namespace) -> int:
    ok, target = security.validate_dir_or_file(args.path)
    if not ok:
        print(target, file=sys.stderr)
        return 1
    explicit = [p.strip() for p in (args.packs or "").split(",") if p.strip()]
    active = packs.detect_active_packs(target, explicit_packs=explicit or None)
    adapter_plans = adapters.detect_adapters(target)
    cfg = {
        "schema_version": 1,
        "packs": [p["id"] for p in active],
        "disabled_packs": [],
        "progressive_skill_limit": 3,
    }
    cfg_path = Path(target) / ".piwd" / "config.json"
    print(f"Target: {target}")
    print(f"Detected packs ({len(active)}): {', '.join(cfg['packs']) or 'none'}")
    print(f"Adapters ({len(adapter_plans)}): {', '.join(a.language for a in adapter_plans) or 'none'}")
    if args.write:
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        security.atomic_write_text(str(cfg_path), json.dumps(cfg, indent=2) + "\n", must_not_exist=False, mode=0o644)
        print(f"Wrote: {cfg_path}")
    else:
        print("Dry preview only (pass --write to persist .piwd/config.json).")
    return 0


def _cmd_doctor(args: argparse.Namespace) -> int:
    if args.json:
        payload = {
            "packs": packs.validate_all_packs(),
            "treesitter": ast_intel.has_treesitter(),
            "lsp_servers": ast_intel.probe_language_servers(),
            "active_packs": [p["id"] for p in packs.detect_active_packs(args.path)],
            "adapters": [
                {
                    "pack_id": a.pack_id,
                    "language": a.language,
                    "build": [" ".join(c) for c in a.build],
                    "lint": [" ".join(c) for c in a.lint],
                    "typecheck": [" ".join(c) for c in a.typecheck],
                    "test": [" ".join(c) for c in a.test],
                    "audit_deps": [" ".join(c) for c in a.audit_deps],
                }
                for a in adapters.detect_adapters(args.path)
            ],
        }
        print(json.dumps(payload, indent=2))
        return 0 if payload["packs"].get("ok") else 1
    out = verifier.super_doctor()
    print(out)
    return 1 if "⛔" in out else 0


def _cmd_verify(args: argparse.Namespace) -> int:
    res = verifier.super_verify(
        args.path,
        run_tests=bool(args.run_tests),
        approve_tests=bool(args.yes),
        audit_deps=bool(args.deps),
    )
    print(res)
    return 1 if ("⛔" in res or "FAIL" in res or res.startswith("Safety Block")) else 0


def _cmd_explain(args: argparse.Namespace) -> int:
    intel = intelligence.analyze_project_intelligence(args.path)
    if "error" in intel:
        print(intel["error"], file=sys.stderr)
        return 1
    routed = json.loads(router.route_task(args.query or "inspect codebase and verify changes", args.path, limit=3))
    adapter_plans = adapters.detect_adapters(args.path)
    if args.json:
        print(json.dumps({"intelligence": intel, "routing": routed}, indent=2))
        return 0

    print(f"Path: {intel.get('path')}")
    print(f"Stacks: {', '.join(intel.get('stacks', []))}")
    print(f"Active packs: {', '.join(intel.get('active_packs', [])) or 'core-only'}")
    print(f"AST parsers used: {', '.join(intel.get('ast_parser_modes', [])) or 'none'}")
    print(f"Indexed files: {intel.get('index_stats', {}).get('files_indexed', 0)}")
    for plan in adapter_plans:
        print(f"Adapter [{plan.language}] ({plan.pack_id}):")
        if plan.build:
            print("  build: " + "; ".join(" ".join(c) for c in plan.build))
        if plan.lint:
            print("  lint: " + "; ".join(" ".join(c) for c in plan.lint))
        if plan.typecheck:
            print("  typecheck: " + "; ".join(" ".join(c) for c in plan.typecheck))
        if plan.test:
            print("  test: " + "; ".join(" ".join(c) for c in plan.test))
        if plan.audit_deps:
            print("  audit_deps: " + "; ".join(" ".join(c) for c in plan.audit_deps))
    if intel.get("symbol_index"):
        print("Top symbols:")
        for sym in intel["symbol_index"][:10]:
            print(f"  - {sym}")
    if intel.get("api_endpoints"):
        print("API endpoints:")
        for ep in intel["api_endpoints"][:10]:
            print(f"  - {ep}")
    print("Recommended skills (progressive max 3):")
    for sk in routed.get("recommended_skills", []):
        print(f"  - {sk['skill']} [{sk.get('tier', 'pack')}] (score={sk['score']})")
    return 0


def _cmd_pack(args: argparse.Namespace) -> int:
    action = args.pack_action
    pdir = Path(args.dir).expanduser() if args.dir else None
    if action == "list":
        loaded = packs.load_packs(pdir)
        if args.json:
            print(json.dumps(loaded, indent=2))
            return 0
        for pk in loaded:
            print(f"{pk['id']} ({pk['category']}, v{pk.get('version', '1.0.0')}): {pk['description']}")
        return 0
    if action == "validate":
        res = packs.validate_all_packs(pdir)
        print(json.dumps(res, indent=2))
        return 0 if res.get("ok") else 1
    if action == "new":
        if not args.pack_id:
            print("Error: pack_id is required for 'piwd pack new <id>'", file=sys.stderr)
            return 1
        try:
            created = packs.scaffold_pack(args.pack_id, category=args.category, packs_dir=pdir)
        except Exception as exc:
            print(f"Error creating pack: {exc}", file=sys.stderr)
            return 1
        print(f"Created pack skeleton: {created / 'pack.json'}")
        return 0
    print(f"Unknown pack action: {action}", file=sys.stderr)
    return 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="piwd", description="Piwd005-Ai modular engineering toolkit CLI")
    sub = p.add_subparsers(dest="cmd")

    p_init = sub.add_parser("init", help="Detect stacks/packs and optionally write .piwd/config.json")
    p_init.add_argument("path", nargs="?", default=".")
    p_init.add_argument("--write", action="store_true", help="Write .piwd/config.json")
    p_init.add_argument("--packs", default="", help="Comma-separated explicit pack IDs")

    p_doc = sub.add_parser("doctor", help="Check Python, packs, Tree-sitter, LSP, scanners, and runtimes")
    p_doc.add_argument("path", nargs="?", default=".")
    p_doc.add_argument("--json", action="store_true")

    p_ver = sub.add_parser("verify", help="Run SAST, linters, optional dep audits, and gated tests")
    p_ver.add_argument("path", nargs="?", default=".")
    p_ver.add_argument("--run-tests", action="store_true")
    p_ver.add_argument("--yes", action="store_true", help="Approve test execution")
    p_ver.add_argument("--deps", action="store_true", help="Run native dependency vulnerability audits")

    p_exp = sub.add_parser("explain", help="Inspect packs, adapters, AST symbols, endpoints, and routed skills")
    p_exp.add_argument("path", nargs="?", default=".")
    p_exp.add_argument("--query", default="")
    p_exp.add_argument("--json", action="store_true")

    p_pack = sub.add_parser("pack", help="List, validate, or scaffold packs")
    p_pack.add_argument("pack_action", choices=["list", "validate", "new"])
    p_pack.add_argument("pack_id", nargs="?", default="")
    p_pack.add_argument("--category", choices=list(packs.VALID_CATEGORIES), default="language")
    p_pack.add_argument("--dir", default="", help="Custom packs directory")
    p_pack.add_argument("--json", action="store_true")

    p_route = sub.add_parser("route", help="Route a task into active packs, <=3 skills, tools, and model tier")
    p_route.add_argument("task")
    p_route.add_argument("path", nargs="?", default=".")
    p_route.add_argument("--limit", type=int, default=3)

    p_ask = sub.add_parser("ask", help="Query provider with scoped codebase context + AST excerpts")
    p_ask.add_argument("question")
    p_ask.add_argument("path", nargs="?", default=".")
    p_ask.add_argument("--provider", default="auto")
    p_ask.add_argument("--tier", default="balanced")
    p_ask.add_argument("--compact", action="store_true")

    for name in ("context", "discover", "intelligence", "sec", "git-audit", "ops", "diff-risk"):
        sp = sub.add_parser(name)
        sp.add_argument("path", nargs="?", default=".")

    p_db = sub.add_parser("db-check")
    p_db.add_argument("target", nargs="?", default="")

    p_lsp = sub.add_parser("lsp-probe")
    p_lsp.add_argument("server")
    p_lsp.add_argument("path", nargs="?", default=".")

    p_mem = sub.add_parser("memory-brief")
    p_mem.add_argument("path", nargs="?", default=".")

    return p


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.cmd:
        parser.print_help()
        return 0
    if args.cmd == "init":
        return _cmd_init(args)
    if args.cmd == "doctor":
        return _cmd_doctor(args)
    if args.cmd == "verify":
        return _cmd_verify(args)
    if args.cmd == "explain":
        return _cmd_explain(args)
    if args.cmd == "pack":
        return _cmd_pack(args)
    if args.cmd == "route":
        print(router.route_task(args.task, args.path, limit=args.limit))
        return 0
    if args.cmd == "ask":
        print(ask.super_ask(args.question, args.path, provider=args.provider, complexity=args.tier, compact=bool(args.compact)))
        return 0
    if args.cmd == "context":
        print(verifier.super_context(args.path))
        return 0
    if args.cmd == "discover":
        print(json.dumps(intelligence.discover_project(args.path), indent=2))
        return 0
    if args.cmd == "intelligence":
        print(json.dumps(intelligence.analyze_project_intelligence(args.path), indent=2))
        return 0
    if args.cmd == "sec":
        out = sast.run_sec_audit(args.path)
        print(out)
        return 1 if ("CRITICAL" in out or "HIGH" in out or "⛔" in out) else 0
    if args.cmd == "git-audit":
        out = verifier.super_git_audit(args.path)
        print(out)
        return 1 if "VERDICT: FAIL" in out else 0
    if args.cmd == "ops":
        out = verifier.super_ops_audit(args.path)
        print(out)
        return 1 if "VERDICT: FAIL" in out else 0
    if args.cmd == "diff-risk":
        print(verifier.super_diff_risk(args.path))
        return 0
    if args.cmd == "db-check":
        print(verifier.super_db_check(args.target))
        return 0
    if args.cmd == "lsp-probe":
        res = ast_intel.run_lsp_initialize_probe(args.server, args.path)
        print(json.dumps(res, indent=2))
        return 0 if res.get("ok") else 1
    if args.cmd == "memory-brief":
        print(memory.memory_project_brief(args.path))
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
