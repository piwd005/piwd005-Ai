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
from typing import Any, Dict, List

from . import intelligence, memory, sast, security


def super_doctor() -> str:
    """Run an automated polyglot self-diagnostic check across compilers, runtimes, container tools, browser engines, and AI directives."""
    report = [
        "==================================================",
        "🚀 UNIVERSAL SUPER-AI DEVELOPER HEALTH CHECK",
        "==================================================",
    ]
    all_ok = True

    py_ver = sys.version_info
    if py_ver >= (3, 10):
        report.append(f"✓ Python Runtime: {py_ver.major}.{py_ver.minor}.{py_ver.micro} (Supported: >= 3.10)")
    else:
        all_ok = False
        report.append(f"❌ Python Runtime: {py_ver.major}.{py_ver.minor}.{py_ver.micro} (Requires Python >= 3.10)")

    node_bin = shutil.which("node")
    if node_bin:
        try:
            node_ver = subprocess.check_output([node_bin, "--version"], text=True, timeout=5).strip()
            report.append(f"✓ Node.js Runtime: {node_ver} (Path: {node_bin})")
        except Exception:
            report.append(f"✓ Node.js Runtime: Detected at {node_bin}")
    else:
        report.append("ℹ Node.js: Not installed on host (Required for JS/TS/React runtime)")

    npm_bin = shutil.which("npm")
    report.append(f"✓ npm Package Manager: Installed ({npm_bin})" if npm_bin else "ℹ npm: Not installed on host")

    php_bin = shutil.which("php")
    if php_bin:
        try:
            php_ver_out = subprocess.check_output([php_bin, "-v"], text=True, timeout=5).split("\n")[0].strip()
            report.append(f"✓ PHP Runtime: {php_ver_out} (Path: {php_bin})")
        except Exception:
            report.append(f"✓ PHP Runtime: Detected at {php_bin}")
    else:
        report.append("ℹ PHP: Not installed on host (Required for Laravel / CodeIgniter)")

    composer_bin = shutil.which("composer")
    report.append(f"✓ Composer Dependency Manager: Installed ({composer_bin})" if composer_bin else "ℹ Composer: Not installed on host")

    for lbl, bin_name, cmd_arg, note in (
        ("Go", "go", "version", "Optional for systems development"),
        ("Rust", "rustc", "--version", "Optional for systems development"),
        ("Docker", "docker", "--version", "Optional for container orchestration"),
    ):
        found = shutil.which(bin_name)
        if found:
            try:
                ver = subprocess.check_output([found, cmd_arg], text=True, timeout=5).strip()
                report.append(f"✓ {lbl} Runtime: {ver}")
            except Exception:
                report.append(f"✓ {lbl}: Installed at {found}")
        else:
            report.append(f"ℹ {lbl}: Not detected on host ({note})")

    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            browser.close()
        report.append("✓ Visual QA Engine: Playwright Chromium browser is installed and operational.")
    except ImportError:
        all_ok = False
        report.append("❌ Visual QA Engine: python-playwright package not installed.")
    except Exception as exc:
        all_ok = False
        report.append(f"⚠ Visual QA Engine: Chromium launch failed ({security.redact_secrets(str(exc))}). Run: playwright install chromium")

    if importlib.util.find_spec("psycopg2") is not None:
        report.append("✓ Database Client: psycopg2-binary installed for direct PostgreSQL inspection.")
    else:
        report.append("ℹ Database Client: psycopg2 not installed (Direct DB query audit unavailable).")

    if shutil.which("git"):
        report.append("✓ Version Control: git command line operational.")
    else:
        all_ok = False
        report.append("❌ Version Control: git not found in PATH.")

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
        report.append("⚠ AI Engineering Skills: skills directory not found.")

    agents_path = os.path.expanduser("~/.gemini/config/AGENTS.md")
    local_agents = os.path.join(repo_root, "AGENTS.md")
    if os.path.exists(agents_path):
        report.append("✓ Core Directives: Global AGENTS.md verified (Universal Laws active).")
    elif os.path.exists(local_agents):
        report.append("✓ Core Directives: Repository AGENTS.md verified (Universal Laws active).")
    else:
        report.append("⚠ Core Directives: AGENTS.md missing.")

    report.append("==================================================")
    report.append("🎉 UNIVERSAL STATUS: 100% HEALTHY & PRODUCTION-READY" if all_ok else "⚠ UNIVERSAL STATUS: WARNINGS DETECTED (Review items above)")
    report.append("==================================================")
    return "\n".join(report)


