"""Universal Project Intelligence: multi-stack discovery, incremental file index, API/DB/dependency/boundary extraction."""

import ast
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from piwd005_core import security

_SKIP_DIRS = {".git", "node_modules", "vendor", "__pycache__", ".venv", "venv", "dist", "build", ".next", ".gradle", "target"}
_CODE_EXTS = (".py", ".php", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".kt", ".java", ".dart", ".rb", ".cs", ".c", ".cpp", ".sql", ".tf", ".yaml", ".yml", ".xml")


def discover_project(target_path: str = ".") -> Dict[str, Any]:
    """Detect languages, frameworks, databases, cloud/infra, build systems, and test commands."""
    root = os.path.abspath(target_path)
    stacks: List[str] = []
    databases: List[str] = []
    cloud_infra: List[str] = []
    configs: List[str] = []
    test_cmds: List[str] = []
    deps_seen: List[str] = []

    top_entries = set(os.listdir(root)) if os.path.isdir(root) else set()

    def _add(lst: List[str], item: str):
        if item not in lst:
            lst.append(item)

    if "__manifest__.py" in top_entries or "odoo-bin" in top_entries:
        _add(stacks, "Odoo Addon")
        _add(databases, "PostgreSQL")
        _add(test_cmds, f"odoo-dev full-audit {root}")

    if "artisan" in top_entries:
        _add(stacks, "Laravel PHP")
        _add(test_cmds, "php artisan test")
    elif "spark" in top_entries:
        _add(stacks, "CodeIgniter 4")
        _add(test_cmds, "vendor/bin/phpunit")
    if "composer.json" in top_entries:
        try:
            comp = json.loads((Path(root) / "composer.json").read_text(encoding="utf-8", errors="ignore"))
            req = {**comp.get("require", {}), **comp.get("require-dev", {})}
            req_low = " ".join(req.keys()).lower()
            if "symfony/" in req_low:
                _add(stacks, "Symfony PHP")
            if "laravel/" in req_low:
                _add(stacks, "Laravel PHP")
            elif not any(s.endswith("PHP") or s == "CodeIgniter 4" for s in stacks):
                _add(stacks, "PHP")
            deps_seen.extend(sorted(req.keys())[:20])
        except Exception:
            _add(stacks, "PHP")

    if "package.json" in top_entries:
        try:
            pkg = json.loads((Path(root) / "package.json").read_text(encoding="utf-8", errors="ignore"))
            deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
            if "next" in deps:
                _add(stacks, "Next.js")
            elif "react" in deps:
                _add(stacks, "React")
            elif "vue" in deps:
                _add(stacks, "Vue")
            elif "@angular/core" in deps:
                _add(stacks, "Angular")
            else:
                _add(stacks, "Node.js")
            dep_str = " ".join(deps.keys()).lower()
            if "pg" in deps or "postgres" in dep_str:
                _add(databases, "PostgreSQL")
            if "mysql" in dep_str:
                _add(databases, "MySQL / MariaDB")
            if "redis" in deps or "ioredis" in deps:
                _add(databases, "Redis")
            if "mongodb" in dep_str or "mongoose" in deps:
                _add(databases, "MongoDB")
            if pkg.get("scripts", {}).get("test"):
                _add(test_cmds, "npm test")
            deps_seen.extend(sorted(deps.keys())[:25])
        except Exception:
            _add(stacks, "Node.js")

    py_manifest = ""
    for mf in ("pyproject.toml", "requirements.txt", "requirements-core.txt"):
        if mf in top_entries:
            py_manifest += "\n" + (Path(root) / mf).read_text(encoding="utf-8", errors="ignore")
    if py_manifest:
        _add(stacks, "Python")
        py_low = py_manifest.lower()
        if "fastapi" in py_low:
            _add(stacks, "FastAPI")
        if "django" in py_low:
            _add(stacks, "Django")
        if any(tok in py_low for tok in ("torch", "transformers", "langchain", "openai", "anthropic", "google-genai", "scikit-learn")):
            _add(stacks, "AI/ML")
        if any(tok in py_low for tok in ("psycopg", "asyncpg")):
            _add(databases, "PostgreSQL")
        if "pymysql" in py_low or "mysqlclient" in py_low:
            _add(databases, "MySQL / MariaDB")
        if "redis" in py_low:
            _add(databases, "Redis")
        if "pymongo" in py_low or "motor" in py_low:
            _add(databases, "MongoDB")
        if os.path.isdir(os.path.join(root, "tests")):
            _add(test_cmds, "pytest -q")

    if "build.gradle.kts" in top_entries or "build.gradle" in top_entries:
        gtxt = ""
        for gf in ("build.gradle.kts", "build.gradle", "app/build.gradle.kts", "app/build.gradle"):
            gp = Path(root) / gf
            if gp.is_file():
                gtxt += gp.read_text(encoding="utf-8", errors="ignore").lower()
        if "springframework.boot" in gtxt:
            _add(stacks, "Java / Spring Boot")
        else:
            _add(stacks, "Android / Gradle")
        if "gradlew" in top_entries:
            _add(test_cmds, "./gradlew test")
    if "go.mod" in top_entries:
        _add(stacks, "Go")
        _add(test_cmds, "go test ./...")
    if "Cargo.toml" in top_entries:
        _add(stacks, "Rust")
        _add(test_cmds, "cargo test")
    if "pom.xml" in top_entries:
        ptxt = (Path(root) / "pom.xml").read_text(encoding="utf-8", errors="ignore").lower()
        _add(stacks, "Java / Spring Boot" if "spring-boot" in ptxt else "Java / Maven")
        _add(test_cmds, "mvn test")
    if "pubspec.yaml" in top_entries:
        _add(stacks, "Flutter / Dart")
        _add(test_cmds, "flutter test")
    if "Gemfile" in top_entries:
        gem_txt = (Path(root) / "Gemfile").read_text(encoding="utf-8", errors="ignore").lower()
        _add(stacks, "Ruby on Rails" if "rails" in gem_txt else "Ruby")
        _add(test_cmds, "bundle exec rspec")
    if any(fn.endswith((".csproj", ".sln")) for fn in top_entries):
        _add(stacks, ".NET / C#")
        _add(test_cmds, "dotnet test")
    if "CMakeLists.txt" in top_entries or any(fn.endswith((".c", ".cpp", ".cc")) for fn in top_entries):
        _add(stacks, "C / C++")
        _add(test_cmds, "ctest --output-on-failure" if "CMakeLists.txt" in top_entries else "make test")
    if any(fn.endswith(".tf") for fn in top_entries):
        _add(stacks, "Terraform")
        _add(cloud_infra, "Terraform")
        _add(test_cmds, "terraform validate")
    if "Dockerfile" in top_entries or "docker-compose.yml" in top_entries or "docker-compose.yaml" in top_entries:
        _add(cloud_infra, "Docker")

    for cfg in (
        ".env", "odoo.conf", "docker-compose.yml", "docker-compose.yaml", "tsconfig.json",
        "Dockerfile", "pyproject.toml", "package.json", "composer.json", "go.mod",
        "Cargo.toml", "pom.xml", "pubspec.yaml", "CMakeLists.txt",
    ):
        if cfg in top_entries:
            configs.append(cfg)

    return {
        "path": root,
        "stacks": stacks or ["Generic"],
        "databases": databases,
        "cloud_infra": cloud_infra,
        "configs": configs,
        "dependencies_preview": deps_seen[:30],
        "recommended_commands": test_cmds,
    }


