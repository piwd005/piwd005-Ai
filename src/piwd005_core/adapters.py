"""Modular LanguageAdapter interface and registry replacing monolithic stack detection."""

from __future__ import annotations

import json
import os
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from piwd005_core import packs, security


def _find_tool(name: str) -> Optional[str]:
    cand = shutil.which(name)
    if cand:
        return cand
    for bindir in (
        Path(sys.executable).resolve().parent,
        Path.home() / ".local" / "share" / "piwd005-ai" / "venv" / "bin",
        Path.home() / ".local" / "bin",
    ):
        tool_path = bindir / name
        if tool_path.is_file() and os.access(tool_path, os.X_OK):
            return str(tool_path)
    return None


@dataclass
class AdapterPlan:
    """Detected build, lint, typecheck, test, and dependency-audit commands for one adapter."""

    pack_id: str
    language: str
    markers: List[str] = field(default_factory=list)
    build: List[List[str]] = field(default_factory=list)
    lint: List[List[str]] = field(default_factory=list)
    typecheck: List[List[str]] = field(default_factory=list)
    test: List[List[str]] = field(default_factory=list)
    audit_deps: List[List[str]] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)


class LanguageAdapter:
    """Base interface implemented by each language or toolchain adapter."""

    pack_id: str = ""
    language: str = ""

    def detect(self, root: Path, top_entries: set[str]) -> List[str]:
        return []

    def build_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        return []

    def lint_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        return []

    def typecheck_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        return []

    def test_commands(self, root: Path, top_entries: set[str]) -> Tuple[List[List[str]], List[str]]:
        return ([], [])

    def audit_deps_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        return []

    def build_plan(self, root: Path, top_entries: set[str]) -> Optional[AdapterPlan]:
        markers = self.detect(root, top_entries)
        if not markers:
            return None
        tests, notes = self.test_commands(root, top_entries)
        return AdapterPlan(
            pack_id=self.pack_id,
            language=self.language,
            markers=markers,
            build=self.build_commands(root, top_entries),
            lint=self.lint_commands(root, top_entries),
            typecheck=self.typecheck_commands(root, top_entries),
            test=tests,
            audit_deps=self.audit_deps_commands(root, top_entries),
            notes=notes,
        )


class PythonAdapter(LanguageAdapter):
    pack_id = "lang-python"
    language = "Python"

    _PY_MARKERS = {"pyproject.toml", "requirements.txt", "requirements-core.txt", "setup.py", "Pipfile"}

    def detect(self, root: Path, top_entries: set[str]) -> List[str]:
        hits = sorted(m for m in self._PY_MARKERS if m in top_entries)
        if not hits and any(fn.endswith(".py") for fn in top_entries):
            hits.append("*.py")
        if not hits and (root / "tests").is_dir():
            try:
                if any(fn.endswith(".py") for fn in os.listdir(root / "tests")):
                    hits.append("tests/*.py")
            except OSError:
                pass
        return hits

    def _python_bin(self, root: Path) -> str:
        for rel in (".venv/bin/python", "venv/bin/python"):
            vp = root / rel
            if vp.is_file() and os.access(vp, os.X_OK):
                return str(vp)
        return sys.executable

    def lint_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        ruff = _find_tool("ruff")
        return [[ruff, "check", "--select", "E9,F", "."]] if ruff else []

    def typecheck_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        cmds: List[List[str]] = []
        mypy = _find_tool("mypy")
        if mypy and ("pyproject.toml" in top_entries or (root / "mypy.ini").is_file()):
            cmds.append([mypy, "."])
        pyright = _find_tool("pyright")
        if pyright and (root / "pyrightconfig.json").is_file():
            cmds.append([pyright])
        return cmds

    def test_commands(self, root: Path, top_entries: set[str]) -> Tuple[List[List[str]], List[str]]:
        has_tests = (root / "tests").is_dir() or any(
            fn.startswith("test_") and fn.endswith(".py") for fn in top_entries
        )
        if not has_tests:
            return ([], [])
        py = self._python_bin(root)
        if _find_tool("pytest") or (root / ".venv/bin/pytest").is_file():
            return ([[py, "-m", "pytest", "-q"]], [])
        return ([[py, "-m", "unittest", "discover", "-s", "tests", "-q"]], [])

    def audit_deps_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        cmds: List[List[str]] = []
        pip_audit = _find_tool("pip-audit")
        if pip_audit:
            if "requirements.lock" in top_entries:
                cmds.append([pip_audit, "-r", "requirements.lock"])
            elif "requirements.txt" in top_entries:
                cmds.append([pip_audit, "-r", "requirements.txt"])
            elif "pyproject.toml" in top_entries:
                cmds.append([pip_audit])
        bandit = _find_tool("bandit")
        if bandit:
            cmds.append([bandit, "-r", ".", "-q", "-ll"])
        return cmds