def super_verify(target_path: str = ".", run_tests: bool = False) -> str:
    """Run static SAST/AST + stack-native syntax/test verification with secret-scrubbed subprocess execution."""
    ok_t, target_or_err = security.validate_dir_or_file(target_path)
    if not ok_t:
        return target_or_err
    root = target_or_err
    info = intelligence.discover_project(root)
    lines = [
        "==================================================",
        f"🛡 UNIVERSAL POLYGLOT VERIFICATION: {os.path.basename(root)}",
        "==================================================",
        f"Detected Stacks: {', '.join(info['stacks'])}",
    ]
    failed = False
    safe_env = security.sanitized_subprocess_env()

    sec_out = sast.run_sec_audit(root)
    lines.append("\n[1] SAST Security Audit:")
    lines.append(sec_out)
    if "⛔" in sec_out or "CRITICAL" in sec_out or "HIGH" in sec_out or "INCOMPLETE" in sec_out:
        failed = True

    php_files = []
    py_files = []
    for cur, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ("vendor", "node_modules", ".git", "venv", ".venv", "__pycache__")]
        for fn in files:
            full_fn = os.path.join(cur, fn)
            if fn.endswith(".php"):
                php_files.append(full_fn)
            elif fn.endswith(".py"):
                py_files.append(full_fn)

    max_scan = 5000
    php_checked = php_files[:max_scan]
    if php_checked and shutil.which("php"):
        php_errs = []
        for pf in php_checked:
            r = subprocess.run(["php", "-l", pf], capture_output=True, text=True, env=safe_env, timeout=10)
            if r.returncode != 0:
                php_errs.append(r.stderr.strip() or r.stdout.strip())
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
        if shutil.which("ruff"):
            rf = subprocess.run(["ruff", "check", "--select", "E9,F", root], capture_output=True, text=True, env=safe_env, timeout=30)
            if rf.returncode != 0:
                failed = True
                linter_notes.append("ruff: FAIL -> " + " | ".join(rf.stdout.strip().splitlines()[:3]))
            else:
                linter_notes.append("ruff: PASS")
        else:
            linter_notes.append("ruff: SKIPPED (not installed)")
    if php_files and os.path.isfile(os.path.join(root, "vendor", "bin", "phpstan")):
        ps = subprocess.run([os.path.join(root, "vendor", "bin", "phpstan"), "analyse", "--no-progress"], cwd=root, env=safe_env, capture_output=True, text=True, timeout=60)
        if ps.returncode != 0:
            failed = True
            linter_notes.append("phpstan: FAIL -> " + " | ".join(ps.stdout.strip().splitlines()[-3:]))
        else:
            linter_notes.append("phpstan: PASS")
    for ext_tool, cmd in (
        ("gitleaks", ["gitleaks", "dir", "--no-banner", "--redact", root]),
        ("semgrep", ["semgrep", "--config", "auto", "--quiet", "--error", root]),
    ):
        if shutil.which(ext_tool):
            er = subprocess.run(cmd, capture_output=True, text=True, env=safe_env, timeout=60)
            if er.returncode != 0:
                failed = True
                linter_notes.append(f"{ext_tool}: FAIL -> " + " | ".join((er.stdout or er.stderr).strip().splitlines()[:3]))
            else:
                linter_notes.append(f"{ext_tool}: PASS")
    if linter_notes:
        lines.append("\n[4] Native Linters & External Scanners:\n - " + "\n - ".join(linter_notes))

    if run_tests:
        use_bwrap = os.environ.get("PIWD005_SANDBOX_TESTS") == "1" and shutil.which("bwrap") is not None
        test_cmds = []
        if os.path.isfile(os.path.join(root, "tsconfig.json")) and shutil.which("npx"):
            test_cmds.append(["npx", "--no-install", "tsc", "--noEmit"])
        if os.path.isdir(os.path.join(root, "tests")) and shutil.which("pytest"):
            test_cmds.append(["pytest", "-q"])
        if os.path.isfile(os.path.join(root, "artisan")) and shutil.which("php"):
            test_cmds.append(["php", "artisan", "test"])
        if os.path.isfile(os.path.join(root, "gradlew")):
            test_cmds.append(["./gradlew", "test"])

        for cmd in test_cmds:
            exec_cmd = (
                ["bwrap", "--ro-bind", "/usr", "/usr", "--bind", root, root, "--unshare-net", "--die-with-parent", "--chdir", root] + cmd
                if use_bwrap
                else cmd
            )
            mode_lbl = "sandboxed:bwrap" if use_bwrap else "scrubbed-env"
            try:
                tr = subprocess.run(exec_cmd, cwd=root, env=safe_env, capture_output=True, text=True, timeout=120)
                status = "PASS" if tr.returncode == 0 else "FAIL"
                if tr.returncode != 0:
                    failed = True
                tail = (tr.stdout + "\n" + tr.stderr).strip().splitlines()[-6:]
                lines.append(f"\n[5] Native Test ({' '.join(cmd)} | {mode_lbl}): {status}\n" + "\n".join(f"   {ln}" for ln in tail))
            except Exception as exc:
                failed = True
                lines.append(f"\n[5] Native Test ({' '.join(cmd)} | {mode_lbl}): ERROR ({security.redact_secrets(str(exc))})")

    lines.append("\n" + ("⛔ OVERALL VERIFY VERDICT: FAIL" if failed else "✅ OVERALL VERIFY VERDICT: PASS"))
    lines.append("==================================================")
    return "\n".join(lines)


