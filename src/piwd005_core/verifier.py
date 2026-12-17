"""Polyglot verification, secret-scrubbed test runner, git/ops/diff-risk auditing, DB inspection, and context cartography."""

import importlib.util
import json
import os
import py_compile
import re
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import quote

from . import adapters, ast_intel, audit_log, intelligence, memory, packs, sast, security


def _find_tool(name: str) -> str | None:
    return adapters._find_tool(name)


def super_doctor() -> str:
    """Run an automated polyglot self-diagnostic check across core tools, packs, AST/LSP, scanners, runtimes, and directives."""
    report = [
        "==================================================",
        "PIWD005-AI TOOLKIT HEALTH CHECK",
        "==================================================",
    ]
    core_ok = True
    missing_optional: List[str] = []

    py_ver = sys.version_info
    if py_ver >= (3, 10):
        report.append(f"✓ Python Runtime: {py_ver.major}.{py_ver.minor}.{py_ver.micro} (Supported: >= 3.10)")
    else:
        core_ok = False
        report.append(f"❌ Python Runtime: {py_ver.major}.{py_ver.minor}.{py_ver.micro} (Requires Python >= 3.10)")

    if shutil.which("git"):
        report.append("✓ Version Control: git command line operational.")
    else:
        core_ok = False
        report.append("❌ Version Control: git not found in PATH.")

    pack_status = packs.validate_all_packs()
    if pack_status.get("ok"):
        report.append(f"✓ Pluggable Packs: {pack_status['packs_checked']} pack manifests validated.")
    else:
        report.append(f"⚠ Pluggable Packs: {', '.join(pack_status.get('errors', ['not found'])[:4])}")

    ts_info = ast_intel.has_treesitter()
    if ts_info.get("available"):
        report.append(f"✓ Multi-Language AST: tree-sitter enabled (provider={ts_info.get('provider') or 'manual'})")
    else:
        missing_optional.append("tree-sitter")
        report.append("ℹ Multi-Language AST: Using stdlib Python AST + structural parser (optional: pip install piwd005-ai[treesitter])")

    for tool_lbl, bin_name in (
        ("Ruff Python Linter", "ruff"),
        ("Semgrep SAST", "semgrep"),
        ("Gitleaks Secret Scanner", "gitleaks"),
        ("Bandit Python SAST", "bandit"),
        ("pip-audit Dep Scanner", "pip-audit"),
        ("govulncheck Go Scanner", "govulncheck"),
        ("cargo-audit Rust Scanner", "cargo-audit"),
    ):
        found_t = _find_tool(bin_name)
        if found_t:
            report.append(f"✓ {tool_lbl}: {found_t}")
        else:
            missing_optional.append(bin_name)
            report.append(f"ℹ {tool_lbl}: Not installed (optional deep scanner)")

    lsp_avail = [s for s in ast_intel.probe_language_servers() if s.get("available")]
    if lsp_avail:
        summary = ", ".join(f"{s['language']}:{s['server']}" for s in lsp_avail[:5])
        report.append(f"✓ LSP Bridge Candidates: {summary}")
    else:
        report.append("ℹ LSP Bridge Candidates: No external language servers detected on PATH")

    node_bin = shutil.which("node")
    if node_bin:
        try:
            node_ver = subprocess.check_output([node_bin, "--version"], text=True, timeout=5).strip()
            report.append(f"✓ Node.js Runtime: {node_ver} (Path: {node_bin})")
        except Exception:
            report.append(f"✓ Node.js Runtime: Detected at {node_bin}")
    else:
        missing_optional.append("node")
        report.append("ℹ Node.js: Not installed on host (Required for JS/TS/React runtime)")

    npm_bin = shutil.which("npm")
    if npm_bin:
        report.append(f"✓ npm Package Manager: Installed ({npm_bin})")
    else:
        missing_optional.append("npm")
        report.append("ℹ npm: Not installed on host")

    php_bin = shutil.which("php")
    if php_bin:
        try:
            php_ver_out = subprocess.check_output([php_bin, "-v"], text=True, timeout=5).split("\n")[0].strip()
            report.append(f"✓ PHP Runtime: {php_ver_out} (Path: {php_bin})")
        except Exception:
            report.append(f"✓ PHP Runtime: Detected at {php_bin}")
    else:
        missing_optional.append("php")
        report.append("ℹ PHP: Not installed on host (Required for Laravel / CodeIgniter)")

    composer_bin = shutil.which("composer")
    if composer_bin:
        report.append(f"✓ Composer Dependency Manager: Installed ({composer_bin})")
    else:
        missing_optional.append("composer")
        report.append("ℹ Composer: Not installed on host")

    for lbl, bin_name, cmd_arg, note in (
        ("Go", "go", "version", "Optional for Go development"),
        ("Rust", "rustc", "--version", "Optional for Rust development"),
        ("Java/Maven", "mvn", "--version", "Optional for JVM/Spring builds"),
        ("Flutter", "flutter", "--version", "Optional for Flutter/Dart"),
        (".NET", "dotnet", "--version", "Optional for C#/.NET"),
        ("Docker", "docker", "--version", "Optional for container orchestration"),
    ):
        found = shutil.which(bin_name)
        if found:
            try:
                ver = subprocess.check_output([found, cmd_arg], text=True, timeout=5).splitlines()[0].strip()
                report.append(f"✓ {lbl} Runtime: {ver}")
            except Exception:
                report.append(f"✓ {lbl}: Installed at {found}")
        else:
            missing_optional.append(bin_name)
            report.append(f"ℹ {lbl}: Not detected on host ({note})")

    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            browser.close()
        report.append("✓ Visual QA Engine: Playwright Chromium browser is installed and operational.")
    except ImportError:
        missing_optional.append("playwright")
        report.append("⚠ Visual QA Engine: python-playwright package not installed (install --pack web).")
    except Exception as exc:
        missing_optional.append("chromium")
        report.append(f"⚠ Visual QA Engine: Chromium launch failed ({security.redact_secrets(str(exc))}). Run: playwright install chromium")

    if importlib.util.find_spec("psycopg2") is not None:
        report.append("✓ Database Client: psycopg2-binary installed for direct PostgreSQL inspection.")
    else:
        missing_optional.append("psycopg2")
        report.append("ℹ Database Client: psycopg2 not installed (Direct DB query audit unavailable).")

    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    skills_dir = os.path.expanduser("~/.gemini/config/skills")
    local_skills_dir = os.path.join(repo_root, "skills")
    if os.path.isdir(skills_dir) and os.listdir(skills_dir):
        active_skills = [d for d in os.listdir(skills_dir) if os.path.isdir(os.path.join(skills_dir, d))]
        report.append(f"✓ AI Engineering Skills: {len(active_skills)} skills active in {skills_dir}.")
    elif os.path.isdir(local_skills_dir):
        active_skills = [d for d in os.listdir(local_skills_dir) if os.path.isdir(os.path.join(local_skills_dir, d))]
        report.append(f"✓ AI Engineering Skills: {len(active_skills)} skills active in repository.")
    else:
        core_ok = False
        report.append("❌ AI Engineering Skills: skills directory not found.")

    agents_path = os.path.expanduser("~/.gemini/config/AGENTS.md")
    local_agents = os.path.join(repo_root, "AGENTS.md")
    if os.path.exists(agents_path):
        report.append("✓ Core Directives: Global AGENTS.md verified.")
    elif os.path.exists(local_agents):
        report.append("✓ Core Directives: Repository AGENTS.md verified.")
    else:
        core_ok = False
        report.append("❌ Core Directives: AGENTS.md missing.")

    report.append("==================================================")
    if not core_ok:
        report.append("⛔ TOOLKIT STATUS: ACTION REQUIRED (Core checks failed)")
    elif missing_optional:
        report.append(f"✅ TOOLKIT STATUS: CORE READY (Optional tools missing: {', '.join(missing_optional[:8])})")
    else:
        report.append("🎉 TOOLKIT STATUS: 100% HEALTHY & MULTI-LANGUAGE READY")
    report.append("==================================================")
    return "\n".join(report)