class TypeScriptJSAdapter(LanguageAdapter):
    pack_id = "lang-typescript"
    language = "TypeScript / JavaScript"

    def detect(self, root: Path, top_entries: set[str]) -> List[str]:
        hits = []
        for fn in ("package.json", "tsconfig.json"):
            if fn in top_entries:
                hits.append(fn)
        if not hits and any(fn.endswith((".ts", ".tsx", ".js", ".jsx")) for fn in top_entries):
            hits.append("*.ts/*.js")
        return hits

    def _pkg(self, root: Path) -> Dict[str, object]:
        pj = root / "package.json"
        if not pj.is_file():
            return {}
        ok, txt = security.read_bounded_text(str(pj), max_bytes=128 * 1024)
        if not ok:
            return {}
        try:
            data = json.loads(txt)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def build_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        scripts = self._pkg(root).get("scripts", {})
        if isinstance(scripts, dict) and scripts.get("build") and _find_tool("npm"):
            return [["npm", "run", "build"]]
        return []

    def lint_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        scripts = self._pkg(root).get("scripts", {})
        if isinstance(scripts, dict) and scripts.get("lint") and _find_tool("npm"):
            return [["npm", "run", "lint"]]
        return []

    def typecheck_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        if "tsconfig.json" not in top_entries:
            return []
        local_tsc = root / "node_modules" / ".bin" / "tsc"
        if local_tsc.is_file():
            return [[str(local_tsc), "--noEmit"]]
        tsc = _find_tool("tsc")
        return [[tsc, "--noEmit"]] if tsc else []

    def test_commands(self, root: Path, top_entries: set[str]) -> Tuple[List[List[str]], List[str]]:
        cmds: List[List[str]] = []
        notes: List[str] = []
        if "tsconfig.json" in top_entries:
            local_tsc = root / "node_modules" / ".bin" / "tsc"
            if local_tsc.is_file():
                cmds.append([str(local_tsc), "--noEmit"])
            elif _find_tool("npx"):
                cmds.append(["npx", "--no-install", "tsc", "--noEmit"])
            else:
                notes.append("npx (for TypeScript tsc --noEmit)")
        pkg = self._pkg(root)
        scripts = pkg.get("scripts", {})
        test_script = str(scripts.get("test", "") if isinstance(scripts, dict) else "")
        if test_script and "no test specified" not in test_script.lower():
            if _find_tool("npm"):
                cmds.append(["npm", "test"])
            else:
                notes.append("npm (for package.json test script)")
        return (cmds, notes)

    def audit_deps_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        if ("package-lock.json" in top_entries or "npm-shrinkwrap.json" in top_entries) and _find_tool("npm"):
            return [["npm", "audit", "--audit-level=high"]]
        return []