def super_git_audit(target_path: str = ".") -> str:
    """Scan unstaged/staged git diffs and untracked files for secrets, debug leftovers, conflict markers, and unsafe patterns."""
    root = os.path.abspath(target_path)
    if not shutil.which("git"):
        return "Error: git is not installed."
    st = subprocess.run(["git", "-C", root, "status", "--porcelain"], capture_output=True, text=True, timeout=15)
    if st.returncode != 0:
        return f"Not a git repository: {root}"

    unstaged = subprocess.run(["git", "-C", root, "diff", "-U0"], capture_output=True, text=True, timeout=20).stdout
    staged = subprocess.run(["git", "-C", root, "diff", "--cached", "-U0"], capture_output=True, text=True, timeout=20).stdout
    diff = unstaged + "\n" + staged

    code_exts = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".php", ".sh", ".bash", ".go", ".rb", ".java", ".kt"}
    universal_patterns = [
        ("CRITICAL", "Conflict Marker", re.compile(r"^\+\s*(?:<{7}|={7}|>{7})(?:\s|$)")),
        ("CRITICAL", "Hardcoded Secret", re.compile(r"""^\+.*(?:AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|-----BEGIN (?:RSA |EC )?PRIVATE KEY-----|(?:^|[\s,(])password\s*[:=]\s*(?:'[^'\r\n]{4,}'|"[^"\r\n]{4,}"))""", re.I)),
    ]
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
        is_code = os.path.splitext(cur_file)[1].lower() in code_exts
        active_patterns = universal_patterns + (code_patterns if is_code else [])
        for sev, title, pat in active_patterns:
            if pat.search(line):
                snippet = "[REDACTED SECRET]" if title == "Hardcoded Secret" else security.redact_secrets(line[1:].strip()[:120])
                findings.append(f"[{sev}] {title} in {cur_file}: {snippet}")

    untracked_proc = subprocess.run(
        ["git", "-C", root, "ls-files", "--others", "--exclude-standard"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    for rel_u in untracked_proc.stdout.splitlines():
        rel_u = rel_u.strip()
        if not rel_u:
            continue
        full_u = os.path.join(root, rel_u)
        if os.path.basename(rel_u).startswith(".env") and os.path.basename(rel_u) not in (".env.example", ".env.sample"):
            findings.append(f"[HIGH] Untracked Environment File: {rel_u} (verify ignored in .gitignore)")
            continue
        ok_u, u_text = security.read_bounded_text(full_u)
        if not ok_u:
            continue
        is_code_u = os.path.splitext(rel_u)[1].lower() in code_exts
        active_u = universal_patterns + (code_patterns if is_code_u else [])
        for lno, raw_ln in enumerate(u_text.splitlines(), start=1):
            prefixed = "+" + raw_ln
            for sev, title, pat in active_u:
                if pat.search(prefixed):
                    snippet = "[REDACTED SECRET]" if title == "Hardcoded Secret" else security.redact_secrets(raw_ln.strip()[:120])
                    findings.append(f"[{sev}] {title} in untracked {rel_u}:{lno}: {snippet}")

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
    root = os.path.abspath(target_path)
    findings: List[str] = []

    for df_name in ("Dockerfile", "dockerfile"):
        df = os.path.join(root, df_name)
        if os.path.isfile(df):
            with open(df, "r", encoding="utf-8", errors="replace") as f:
                txt = f.read()
            if re.search(r"^\s*FROM\s+\S+:latest\b", txt, re.M):
                findings.append(f"[MEDIUM] {df_name}: Avoid mutable ':latest' base image tag; pin version.")
            if not re.search(r"^\s*USER\s+", txt, re.M):
                findings.append(f"[HIGH] {df_name}: Missing non-root 'USER' instruction (runs as root).")
            if not re.search(r"^\s*HEALTHCHECK\s+", txt, re.M):
                findings.append(f"[LOW] {df_name}: Missing 'HEALTHCHECK' instruction.")

    for cf_name in ("docker-compose.yml", "docker-compose.yaml", "compose.yml"):
        cf = os.path.join(root, cf_name)
        if os.path.isfile(cf):
            with open(cf, "r", encoding="utf-8", errors="replace") as f:
                txt = f.read()
            if "restart:" not in txt:
                findings.append(f"[MEDIUM] {cf_name}: No 'restart:' policy configured on services.")
            if "privileged: true" in txt:
                findings.append(f"[CRITICAL] {cf_name}: 'privileged: true' container detected.")

    if shutil.which("git") and os.path.isdir(os.path.join(root, ".git")):
        tracked = subprocess.run(["git", "-C", root, "ls-files", ".env"], capture_output=True, text=True, timeout=5).stdout.strip()
        if tracked:
            findings.append("[CRITICAL] .env file is tracked by git! Remove from index and rotate secrets.")

    header = f"🐳 DEVOPS / CONTAINER AUDIT ({os.path.basename(root)})"
    if findings:
        return "\n".join([header] + [f" - {f}" for f in findings] + ["VERDICT: FAIL"])
    return f"{header}\n✅ PASS (no Dockerfile/Compose/.env hygiene issues detected)\nVERDICT: PASS"


def super_diff_risk(target_path: str = ".") -> str:
    """Analyze git diff blast radius & risk score (LOW/MEDIUM/HIGH/CRITICAL) and recommend targeted checks."""
    root = os.path.abspath(target_path)
    if not shutil.which("git"):
        return "Error: git is not installed."
    st = subprocess.run(["git", "-C", root, "status", "--porcelain"], capture_output=True, text=True, timeout=15)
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
        conn = sqlite3.connect(f"file:{db_msg}?mode=ro", uri=True)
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
    """Zero-guesswork codebase cartographer enriched with symbol maps, DB models, endpoints, and verified memories."""
    ok_t, target_or_err = security.validate_dir_or_file(target_path)
    if not ok_t:
        return target_or_err
    root = target_or_err
    intel = intelligence.analyze_project_intelligence(root)
    git_branch = None
    recent_commits: List[str] = []
    if shutil.which("git") and os.path.isdir(os.path.join(root, ".git")):
        git_branch = subprocess.run(["git", "-C", root, "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True, timeout=5).stdout.strip()
        recent_commits = subprocess.run(["git", "-C", root, "log", "-n", "5", "--oneline"], capture_output=True, text=True, timeout=5).stdout.strip().splitlines()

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

    scope = os.path.basename(root) or "global"
    verified_notes: List[Dict[str, Any]] = []
    try:
        mem_data = json.loads(memory.memory_list(scope=scope, limit=5, verified_only=True))
        verified_notes = mem_data.get("results", [])
    except Exception:
        verified_notes = []

    return json.dumps(
        {
            **intel,
            "git_branch": git_branch,
            "recent_commits": recent_commits,
            "env_keys": sorted(set(env_keys))[:40],
            "verified_memories": verified_notes,
        },
        indent=2,
    )