def _detect_test_commands(root: str) -> tuple[List[List[str]], List[str]]:
    """Detect native test & verification commands via registered LanguageAdapter modules."""
    return adapters.detect_test_commands(root)


_LOCAL_SEMGREP_RULES = Path(__file__).resolve().with_name("semgrep_rules.yml")


def _build_bwrap_cmd(root: str, cmd: List[str]) -> List[str]:
    """Build a read-only system + venv bwrap command so ~/.local venvs work inside the sandbox."""
    bwrap_args = ["bwrap"]
    ro_candidates = [
        "/usr",
        "/bin",
        "/lib",
        "/lib64",
        "/etc/alternatives",
        sys.prefix,
        os.path.expanduser("~/.local/share/piwd005-ai/venv"),
    ]
    seen: set[str] = set()
    for p in ro_candidates:
        rp = os.path.realpath(p) if os.path.exists(p) else ""
        for bind_p in (p, rp):
            if bind_p and os.path.exists(bind_p) and bind_p not in seen:
                bwrap_args.extend(["--ro-bind", bind_p, bind_p])
                seen.add(bind_p)
    bwrap_args.extend(["--bind", root, root, "--unshare-net", "--die-with-parent", "--chdir", root])
    return bwrap_args + cmd


def super_verify(
    target_path: str = ".",
    run_tests: bool = False,
    approve_tests: bool = False,
    audit_deps: bool = False,
) -> str:
    """Run static SAST/AST + trusted system linters + optional native dep audit + gated test execution."""
    ok_t, target_or_err = security.validate_dir_or_file(target_path)
    if not ok_t:
        return target_or_err
    if run_tests:
        blk = audit_log.require_approval("super_verify --run-tests", approval_env="PIWD005_ALLOW_TEST_EXEC", explicit=approve_tests)
        if blk:
            return blk
    root = target_or_err
    info = intelligence.discover_project(root)
    active_packs = info.get("active_packs", [])
    lines = [
        "==================================================",
        f"🛡 PIWD005-AI POLYGLOT VERIFICATION: {os.path.basename(root)}",
        "==================================================",
        f"Detected Stacks: {', '.join(info['stacks'])}",
        f"Active Packs: {', '.join(active_packs) if active_packs else 'core-only'}",
    ]
    failed = False
    safe_env = security.sanitized_subprocess_env({"CI": "1", "GIT_TERMINAL_PROMPT": "0"})

    sec_out = sast.run_sec_audit(root)
    lines.append("\n[1] SAST Security Audit:")
    lines.append(sec_out)
    if "⛔" in sec_out or "CRITICAL" in sec_out or "HIGH" in sec_out or "INCOMPLETE" in sec_out:
        failed = True

    php_files = []
    py_files = []
    if os.path.isdir(root):
        for cur, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in ("vendor", "node_modules", ".git", "venv", ".venv", "__pycache__")]
            for fn in files:
                full_fn = os.path.join(cur, fn)
                if fn.endswith(".php"):
                    php_files.append(full_fn)
                elif fn.endswith(".py"):
                    py_files.append(full_fn)
    elif root.endswith(".php"):
        php_files.append(root)
    elif root.endswith(".py"):
        py_files.append(root)

    max_scan = 5000
    php_checked = php_files[:max_scan]
    if php_checked and shutil.which("php"):
        php_errs = []
        for pf in php_checked:
            try:
                r = subprocess.run(["php", "-l", pf], capture_output=True, text=True, env=safe_env, timeout=10)
                if r.returncode != 0:
                    php_errs.append(r.stderr.strip() or r.stdout.strip())
            except (subprocess.TimeoutExpired, OSError) as exc:
                php_errs.append(f"{os.path.basename(pf)}: {exc}")
        if php_errs:
            failed = True
            lines.append(f"\n[2] PHP Syntax Check: FAIL ({len(php_errs)} errors in {len(php_checked)}/{len(php_files)} files)\n - " + "\n - ".join(php_errs[:5]))
        else:
            lines.append(f"\n[2] PHP Syntax Check: PASS ({len(php_checked)}/{len(php_files)} files)")

    py_checked = py_files[:max_scan]
    if py_checked:
        py_errs = []
        for pyf in py_checked:
            try:
                py_compile.compile(pyf, doraise=True)
            except py_compile.PyCompileError as exc:
                py_errs.append(str(exc))
        if py_errs:
            failed = True
            lines.append(f"\n[3] Python Compile Check: FAIL ({len(py_errs)} errors in {len(py_checked)}/{len(py_files)} files)\n - " + "\n - ".join(py_errs[:5]))
        else:
            lines.append(f"\n[3] Python Compile Check: PASS ({len(py_checked)}/{len(py_files)} files)")

    linter_notes: List[str] = []
    if py_files:
        ruff_bin = _find_tool("ruff")
        if ruff_bin:
            try:
                rf = subprocess.run([ruff_bin, "check", "--select", "E9,F", root], capture_output=True, text=True, env=safe_env, timeout=30)
                if rf.returncode != 0:
                    failed = True
                    linter_notes.append("ruff: FAIL -> " + " | ".join(rf.stdout.strip().splitlines()[:3]))
                else:
                    linter_notes.append("ruff: PASS")
            except subprocess.TimeoutExpired:
                failed = True
                linter_notes.append("ruff: FAIL (timed out after 30s)")
            except OSError as exc:
                failed = True
                linter_notes.append(f"ruff: FAIL ({security.redact_secrets(str(exc))})")
        else:
            linter_notes.append("ruff: SKIPPED (not installed)")

    semgrep_cfg = os.environ.get("PIWD005_SEMGREP_CONFIG", "").strip()
    if not semgrep_cfg and _LOCAL_SEMGREP_RULES.is_file():
        semgrep_cfg = str(_LOCAL_SEMGREP_RULES)
    ext_specs: List[tuple[str, List[str]]] = [("gitleaks", ["dir", "--no-banner", "--redact", root])]
    if semgrep_cfg:
        ext_specs.append(("semgrep", ["--config", semgrep_cfg, "--metrics=off", "--quiet", "--error", root]))
    if py_files:
        ext_specs.append(("bandit", ["-r", root, "-q", "-ll"]))
    for ext_tool, cmd_args in ext_specs:
        ext_bin = _find_tool(ext_tool)
        if ext_bin:
            try:
                er = subprocess.run([ext_bin, *cmd_args], capture_output=True, text=True, env=safe_env, timeout=60)
                if er.returncode != 0:
                    failed = True
                    linter_notes.append(f"{ext_tool}: FAIL -> " + " | ".join((er.stdout or er.stderr).strip().splitlines()[:3]))
                else:
                    linter_notes.append(f"{ext_tool}: PASS")
            except subprocess.TimeoutExpired:
                failed = True
                linter_notes.append(f"{ext_tool}: FAIL (timed out after 60s)")
            except OSError as exc:
                failed = True
                linter_notes.append(f"{ext_tool}: FAIL ({security.redact_secrets(str(exc))})")
    if linter_notes:
        lines.append("\n[4] Trusted System Linters & External Scanners:\n - " + "\n - ".join(linter_notes))

    dep_cmds = [c for c in adapters.detect_dep_audit_commands(root) if os.path.basename(c[0]) != "bandit"]
    if dep_cmds and audit_deps and os.path.isdir(root):
        dep_notes: List[str] = []
        for cmd in dep_cmds:
            try:
                dr = subprocess.run(cmd, cwd=root, env=safe_env, capture_output=True, text=True, timeout=45)
                if dr.returncode == 0:
                    dep_notes.append(f"{' '.join(cmd)}: PASS")
                else:
                    out_txt = (dr.stdout or dr.stderr or "").strip()
                    low_out = out_txt.lower()
                    if any(tok in low_out for tok in ("network", "connection", "timed out", "getaddrinfo", "enotfound")):
                        dep_notes.append(f"{' '.join(cmd)}: SKIPPED (offline/registry unreachable)")
                    else:
                        failed = True
                        dep_notes.append(f"{' '.join(cmd)}: FAIL -> {' | '.join(out_txt.splitlines()[:3])}")
            except (subprocess.TimeoutExpired, OSError) as exc:
                dep_notes.append(f"{' '.join(cmd)}: SKIPPED ({security.redact_secrets(str(exc))})")
        lines.append("\n[4b] Native Dependency Audits:\n - " + "\n - ".join(dep_notes))
    elif dep_cmds:
        lines.append(
            "\n[4b] Native Dependency Audits Available (pass --deps to run): "
            + ", ".join(" ".join(c) for c in dep_cmds)
        )

    tests_executed = False
    if run_tests and os.path.isdir(root):
        use_bwrap = os.environ.get("PIWD005_SANDBOX_TESTS") == "1" and shutil.which("bwrap") is not None
        test_cmds, missing_runners = _detect_test_commands(root)
        if missing_runners:
            failed = True
            lines.append("\n[5] Native Test Runners Missing (FAIL — cannot verify tests): " + ", ".join(missing_runners))
        if not test_cmds and not missing_runners:
            lines.append("\n[5] Native Tests: No runnable test suite detected (static verify only — no test execution attested).")
        for cmd in test_cmds:
            exec_cmd = _build_bwrap_cmd(root, cmd) if use_bwrap else cmd
            mode_lbl = "sandboxed:bwrap" if use_bwrap else "scrubbed-env"
            try:
                tr = subprocess.run(exec_cmd, cwd=root, env=safe_env, capture_output=True, text=True, timeout=120)
                status = "PASS" if tr.returncode == 0 else "FAIL"
                if tr.returncode != 0:
                    failed = True
                else:
                    tests_executed = True
                    try:
                        from . import memory as _mem
                        _mem.record_execution_attestation(" ".join(cmd), 0, project_path=root, output_excerpt=(tr.stdout or "")[-400:], tool_name="super_verify_test")
                    except Exception:
                        pass
                tail = (tr.stdout + "\n" + tr.stderr).strip().splitlines()[-6:]
                lines.append(f"\n[5] Native Test ({' '.join(cmd)} | {mode_lbl}): {status}\n" + "\n".join(f"   {ln}" for ln in tail))
            except Exception as exc:
                failed = True
                lines.append(f"\n[5] Native Test ({' '.join(cmd)} | {mode_lbl}): ERROR ({security.redact_secrets(str(exc))})")

    if not failed:
        try:
            from . import memory as _mem
            attested_run_tests = bool(run_tests and tests_executed)
            _mem.record_execution_attestation(
                f"super-dev verify {root} --run-tests={attested_run_tests}",
                0,
                project_path=root,
                output_excerpt="OVERALL VERIFY VERDICT: PASS",
                tool_name="super_verify",
            )
        except Exception:
            pass
    lines.append("\n" + ("⛔ OVERALL VERIFY VERDICT: FAIL" if failed else "✅ OVERALL VERIFY VERDICT: PASS"))
    lines.append("==================================================")
    return "\n".join(lines)


