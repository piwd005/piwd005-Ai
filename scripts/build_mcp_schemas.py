"""Generate or verify static JSON schemas in mcp-schemas/ from live odoo-dev and super-dev MCP servers."""
import argparse
import asyncio
import importlib.util
import inspect
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "mcp-schemas"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


async def collect_schemas(root: Path = ROOT) -> dict[str, str]:
    schemas: dict[str, str] = {}
    for mod_name, rel_path in (
        ("odoo_mcp_schema", "plugins/odoo-dev/mcp_server.py"),
        ("super_mcp_schema", "plugins/super-dev/mcp_server.py"),
        ("memory_mcp_schema", "plugins/memory-dev/mcp_server.py"),
    ):
        mod = _load_module(mod_name, root / rel_path)
        tools = await mod.server.list_tools()
        for tool in tools:
            payload = {
                "name": tool.name,
                "description": inspect.cleandoc(tool.description or ""),
                "parameters": tool.input_schema,
            }
            schemas[f"{tool.name}.json"] = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    return schemas


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if mcp-schemas/ is missing or out of sync")
    args = parser.parse_args()

    schemas = asyncio.run(collect_schemas())
    if args.check:
        existing = {p.name for p in OUTPUT_DIR.glob("*.json")} if OUTPUT_DIR.is_dir() else set()
        expected = set(schemas.keys())
        if existing != expected:
            missing = sorted(expected - existing)
            extra = sorted(existing - expected)
            parser.exit(1, f"mcp-schemas/ mismatch (missing={missing}, extra={extra}). Run scripts/build_mcp_schemas.py\n")
        for fname, content in sorted(schemas.items()):
            current = (OUTPUT_DIR / fname).read_text(encoding="utf-8")
            if current != content:
                parser.exit(1, f"mcp-schemas/{fname} is stale. Run scripts/build_mcp_schemas.py\n")
        print(f"✓ All {len(schemas)} MCP schemas match live server definitions.")
        return

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for stale in OUTPUT_DIR.glob("*.json"):
        if stale.name not in schemas:
            stale.unlink()
    for fname, content in sorted(schemas.items()):
        (OUTPUT_DIR / fname).write_text(content, encoding="utf-8")
    print(f"✓ Wrote {len(schemas)} MCP schemas to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