def _cache_file_for(root: str) -> Path:
    digest = hashlib.sha256(root.encode("utf-8")).hexdigest()[:16]
    return security.get_private_tmp_dir() / f"index_{digest}.json"


def _analyze_file(rel: str, full: str) -> Dict[str, Any]:
    endpoints: List[str] = []
    models: List[str] = []
    imports: List[str] = []
    symbols: List[str] = []
    k8s_or_cloud: List[str] = []
    security_signals: List[str] = []

    ok, txt = security.read_bounded_text(full, max_bytes=512 * 1024)
    if not ok:
        return {"endpoints": [], "models": [], "imports": [], "symbols": [], "cloud": [], "security": []}

    if rel.endswith(".py"):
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
                    if any(k in b for b in bases for k in ("Model", "Base", "SQLModel")):
                        models.append(f"{rel}:{node.name}")
        except SyntaxError:
            pass
        for m in re.finditer(r"""@(?:app|router)\.(get|post|put|patch|delete)\(\s*['"]([^'"]+)['"]""", txt):
            endpoints.append(f"{m.group(1).upper()} {m.group(2)} ({rel})")
        for m in re.finditer(r"""\bpath\(\s*['"]([^'"]+)['"]""", txt):
            endpoints.append(f"DJANGO {m.group(1)} ({rel})")
    elif rel.endswith((".ts", ".tsx", ".js", ".jsx")):
        if rel.endswith(("route.ts", "route.js")) and "/api/" in rel.replace("\\", "/"):
            endpoints.append(f"NEXT_API {rel}")
        for m in re.finditer(r"""(?:app|router)\.(get|post|put|patch|delete)\(\s*['"]([^'"]+)['"]""", txt):
            endpoints.append(f"{m.group(1).upper()} {m.group(2)} ({rel})")
        for m in re.finditer(r"""from\s+['"]([^'"]+)['"]""", txt):
            imports.append(m.group(1))
        for m in re.finditer(r"""export\s+(?:async\s+)?(?:function|class)\s+([A-Za-z0-9_]+)""", txt):
            symbols.append(f"{rel} export {m.group(1)}")
    elif rel.endswith(".php"):
        for m in re.finditer(r"""Route::(get|post|put|patch|delete)\(\s*['"]([^'"]+)['"]""", txt):
            endpoints.append(f"{m.group(1).upper()} {m.group(2)} ({rel})")
        for m in re.finditer(r"""class\s+(\w+)\s+extends\s+Model\b""", txt):
            models.append(f"{rel}:{m.group(1)}")
        for m in re.finditer(r"""(?:class|function)\s+([A-Za-z0-9_]+)""", txt):
            symbols.append(f"{rel} {m.group(1)}")
    elif rel.endswith(".go"):
        for m in re.finditer(r"""\.(?:GET|POST|PUT|PATCH|DELETE|HandleFunc)\(\s*["']([^"']+)["']""", txt):
            endpoints.append(f"GO {m.group(1)} ({rel})")
        for m in re.finditer(r"""^func\s+(?:\([^)]+\)\s+)?([A-Za-z0-9_]+)""", txt, re.M):
            symbols.append(f"{rel} func {m.group(1)}")
    elif rel.endswith(".rs"):
        for m in re.finditer(r"""^\s*(?:pub\s+)?(?:async\s+)?(?:fn|struct|enum)\s+([A-Za-z0-9_]+)""", txt, re.M):
            symbols.append(f"{rel} {m.group(1)}")
    elif rel.endswith(".java") or rel.endswith(".kt"):
        for m in re.finditer(r"""@(Get|Post|Put|Delete|Request)Mapping\(\s*(?:value\s*=\s*)?["']([^"']+)["']""", txt):
            endpoints.append(f"{m.group(1).upper()} {m.group(2)} ({rel})")
    elif rel.endswith(".sql"):
        for m in re.finditer(r"""CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([A-Za-z0-9_."]+)""", txt, re.I):
            models.append(f"{rel}:{m.group(1)}")
    elif rel.endswith((".yaml", ".yml")) and "apiVersion:" in txt and "kind:" in txt:
        k8s_or_cloud.append("Kubernetes")
    elif rel.endswith(".tf"):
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
        "symbols": symbols[:25],
        "cloud": sorted(set(k8s_or_cloud)),
        "security": security_signals,
    }