def _scan_line_secrets(raw_line: str) -> List[str]:
    hits: List[str] = []
    for pat, label in security.SECRET_PATTERNS:
        if pat.search(raw_line):
            hits.append(label)
            break
    return hits


def super_git_audit(target_path: str = ".") -> str:
    """Scan unstaged/staged git diffs and untracked files for secrets, conflict markers, and debug leftovers."""
    ok_t, target_or_err = security.validate_dir_or_file(target_path)
    if not ok_t:
        return target_or_err
    root = target_or_err
    if not shutil.which("git"):
        return "Error: git is not installed."
    st = security.safe_git_run(root, ["status", "--porcelain"], timeout=15)
    if st.returncode != 0:
        return f"Not a git repository: {root}"

    unstaged = security.safe_git_run(root, ["diff", "-U0"], timeout=20).stdout
    staged = security.safe_git_run(root, ["diff", "--cached", "-U0"], timeout=20).stdout
    diff = unstaged + "\n" + staged

    code_exts = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".php", ".sh", ".bash", ".go", ".rb", ".java", ".kt"}
    conflict_re = re.compile(r"^\+\s*(?:<{7}|={7}|>{7})(?:\s|$)")
    code_patterns = [
        ("HIGH", "Debug Leftover", re.compile(r"^\+.*\b(?:dd\(|var_dump\(|print_r\(|pdb\.set_trace\(|breakpoint\()")),
        ("MEDIUM", "Console Log", re.compile(r"^\+.*\bconsole\.log\(")),
        ("HIGH", "Dangerous Eval/Shell", re.compile(r"^\+.*(?:\beval\(|shell\s*=\s*True)")),
    ]
    findings = []
    cur_file = "(diff)"
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            cur_file = line[6:]
            continue
        if not line.startswith("+") or line.startswith("+++"):
            continue
        raw_content = line[1:]
        if conflict_re.search(line):
            findings.append(f"[CRITICAL] Conflict Marker in {cur_file}: {security.redact_secrets(raw_content.strip()[:120])}")
        if _scan_line_secrets(raw_content):
            findings.append(f"[CRITICAL] Hardcoded Secret in {cur_file}: [REDACTED SECRET]")
        if os.path.splitext(cur_file)[1].lower() in code_exts:
            for sev, title, pat in code_patterns:
                if pat.search(line):
                    findings.append(f"[{sev}] {title} in {cur_file}: {security.redact_secrets(raw_content.strip()[:120])}")

    untracked_proc = security.safe_git_run(root, ["ls-files", "--others", "--exclude-standard"], timeout=15)
    for rel_u in untracked_proc.stdout.splitlines():
        rel_u = rel_u.strip()
        if not rel_u:
            continue
        full_u = os.path.join(root, rel_u)
        bname = os.path.basename(rel_u).lower()
        if bname.startswith(".env") and bname not in (".env.example", ".env.sample"):
            findings.append(f"[HIGH] Untracked Environment File: {rel_u} (verify ignored in .gitignore)")
            continue
        ok_u, u_text = security.read_bounded_text(full_u)
        if not ok_u:
            continue
        is_code_u = os.path.splitext(rel_u)[1].lower() in code_exts
        for lno, raw_ln in enumerate(u_text.splitlines(), start=1):
            prefixed = "+" + raw_ln
            if conflict_re.search(prefixed):
                findings.append(f"[CRITICAL] Conflict Marker in untracked {rel_u}:{lno}: {security.redact_secrets(raw_ln.strip()[:120])}")
            if _scan_line_secrets(raw_ln):
                findings.append(f"[CRITICAL] Hardcoded Secret in untracked {rel_u}:{lno}: [REDACTED SECRET]")
            if is_code_u:
                for sev, title, pat in code_patterns:
                    if pat.search(prefixed):
                        findings.append(f"[{sev}] {title} in untracked {rel_u}:{lno}: {security.redact_secrets(raw_ln.strip()[:120])}")

    changed_cnt = len([ln for ln in st.stdout.splitlines() if ln.strip()])
    out = [
        "==================================================",
        f"🔍 GIT PRE-REVIEW AUDIT (Diff + Staged + Untracked): {os.path.basename(root)}",
        "==================================================",
        f"Changed/Untracked Files: {changed_cnt}",
    ]
    if findings:
        out.append(f"⛔ Findings ({len(findings)}):")
        out.extend(f" - {f}" for f in findings[:25])
        out.append("VERDICT: FAIL")
    else:
        out.append("✅ Zero conflict markers, debug leftovers, or enabled secret signatures detected across diff/staged/untracked.")
        out.append("VERDICT: PASS")
    out.append("==================================================")
    return "\n".join(out)


