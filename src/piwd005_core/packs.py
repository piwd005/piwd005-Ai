"""Pluggable Language, Domain, and Platform pack registry, manifest validator, and scaffolder."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from piwd005_core import security

VALID_CATEGORIES = ("language", "domain", "platform")
_PACK_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")
_SKIP_DIRS = {
    ".git",
    "node_modules",
    "vendor",
    "__pycache__",
    ".venv",
    "venv",
    "dist",
    "build",
    ".next",
    ".gradle",
    "target",
}

CORE_SKILLS = frozenset({
    "architecture-rfc-and-scaling",
    "clean-architecture-polyglot",
    "cost-aware-model-tiering",
    "devops-docker-sre",
    "first-principles-planner",
    "git-workflow-and-pr-review",
    "hypothesis-root-cause-debugging",
    "owasp-security-auditor",
    "playwright-universal-e2e",
    "ponytail",
    "postgres-dba-guru",
    "query-clarity-and-design",
    "responsive-web-designer",
    "test-driven-implementation",
    "ui-ux-architect",
    "verification-and-two-stage-review",
})


def find_packs_dir() -> Optional[Path]:
    """Locate the built-in or installed packs/ directory."""
    env_dir = os.environ.get("PIWD005_PACKS_DIR", "").strip()
    repo_root = Path(__file__).resolve().parents[2]
    candidates = [
        Path(env_dir).expanduser() if env_dir else None,
        repo_root / "packs",
        Path.home() / ".local" / "share" / "piwd005-ai" / "packs",
        Path.home() / ".piwd005" / "packs",
    ]
    for cand in candidates:
        if cand is not None and cand.is_dir():
            return cand
    return None


def validate_pack_manifest(manifest: Any, expected_id: Optional[str] = None) -> List[str]:
    """Validate a pack.json manifest structure and return error messages (empty list = valid)."""
    errors: List[str] = []
    if not isinstance(manifest, dict):
        return ["Manifest must be a JSON object."]

    if manifest.get("schema_version") != 1:
        errors.append("schema_version must equal 1.")

    pack_id = manifest.get("id")
    if not isinstance(pack_id, str) or not _PACK_ID_RE.match(pack_id):
        errors.append("id must match ^[a-z0-9][a-z0-9-]{1,62}$.")
    elif expected_id and pack_id != expected_id:
        errors.append(f"id '{pack_id}' must match directory name '{expected_id}'.")

    if not isinstance(manifest.get("name"), str) or not manifest["name"].strip():
        errors.append("name must be a non-empty string.")

    cat = manifest.get("category")
    if cat not in VALID_CATEGORIES:
        errors.append(f"category must be one of {VALID_CATEGORIES}.")

    if not isinstance(manifest.get("description"), str) or len(manifest["description"].strip()) < 10:
        errors.append("description must be a descriptive string (>= 10 chars).")

    detect = manifest.get("detect")
    if not isinstance(detect, dict):
        errors.append("detect must be an object with files/extensions/markers lists.")
    else:
        for key in ("files", "extensions", "markers"):
            val = detect.get(key, [])
            if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
                errors.append(f"detect.{key} must be a list of strings.")

    commands = manifest.get("commands", {})
    if not isinstance(commands, dict):
        errors.append("commands must be an object.")
    else:
        for kind in ("build", "lint", "typecheck", "test", "audit_deps"):
            cmds = commands.get(kind, [])
            if not isinstance(cmds, list) or not all(
                isinstance(cmd, list) and cmd and all(isinstance(arg, str) for arg in cmd)
                for cmd in cmds
            ):
                errors.append(f"commands.{kind} must be a list of non-empty string command arrays.")

    for list_key in ("skills", "mcp_tools", "databases"):
        val = manifest.get(list_key, [])
        if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
            errors.append(f"{list_key} must be a list of strings.")

    return errors


def load_packs(packs_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Load and return all valid pack manifests sorted by priority and id."""
    base = packs_dir or find_packs_dir()
    if base is None or not base.is_dir():
        return []
    packs: List[Dict[str, Any]] = []
    for entry in sorted(base.iterdir()):
        if not entry.is_dir():
            continue
        mf = entry / "pack.json"
        if not mf.is_file():
            continue
        ok, txt = security.read_bounded_text(str(mf), max_bytes=128 * 1024)
        if not ok:
            continue
        try:
            data = json.loads(txt)
        except Exception:
            continue
        if validate_pack_manifest(data, expected_id=entry.name):
            continue
        data = dict(data)
        data["_pack_dir"] = str(entry)
        packs.append(data)
    packs.sort(key=lambda p: (int(p.get("priority", 50)), str(p.get("id", ""))))
    return packs


