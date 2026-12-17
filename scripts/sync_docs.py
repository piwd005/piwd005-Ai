#!/usr/bin/env python3
"""Verify or synchronize skill, MCP tool, test method, and directive byte counts in README.md and skills/README.md."""

import argparse
import ast
import asyncio
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_mod(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


async def _count_mcp_tools() -> dict[str, int]:
    counts: dict[str, int] = {}
    for srv_name, rel_path in (
        ("super-dev", "plugins/super-dev/mcp_server.py"),
        ("memory-dev", "plugins/memory-dev/mcp_server.py"),
        ("odoo-dev", "plugins/odoo-dev/mcp_server.py"),
    ):
        mod = _load_mod(f"doc_sync_{srv_name}", ROOT / rel_path)
        tools = await mod.server.list_tools()
        counts[srv_name] = len(tools)
    counts["total"] = sum(counts.values())
    return counts


def _count_test_methods() -> int:
    total = 0
    for tf in sorted((ROOT / "tests").glob("test_*.py")):
        tree = ast.parse(tf.read_text(encoding="utf-8"), filename=str(tf))
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                total += 1
    return total


def collect_metrics() -> dict[str, object]:
    skills_count = sum(1 for p in (ROOT / "skills").iterdir() if p.is_dir())
    tool_counts = asyncio.run(_count_mcp_tools())
    agents_kb = round((ROOT / "AGENTS.md").stat().st_size / 1024.0, 1)
    gemini_kb = round((ROOT / "GEMINI.md").stat().st_size / 1024.0, 1)
    tests_count = _count_test_methods()
    packs_count = sum(1 for p in (ROOT / "packs").iterdir() if p.is_dir() and (p / "pack.json").is_file()) if (ROOT / "packs").is_dir() else 0
    return {
        "skills": skills_count,
        "packs": packs_count,
        "tools": tool_counts,
        "agents_kb": agents_kb,
        "gemini_kb": gemini_kb,
        "tests": tests_count,
    }


def apply_updates(metrics: dict[str, object], write: bool) -> list[str]:
    mismatches: list[str] = []
    tools = metrics["tools"]

    readme_path = ROOT / "README.md"
    readme_orig = readme_path.read_text(encoding="utf-8")
    readme_new = readme_orig
    readme_new = re.sub(
        r"`AGENTS\.md` \(~[0-9.]+ KB\) & `GEMINI\.md` \(~[0-9.]+ KB\)",
        f"`AGENTS.md` (~{metrics['agents_kb']:.1f} KB) & `GEMINI.md` (~{metrics['gemini_kb']:.1f} KB)",
        readme_new,
    )
    readme_new = re.sub(
        r"(### 3\. Modular CLI \(`piwd` / `super-dev`\) & Core MCP Server[^\n]*\n)\d+ MCP tools",
        rf"\g<1>{tools['super-dev']} MCP tools",
        readme_new,
    )
    readme_new = re.sub(
        r"(### 4\. Personal Engineering Memory MCP Server[^\n]*\n)\d+ SQLite FTS5",
        rf"\g<1>{tools['memory-dev']} SQLite FTS5",
        readme_new,
    )
    readme_new = re.sub(
        r"(### 5\. Optional Odoo ERP Platform Pack[^\n]*\n)\d+ MCP tools",
        rf"\g<1>{tools['odoo-dev']} MCP tools",
        readme_new,
    )
    readme_new = re.sub(
        r"\*\*\d+ Live-Verified MCP Schemas",
        f"**{tools['total']} Live-Verified MCP Schemas",
        readme_new,
    )
    readme_new = re.sub(
        r"\*\*\d+ Pluggable Language, Domain & Platform Packs",
        f"**{metrics['packs']} Pluggable Language, Domain & Platform Packs",
        readme_new,
    )
    if readme_new != readme_orig:
        if write:
            readme_path.write_text(readme_new, encoding="utf-8")
        else:
            mismatches.append("README.md is out of sync with live metrics")

    skills_readme = ROOT / "skills" / "README.md"
    sr_orig = skills_readme.read_text(encoding="utf-8")
    sr_new = re.sub(
        r"This directory contains \d+ modular skills",
        f"This directory contains {metrics['skills']} modular skills",
        sr_orig,
    )
    if sr_new != sr_orig:
        if write:
            skills_readme.write_text(sr_new, encoding="utf-8")
        else:
            mismatches.append("skills/README.md skill count is out of sync")

    return mismatches


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if docs disagree with live repository counts")
    args = parser.parse_args()

    metrics = collect_metrics()
    mismatches = apply_updates(metrics, write=not args.check)
    if args.check and mismatches:
        for m in mismatches:
            print(f"❌ {m}", file=sys.stderr)
        print("Run: python3 scripts/sync_docs.py", file=sys.stderr)
        return 1
    print(
        f"✓ Docs {'verified' if args.check else 'synced'}: "
        f"{metrics['skills']} skills, {metrics['packs']} packs, {metrics['tools']['total']} MCP tools "
        f"({metrics['tools']['super-dev']}+{metrics['tools']['memory-dev']}+{metrics['tools']['odoo-dev']}), "
        f"AGENTS={metrics['agents_kb']}KB, GEMINI={metrics['gemini_kb']}KB, {metrics['tests']} test methods."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