def super_ops_audit(target_path: str = ".") -> str:
    """Audit Dockerfile, docker-compose, and .env tracking for production DevOps/SRE hygiene."""
    ok_t, target_or_err = security.validate_dir_or_file(target_path)
    if not ok_t:
        return target_or_err
    root = target_or_err
    findings: List[str] = []

    for df_name in ("Dockerfile", "dockerfile"):
        df = os.path.join(root, df_name)
        if os.path.isfile(df):
            ok_df, txt = security.read_bounded_text(df)
            if not ok_df:
                findings.append(f"[HIGH] {df_name}: {txt}")
                continue
            if re.search(r"^\s*FROM\s+\S+:latest\b", txt, re.M):
                findings.append(f"[MEDIUM] {df_name}: Avoid mutable ':latest' base image tag; pin version.")
            users = re.findall(r"^\s*USER\s+(\S+)", txt, re.M)
            if not users:
                findings.append(f"[HIGH] {df_name}: Missing non-root 'USER' instruction (runs as root).")
            elif users[-1].lower().split(":", 1)[0] in ("root", "0"):
                findings.append(f"[CRITICAL] {df_name}: Final 'USER {users[-1]}' still runs container as root.")
            if not re.search(r"^\s*HEALTHCHECK\s+", txt, re.M):
                findings.append(f"[LOW] {df_name}: Missing 'HEALTHCHECK' instruction.")

    for cf_name in ("docker-compose.yml", "docker-compose.yaml", "compose.yml"):
        cf = os.path.join(root, cf_name)
        if os.path.isfile(cf):
            ok_cf, txt = security.read_bounded_text(cf)
            if not ok_cf:
                findings.append(f"[HIGH] {cf_name}: {txt}")
                continue
            if "restart:" not in txt:
                findings.append(f"[MEDIUM] {cf_name}: No 'restart:' policy configured on services.")
            if "privileged: true" in txt:
                findings.append(f"[CRITICAL] {cf_name}: 'privileged: true' container detected.")

    if shutil.which("git") and os.path.isdir(os.path.join(root, ".git")):
        tracked = security.safe_git_run(root, ["ls-files", ".env"], timeout=5).stdout.strip()
        if tracked:
            findings.append("[CRITICAL] .env file is tracked by git! Remove from index and rotate secrets.")

    header = f"🐳 DEVOPS / CONTAINER AUDIT ({os.path.basename(root)})"
    if findings:
        return "\n".join([header] + [f" - {f}" for f in findings] + ["VERDICT: FAIL"])
    return f"{header}\n✅ PASS (no Dockerfile/Compose/.env hygiene issues detected)\nVERDICT: PASS"