class GoAdapter(LanguageAdapter):
    pack_id = "lang-go"
    language = "Go"

    def detect(self, root: Path, top_entries: set[str]) -> List[str]:
        return ["go.mod"] if "go.mod" in top_entries else ([] if not any(f.endswith(".go") for f in top_entries) else ["*.go"])

    def build_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        return [["go", "build", "./..."]] if "go.mod" in top_entries and _find_tool("go") else []

    def lint_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        cmds: List[List[str]] = []
        if "go.mod" in top_entries and _find_tool("go"):
            cmds.append(["go", "vet", "./..."])
        if _find_tool("golangci-lint"):
            cmds.append(["golangci-lint", "run"])
        return cmds

    def test_commands(self, root: Path, top_entries: set[str]) -> Tuple[List[List[str]], List[str]]:
        if "go.mod" not in top_entries:
            return ([], [])
        if _find_tool("go"):
            return ([["go", "test", "./..."]], [])
        return ([], ["go (for go test ./...)"])

    def audit_deps_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        if "go.mod" in top_entries and _find_tool("govulncheck"):
            return [["govulncheck", "./..."]]
        return []


class RustAdapter(LanguageAdapter):
    pack_id = "lang-rust"
    language = "Rust"

    def detect(self, root: Path, top_entries: set[str]) -> List[str]:
        return ["Cargo.toml"] if "Cargo.toml" in top_entries else []

    def build_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        return [["cargo", "build"]] if _find_tool("cargo") else []

    def lint_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        return [["cargo", "clippy", "--", "-D", "warnings"]] if _find_tool("cargo") else []

    def typecheck_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        return [["cargo", "check"]] if _find_tool("cargo") else []

    def test_commands(self, root: Path, top_entries: set[str]) -> Tuple[List[List[str]], List[str]]:
        if _find_tool("cargo"):
            return ([["cargo", "test"]], [])
        return ([], ["cargo (for cargo test)"])

    def audit_deps_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        if _find_tool("cargo-audit"):
            return [["cargo", "audit"]]
        return []


class JavaAdapter(LanguageAdapter):
    pack_id = "lang-java"
    language = "Java / JVM"

    def detect(self, root: Path, top_entries: set[str]) -> List[str]:
        return sorted(f for f in ("pom.xml", "build.gradle", "build.gradle.kts") if f in top_entries)

    def build_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        if "pom.xml" in top_entries and _find_tool("mvn"):
            return [["mvn", "-B", "compile"]]
        if "gradlew" in top_entries and os.access(root / "gradlew", os.X_OK):
            return [["./gradlew", "assemble"]]
        return []

    def test_commands(self, root: Path, top_entries: set[str]) -> Tuple[List[List[str]], List[str]]:
        cmds: List[List[str]] = []
        notes: List[str] = []
        if "gradlew" in top_entries and os.access(root / "gradlew", os.X_OK):
            cmds.append(["./gradlew", "test"])
        if "pom.xml" in top_entries:
            if _find_tool("mvn"):
                cmds.append(["mvn", "test", "-q"])
            else:
                notes.append("mvn (for mvn test)")
        return (cmds, notes)


class PHPAdapter(LanguageAdapter):
    pack_id = "lang-php"
    language = "PHP"

    def detect(self, root: Path, top_entries: set[str]) -> List[str]:
        hits = sorted(f for f in ("composer.json", "artisan", "spark") if f in top_entries)
        if not hits and any(f.endswith(".php") for f in top_entries):
            hits.append("*.php")
        return hits

    def typecheck_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        if (root / "vendor" / "bin" / "phpstan").is_file() and _find_tool("php"):
            return [["php", os.path.join("vendor", "bin", "phpstan"), "analyse", "--no-progress"]]
        return []

    def test_commands(self, root: Path, top_entries: set[str]) -> Tuple[List[List[str]], List[str]]:
        cmds: List[List[str]] = []
        notes: List[str] = []
        php_bin = _find_tool("php")
        if "artisan" in top_entries:
            if php_bin:
                cmds.append(["php", "artisan", "test"])
            else:
                notes.append("php (for artisan test)")
        elif (root / "vendor" / "bin" / "phpunit").is_file():
            if php_bin:
                cmds.append(["php", os.path.join("vendor", "bin", "phpunit")])
            else:
                notes.append("php (for vendor/bin/phpunit)")
        if (root / "vendor" / "bin" / "phpstan").is_file():
            if php_bin:
                cmds.append(["php", os.path.join("vendor", "bin", "phpstan"), "analyse", "--no-progress"])
            else:
                notes.append("php (for vendor/bin/phpstan)")
        return (cmds, notes)

    def audit_deps_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        if "composer.lock" in top_entries and _find_tool("composer"):
            return [["composer", "audit"]]
        return []