def validate_all_packs(packs_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Validate every pack directory under packs_dir and report any schema failures."""
    base = packs_dir or find_packs_dir()
    if base is None or not base.is_dir():
        return {"ok": False, "packs_checked": 0, "errors": ["packs/ directory not found."]}
    checked = 0
    errors: List[str] = []
    for entry in sorted(base.iterdir()):
        if not entry.is_dir():
            continue
        mf = entry / "pack.json"
        if not mf.is_file():
            errors.append(f"{entry.name}: missing pack.json")
            continue
        checked += 1
        try:
            data = json.loads(mf.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"{entry.name}: invalid JSON ({exc})")
            continue
        errs = validate_pack_manifest(data, expected_id=entry.name)
        for e in errs:
            errors.append(f"{entry.name}: {e}")
    return {"ok": not errors and checked > 0, "packs_checked": checked, "errors": errors}


def _collect_repo_signals(root: str) -> Dict[str, Any]:
    root_path = Path(root)
    top_entries: set[str] = set()
    extensions: set[str] = set()
    if root_path.is_file():
        top_entries.add(root_path.name)
        if root_path.suffix:
            extensions.add(root_path.suffix.lower())
    elif root_path.is_dir():
        try:
            top_entries = set(os.listdir(root))
        except OSError:
            top_entries = set()
        seen = 0
        for cur, dirs, files in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d not in _SKIP_DIRS)
            for fn in sorted(files):
                seen += 1
                if fn not in top_entries and (
                    fn in {"go.mod", "Cargo.toml", "pom.xml", "composer.json", "package.json", "pyproject.toml", "Gemfile", "__manifest__.py"}
                ):
                    top_entries.add(fn)
                _, ext = os.path.splitext(fn)
                if ext:
                    extensions.add(ext.lower())
                if seen >= 120:
                    break
            if seen >= 120:
                break

    manifest_blob = ""
    for mf in (
        "pyproject.toml",
        "requirements.txt",
        "package.json",
        "composer.json",
        "Gemfile",
        "go.mod",
        "Cargo.toml",
        "pom.xml",
        "build.gradle",
        "build.gradle.kts",
    ):
        mp = root_path / mf
        if mp.is_file():
            ok, txt = security.read_bounded_text(str(mp), max_bytes=64 * 1024)
            if ok:
                manifest_blob += "\n" + txt.lower()

    return {
        "top_entries": top_entries,
        "extensions": extensions,
        "manifest_blob": manifest_blob,
    }


def _read_piwd_config(root: str) -> Dict[str, Any]:
    cfg = Path(root) / ".piwd" / "config.json"
    if not cfg.is_file():
        return {}
    ok, txt = security.read_bounded_text(str(cfg), max_bytes=64 * 1024)
    if not ok:
        return {}
    try:
        data = json.loads(txt)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _matches_pattern(entry: str, pattern: str) -> bool:
    if pattern.startswith("*."):
        return entry.lower().endswith(pattern[1:].lower())
    return entry == pattern


def detect_active_packs(
    target_path: str = ".",
    explicit_packs: Optional[List[str]] = None,
    packs_dir: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Detect active language, domain, and platform packs for a repository."""
    ok_t, target_or_err = security.validate_dir_or_file(target_path)
    root = target_or_err if ok_t else os.path.abspath(".")
    all_packs = load_packs(packs_dir)
    if not all_packs:
        return []

    cfg = _read_piwd_config(root)
    forced = set(explicit_packs or []) | set(cfg.get("packs", []) if isinstance(cfg.get("packs"), list) else [])
    disabled = set(cfg.get("disabled_packs", []) if isinstance(cfg.get("disabled_packs"), list) else [])
    sig = _collect_repo_signals(root)
    top_entries: set[str] = sig["top_entries"]
    extensions: set[str] = sig["extensions"]
    manifest_blob: str = sig["manifest_blob"]

    active: List[Dict[str, Any]] = []
    for pack in all_packs:
        pid = pack["id"]
        if pid in disabled:
            continue
        reasons: List[str] = []
        if pid in forced:
            reasons.append("explicit-config")

        det = pack.get("detect", {})
        for pat in det.get("files", []):
            if any(_matches_pattern(e, pat) for e in top_entries):
                reasons.append(f"file:{pat}")
        for ext in det.get("extensions", []):
            if ext.lower() in extensions:
                reasons.append(f"ext:{ext}")
        for marker in det.get("markers", []):
            if marker.lower() in manifest_blob:
                reasons.append(f"marker:{marker}")

        if reasons:
            enriched = dict(pack)
            enriched["match_reasons"] = sorted(set(reasons))[:8]
            active.append(enriched)

    return active


def all_pack_skill_map(packs_dir: Optional[Path] = None) -> Dict[str, List[str]]:
    """Return mapping of skill_name -> list of pack_ids declaring it."""
    mapping: Dict[str, List[str]] = {}
    for pack in load_packs(packs_dir):
        pid = pack["id"]
        for sk in pack.get("skills", []):
            mapping.setdefault(sk, []).append(pid)
    return mapping


def scaffold_pack(pack_id: str, category: str = "language", packs_dir: Optional[Path] = None) -> Path:
    """Create a validated pack skeleton under packs_dir/<pack_id>/pack.json."""
    pid = (pack_id or "").strip().lower()
    if not _PACK_ID_RE.match(pid):
        raise ValueError("pack_id must match ^[a-z0-9][a-z0-9-]{1,62}$")
    if category not in VALID_CATEGORIES:
        raise ValueError(f"category must be one of {VALID_CATEGORIES}")

    base = packs_dir or find_packs_dir()
    if base is None:
        base = Path.cwd() / "packs"
    base.mkdir(parents=True, exist_ok=True)
    target_dir = base / pid
    if target_dir.exists():
        raise FileExistsError(f"Pack directory already exists: {target_dir}")

    title = pid.replace("-", " ").title()
    manifest = {
        "schema_version": 1,
        "id": pid,
        "name": f"{title} Pack",
        "category": category,
        "version": "0.1.0",
        "description": f"{title} {category} adapter, verification commands, and skill bindings.",
        "detect": {
            "files": [],
            "extensions": [],
            "markers": [],
        },
        "commands": {
            "build": [],
            "lint": [],
            "typecheck": [],
            "test": [],
            "audit_deps": [],
        },
        "skills": [],
        "mcp_tools": ["super_context", "super_verify"],
        "databases": [],
        "priority": 40,
    }
    target_dir.mkdir(parents=True, exist_ok=True)
    security.atomic_write_text(str(target_dir / "pack.json"), json.dumps(manifest, indent=2) + "\n", must_not_exist=True, mode=0o644)
    return target_dir