def analyze_project_intelligence(target_path: str = ".") -> Dict[str, Any]:
    """Build incremental project intelligence (endpoints, models, symbols, dependency graph, infra, boundaries)."""
    ok_t, target_or_err = security.validate_dir_or_file(target_path)
    if not ok_t:
        return {"error": target_or_err}
    root = target_or_err
    disc = discover_project(root)

    cache_path = _cache_file_for(root)
    cache: Dict[str, Any] = {}
    if cache_path.is_file():
        try:
            cache = json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception:
            cache = {}

    new_cache: Dict[str, Any] = {}
    cache_hits = 0
    files_indexed = 0
    endpoints: List[str] = []
    models: List[str] = []
    symbols: List[str] = []
    dep_graph: Dict[str, List[str]] = {}
    security_boundaries: List[str] = []
    cloud_extra = set(disc.get("cloud_infra", []))
    entrypoints: List[str] = []

    if os.path.isdir(root):
        for cur, dirs, files in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d not in _SKIP_DIRS)
            for fn in sorted(files):
                if not fn.endswith(_CODE_EXTS):
                    continue
                full = os.path.join(cur, fn)
                rel = os.path.relpath(full, root)
                if files_indexed >= 400:
                    break
                try:
                    st = os.stat(full)
                except OSError:
                    continue
                files_indexed += 1
                if len(entrypoints) < 60:
                    entrypoints.append(rel)
                sig = f"v2:{st.st_mtime_ns}:{st.st_size}"
                cached = cache.get(rel)
                if cached and cached.get("sig") == sig:
                    meta = cached["meta"]
                    cache_hits += 1
                else:
                    meta = _analyze_file(rel, full)
                new_cache[rel] = {"sig": sig, "meta": meta}
                endpoints.extend(meta.get("endpoints", []))
                models.extend(meta.get("models", []))
                symbols.extend(meta.get("symbols", []))
                if meta.get("imports"):
                    dep_graph[rel] = meta["imports"]
                cloud_extra.update(meta.get("cloud", []))
                security_boundaries.extend(meta.get("security", []))
            if files_indexed >= 400:
                break

    try:
        security.atomic_write_text(str(cache_path), json.dumps(new_cache), must_not_exist=False, mode=0o600)
    except Exception:
        pass

    return {
        **disc,
        "cloud_infra": sorted(cloud_extra),
        "index_stats": {"files_indexed": files_indexed, "cache_hits": cache_hits},
        "entrypoints": entrypoints,
        "api_endpoints": endpoints[:50],
        "db_models": models[:50],
        "symbol_index": symbols[:80],
        "dependency_graph": dict(list(dep_graph.items())[:40]),
        "security_boundaries": sorted(set(security_boundaries))[:30],
    }