class DotNetAdapter(LanguageAdapter):
    pack_id = "lang-csharp"
    language = "C# / .NET"

    def detect(self, root: Path, top_entries: set[str]) -> List[str]:
        return sorted(f for f in top_entries if f.endswith((".csproj", ".sln")))

    def build_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        return [["dotnet", "build", "--nologo"]] if _find_tool("dotnet") else []

    def test_commands(self, root: Path, top_entries: set[str]) -> Tuple[List[List[str]], List[str]]:
        if _find_tool("dotnet"):
            return ([["dotnet", "test"]], [])
        return ([], [".NET project detected but dotnet was not found on PATH"])

    def audit_deps_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        return [["dotnet", "list", "package", "--vulnerable"]] if _find_tool("dotnet") else []


class RubyAdapter(LanguageAdapter):
    pack_id = "lang-ruby"
    language = "Ruby"

    def detect(self, root: Path, top_entries: set[str]) -> List[str]:
        return ["Gemfile"] if "Gemfile" in top_entries else []

    def lint_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        if _find_tool("rubocop"):
            return [["rubocop"]]
        return []

    def test_commands(self, root: Path, top_entries: set[str]) -> Tuple[List[List[str]], List[str]]:
        if (root / "spec").is_dir() and _find_tool("bundle"):
            return ([["bundle", "exec", "rspec"]], [])
        return ([], [])

    def audit_deps_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        return [["bundle-audit", "check"]] if _find_tool("bundle-audit") else []


class CppAdapter(LanguageAdapter):
    pack_id = "lang-cpp"
    language = "C / C++"

    def detect(self, root: Path, top_entries: set[str]) -> List[str]:
        hits = []
        if "CMakeLists.txt" in top_entries:
            hits.append("CMakeLists.txt")
        if any(f.endswith((".c", ".cc", ".cpp", ".cxx")) for f in top_entries):
            hits.append("*.c/*.cpp")
        return hits

    def build_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        if "CMakeLists.txt" in top_entries and (root / "build").is_dir() and _find_tool("cmake"):
            return [["cmake", "--build", "build"]]
        return []

    def lint_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        return [["cppcheck", "--enable=warning", "."]] if _find_tool("cppcheck") else []

    def test_commands(self, root: Path, top_entries: set[str]) -> Tuple[List[List[str]], List[str]]:
        if "CMakeLists.txt" in top_entries and (root / "build").is_dir() and _find_tool("ctest"):
            return ([["ctest", "--test-dir", "build", "--output-on-failure"]], [])
        return ([], [])


class DartFlutterAdapter(LanguageAdapter):
    pack_id = "lang-kotlin-dart"
    language = "Flutter / Dart"

    def detect(self, root: Path, top_entries: set[str]) -> List[str]:
        return ["pubspec.yaml"] if "pubspec.yaml" in top_entries else []

    def lint_commands(self, root: Path, top_entries: set[str]) -> List[List[str]]:
        return [["dart", "analyze"]] if _find_tool("dart") else []

    def test_commands(self, root: Path, top_entries: set[str]) -> Tuple[List[List[str]], List[str]]:
        if _find_tool("flutter"):
            return ([["flutter", "test"]], [])
        if _find_tool("dart"):
            return ([["dart", "test"]], [])
        return ([], ["pubspec.yaml present but flutter/dart was not found on PATH"])