def super_diff_risk(target_path: str = ".") -> str:
    """Analyze git diff blast radius & risk score (LOW/MEDIUM/HIGH/CRITICAL) and recommend targeted checks."""
    ok_t, target_or_err = security.validate_dir_or_file(target_path)
    if not ok_t:
        return target_or_err
    root = target_or_err
    if not shutil.which("git"):
        return "Error: git is not installed."
    st = security.safe_git_run(root, ["status", "--porcelain"], timeout=15)
    if st.returncode != 0:
        return f"Not a git repository: {root}"

    changed = [ln[3:].strip().split(" -> ")[-1] for ln in st.stdout.splitlines() if ln.strip()]
    if not changed:
        return json.dumps({"path": root, "changed_files": 0, "risk": "LOW", "reasons": ["Clean working tree"], "recommended_checks": []}, indent=2)

    score = 0
    reasons: List[str] = []
    checks: List[str] = ["super-dev git-audit ."]

    for f in changed:
        fl = f.lower()
        if any(k in fl for k in ("auth", "security", "permission", "acl", "ir.model.access", "middleware", "jwt", "oauth")):
            score += 3
            reasons.append(f"Security/Auth surface touched: {f}")
            checks.append("super-dev sec .")
        if any(k in fl for k in ("migration", "alembic", "schema", "models/", ".sql")):
            score += 2
            reasons.append(f"Data/Schema layer touched: {f}")
        if any(k in fl for k in ("package.json", "requirements.txt", "composer.json", "build.gradle", "dockerfile", "docker-compose", ".github/workflows")):
            score += 2
            reasons.append(f"Build/Dependency/Infra config touched: {f}")
            checks.append("super-dev ops-audit .")

    has_test_change = any("test" in f.lower() for f in changed)
    if not has_test_change and len(changed) >= 2:
        score += 1
        reasons.append("Multiple files changed without matching test updates")
        checks.append("super-dev verify . --run-tests")

    risk = "CRITICAL" if score >= 6 else ("HIGH" if score >= 4 else ("MEDIUM" if score >= 2 else "LOW"))
    return json.dumps(
        {
            "path": root,
            "changed_files": len(changed),
            "risk": risk,
            "score": score,
            "reasons": sorted(set(reasons)) or ["Standard localized change"],
            "recommended_checks": sorted(set(checks)),
        },
        indent=2,
    )


