"""Multi-language code intelligence: stdlib AST, optional Tree-sitter CST, structural fallback, and LSP probe."""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

from piwd005_core import security

_LSP_SERVERS: Dict[str, List[str]] = {
    "Python": ["pyright-langserver", "pylsp", "ruff"],
    "TypeScript / JavaScript": ["typescript-language-server", "vtsls"],
    "Go": ["gopls"],
    "Rust": ["rust-analyzer"],
    "Java / JVM": ["jdtls"],
    "PHP": ["intelephense", "phpactor"],
    "C# / .NET": ["omnisharp", "csharp-ls"],
    "Ruby": ["solargraph", "ruby-lsp"],
    "C / C++": ["clangd"],
    "Flutter / Dart": ["dart"],
}

_EXT_TO_TS_LANG = {
    ".ts": "typescript",
    ".tsx": "tsx",
    ".js": "javascript",
    ".jsx": "javascript",
    ".go": "go",
    ".rs": "rust",
    ".java": "java",
    ".kt": "kotlin",
    ".php": "php",
    ".cs": "c_sharp",
    ".rb": "ruby",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".hpp": "cpp",
}


def has_treesitter() -> Dict[str, Any]:
    """Report whether tree-sitter runtime and language grammar packs are installed."""
    ts_ok = False
    provider = None
    try:
        import tree_sitter  # noqa: F401

        ts_ok = True
    except ImportError:
        return {"available": False, "provider": None}

    for mod_name in ("tree_sitter_language_pack", "tree_sitter_languages"):
        try:
            __import__(mod_name)
            provider = mod_name
            break
        except ImportError:
            continue
    return {"available": ts_ok, "provider": provider}


def _get_ts_parser(lang_name: str):
    try:
        import tree_sitter  # noqa: F401
    except ImportError:
        return None
    for mod_name in ("tree_sitter_language_pack", "tree_sitter_languages"):
        try:
            pack = __import__(mod_name)
            if hasattr(pack, "get_parser"):
                return pack.get_parser(lang_name)
        except Exception:
            continue
    return None


def _extract_with_treesitter(rel: str, txt: str, lang_name: str) -> Optional[Dict[str, List[str]]]:
    parser = _get_ts_parser(lang_name)
    if parser is None:
        return None
    try:
        data = txt.encode("utf-8", errors="ignore")
        tree = parser.parse(data)
        root = tree.root_node
    except Exception:
        return None

    symbols: List[str] = []
    imports: List[str] = []
    models: List[str] = []

    fn_types = {
        "function_declaration",
        "function_definition",
        "method_declaration",
        "function_item",
        "method_definition",
        "method",
    }
    class_types = {
        "class_declaration",
        "class_definition",
        "struct_item",
        "struct_specifier",
        "interface_declaration",
        "enum_declaration",
        "enum_item",
        "trait_item",
        "type_declaration",
    }
    import_types = {"import_statement", "import_declaration", "use_declaration", "using_directive"}

    stack = [root]
    while stack:
        node = stack.pop()
        ntype = node.type
        if ntype in fn_types or ntype in class_types:
            name_node = node.child_by_field_name("name")
            if name_node is not None:
                ident = data[name_node.start_byte : name_node.end_byte].decode("utf-8", errors="ignore").strip()
                if ident:
                    line = node.start_point[0] + 1
                    kind = "type" if ntype in class_types else "fn"
                    symbols.append(f"{rel}:{line} {kind} {ident}")
                    if ntype in class_types and any(k in ident.lower() for k in ("model", "entity", "schema", "record")):
                        models.append(f"{rel}:{ident}")
        elif ntype in import_types:
            snippet = data[node.start_byte : min(node.end_byte, node.start_byte + 120)].decode("utf-8", errors="ignore")
            m = re.search(r"""['"]([^'"]+)['"]|([A-Za-z0-9_.:/\\-]+)\s*;?$""", snippet.strip())
            if m:
                imp = (m.group(1) or m.group(2) or "").strip()
                if imp:
                    imports.append(imp)
        for child in reversed(node.children):
            stack.append(child)

    return {"symbols": symbols[:30], "imports": sorted(set(imports))[:30], "models": models[:25]}