class TerraformAdapter(LanguageAdapter):
    pack_id = "domain-devops-iac"
    language = "Terraform"

    def detect(self, root: Path, top_entries: set[str]) -> List[str]:
        return ["*.tf"] if any(f.endswith(".tf") for f in top_entries) else []

    def test_commands(self, root: Path, top_entries: set[str]) -> Tuple[List[List[str]], List[str]]:
        return ([["terraform", "validate"]], []) if _find_tool("terraform") else ([], [])


_BUILTIN_ADAPTERS: List[LanguageAdapter] = [
    PythonAdapter(),
    TypeScriptJSAdapter(),
    GoAdapter(),
    RustAdapter(),
    JavaAdapter(),
    PHPAdapter(),
    DotNetAdapter(),
    RubyAdapter(),
    CppAdapter(),
    DartFlutterAdapter(),
    TerraformAdapter(),
]


def detect_adapters(target_path: str = ".") -> List[AdapterPlan]:
    """Detect all active language adapters and their build/lint/typecheck/test/audit plans."""
    ok_t, target_or_err = security.validate_dir_or_file(target_path)
    root_path = Path(target_or_err if ok_t else os.path.abspath("."))
    try:
        top_entries = set(os.listdir(root_path)) if root_path.is_dir() else {root_path.name}
    except OSError:
        top_entries = set()

    plans: List[AdapterPlan] = []
    seen_packs: set[str] = set()
    for adapter in _BUILTIN_ADAPTERS:
        plan = adapter.build_plan(root_path, top_entries)
        if plan is not None:
            plans.append(plan)
            seen_packs.add(plan.pack_id)

    # Also include any custom user packs that are not backed by a specialized Python adapter class
    for pack in packs.detect_active_packs(str(root_path)):
        pid = pack["id"]
        if pid in seen_packs or pack.get("category") != "language":
            continue
        cmds = pack.get("commands", {})
        plans.append(
            AdapterPlan(
                pack_id=pid,
                language=pack.get("name", pid),
                markers=pack.get("match_reasons", []),
                build=list(cmds.get("build", [])),
                lint=list(cmds.get("lint", [])),
                typecheck=list(cmds.get("typecheck", [])),
                test=[c for c in cmds.get("test", []) if c and _find_tool(c[0])],
                audit_deps=[c for c in cmds.get("audit_deps", []) if c and _find_tool(c[0])],
            )
        )
    return plans


def detect_test_commands(root: str) -> Tuple[List[List[str]], List[str]]:
    """Aggregate native test commands and missing-tool notes across active language adapters."""
    cmds: List[List[str]] = []
    notes: List[str] = []
    for plan in detect_adapters(root):
        cmds.extend(plan.test)
        notes.extend(plan.notes)
    return (cmds, notes)


def detect_dep_audit_commands(root: str) -> List[List[str]]:
    """Return available native dependency/security audit commands for active adapters."""
    cmds: List[List[str]] = []
    for plan in detect_adapters(root):
        cmds.extend(plan.audit_deps)
    return cmds


def detect_build_and_lint_commands(root: str) -> Dict[str, List[List[str]]]:
    """Return aggregated build, lint, typecheck, test, and audit_deps command lists."""
    out: Dict[str, List[List[str]]] = {
        "build": [],
        "lint": [],
        "typecheck": [],
        "test": [],
        "audit_deps": [],
    }
    for plan in detect_adapters(root):
        out["build"].extend(plan.build)
        out["lint"].extend(plan.lint)
        out["typecheck"].extend(plan.typecheck)
        out["test"].extend(plan.test)
        out["audit_deps"].extend(plan.audit_deps)
    return out