def super_db_check(target: str = "", dsn_env: str = "PIWD005_DB_DSN", _block_inline_secret: bool = False) -> str:
    """Diagnostic read-only check of a SQLite file or PostgreSQL DSN (from target or env var) for FK indexes and locks."""
    eff_target = (target or "").strip()
    if eff_target.startswith("env:"):
        env_key = eff_target.split(":", 1)[1].strip() or dsn_env
        eff_target = os.environ.get(env_key, "").strip()
    elif not eff_target:
        eff_target = os.environ.get(dsn_env, "").strip()

    if not eff_target:
        return f"Error: No database target provided and environment variable '{dsn_env}' is not set."

    if os.path.isfile(eff_target):
        ok_db, db_msg = security.validate_read_path(eff_target)
        if not ok_db:
            return db_msg
        conn = sqlite3.connect(f"file:{quote(db_msg, safe='/')}?mode=ro", uri=True)
        try:
            tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
            missing = []
            for tbl in tables:
                fks = conn.execute("SELECT * FROM pragma_foreign_key_list(?)", (tbl,)).fetchall()
                if not fks:
                    continue
                idxs = conn.execute("SELECT * FROM pragma_index_list(?)", (tbl,)).fetchall()
                idx_cols = set()
                for idx in idxs:
                    for ic in conn.execute("SELECT * FROM pragma_index_info(?)", (idx[1],)).fetchall():
                        idx_cols.add(ic[2])
                for fk in fks:
                    if fk[3] not in idx_cols:
                        missing.append(f"{tbl}.{fk[3]}")
            return f"SQLite DB Diagnostic ({len(tables)} tables): " + (f"Unindexed FKs: {missing}" if missing else "PASS (all FKs indexed)")
        finally:
            conn.close()

    if _block_inline_secret and (target or "").strip() and security.dsn_has_inline_password(eff_target):
        return (
            "Security Block: Do not pass database passwords in MCP tool arguments. "
            f"Set {dsn_env} (or PGPASSWORD) in the environment and omit inline passwords."
        )

    ok_dsn, pg_host, conn_kwargs = security.validate_pg_dsn(eff_target)
    if not ok_dsn:
        return pg_host

    try:
        import psycopg2
    except ImportError:
        return "Error: psycopg2-binary not installed."
    conn = None
    try:
        conn = psycopg2.connect(**conn_kwargs)
        cur = conn.cursor()
        cur.execute("""
            SELECT c.conrelid::regclass, string_agg(a.attname, ', ' ORDER BY k.ord)
            FROM pg_constraint co
            JOIN pg_class c ON c.oid = co.conrelid
            JOIN LATERAL unnest(co.conkey) WITH ORDINALITY AS k(attnum, ord) ON true
            JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum = k.attnum
            WHERE co.contype = 'f'
              AND NOT EXISTS (
                SELECT 1 FROM pg_index i
                WHERE i.indrelid = c.oid
                  AND i.indisvalid
                  AND (i.indkey::smallint[])[0:array_length(co.conkey, 1) - 1] = co.conkey
              )
            GROUP BY co.oid, c.conrelid
            LIMIT 25;
        """)
        unindexed = [f"{r[0]}({r[1]})" for r in cur.fetchall()]
        cur.execute("SELECT count(*) FROM pg_stat_activity WHERE wait_event_type = 'Lock';")
        locks = cur.fetchone()[0]
        return f"PostgreSQL Read-Only Diagnostic (host={pg_host}): locks={locks} | unindexed_fks={len(unindexed)} {unindexed[:10]}"
    except Exception as exc:
        return f"PostgreSQL connection error (host={pg_host}): {security.redact_secrets(str(exc))}"
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def super_context(target_path: str = ".") -> str:
    """Zero-guesswork codebase cartographer enriched with symbol maps, DB models, endpoints, and collision-safe memories."""
    ok_t, target_or_err = security.validate_dir_or_file(target_path)
    if not ok_t:
        return target_or_err
    root = target_or_err
    intel = intelligence.analyze_project_intelligence(root)
    git_branch = None
    recent_commits: List[str] = []
    if shutil.which("git") and os.path.isdir(os.path.join(root, ".git")):
        git_branch = security.safe_git_run(root, ["rev-parse", "--abbrev-ref", "HEAD"], timeout=5).stdout.strip()
        recent_commits = security.safe_git_run(root, ["log", "-n", "5", "--oneline"], timeout=5).stdout.strip().splitlines()

    env_keys: List[str] = []
    for ef in (".env.example", ".env.sample"):
        ep = os.path.join(root, ef)
        ok_ep, ep_text = security.read_bounded_text(ep)
        if ok_ep:
            for ln in ep_text.splitlines():
                if "=" in ln and not ln.strip().startswith("#"):
                    env_keys.append(ln.split("=", 1)[0].strip())
            break
    if os.path.isfile(os.path.join(root, ".env")) and not env_keys:
        env_keys.append(".env present (not read per security policy)")

    project_memories: List[Dict[str, Any]] = []
    global_preferences: List[Dict[str, Any]] = []
    try:
        brief = json.loads(memory.memory_project_brief(root, limit=5))
        project_memories = brief.get("project_memories", [])
        global_preferences = brief.get("global_preferences", [])
    except Exception:
        pass

    return json.dumps(
        {
            **intel,
            "git_branch": git_branch,
            "recent_commits": recent_commits,
            "env_keys": sorted(set(env_keys))[:40],
            "memory_scope": memory.project_scope_for(root),
            "verified_memories": [m for m in project_memories if m.get("verification_status") == "verified"],
            "project_memories": project_memories,
            "global_preferences": global_preferences,
        },
        indent=2,
    )