def extract_symbols_and_graph(rel: str, txt: str) -> Dict[str, Any]:
    """Extract symbols, API endpoints, models, imports, cloud signals, and parser mode for one file."""
    endpoints: List[str] = []
    models: List[str] = []
    imports: List[str] = []
    symbols: List[str] = []
    k8s_or_cloud: List[str] = []
    security_signals: List[str] = []
    parser_mode = "structural"

    ext = os.path.splitext(rel)[1].lower()
    if ext == ".py":
        parser_mode = "python-ast"
        try:
            tree = ast.parse(txt, filename=rel)
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    args = [a.arg for a in node.args.args[:4]]
                    symbols.append(f"{rel}:{node.lineno} def {node.name}({', '.join(args)})")
                elif isinstance(node, ast.ClassDef):
                    symbols.append(f"{rel}:{node.lineno} class {node.name}")
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for a in node.names:
                        imports.append(a.name.split(".")[0])
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imports.append(node.module.split(".")[0])
                elif isinstance(node, ast.ClassDef):
                    bases = [ast.unparse(b) if hasattr(ast, "unparse") else "" for b in node.bases]
                    if any(k in b for b in bases for k in ("Model", "Base", "SQLModel", "BaseModel")):
                        models.append(f"{rel}:{node.name}")
        except SyntaxError:
            pass
        for m in re.finditer(r"""@(?:app|router)\.(get|post|put|patch|delete)\(\s*['"]([^'"]+)['"]""", txt):
            endpoints.append(f"{m.group(1).upper()} {m.group(2)} ({rel})")
        for m in re.finditer(r"""\bpath\(\s*['"]([^'"]+)['"]""", txt):
            endpoints.append(f"DJANGO {m.group(1)} ({rel})")

    else:
        ts_lang = _EXT_TO_TS_LANG.get(ext)
        ts_res = _extract_with_treesitter(rel, txt, ts_lang) if ts_lang else None
        if ts_res is not None:
            parser_mode = f"tree-sitter:{ts_lang}"
            symbols.extend(ts_res["symbols"])
            imports.extend(ts_res["imports"])
            models.extend(ts_res["models"])

        if ext in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"):
            if rel.endswith(("route.ts", "route.js")) and "/api/" in rel.replace("\\", "/"):
                endpoints.append(f"NEXT_API {rel}")
            for m in re.finditer(r"""(?:app|router)\.(get|post|put|patch|delete)\(\s*['"]([^'"]+)['"]""", txt):
                endpoints.append(f"{m.group(1).upper()} {m.group(2)} ({rel})")
            if not ts_res:
                for m in re.finditer(r"""from\s+['"]([^'"]+)['"]""", txt):
                    imports.append(m.group(1))
                for m in re.finditer(r"""(?:^|\n)\s*(?:export\s+)?(?:async\s+)?(?:function|class|interface|type)\s+([A-Za-z0-9_]+)""", txt):
                    line = txt.count("\n", 0, m.start()) + 1
                    symbols.append(f"{rel}:{line} {m.group(1)}")
        elif ext == ".php":
            for m in re.finditer(r"""Route::(get|post|put|patch|delete)\(\s*['"]([^'"]+)['"]""", txt):
                endpoints.append(f"{m.group(1).upper()} {m.group(2)} ({rel})")
            for m in re.finditer(r"""class\s+(\w+)\s+extends\s+Model\b""", txt):
                models.append(f"{rel}:{m.group(1)}")
            if not ts_res:
                for m in re.finditer(r"""^\s*use\s+([A-Za-z0-9_\\]+)\s*;""", txt, re.M):
                    imports.append(m.group(1))
                for m in re.finditer(r"""(?:class|interface|trait|function)\s+([A-Za-z0-9_]+)""", txt):
                    line = txt.count("\n", 0, m.start()) + 1
                    symbols.append(f"{rel}:{line} {m.group(1)}")
        elif ext == ".go":
            for m in re.finditer(r"""\.(?:GET|POST|PUT|PATCH|DELETE|HandleFunc)\(\s*["']([^"']+)["']""", txt):
                endpoints.append(f"GO {m.group(1)} ({rel})")
            if not ts_res:
                for m in re.finditer(r"""^\s*(?:import\s+(?:[A-Za-z_][A-Za-z0-9_]*\s+)?)?"([^"]+)"\s*$""", txt, re.M):
                    imports.append(m.group(1))
                for m in re.finditer(r"""^(?:func\s+(?:\([^)]+\)\s+)?|type\s+)([A-Za-z0-9_]+)""", txt, re.M):
                    line = txt.count("\n", 0, m.start()) + 1
                    symbols.append(f"{rel}:{line} {m.group(1)}")
        elif ext == ".rs":
            for m in re.finditer(r"""#\[(?:get|post|put|delete)\(\s*"([^"]+)"\s*\)\]""", txt):
                endpoints.append(f"RUST {m.group(1)} ({rel})")
            if not ts_res:
                for m in re.finditer(r"""^\s*use\s+([A-Za-z0-9_:]+)\s*;""", txt, re.M):
                    imports.append(m.group(1))
                for m in re.finditer(r"""^\s*(?:pub\s+)?(?:async\s+)?(?:fn|struct|enum|trait|impl)\s+([A-Za-z0-9_]+)""", txt, re.M):
                    line = txt.count("\n", 0, m.start()) + 1
                    symbols.append(f"{rel}:{line} {m.group(1)}")
        elif ext in (".java", ".kt"):
            for m in re.finditer(r"""@(Get|Post|Put|Delete|Request)Mapping\(\s*(?:value\s*=\s*)?["']([^"']+)["']""", txt):
                endpoints.append(f"{m.group(1).upper()} {m.group(2)} ({rel})")
            if not ts_res:
                for m in re.finditer(r"""^\s*import\s+([A-Za-z0-9_.]+)\s*;?""", txt, re.M):
                    imports.append(m.group(1))
                for m in re.finditer(r"""\b(?:class|interface|enum|fun|void)\s+([A-Za-z0-9_]+)""", txt):
                    line = txt.count("\n", 0, m.start()) + 1
                    symbols.append(f"{rel}:{line} {m.group(1)}")
        elif ext == ".cs":
            for m in re.finditer(r"""\[Http(Get|Post|Put|Delete)\(\s*"([^"]*)"\s*\)\]""", txt):
                endpoints.append(f"CS_{m.group(1).upper()} {m.group(2) or '/'} ({rel})")
            if not ts_res:
                for m in re.finditer(r"""^\s*using\s+([A-Za-z0-9_.]+)\s*;""", txt, re.M):
                    imports.append(m.group(1))
                for m in re.finditer(r"""\b(?:class|interface|record|struct|enum)\s+([A-Za-z0-9_]+)""", txt):
                    line = txt.count("\n", 0, m.start()) + 1
                    symbols.append(f"{rel}:{line} {m.group(1)}")
        elif ext == ".rb":
            for m in re.finditer(r"""^\s*(?:get|post|put|patch|delete)\s+['"]([^'"]+)['"]""", txt, re.M):
                endpoints.append(f"RAILS {m.group(1)} ({rel})")
            if not ts_res:
                for m in re.finditer(r"""^\s*(?:class|module|def)\s+([A-Za-z0-9_?!:]+)""", txt, re.M):
                    line = txt.count("\n", 0, m.start()) + 1
                    symbols.append(f"{rel}:{line} {m.group(1)}")
        elif ext in (".c", ".cc", ".cpp", ".cxx", ".h", ".hpp"):
            if not ts_res:
                for m in re.finditer(r"""^\s*#include\s+[<"]([^>"]+)[>"]""", txt, re.M):
                    imports.append(m.group(1))
                for m in re.finditer(r"""^(?:[A-Za-z_][A-Za-z0-9_:*&\s]+)\s+([A-Za-z_][A-Za-z0-9_]*)\s*\([^;]*\)\s*\{""", txt, re.M):
                    ident = m.group(1)
                    if ident not in {"if", "for", "while", "switch", "catch"}:
                        line = txt.count("\n", 0, m.start()) + 1
                        symbols.append(f"{rel}:{line} fn {ident}")
        elif ext == ".dart":
            for m in re.finditer(r"""^\s*import\s+['"]([^'"]+)['"]""", txt, re.M):
                imports.append(m.group(1))
            for m in re.finditer(r"""^\s*(?:class|mixin|enum)\s+([A-Za-z0-9_]+)""", txt, re.M):
                line = txt.count("\n", 0, m.start()) + 1
                symbols.append(f"{rel}:{line} {m.group(1)}")
        elif ext == ".sql":
            for m in re.finditer(r"""CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([A-Za-z0-9_."]+)""", txt, re.I):
                models.append(f"{rel}:{m.group(1)}")
        elif ext in (".yaml", ".yml") and "apiVersion:" in txt and "kind:" in txt:
            k8s_or_cloud.append("Kubernetes")
        elif ext == ".tf":
            k8s_or_cloud.append("Terraform")
            for provider in ("aws_", "google_", "azurerm_"):
                if provider in txt:
                    k8s_or_cloud.append(provider.rstrip("_"))

    if any(tok in rel.lower() for tok in ("auth", "security", "permission", "policy", "middleware", "guard")):
        security_signals.append(rel)

    return {
        "endpoints": endpoints[:25],
        "models": models[:25],
        "imports": sorted(set(imports))[:30],
        "symbols": symbols[:30],
        "cloud": sorted(set(k8s_or_cloud)),
        "security": security_signals,
        "parser_mode": parser_mode,
    }