def extract_relevant_code_context(
    target_path: str,
    question: str,
    intel: Optional[Dict[str, Any]] = None,
    max_files: int = 4,
    max_chars: int = 7000,
) -> Dict[str, Any]:
    """Retrieve symbol-level implementation blocks and source-code excerpts relevant to a question."""
    ok_t, target_or_err = security.validate_dir_or_file(target_path)
    if not ok_t:
        return {"matched_symbols": [], "matched_dependencies": {}, "excerpts": []}
    root = target_or_err

    stop_words = {
        "the", "and", "for", "with", "that", "this", "from", "how", "what", "why", "when", "where",
        "does", "should", "could", "would", "can", "into", "about", "there", "which", "have", "has",
    }
    raw_tokens = re.findall(r"[A-Za-z0-9_]{2,}", question or "")
    q_tokens: set[str] = set()
    for tok in raw_tokens:
        low = tok.lower()
        if low not in stop_words:
            q_tokens.add(low)
        for sub in re.split(r"[_]|(?<=[a-z])(?=[A-Z])", tok):
            sl = sub.lower()
            if len(sl) >= 3 and sl not in stop_words:
                q_tokens.add(sl)

    if intel is None:
        intel = analyze_project_intelligence(root)

    matched_symbols = [
        sym for sym in intel.get("symbol_index", [])
        if any(t in sym.lower() for t in q_tokens)
    ][:20]

    scored_files: List[tuple[int, str, str, str]] = []
    if os.path.isfile(root):
        candidates = [(os.path.basename(root), root)]
    else:
        candidates = []
        for cur, dirs, files in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d not in _SKIP_DIRS)
            for fn in sorted(files):
                if fn.endswith(_CODE_EXTS):
                    full = os.path.join(cur, fn)
                    candidates.append((os.path.relpath(full, root), full))
                if len(candidates) >= 300:
                    break
            if len(candidates) >= 300:
                break

    for rel, full in candidates:
        ok_r, _ = security.validate_read_path(full)
        if not ok_r:
            continue
        try:
            st = os.stat(full)
            if st.st_size > 250_000:
                continue
            txt = Path(full).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel_low = rel.lower()
        txt_low = txt.lower()
        score = 0
        for tok in q_tokens:
            if tok in rel_low:
                score += 6
            hits = txt_low.count(tok)
            if hits:
                score += min(hits, 5) * 2
        if any(sym.startswith(f"{rel}:") for sym in matched_symbols):
            score += 5
        if score > 0:
            scored_files.append((score, rel, full, txt))

    scored_files.sort(key=lambda item: (-item[0], item[1]))
    excerpts: List[Dict[str, Any]] = []
    matched_deps: Dict[str, List[str]] = {}
    dep_graph = intel.get("dependency_graph", {})
    used_chars = 0

    for score, rel, _full, txt in scored_files[:max_files]:
        if used_chars >= max_chars:
            break
        lines = txt.splitlines()
        start_line, end_line = 1, min(len(lines), 45)
        best_span = None

        if rel.endswith(".py"):
            try:
                tree = ast.parse(txt)
                best_node_score = -1
                for node in ast.walk(tree):
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        s_ln = node.lineno
                        e_ln = getattr(node, "end_lineno", min(len(lines), s_ln + 35))
                        block = "\n".join(lines[s_ln - 1 : e_ln]).lower()
                        n_score = sum(3 if tok in node.name.lower() else (1 if tok in block else 0) for tok in q_tokens)
                        if n_score > best_node_score:
                            best_node_score = n_score
                            best_span = (s_ln, min(e_ln, s_ln + 45))
            except SyntaxError:
                best_span = None

        if best_span is None:
            best_ln = 1
            best_lscore = -1
            for idx, ln in enumerate(lines, start=1):
                l_low = ln.lower()
                lscore = sum(1 for tok in q_tokens if tok in l_low)
                if lscore > best_lscore:
                    best_lscore = lscore
                    best_ln = idx
            start_line = max(1, best_ln - 8)
            end_line = min(len(lines), best_ln + 28)
        else:
            start_line, end_line = best_span

        numbered = [f"{ln_no}: {lines[ln_no - 1]}" for ln_no in range(start_line, end_line + 1)]
        snippet = security.redact_secrets("\n".join(numbered))
        if len(snippet) > (max_chars - used_chars):
            snippet = snippet[: max(200, max_chars - used_chars)] + "\n... [truncated]"
        used_chars += len(snippet)
        excerpts.append({
            "file": rel,
            "start_line": start_line,
            "end_line": end_line,
            "score": score,
            "code": snippet,
        })
        if rel in dep_graph:
            matched_deps[rel] = dep_graph[rel][:15]

    return {
        "matched_symbols": matched_symbols,
        "matched_dependencies": matched_deps,
        "excerpts": excerpts,
    }