def probe_language_servers(languages: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """Check which Language Server Protocol binaries are available for detected project languages."""
    targets = languages or list(_LSP_SERVERS.keys())
    results: List[Dict[str, Any]] = []
    for lang in targets:
        bins = _LSP_SERVERS.get(lang, [])
        found = next((b for b in bins if shutil.which(b)), None)
        if bins:
            results.append({"language": lang, "server": found, "available": bool(found), "candidates": bins})
    return results


def run_lsp_initialize_probe(server_bin: str, root: str = ".", timeout: float = 5.0) -> Dict[str, Any]:
    """Perform a single bounded JSON-RPC initialize+exit probe against a local LSP binary."""
    exe = shutil.which(server_bin)
    if not exe:
        return {"ok": False, "error": f"{server_bin} not installed"}
    root_uri = Path(os.path.abspath(root)).as_uri()
    req = json.dumps({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {"processId": os.getpid(), "rootUri": root_uri, "capabilities": {}},
    })
    exit_msg = json.dumps({"jsonrpc": "2.0", "method": "exit", "params": {}})
    payload = (
        f"Content-Length: {len(req.encode('utf-8'))}\r\n\r\n{req}"
        f"Content-Length: {len(exit_msg.encode('utf-8'))}\r\n\r\n{exit_msg}"
    ).encode("utf-8")
    try:
        proc = subprocess.run(
            [exe],
            input=payload,
            capture_output=True,
            shell=False,
            env=security.sanitized_subprocess_env(),
            timeout=max(1.0, min(timeout, 10.0)),
        )
        raw = proc.stdout.decode("utf-8", errors="ignore")
        return {"ok": "capabilities" in raw or "jsonrpc" in raw, "server": server_bin, "returncode": proc.returncode}
    except (subprocess.TimeoutExpired, OSError) as exc:
        return {"ok": False, "server": server_bin, "error": str(exc)}
