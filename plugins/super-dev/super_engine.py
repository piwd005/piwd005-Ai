#!/usr/bin/env python3
"""
Universal Super-AI Developer Engine (piwd005-Ai)
Industry-wide polyglot engineering, security auditing, web verification,
API validation, and architectural design engine.
"""

import ast
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Dict, List, Optional

_CUR_DIR = os.path.dirname(os.path.abspath(__file__))
if _CUR_DIR not in sys.path:
    sys.path.insert(0, _CUR_DIR)
import security_guard

# Optional dependencies handled defensively
try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False

PSYCOPG2_AVAILABLE = importlib.util.find_spec("psycopg2") is not None

try:
    import urllib.request
    import urllib.error
except ImportError:
    pass


# ==============================================================================
# 1. Polyglot Diagnostic Health Check
# ==============================================================================

def super_doctor() -> str:
    """Run an automated polyglot self-diagnostic check across compilers, runtimes,

    containerization tools, browser engines, and AI directives.
    """
    report = [
        "==================================================",
        "🚀 UNIVERSAL SUPER-AI DEVELOPER HEALTH CHECK",
        "==================================================",
    ]
    all_ok = True

    # 1. Python Runtime
    py_ver = sys.version_info
    if py_ver >= (3, 10):
        report.append(f"✓ Python Runtime: {py_ver.major}.{py_ver.minor}.{py_ver.micro} (Supported: >= 3.10)")
    else:
        all_ok = False
        report.append(f"❌ Python Runtime: {py_ver.major}.{py_ver.minor}.{py_ver.micro} (Requires Python >= 3.10)")

    # 2. Node.js & npm (Frontend Ecosystem)
    node_bin = shutil.which("node")
    if node_bin:
        try:
            node_ver = subprocess.check_output([node_bin, "--version"], text=True).strip()
            report.append(f"✓ Node.js Runtime: {node_ver} (Path: {node_bin})")
        except Exception:
            report.append(f"✓ Node.js Runtime: Detected at {node_bin}")
    else:
        report.append("ℹ Node.js: Not installed on host (Required for JS/TS/React runtime)")

    npm_bin = shutil.which("npm")
    if npm_bin:
        report.append(f"✓ npm Package Manager: Installed ({npm_bin})")
    else:
        report.append("ℹ npm: Not installed on host")

    # 3. PHP Runtime & Composer (Laravel & CodeIgniter Ecosystem)
    php_bin = shutil.which("php")
    if php_bin:
        try:
            php_ver_out = subprocess.check_output([php_bin, "-v"], text=True).split("\n")[0].strip()
            report.append(f"✓ PHP Runtime: {php_ver_out} (Path: {php_bin})")
        except Exception:
            report.append(f"✓ PHP Runtime: Detected at {php_bin}")
    else:
        report.append("ℹ PHP: Not installed on host (Required for Laravel / CodeIgniter)")

    composer_bin = shutil.which("composer")
    if composer_bin:
        report.append(f"✓ Composer Dependency Manager: Installed ({composer_bin})")
    else:
        report.append("ℹ Composer: Not installed on host")

    # 4. Go Language (Systems & Microservices)
    go_bin = shutil.which("go")
    if go_bin:
        try:
            go_ver = subprocess.check_output([go_bin, "version"], text=True).strip()
            report.append(f"✓ Go Runtime: {go_ver}")
        except Exception:
            report.append(f"✓ Go Runtime: Installed at {go_bin}")
    else:
        report.append("ℹ Go: Not installed on host (Optional for systems development)")

    # 4. Rust & Cargo (High Performance & Safety)
    rustc_bin = shutil.which("rustc")
    if rustc_bin:
        try:
            rust_ver = subprocess.check_output([rustc_bin, "--version"], text=True).strip()
            report.append(f"✓ Rust Compiler: {rust_ver}")
        except Exception:
            report.append(f"✓ Rust: Installed at {rustc_bin}")
    else:
        report.append("ℹ Rust: Not installed on host (Optional for systems development)")

    # 5. Docker (Containers & Microservices)
    docker_bin = shutil.which("docker")
    if docker_bin:
        try:
            dock_ver = subprocess.check_output([docker_bin, "--version"], text=True).strip()
            report.append(f"✓ Docker Container Engine: {dock_ver}")
        except Exception:
            report.append(f"✓ Docker: Installed at {docker_bin}")
    else:
        report.append("ℹ Docker: Not detected on host (Optional for container orchestration)")

    # 6. Playwright Headless Chromium Engine (Visual QA & Web Inspection)
    if PLAYWRIGHT_AVAILABLE:
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                browser.close()
            report.append("✓ Visual QA Engine: Playwright Chromium browser is installed and operational.")
        except Exception as e:
            all_ok = False
            report.append(f"⚠ Visual QA Engine: Chromium launch failed ({str(e)}). Run: playwright install chromium")
    else:
        all_ok = False
        report.append("❌ Visual QA Engine: python-playwright package not installed.")

    # 7. PostgreSQL Database Client
    if PSYCOPG2_AVAILABLE:
        report.append("✓ Database Client: psycopg2-binary installed for direct PostgreSQL inspection.")
    else:
        report.append("ℹ Database Client: psycopg2 not installed (Direct DB query audit unavailable).")

    # 8. Git Version Control
    git_bin = shutil.which("git")
    if git_bin:
        report.append("✓ Version Control: git command line operational.")
    else:
        all_ok = False
        report.append("❌ Version Control: git not found in PATH.")

    # 9. AI Engineering Skills Repository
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

    # 10. Core Invariant Directives
    agents_path = os.path.expanduser("~/.gemini/config/AGENTS.md")
    local_agents = os.path.join(repo_root, "AGENTS.md")
    if os.path.exists(agents_path):
        report.append("✓ Core Directives: Global AGENTS.md verified (Universal Laws active).")
    elif os.path.exists(local_agents):
        report.append("✓ Core Directives: Repository AGENTS.md verified (Universal Laws active).")
    else:
        report.append("⚠ Core Directives: AGENTS.md missing.")

    report.append("==================================================")
    if all_ok:
        report.append("🎉 UNIVERSAL STATUS: 100% HEALTHY & PRODUCTION-READY")
    else:
        report.append("⚠ UNIVERSAL STATUS: WARNINGS DETECTED (Review items above)")
    report.append("==================================================")

    return "\n".join(report)


# ==============================================================================
# 2. Universal AST & Security Vulnerability Auditor
# ==============================================================================

class SecurityVisitor(ast.NodeVisitor):
    """AST visitor to detect security vulnerabilities in Python source code."""

    def __init__(self, filename: str):
        self.filename = filename
        self.findings = []

    def visit_Call(self, node: ast.Call):
        func_name = ""
        if isinstance(node.func, ast.Name):
            func_name = node.func.id
        elif isinstance(node.func, ast.Attribute):
            func_name = node.func.attr

        # 1. Dangerous eval/exec
        if func_name in ("eval", "exec"):
            self.findings.append({
                "severity": "CRITICAL",
                "line": node.lineno,
                "type": "Code Injection",
                "message": f"Use of dangerous dynamic execution function '{func_name}()'. Use safe parsing (e.g. ast.literal_eval or json.loads)."
            })

        # 2. Insecure deserialization
        if func_name in ("loads", "load") and isinstance(getattr(node, 'func', None), ast.Attribute):
            val = getattr(node.func, 'value', None)
            if isinstance(val, ast.Name) and val.id == "pickle":
                self.findings.append({
                    "severity": "CRITICAL",
                    "line": node.lineno,
                    "type": "Insecure Deserialization",
                    "message": "Use of unsafe 'pickle.loads()'. Deserializing untrusted data can lead to arbitrary remote code execution."
                })
            elif isinstance(val, ast.Name) and val.id == "yaml" and func_name == "load":
                loader_safe = any(
                    kw.arg == "Loader" and "SafeLoader" in ast.dump(kw.value)
                    for kw in getattr(node, "keywords", [])
                )
                if not loader_safe:
                    self.findings.append({
                        "severity": "HIGH",
                        "line": node.lineno,
                        "type": "Insecure Deserialization",
                        "message": "Use of 'yaml.load()' without SafeLoader. Use 'yaml.safe_load()' instead."
                    })

        # 3. Command injection via os.system / os.popen / os.exec* or subprocess(..., shell=True)
        if isinstance(getattr(node, 'func', None), ast.Attribute):
            val = getattr(node.func, 'value', None)
            if isinstance(val, ast.Name) and val.id == "os" and (func_name in ("system", "popen") or func_name.startswith("exec")):
                self.findings.append({
                    "severity": "HIGH",
                    "line": node.lineno,
                    "type": "Command Injection",
                    "message": f"Use of unescaped 'os.{func_name}()'. Use 'subprocess.run()' with arguments list and 'shell=False'."
                })
            elif isinstance(val, ast.Name) and val.id == "subprocess" and func_name in ("run", "Popen", "call", "check_call", "check_output"):
                for kw in getattr(node, "keywords", []):
                    if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                        self.findings.append({
                            "severity": "CRITICAL",
                            "line": node.lineno,
                            "type": "Command Injection",
                            "message": f"Use of 'subprocess.{func_name}(..., shell=True)'. Pass argv list with 'shell=False'."
                        })

        # 4. SQL Injection via string interpolation in execute()
        if func_name == "execute":
            if node.args:
                first_arg = node.args[0]
                if isinstance(first_arg, ast.JoinedStr):  # f-string
                    self.findings.append({
                        "severity": "CRITICAL",
                        "line": node.lineno,
                        "type": "SQL Injection",
                        "message": "SQL query formed using Python f-string in .execute(). Always use parameterized queries: .execute('SELECT ... WHERE id = %s', [id])."
                    })
                elif isinstance(first_arg, ast.BinOp) and isinstance(first_arg.op, (ast.Mod, ast.Add)):  # % or +
                    self.findings.append({
                        "severity": "CRITICAL",
                        "line": node.lineno,
                        "type": "SQL Injection",
                        "message": "SQL query formed using string concatenation/formatting (%) in .execute(). Use parameterized queries."
                    })

        self.generic_visit(node)


def super_sec_audit(target_path: str) -> str:
    """Static Application Security Testing (SAST) heuristic & Python AST auditor.

    Scans Python (AST), JS/TS, PHP, Kotlin/Java/Android, Go, Ruby, C#, Terraform,
    SQL, and config files for OWASP patterns and secrets.
    """
    ok_t, target_or_err = security_guard.validate_dir_or_file(target_path)
    if not ok_t:
        return target_or_err
    target_path = target_or_err

    scan_exts = (
        ".py", ".js", ".ts", ".jsx", ".tsx", ".go", ".sql", ".php", ".phtml",
        ".json", ".yaml", ".yml", ".kt", ".kts", ".java", ".tf", ".rb", ".cs",
    )
    files_to_scan = []
    if os.path.isdir(target_path):
        for root, dirs, files in os.walk(target_path):
            dirs[:] = [d for d in dirs if d not in (".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".gradle", "target")]
            for f in files:
                if f.endswith(scan_exts) or f == "AndroidManifest.xml":
                    files_to_scan.append(os.path.join(root, f))
    else:
        files_to_scan.append(target_path)

    findings = []
    scan_errors = []
    files_scanned = 0
    files_skipped = 0

    SECRET_PATTERNS = [
        (re.compile(r"""(?:api[_-]?key|secret|token|password|auth[_-]?token|jwt[_-]?secret|client[_-]?secret)\s*[:=]\s*['"][A-Za-z0-9_\-\.]{12,}['"]""", re.IGNORECASE), "Exposed Secret / API Key"),
        (re.compile(r"""-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"""), "Hardcoded Private Key"),
        (re.compile(r"""ghp_[A-Za-z0-9]{20,}"""), "GitHub Personal Access Token"),
        (re.compile(r"""glpat-[0-9A-Za-z_-]{16,}"""), "GitLab Personal Access Token"),
        (re.compile(r"""xox[baprs]-[0-9A-Za-z-]{10,}"""), "Slack Token"),
        (re.compile(r"""npm_[0-9A-Za-z]{20,}"""), "npm Access Token"),
        (re.compile(r"""hf_[0-9A-Za-z]{20,}"""), "HuggingFace Token"),
        (re.compile(r"""SG\.[0-9A-Za-z_-]{16,}\.[0-9A-Za-z_-]{16,}"""), "SendGrid API Key"),
        (re.compile(r"""rzp_(?:live|test)_[0-9A-Za-z]{10,}"""), "Razorpay Key"),
        (re.compile(r"""AKIA[0-9A-Z]{16}"""), "AWS Access Key ID"),
    ]

    JS_VULN_PATTERNS = [
        (re.compile(r"""dangerouslySetInnerHTML\s*=\s*\{\s*\{\s*__html\s*:"""), "HIGH", "XSS Risk", "Use of dangerouslySetInnerHTML without verified DOMPurify sanitization."),
        (re.compile(r"""\bdocument\.write\s*\("""), "HIGH", "XSS Risk", "Use of document.write() can introduce DOM-based XSS."),
        (re.compile(r"""\binnerHTML\s*=\s*`.*?\$\{.*?\}"""), "HIGH", "DOM XSS", "Dynamic template interpolation into innerHTML. Use textContent or React safe binding."),
    ]

    PHP_VULN_PATTERNS = [
        (re.compile(r"""\$this->db->query\s*\(\s*["'].*?\$[a-zA-Z_].*?["']\s*\)"""), "CRITICAL", "CodeIgniter SQL Injection", "Raw string interpolation in $this->db->query(). Use Query Builder or bound parameters: $this->db->query($sql, array($val))."),
        (re.compile(r"""(?:DB::raw|whereRaw|havingRaw|orderByRaw|selectRaw)\s*\(\s*["'].*?\$[a-zA-Z_].*?["']\s*\)"""), "CRITICAL", "Laravel SQL Injection", "Raw variable interpolation in DB::raw() or whereRaw(). Use parameter bindings: whereRaw('... = ?', [$val])."),
        (re.compile(r"""\{!!\s*\$[a-zA-Z_].*?\s*!!\}"""), "HIGH", "Blade XSS Vulnerability", "Unescaped output {!! $var !!} in Blade template. Use safe {{ $var }} or sanitize with HTMLPurifier."),
        (re.compile(r"""\bunserialize\s*\(\s*\$[a-zA-Z_]"""), "CRITICAL", "Insecure PHP Deserialization", "Unsafe unserialize() on dynamic input allows Object Injection / RCE. Use json_decode() instead."),
        (re.compile(r"""\$config\['csrf_protection'\]\s*=\s*(?:FALSE|false|0)\s*;"""), "HIGH", "CodeIgniter CSRF Disabled", "CSRF protection explicitly disabled in config.php. Set $config['csrf_protection'] = TRUE;"),
    ]

    ANDROID_VULN_PATTERNS = [
        (re.compile(r"""setJavaScriptEnabled\s*\(\s*true\s*\)"""), "MEDIUM", "Android WebView JS Enabled", "Verify WebView only loads trusted HTTPS origins when JavaScript is enabled."),
        (re.compile(r"""addJavascriptInterface\s*\("""), "HIGH", "Android WebView JS Bridge", "addJavascriptInterface exposes Java/Kotlin methods to web content; validate origins and @JavascriptInterface surface."),
        (re.compile(r"""(?:ALLOW_ALL_HOSTNAME_VERIFIER|TrustAllX509TrustManager|checkServerTrusted\s*\([^)]*\)\s*\{\s*\})"""), "CRITICAL", "Android Insecure TLS Validation", "Disabled TLS certificate/hostname verification exposes traffic to MITM attacks."),
        (re.compile(r"""android:usesCleartextTraffic\s*=\s*["']true["']"""), "HIGH", "Android Cleartext Traffic", "usesCleartextTraffic=\"true\" permits unencrypted HTTP; enforce HTTPS via Network Security Config."),
        (re.compile(r"""android:debuggable\s*=\s*["']true["']"""), "HIGH", "Android Debuggable Manifest", "Hardcoded android:debuggable=\"true\" must not ship in release builds."),
        (re.compile(r"""MODE_WORLD_(?:READABLE|WRITEABLE)"""), "HIGH", "Android World-Accessible Storage", "MODE_WORLD_READABLE/WRITEABLE exposes app files; use private storage or FileProvider."),
    ]

    TERRAFORM_VULN_PATTERNS = [
        (re.compile(r"""0\.0\.0\.0/0"""), "HIGH", "Terraform Open Network Exposure", "CIDR 0.0.0.0/0 detected; restrict ingress/security group ranges to known IPs."),
        (re.compile(r"""publicly_accessible\s*=\s*true"""), "HIGH", "Terraform Public Resource", "publicly_accessible = true exposes database/compute directly to the internet."),
        (re.compile(r"""acl\s*=\s*["']public-read(?:-write)?["']"""), "HIGH", "Terraform Public Storage ACL", "Public S3 ACL detected; enforce private buckets and block public access."),
    ]

    for file_path in files_to_scan:
        rel_path = os.path.relpath(file_path, target_path) if os.path.isdir(target_path) else os.path.basename(file_path)
        ok_read, content_or_err = security_guard.read_bounded_text(file_path)
        if not ok_read:
            files_skipped += 1
            scan_errors.append(f"{rel_path}: {content_or_err}")
            continue

        files_scanned += 1
        content = content_or_err

        # 1. Python AST Scan
        if file_path.endswith(".py"):
            try:
                tree = ast.parse(content, filename=file_path)
                visitor = SecurityVisitor(rel_path)
                visitor.visit(tree)
                for finding in visitor.findings:
                    findings.append(f"[{finding['severity']}] {rel_path}:{finding['line']} - {finding['type']}: {finding['message']}")
            except SyntaxError as exc:
                scan_errors.append(f"{rel_path}: SyntaxError line {exc.lineno}")
            except Exception as exc:
                scan_errors.append(f"{rel_path}: AST parse error ({exc})")

        # 2. Text / Secret / JS / PHP / Android / Terraform Pattern Scan
        is_test_fixture = any(t in rel_path.lower() for t in ("test", "fixture", "mock", "example"))
        for line_no, line in enumerate(content.splitlines(), start=1):
            for pat, desc in SECRET_PATTERNS:
                if pat.search(line):
                    sev = "LOW/TEST-FIXTURE" if is_test_fixture else "CRITICAL"
                    findings.append(f"[{sev}] {rel_path}:{line_no} - {desc}: Potential hardcoded secret pattern detected. Verify and move real secrets to environment variables.")
                    break

            if file_path.endswith((".js", ".jsx", ".ts", ".tsx")):
                for pat, sev, vtype, msg in JS_VULN_PATTERNS:
                    if pat.search(line):
                        findings.append(f"[{sev}] {rel_path}:{line_no} - {vtype}: {msg}")

            if file_path.endswith((".php", ".phtml", ".blade.php")):
                for pat, sev, vtype, msg in PHP_VULN_PATTERNS:
                    if pat.search(line):
                        findings.append(f"[{sev}] {rel_path}:{line_no} - {vtype}: {msg}")

            if file_path.endswith((".kt", ".kts", ".java")) or os.path.basename(file_path) == "AndroidManifest.xml":
                for pat, sev, vtype, msg in ANDROID_VULN_PATTERNS:
                    if pat.search(line):
                        findings.append(f"[{sev}] {rel_path}:{line_no} - {vtype}: {msg}")

            if file_path.endswith(".tf"):
                for pat, sev, vtype, msg in TERRAFORM_VULN_PATTERNS:
                    if pat.search(line):
                        findings.append(f"[{sev}] {rel_path}:{line_no} - {vtype}: {msg}")

    report = [
        "==================================================",
        "🛡️ STATIC & AST SECURITY AUDIT REPORT",
        "==================================================",
        f"Discovered: {len(files_to_scan)} | Scanned: {files_scanned} | Skipped: {files_skipped} | Errors: {len(scan_errors)} under '{target_path}'",
    ]
    if scan_errors:
        report.append(f"⚠ Scan Warnings/Errors ({len(scan_errors)}):")
        for se in scan_errors[:10]:
            report.append(f"  - {se}")
    if findings:
        report.append(f"Findings Detected: {len(findings)}\n")
        report.extend(findings)
        report.append("\n⛔ SECURITY VERDICT: ACTION REQUIRED - Review and fix identified findings before deployment.")
    elif scan_errors:
        report.append(f"\n⚠️ SECURITY VERDICT: INCOMPLETE ({len(scan_errors)} file(s) failed to scan/parse)")
    else:
        report.append("✅ SECURITY VERDICT: NO ISSUES DETECTED BY ENABLED STATIC CHECKS")
        report.append("Note: Static/AST pattern checks do not replace full data-flow SAST or manual security review.")
    report.append("==================================================")

    return "\n".join(report)


# ==============================================================================
# 3. Universal Web & UI Headless Playwright Inspector
# ==============================================================================

def super_web_capture(
    url: str,
    output: Optional[str] = None,
    viewport: str = "desktop",
    wait_ms: int = 3000
) -> str:
    """Universal Web Application Inspector using Headless Chromium.

    Captures screenshots across responsive viewports, monitors browser console errors,
    and detects White Screen of Death (WSOD) or uncaught exceptions.
    """
    if not PLAYWRIGHT_AVAILABLE:
        return "Error: Playwright is not installed. Run 'pip install playwright && playwright install chromium'."

    ok_url, url_msg = security_guard.validate_url(url)
    if not ok_url:
        return url_msg
    wait_ms = max(0, min(int(wait_ms), 30000))

    viewports = {
        "desktop": {"width": 1920, "height": 1080},
        "tablet": {"width": 768, "height": 1024},
        "mobile": {"width": 390, "height": 844},
    }
    vp = viewports.get(viewport.lower(), viewports["desktop"])

    if not output:
        priv_dir = security_guard.get_private_tmp_dir()
        tmp_shot = tempfile.NamedTemporaryFile(prefix=f"super_web_{viewport}_", suffix=".png", dir=str(priv_dir), delete=False)
        output = tmp_shot.name
        tmp_shot.close()
        os.chmod(output, 0o600)
    else:
        ok_out, out_msg = security_guard.validate_write_path(output, screenshot_only=True)
        if not ok_out:
            return out_msg
        output = out_msg
        os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)

    console_errors = []
    page_errors = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                viewport=vp,
                device_scale_factor=2,
                user_agent="Mozilla/5.0 (SuperAI-Inspector; Universal QA Engine)"
            )
            security_guard.install_playwright_egress_guard(context)
            page = context.new_page()

            page.on("console", lambda msg: console_errors.append(f"[{msg.type}] {security_guard.redact_secrets(msg.text)}") if msg.type in ("error", "warning") else None)
            page.on("pageerror", lambda err: page_errors.append(security_guard.redact_secrets(str(err))))

            # Navigate
            response = page.goto(url, wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(wait_ms)

            # WSOD Check: check if document body is empty or height is 0
            body_height = page.evaluate("document.body ? document.body.scrollHeight : 0")
            body_text = page.evaluate("document.body ? document.body.innerText.trim() : ''")
            is_wsod = body_height <= 10 or len(body_text) == 0

            # Take full page screenshot
            page.screenshot(path=output, full_page=True)
            browser.close()

        status_code = response.status if response else "Unknown"
        report = [
            "==================================================",
            "🌐 UNIVERSAL WEB INSPECTION REPORT",
            "==================================================",
            f"Target URL: {url}",
            f"HTTP Status: {status_code}",
            f"Viewport: {viewport} ({vp['width']}x{vp['height']})",
            f"Screenshot Saved: {output}",
            f"DOM Body Height: {body_height}px",
        ]

        if is_wsod:
            report.append("⛔ CRITICAL: White Screen of Death (WSOD) detected! The rendered DOM body is blank or 0px high.")

        if page_errors:
            report.append(f"\n❌ Uncaught JavaScript Exceptions ({len(page_errors)}):")
            for err in page_errors[:5]:
                report.append(f"   - {err}")

        if console_errors:
            report.append(f"\n⚠ Browser Console Logs ({len(console_errors)}):")
            for c_err in console_errors[:5]:
                report.append(f"   - {c_err}")

        if not is_wsod and not page_errors and not console_errors:
            report.append("\n✅ VISUAL VERDICT: PAGE RENDERED WITHOUT ERRORS")
        else:
            report.append("\n⛔ VISUAL VERDICT: DEFECTS DETECTED")
        report.append("==================================================")

        return "\n".join(report)

    except Exception as e:
        return f"Error during web inspection of '{url}': {security_guard.redact_secrets(str(e))}"


# ==============================================================================
# 4. Universal API Contract & Latency Tester
# ==============================================================================

def super_api_test(
    url: str,
    method: str = "GET",
    headers: Optional[Dict[str, str]] = None,
    data: Optional[str] = None,
    allow_mutating: bool = False,
) -> str:
    """Send an HTTP request to an API endpoint and measure status, response time, and JSON validity."""
    eff_method = (method or "GET").upper()
    start_time = time.time()
    try:
        status, _, raw_body = security_guard.safe_http_request(
            url=url,
            method=eff_method,
            headers=headers,
            data=data,
            timeout=15,
            max_bytes=security_guard.MAX_HTTP_BYTES,
            allow_mutating=allow_mutating,
        )
        latency_ms = (time.time() - start_time) * 1000

        is_json = False
        try:
            parsed_json = json.loads(raw_body)
            is_json = True
            preview = security_guard.redact_secrets(json.dumps(parsed_json, indent=2)[:500])
        except Exception:
            preview = security_guard.redact_secrets(raw_body[:500])

        report = [
            "==================================================",
            "⚡ UNIVERSAL API ENDPOINT TEST REPORT",
            "==================================================",
            f"Target: {eff_method} {url}",
            f"HTTP Status: {status} OK",
            f"Latency: {latency_ms:.2f} ms",
            f"Payload Type: {'JSON (Valid)' if is_json else 'Raw / HTML / PlainText'}",
            "Preview:",
            preview,
            "==================================================",
            f"✅ RESULT: {'PASSED' if status < 400 else 'FAILED'}"
        ]
        return "\n".join(report)

    except (ValueError, PermissionError) as sec_err:
        return str(sec_err)
    except urllib.error.HTTPError as e:
        latency_ms = (time.time() - start_time) * 1000
        return f"HTTP Error {e.code}: {security_guard.redact_secrets(str(e.reason))} (Latency: {latency_ms:.2f} ms)"
    except Exception as e:
        return f"API Request Failed: {security_guard.redact_secrets(str(e))}"


# ==============================================================================
# 5. Universal Architectural Pre-Flight Blueprint Generator
# ==============================================================================

def super_blueprint(name: str, blueprint_type: str = "fullstack", stack: str = "FastAPI + React + PostgreSQL") -> str:
    """Generate a production-ready C4 Architectural Blueprint, Entity-Relationship model,

    and API matrix for any software system.
    """
    clean_name = re.sub(r"[^A-Za-z0-9_]", "", name.replace(" ", "_"))

    bp = f"""# Architectural Pre-Flight Blueprint: {name}
Stack: {stack}
Architecture Type: {blueprint_type.capitalize()}

## 1. C4 Context & Container Topology
```mermaid
graph TD
    User["End User / Client App"] -->|HTTPS / REST / WebSocket| API["API Gateway / Backend ({stack.split('+')[0].strip()})"]
    API -->|Auth / Session Cache| Cache["Redis In-Memory Cache"]
    API -->|Async Job Queue| Worker["Background Task Worker"]
    API -->|Transactional Persistence| DB[("Relational Database ({stack.split('+')[-1].strip()})")]
    Worker -->|State / Status| DB
```

## 2. Entity-Relationship Data Model
```mermaid
erDiagram
    {clean_name.upper()} ||--o{{ {clean_name.upper()}_ITEM : contains
    USER ||--o{{ {clean_name.upper()} : creates

    USER {{
        uuid id PK
        string email
        string hashed_password
        datetime created_at
    }}

    {clean_name.upper()} {{
        uuid id PK
        uuid user_id FK
        string title
        string status
        decimal total_amount
        datetime created_at
        datetime updated_at
    }}

    {clean_name.upper()}_ITEM {{
        uuid id PK
        uuid {clean_name.lower()}_id FK
        string item_name
        int quantity
        decimal unit_price
    }}
```

## 3. State Machine Lifecycle
```mermaid
stateDiagram-v2
    [*] --> DRAFT : Create Initial Record
    DRAFT --> PENDING_REVIEW : submit() [Validate Schema]
    PENDING_REVIEW --> APPROVED : approve() [Authorization Verified]
    PENDING_REVIEW --> REJECTED : reject() [Reason Logged]
    APPROVED --> PROCESSING : execute() [Spawn Async Task]
    PROCESSING --> COMPLETED : on_success() [Commit DB Transaction]
    PROCESSING --> FAILED : on_error() [Trigger Rollback]
    COMPLETED --> [*]
    FAILED --> [*]
    REJECTED --> [*]
```

## 4. API Contract & Endpoint Matrix
| Method | Path | Required Role | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/{clean_name.lower()}` | Authenticated | Create new record (Accepts JSON body) |
| `GET` | `/api/v1/{clean_name.lower()}` | Authenticated | List paginated records (Supports limit, cursor) |
| `GET` | `/api/v1/{clean_name.lower()}/:id` | Authenticated | Retrieve single record details |
| `PATCH`| `/api/v1/{clean_name.lower()}/:id` | Owner / Admin | Update mutable fields |
| `DELETE`|`/api/v1/{clean_name.lower()}/:id`| Owner / Admin | Soft delete record |

## 5. Security & Concurrency Directives
1. **Idempotency Keys**: Enforce `X-Idempotency-Key` header on all mutation endpoints (`POST`, `PATCH`).
2. **Transaction Isolation**: Wrap multi-table modifications inside `BEGIN ... COMMIT` with explicit row-level locking where concurrent updates are expected.
3. **Cursor-Based Pagination**: Prohibit unbounded `OFFSET` queries on high-volume tables. Use `WHERE id > :cursor LIMIT 50`.
4. **Input Validation**: Enforce strict schema validation (e.g. Pydantic v2 / Zod) before database operations.
"""
    return bp


# ==============================================================================
# 6. Universal PHP / Laravel / CodeIgniter Scaffolding Engine
# ==============================================================================

def super_php_scaffold(framework: str, component_type: str, name: str, output_dir: Optional[str] = None) -> str:
    """Scaffold production-grade, super-senior PHP components for Laravel and CodeIgniter.

    Args:
        framework: 'laravel', 'ci3', 'ci4'.
        component_type: 'action', 'request', 'resource', 'model', 'service', 'repository', 'controller'.
        name: Name of the component (e.g. 'CreateOrder', 'StoreUser', 'PaymentService').
        output_dir: Optional destination directory to write the generated file.

    Returns:
        Generated PHP code or summary of created file.
    """
    clean_name = re.sub(r"[^A-Za-z0-9_]", "", name)
    framework = framework.lower()
    component_type = component_type.lower()

    content = ""
    file_ext = ".php"
    filename = f"{clean_name}{file_ext}"

    if framework == "laravel":
        if component_type == "action":
            filename = f"{clean_name}Action.php"
            content = f"""<?php

namespace App\\Actions;

use Illuminate\\Support\\Facades\\DB;
use Illuminate\\Support\\Facades\\Log;
use Throwable;

/**
 * {clean_name}Action
 * Single-responsibility Action class for enterprise business workflows.
 */
class {clean_name}Action
{{
    /**
     * Execute the domain action inside a database transaction with deadlock retries.
     *
     * @param array $payload
     * @return mixed
     * @throws Throwable
     */
    public function execute(array $payload): mixed
    {{
        return DB::transaction(function () use ($payload) {{
            Log::info('{clean_name}Action initiated', ['payload_keys' => array_keys($payload)]);

            // TODO: Implement domain logic with zero N+1 queries
            $result = true;

            Log::info('{clean_name}Action completed successfully');
            return $result;
        }}, 5); // 5 retry attempts on PostgreSQL/MySQL deadlock
    }}
}}
"""
        elif component_type == "request":
            filename = f"{clean_name}Request.php"
            content = f"""<?php

namespace App\\Http\\Requests;

use Illuminate\\Foundation\\Http\\FormRequest;

/**
 * {clean_name}Request
 * Strictly validated form request with deny-by-default policy authorization.
 */
class {clean_name}Request extends FormRequest
{{
    public function authorize(): bool
    {{
        // Deny-by-default server-side authorization; bind to your domain Policy/Gate:
        return $this->user()?->can('create', \\App\\Models\\{clean_name}::class) ?? false;
    }}

    public function rules(): array
    {{
        return [
            // 'title' => ['required', 'string', 'max:255'],
            // 'amount' => ['required', 'numeric', 'min:0'],
        ];
    }}

    public function messages(): array
    {{
        return [
            // 'title.required' => 'The title field is mandatory.',
        ];
    }}
}}
"""
        elif component_type == "resource":
            filename = f"{clean_name}Resource.php"
            content = f"""<?php

namespace App\\Http\\Resources;

use Illuminate\\Http\\Request;
use Illuminate\\Http\\Resources\\Json\\JsonResource;

/**
 * {clean_name}Resource
 * API serialization layer with defensive eager loading checks.
 */
class {clean_name}Resource extends JsonResource
{{
    public function toArray(Request $request): array
    {{
        return [
            'id' => $this->id,
            'created_at' => $this->created_at?->toIso8601String(),
            'updated_at' => $this->updated_at?->toIso8601String(),
            // Eager-loaded relationship defense:
            // 'items' => ItemResource::collection($this->whenLoaded('items')),
        ];
    }}
}}
"""
        elif component_type == "model":
            filename = f"{clean_name}.php"
            content = f"""<?php

namespace App\\Models;

use Illuminate\\Database\\Eloquent\\Model;
use Illuminate\\Database\\Eloquent\\Factories\\HasFactory;
use Illuminate\\Database\\Eloquent\\SoftDeletes;

/**
 * {clean_name}
 * Production Eloquent model with mass-assignment defense and strict casting.
 */
class {clean_name} extends Model
{{
    use HasFactory, SoftDeletes;

    // Eloquent resolves table name via Str::pluralStudly(); set protected $table explicitly if non-standard.
    // protected $table = '...';

    protected $fillable = [
        // 'title',
        // 'status',
    ];

    protected $casts = [
        'created_at' => 'datetime',
        'updated_at' => 'datetime',
        'deleted_at' => 'datetime',
    ];

    // Query Scopes
    public function scopeActive($query)
    {{
        return $query->where('status', 'active');
    }}
}}
"""
        else:
            return f"Error: Unknown Laravel component type '{component_type}'. Supported: action, request, resource, model."

    elif framework in ("ci3", "codeigniter3", "codeigniter"):
        if component_type == "service":
            filename = f"{clean_name}_service.php"
            content = f"""<?php
defined('BASEPATH') OR exit('No direct script access allowed');

/**
 * {clean_name}_service
 * Service layer for CodeIgniter 3 to decouple business logic from controllers.
 */
class {clean_name}_service {{

    protected $CI;

    public function __construct() {{
        $this->CI =& get_instance();
        $this->CI->load->database();
    }}

    /**
     * Execute transactional operation with safe Query Builder bindings.
     */
    public function process(array $data) {{
        $this->CI->db->trans_start();

        // Safe parameterized insert
        // $this->CI->db->insert('{clean_name.lower()}s', $data);

        $this->CI->db->trans_complete();

        if ($this->CI->db->trans_status() === FALSE) {{
            log_message('error', '{clean_name}_service: Transaction rolled back');
            return FALSE;
        }}

        return TRUE;
    }}
}}
"""
        elif component_type == "repository":
            filename = f"{clean_name}_repository.php"
            content = f"""<?php
defined('BASEPATH') OR exit('No direct script access allowed');

/**
 * {clean_name}_repository
 * Data access repository for CodeIgniter 3 eliminating raw SQL queries.
 */
class {clean_name}_repository {{

    protected $CI;
    protected $table = '{clean_name.lower()}s';

    public function __construct() {{
        $this->CI =& get_instance();
        $this->CI->load->database();
    }}

    public function find_by_id($id) {{
        return $this->CI->db->get_where($this->table, array('id' => $id))->row_array();
    }}

    public function get_active($limit = 50, $offset = 0) {{
        return $this->CI->db->where('status', 'active')
                            ->limit($limit, $offset)
                            ->get($this->table)
                            ->result_array();
    }}
}}
"""
        elif component_type == "controller":
            filename = f"{clean_name}.php"
            content = f"""<?php
defined('BASEPATH') OR exit('No direct script access allowed');

/**
 * {clean_name}
 * Thin REST-ready controller for CodeIgniter 3.
 */
class {clean_name} extends CI_Controller {{

    public function __construct() {{
        parent::__construct();
        $this->load->library('form_validation');
    }}

    public function index() {{
        $this->output
            ->set_content_type('application/json')
            ->set_output(json_encode(array('status' => 'ok', 'service' => '{clean_name}')));
    }}
}}
"""
        else:
            return f"Error: Unknown CodeIgniter component type '{component_type}'. Supported: service, repository, controller."

    elif framework in ("ci4", "codeigniter4"):
        if component_type == "model":
            filename = f"{clean_name}Model.php"
            content = f"""<?php

namespace App\\Models;

use CodeIgniter\\Model;

/**
 * {clean_name}Model
 * Modern CodeIgniter 4 Model with automatic validation and timestamps.
 */
class {clean_name}Model extends Model
{{
    protected $table            = '{clean_name.lower()}s';
    protected $primaryKey       = 'id';
    protected $useAutoIncrement = true;
    protected $returnType       = 'array';
    protected $useSoftDeletes   = false;
    protected $protectFields    = true;
    protected $allowedFields    = [];

    // Dates
    protected $useTimestamps = true;
    protected $dateFormat    = 'datetime';
    protected $createdField  = 'created_at';
    protected $updatedField  = 'updated_at';

    // Validation Rules
    protected $validationRules      = [];
    protected $validationMessages   = [];
    protected $skipValidation       = false;
    protected $cleanValidationRules = true;
}}
"""
        elif component_type == "controller":
            filename = f"{clean_name}.php"
            content = f"""<?php

namespace App\\Controllers;

use App\\Controllers\\BaseController;
use CodeIgniter\\HTTP\\ResponseInterface;

/**
 * {clean_name}
 * CodeIgniter 4 Controller with JSON response helpers.
 */
class {clean_name} extends BaseController
{{
    public function index(): ResponseInterface
    {{
        return $this->response->setJSON([
            'status'  => 'success',
            'message' => '{clean_name} API ready',
        ]);
    }}
}}
"""
        else:
            return f"Error: Unknown CI4 component type '{component_type}'. Supported: model, controller."

    else:
        return f"Error: Unsupported framework '{framework}'. Supported: laravel, ci3, ci4."

    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        dest_path = os.path.join(output_dir, filename)
        with open(dest_path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"✓ Successfully scaffolded {framework.upper()} {component_type} to: {dest_path}\n\n{content}"

    return f"// Scaffolding: {framework.upper()} {component_type.upper()} ({filename})\n\n{content}"


# ==============================================================================
# 7. Universal Polyglot Project Discovery, Verification & Multi-Viewport QA
# ==============================================================================

def super_discover(target_path: str = ".") -> str:
    """Auto-detect project stacks, test runners, env configs, and entry points."""
    root = os.path.abspath(target_path)
    stacks: List[str] = []
    configs: List[str] = []
    test_cmds: List[str] = []

    if os.path.isfile(os.path.join(root, "__manifest__.py")):
        stacks.append("Odoo Addon")
        test_cmds.append(f"odoo-dev full-audit {root}")
    if os.path.isfile(os.path.join(root, "artisan")):
        stacks.append("Laravel PHP")
        test_cmds.append("php artisan test")
    elif os.path.isfile(os.path.join(root, "spark")):
        stacks.append("CodeIgniter 4")
        test_cmds.append("vendor/bin/phpunit")
    elif os.path.isfile(os.path.join(root, "composer.json")):
        stacks.append("PHP")
    if os.path.isfile(os.path.join(root, "package.json")):
        try:
            with open(os.path.join(root, "package.json"), "r", encoding="utf-8") as f:
                pkg = json.load(f)
            deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
            if "next" in deps:
                stacks.append("Next.js")
            elif "react" in deps:
                stacks.append("React")
            else:
                stacks.append("Node.js")
            if pkg.get("scripts", {}).get("test"):
                test_cmds.append("npm test")
        except Exception:
            stacks.append("Node.js")
    if os.path.isfile(os.path.join(root, "pyproject.toml")) or os.path.isfile(os.path.join(root, "requirements.txt")):
        stacks.append("Python")
        if os.path.isdir(os.path.join(root, "tests")):
            test_cmds.append("pytest -q")
    if os.path.isfile(os.path.join(root, "build.gradle.kts")) or os.path.isfile(os.path.join(root, "build.gradle")):
        stacks.append("Android / Gradle")
        if os.path.isfile(os.path.join(root, "gradlew")):
            test_cmds.append("./gradlew test")
    if os.path.isfile(os.path.join(root, "go.mod")):
        stacks.append("Go")
        test_cmds.append("go test ./...")
    if os.path.isfile(os.path.join(root, "Cargo.toml")):
        stacks.append("Rust")
        test_cmds.append("cargo test")
    if os.path.isfile(os.path.join(root, "pom.xml")):
        stacks.append("Java / Maven")
        test_cmds.append("mvn test")
    if os.path.isfile(os.path.join(root, "pubspec.yaml")):
        stacks.append("Flutter / Dart")
        test_cmds.append("flutter test")
    if os.path.isfile(os.path.join(root, "Gemfile")):
        stacks.append("Ruby")
        test_cmds.append("bundle exec rspec")
    if any(fn.endswith((".csproj", ".sln")) for fn in os.listdir(root) if os.path.isfile(os.path.join(root, fn))):
        stacks.append(".NET / C#")
        test_cmds.append("dotnet test")
    if any(fn.endswith(".tf") for fn in os.listdir(root) if os.path.isfile(os.path.join(root, fn))):
        stacks.append("Terraform")
        test_cmds.append("terraform validate")

    for cfg in (".env", "odoo.conf", "docker-compose.yml", "docker-compose.yaml", "tsconfig.json", "Dockerfile", "go.mod", "Cargo.toml", "pom.xml", "pubspec.yaml"):
        if os.path.isfile(os.path.join(root, cfg)):
            configs.append(cfg)

    return json.dumps(
        {
            "path": root,
            "stacks": stacks or ["Generic"],
            "configs": configs,
            "recommended_commands": test_cmds,
        },
        indent=2,
    )


def super_verify(target_path: str = ".", run_tests: bool = False) -> str:
    """Run static SAST/AST + stack-native syntax/test verification in one command."""
    ok_t, target_or_err = security_guard.validate_dir_or_file(target_path)
    if not ok_t:
        return target_or_err
    root = target_or_err
    info = json.loads(super_discover(root))
    lines = [
        "==================================================",
        f"🛡 UNIVERSAL POLYGLOT VERIFICATION: {os.path.basename(root)}",
        "==================================================",
        f"Detected Stacks: {', '.join(info['stacks'])}",
    ]
    failed = False

    # 1. Static/AST SAST
    sec_out = super_sec_audit(root)
    lines.append("\n[1] SAST Security Audit:")
    lines.append(sec_out)
    if "⛔" in sec_out or "CRITICAL" in sec_out or "HIGH" in sec_out or "INCOMPLETE" in sec_out:
        failed = True

    # 2. PHP syntax check (full scan up to 5000 files, reporting coverage)
    php_files = []
    for cur, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ("vendor", "node_modules", ".git")]
        for fn in files:
            if fn.endswith(".php"):
                php_files.append(os.path.join(cur, fn))
    max_scan = 5000
    php_checked = php_files[:max_scan]
    if php_checked and shutil.which("php"):
        php_errs = []
        for pf in php_checked:
            r = subprocess.run(["php", "-l", pf], capture_output=True, text=True, timeout=10)
            if r.returncode != 0:
                php_errs.append(r.stderr.strip() or r.stdout.strip())
        if php_errs:
            failed = True
            lines.append(f"\n[2] PHP Syntax Check: FAIL ({len(php_errs)} errors in {len(php_checked)}/{len(php_files)} files)\n - " + "\n - ".join(php_errs[:5]))
        else:
            lines.append(f"\n[2] PHP Syntax Check: PASS ({len(php_checked)}/{len(php_files)} files)")

    # 3. Python compile check (full scan up to 5000 files, reporting coverage)
    py_files = []
    for cur, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ("venv", ".venv", "node_modules", ".git", "__pycache__")]
        for fn in files:
            if fn.endswith(".py"):
                py_files.append(os.path.join(cur, fn))
    py_checked = py_files[:max_scan]
    if py_checked:
        import py_compile
        py_errs = []
        for pyf in py_checked:
            try:
                py_compile.compile(pyf, doraise=True)
            except py_compile.PyCompileError as e:
                py_errs.append(str(e))
        if py_errs:
            failed = True
            lines.append(f"\n[3] Python Compile Check: FAIL ({len(py_errs)} errors in {len(py_checked)}/{len(py_files)} files)\n - " + "\n - ".join(py_errs[:5]))
        else:
            lines.append(f"\n[3] Python Compile Check: PASS ({len(py_checked)}/{len(py_files)} files)")

    # 4. Native linters & optional external security engines (transparent status reporting)
    linter_notes: List[str] = []
    if py_files:
        if shutil.which("ruff"):
            rf = subprocess.run(["ruff", "check", "--select", "E9,F", root], capture_output=True, text=True, timeout=30)
            if rf.returncode != 0:
                failed = True
                linter_notes.append("ruff: FAIL -> " + " | ".join(rf.stdout.strip().splitlines()[:3]))
            else:
                linter_notes.append("ruff: PASS")
        else:
            linter_notes.append("ruff: SKIPPED (not installed)")
    if php_files and os.path.isfile(os.path.join(root, "vendor", "bin", "phpstan")):
        ps = subprocess.run([os.path.join(root, "vendor", "bin", "phpstan"), "analyse", "--no-progress"], cwd=root, capture_output=True, text=True, timeout=60)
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
            er = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            if er.returncode != 0:
                failed = True
                linter_notes.append(f"{ext_tool}: FAIL -> " + " | ".join((er.stdout or er.stderr).strip().splitlines()[:3]))
            else:
                linter_notes.append(f"{ext_tool}: PASS")
    if linter_notes:
        lines.append("\n[4] Native Linters & External Scanners:\n - " + "\n - ".join(linter_notes))

    # 5. Optional native test / typecheck runner (uses minimal scrubbed env)
    if run_tests:
        safe_env = {
            k: os.environ[k]
            for k in ("PATH", "HOME", "LANG", "LC_ALL", "TERM", "TMPDIR")
            if k in os.environ
        }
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
            try:
                tr = subprocess.run(cmd, cwd=root, env=safe_env, capture_output=True, text=True, timeout=120)
                status = "PASS" if tr.returncode == 0 else "FAIL"
                if tr.returncode != 0:
                    failed = True
                tail = (tr.stdout + "\n" + tr.stderr).strip().splitlines()[-6:]
                lines.append(f"\n[5] Native Test ({' '.join(cmd)}): {status}\n" + "\n".join(f"   {ln}" for ln in tail))
            except Exception as exc:
                failed = True
                lines.append(f"\n[5] Native Test ({' '.join(cmd)}): ERROR ({security_guard.redact_secrets(str(exc))})")

    lines.append("\n" + ("⛔ OVERALL VERIFY VERDICT: FAIL" if failed else "✅ OVERALL VERIFY VERDICT: PASS"))
    lines.append("==================================================")
    return "\n".join(lines)


def super_web_audit(url: str, out_docx: Optional[str] = None, wait_ms: int = 2000, shot_dir: Optional[str] = None) -> str:
    """Multi-viewport Playwright QA audit (Desktop 1440x900, Tablet 768x1024, Mobile 390x844) with optional .docx report."""
    if not PLAYWRIGHT_AVAILABLE:
        return "Error: Playwright is not installed. Run 'pip install playwright && playwright install chromium'."

    ok_url, url_msg = security_guard.validate_url(url)
    if not ok_url:
        return url_msg
    wait_ms = max(0, min(int(wait_ms), 30000))

    if out_docx:
        ok_doc, doc_msg = security_guard.validate_write_path(out_docx)
        if not ok_doc:
            return doc_msg
        out_docx = doc_msg

    if shot_dir:
        ok_sd, sd_msg = security_guard.validate_write_path(shot_dir, screenshot_only=True)
        if not ok_sd:
            return sd_msg
        work_shot_dir = sd_msg
        os.makedirs(work_shot_dir, exist_ok=True)
    else:
        work_shot_dir = tempfile.mkdtemp(prefix="super_audit_", dir=str(security_guard.get_private_tmp_dir()))

    viewports = [
        ("Desktop", 1440, 900, os.path.join(work_shot_dir, "super_audit_desktop.png")),
        ("Tablet", 768, 1024, os.path.join(work_shot_dir, "super_audit_tablet.png")),
        ("Mobile", 390, 844, os.path.join(work_shot_dir, "super_audit_mobile.png")),
    ]
    rows = []
    page_errors: List[str] = []
    console_errors: List[str] = []
    http_5xx: List[str] = []
    broken_assets: List[str] = []
    a11y_issues: List[str] = []
    any_fail = False

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            for label, w, h, shot_path in viewports:
                context = browser.new_context(viewport={"width": w, "height": h})
                security_guard.install_playwright_egress_guard(context)
                page = context.new_page()
                page.on("pageerror", lambda err, lbl=label: page_errors.append(f"[{lbl}] {security_guard.redact_secrets(str(err))}"))
                page.on("console", lambda msg, lbl=label: console_errors.append(f"[{lbl}] {security_guard.redact_secrets(msg.text)}") if msg.type == "error" else None)

                def _on_resp(r, lbl=label):
                    if r.status >= 500:
                        http_5xx.append(f"[{lbl}] {r.status} {r.url}")
                    elif r.status >= 400:
                        broken_assets.append(f"[{lbl}] {r.status} {r.url}")

                page.on("response", _on_resp)

                t0 = time.time()
                resp = page.goto(url, wait_until="domcontentloaded", timeout=30000)
                load_ms = int((time.time() - t0) * 1000)
                page.wait_for_timeout(wait_ms)
                overflow = bool(page.evaluate("document.documentElement.scrollWidth > window.innerWidth"))
                body_h = page.evaluate("document.body ? document.body.scrollHeight : 0")
                wsod = body_h <= 10
                if label == "Desktop":
                    a11y = page.evaluate("""() => {
                        const imgsNoAlt = Array.from(document.querySelectorAll('img')).filter(i => !i.hasAttribute('alt')).length;
                        const emptyBtns = Array.from(document.querySelectorAll('button')).filter(b => !(b.innerText || b.getAttribute('aria-label') || b.getAttribute('title') || '').trim()).length;
                        const hasLang = Boolean(document.documentElement.getAttribute('lang'));
                        const hasTitle = Boolean((document.title || '').trim());
                        return {imgsNoAlt, emptyBtns, hasLang, hasTitle};
                    }""")
                    if a11y.get("imgsNoAlt"):
                        a11y_issues.append(f"Images missing alt: {a11y['imgsNoAlt']}")
                    if a11y.get("emptyBtns"):
                        a11y_issues.append(f"Buttons missing accessible text/aria-label: {a11y['emptyBtns']}")
                    if not a11y.get("hasLang"):
                        a11y_issues.append("Missing <html lang>")
                    if not a11y.get("hasTitle"):
                        a11y_issues.append("Missing <title>")

                page.screenshot(path=shot_path, full_page=False)
                status = "FAIL" if (wsod or overflow or (resp and resp.status >= 500)) else "PASS"
                if status == "FAIL":
                    any_fail = True
                rows.append([f"{label} ({w}x{h})", status, f"HTTP={resp.status if resp else '?'} | {load_ms}ms | overflow={overflow} | wsod={wsod}", shot_path])
                context.close()
            browser.close()
    except Exception as exc:
        return f"Error during multi-viewport web audit of '{url}': {security_guard.redact_secrets(str(exc))}"

    if page_errors or http_5xx or console_errors or broken_assets or a11y_issues:
        any_fail = True

    if out_docx:
        repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        for sp in (
            os.path.join(repo_root, "skills", "odoo-uat-reporter", "scripts"),
            os.path.expanduser("~/.gemini/config/skills/odoo-uat-reporter/scripts"),
        ):
            if os.path.isdir(sp) and sp not in sys.path:
                sys.path.insert(0, sp)
        from odoo_docx_builder import UATDocxReport

        verdict = "FAIL" if any_fail else "PASS"
        rep = UATDocxReport("Multi-Viewport Web QA Report", f"Target: {url} | Verdict: {verdict}")
        rep.add_heading("1. Viewport, Timing & Overflow Checks")
        rep.add_table(
            ["Viewport", "Status", "Metrics"],
            [[r[0], r[1], r[2]] for r in rows],
            [2.0, 1.0, 4.2],
            status_col=1,
        )
        rep.add_heading("2. Runtime, Asset & Automated A11y Screening (not full WCAG certification)")
        rep.add_table(
            ["Category", "Count", "Details"],
            [
                ["Uncaught Page Errors", str(len(page_errors)), "; ".join(page_errors[:3]) or "None"],
                ["Console Errors", str(len(console_errors)), "; ".join(console_errors[:3]) or "None"],
                ["HTTP 5xx Responses", str(len(http_5xx)), "; ".join(http_5xx[:3]) or "None"],
                ["Broken 4xx Assets", str(len(broken_assets)), "; ".join(broken_assets[:3]) or "None"],
                ["A11y Screening Warnings", str(len(a11y_issues)), "; ".join(a11y_issues) or "None"],
            ],
            [2.0, 0.9, 4.3],
        )
        rep.add_heading("3. Visual Evidence")
        for r in rows:
            rep.add_evidence(r[3], f"[{r[1]}] {r[0]} — {r[2]}")
        rep.save_and_verify(out_docx)

    summary = [f"{r[0]}: {r[1]} ({r[2]})" for r in rows]
    summary.append(f"page_errors={len(page_errors)} console_errors={len(console_errors)} http_5xx={len(http_5xx)} broken_4xx={len(broken_assets)} a11y={len(a11y_issues)}")
    if a11y_issues:
        summary.append("a11y_details: " + "; ".join(a11y_issues))
    summary.append(f"VERDICT: {'FAIL' if any_fail else 'PASS'}")
    if out_docx:
        summary.append(f"DOCX: {out_docx}")
    return "\n".join(summary)


def super_git_audit(target_path: str = ".") -> str:
    """Scan unstaged/staged git diffs and untracked files for secrets, debug leftovers, conflict markers, and unsafe patterns."""
    ok_t, target_or_err = security_guard.validate_dir_or_file(target_path)
    if not ok_t:
        return target_or_err
    root = target_or_err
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
        ("HIGH", "Dangerous Eval/Shell", re.compile(r"^\+.*(?:eval\(|shell\s*=\s*True)")),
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
                snippet = "[REDACTED SECRET]" if title == "Hardcoded Secret" else security_guard.redact_secrets(line[1:].strip()[:120])
                findings.append(f"[{sev}] {title} in {cur_file}: {snippet}")

    # Also scan untracked file contents via bounded reads (skip sensitive key/.env files cleanly)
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
        ok_u, u_text = security_guard.read_bounded_text(full_u)
        if not ok_u:
            continue
        is_code_u = os.path.splitext(rel_u)[1].lower() in code_exts
        active_u = universal_patterns + (code_patterns if is_code_u else [])
        for lno, raw_ln in enumerate(u_text.splitlines(), start=1):
            prefixed = "+" + raw_ln
            for sev, title, pat in active_u:
                if pat.search(prefixed):
                    snippet = "[REDACTED SECRET]" if title == "Hardcoded Secret" else security_guard.redact_secrets(raw_ln.strip()[:120])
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


def super_api_suite(base_url: str, endpoints: Optional[str] = None, allow_mutating: bool = False) -> str:
    """Probe OpenAPI /openapi.json GET routes or comma-separated endpoints with redirect protection and byte limits."""
    ok_base, base_msg = security_guard.validate_url(base_url)
    if not ok_base:
        return base_msg

    allow_mut = allow_mutating or os.environ.get("PIWD005_ALLOW_MUTATING_HTTP") == "1"
    base = base_url.rstrip("/")
    targets: List[tuple] = []
    if endpoints:
        for item in endpoints.split(","):
            item = item.strip()
            if not item:
                continue
            if ":" in item and item.split(":", 1)[0].upper() in ("GET", "HEAD", "OPTIONS", "POST", "PUT", "PATCH", "DELETE"):
                m, p = item.split(":", 1)
                m = m.upper()
                if m not in ("GET", "HEAD", "OPTIONS") and not allow_mut:
                    return f"Safety Block: Mutating HTTP method '{m}' in endpoints is blocked by default. Pass allow_mutating=True or set PIWD005_ALLOW_MUTATING_HTTP=1."
                targets.append((m, p if p.startswith("/") else f"/{p}"))
            else:
                targets.append(("GET", item if item.startswith("/") else f"/{item}"))
    else:
        try:
            _, _, spec_text = security_guard.safe_http_request(
                f"{base}/openapi.json",
                method="GET",
                timeout=5,
                max_bytes=security_guard.MAX_HTTP_BYTES,
            )
            spec = json.loads(spec_text)
            for path_str, methods in spec.get("paths", {}).items():
                if "get" in methods and "{" not in path_str:
                    targets.append(("GET", path_str))
        except Exception:
            targets = [("GET", "/"), ("GET", "/health")]

    results = []
    any_5xx = False
    for method, path_str in targets[:25]:
        url = f"{base}{path_str}"
        t0 = time.time()
        try:
            status, _, _ = security_guard.safe_http_request(
                url=url,
                method=method,
                timeout=10,
                max_bytes=security_guard.MAX_HTTP_BYTES,
                allow_mutating=allow_mut,
            )
            ms = int((time.time() - t0) * 1000)
            results.append(f"[PASS] {method} {path_str} -> HTTP {status} ({ms}ms)")
        except (ValueError, PermissionError) as sec_err:
            any_5xx = True
            results.append(f"[FAIL] {method} {path_str} -> {sec_err}")
        except urllib.error.HTTPError as e:
            ms = int((time.time() - t0) * 1000)
            tag = "FAIL" if e.code >= 500 else "INFO"
            if e.code >= 500:
                any_5xx = True
            results.append(f"[{tag}] {method} {path_str} -> HTTP {e.code} ({ms}ms)")
        except Exception as exc:
            any_5xx = True
            results.append(f"[FAIL] {method} {path_str} -> {security_guard.redact_secrets(str(exc))}")

    return "\n".join(results + [f"VERDICT: {'FAIL' if any_5xx else 'PASS'}"])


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
        ok_db, db_msg = security_guard.validate_read_path(eff_target)
        if not ok_db:
            return db_msg
        import sqlite3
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

    if _block_inline_secret and (target or "").strip() and security_guard.dsn_has_inline_password(eff_target):
        return (
            "Security Block: Do not pass database passwords in MCP tool arguments. "
            f"Set {dsn_env} (or PGPASSWORD) in the environment and omit inline passwords."
        )

    ok_dsn, pg_host, conn_kwargs = security_guard.validate_pg_dsn(eff_target)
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
        return f"PostgreSQL connection error (host={pg_host}): {security_guard.redact_secrets(str(exc))}"
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def super_context(target_path: str = ".") -> str:
    """Zero-guesswork codebase cartographer: git state, stack, key entrypoints, and non-secret env template keys."""
    ok_t, target_or_err = security_guard.validate_dir_or_file(target_path)
    if not ok_t:
        return target_or_err
    root = target_or_err
    disc = json.loads(super_discover(root))
    git_branch = None
    recent_commits: List[str] = []
    if shutil.which("git") and os.path.isdir(os.path.join(root, ".git")):
        git_branch = subprocess.run(["git", "-C", root, "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True, timeout=5).stdout.strip()
        recent_commits = subprocess.run(["git", "-C", root, "log", "-n", "5", "--oneline"], capture_output=True, text=True, timeout=5).stdout.strip().splitlines()

    entrypoints: List[str] = []
    skip_dirs = {".git", "node_modules", "vendor", "__pycache__", ".venv", "venv", "dist", "build", ".next"}
    key_patterns = ("routes", "controllers", "models", "routers", "services", "pages", "app", "src", "tests")
    for cur, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in skip_dirs)
        rel_cur = os.path.relpath(cur, root)
        for fn in sorted(files):
            if fn.endswith((".py", ".php", ".ts", ".tsx", ".kt", ".xml")) and (
                rel_cur == "." or any(k in rel_cur.lower() for k in key_patterns)
            ):
                entrypoints.append(fn if rel_cur == "." else f"{rel_cur}/{fn}")
                if len(entrypoints) >= 60:
                    break
        if len(entrypoints) >= 60:
            break

    env_keys: List[str] = []
    for ef in (".env.example", ".env.sample"):
        ep = os.path.join(root, ef)
        ok_ep, ep_text = security_guard.read_bounded_text(ep)
        if ok_ep:
            for ln in ep_text.splitlines():
                if "=" in ln and not ln.strip().startswith("#"):
                    env_keys.append(ln.split("=", 1)[0].strip())
            break
    if os.path.isfile(os.path.join(root, ".env")) and not env_keys:
        env_keys.append(".env present (not read per security policy)")

    return json.dumps(
        {
            **disc,
            "git_branch": git_branch,
            "recent_commits": recent_commits,
            "env_keys": sorted(set(env_keys))[:40],
            "entrypoints": entrypoints,
        },
        indent=2,
    )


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


def super_test_gen(source_file: str, output_path: Optional[str] = None) -> str:
    """Generate starter unit test skeletons for Python (pytest), PHP (Laravel/PHPUnit), or TypeScript/JS."""
    ok_src, src_msg = security_guard.validate_read_path(source_file)
    if not ok_src:
        return src_msg
    src = src_msg

    ext = os.path.splitext(src)[1].lower()
    base = os.path.splitext(os.path.basename(src))[0]
    with open(src, "r", encoding="utf-8", errors="replace") as f:
        code = f.read()

    if ext == ".py":
        import ast
        tree = ast.parse(code)
        funcs = [n.name for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")]
        out = [f'"""Unit tests for {base}."""', "", "import pytest", "", ""]
        for fn in funcs or ["example"]:
            out.extend([f"def test_{fn}_basic():", f"    # TODO: call {fn}(...) with valid and edge-case inputs", "    assert True", ""])
        dest = output_path or os.path.join(os.path.dirname(src), f"test_{base}.py")
    elif ext == ".php":
        methods = re.findall(r"public\s+function\s+([a-zA-Z0-9_]+)\s*\(", code)
        out = ["<?php", "", "namespace Tests\\Unit;", "", "use Tests\\TestCase;", "", f"class {base}Test extends TestCase", "{"]
        for m in [x for x in methods if not x.startswith("__")] or ["basicBehavior"]:
            out.extend([f"    public function test_{m}(): void", "    {", f"        // TODO: verify {base}::{m}()", "        $this->assertTrue(true);", "    }", ""])
        out.append("}")
        dest = output_path or os.path.join(os.path.dirname(src), f"{base}Test.php")
    elif ext in (".ts", ".tsx", ".js", ".jsx"):
        fns = re.findall(r"export\s+(?:async\s+)?function\s+([a-zA-Z0-9_]+)", code)
        out = ["import { describe, it, expect } from 'vitest';", "", f"describe('{base}', () => {{"]
        for fn in fns or ["behavior"]:
            out.extend([f"  it('handles {fn}', () => {{", "    expect(true).toBe(true);", "  });"])
        out.append("});")
        dest = output_path or os.path.join(os.path.dirname(src), f"{base}.test{ext}")
    else:
        return f"Unsupported file extension for test-gen: {ext}"

    content = "\n".join(out) + "\n"
    if output_path:
        ok_wr, wr_msg = security_guard.atomic_write_text(dest, content, must_not_exist=True)
        if not ok_wr:
            return wr_msg
        return f"✓ Generated starter test suite at: {wr_msg}\n\n{content}"
    return content


def super_audit_report(
    target_path: str = ".",
    out_docx: Optional[str] = None,
    url: Optional[str] = None,
    run_tests: bool = False,
) -> str:
    """Unified Polyglot Engineering Audit & .docx Report (Context + Verify + Ops + Git + Optional Web Screening)."""
    ok_t, target_or_err = security_guard.validate_dir_or_file(target_path)
    if not ok_t:
        return target_or_err
    root = target_or_err
    if out_docx:
        ok_doc, doc_msg = security_guard.validate_write_path(out_docx)
        if not ok_doc:
            return doc_msg
        out_docx = doc_msg

    ctx = json.loads(super_context(root))
    ver_out = super_verify(root, run_tests=run_tests)
    ops_out = super_ops_audit(root)
    git_out = super_git_audit(root)
    shot_dir = tempfile.mkdtemp(prefix="super_audit_", dir=str(security_guard.get_private_tmp_dir())) if url else None
    web_out = super_web_audit(url, shot_dir=shot_dir) if url else None

    ver_status = "FAIL" if "OVERALL VERIFY VERDICT: FAIL" in ver_out else "PASS"
    ops_status = "FAIL" if "VERDICT: FAIL" in ops_out else "PASS"
    git_status = "INFO" if git_out.startswith("Not a git repository") else ("FAIL" if "VERDICT: FAIL" in git_out else "PASS")
    web_status = ("FAIL" if "VERDICT: FAIL" in web_out else "PASS") if web_out else "INFO"

    def _pick_summary(txt: str, idx: int, default: str) -> str:
        lns = txt.splitlines()
        if not lns:
            return default
        return lns[idx] if len(lns) > abs(idx) else lns[-1]

    overall = "FAIL" if "FAIL" in (ver_status, ops_status, git_status, web_status) else "PASS"
    if out_docx:
        dest = out_docx
    else:
        priv_dir = security_guard.get_private_tmp_dir()
        tmp_doc = tempfile.NamedTemporaryFile(prefix=f"{os.path.basename(root)}_Audit_", suffix=".docx", dir=str(priv_dir), delete=False)
        dest = tmp_doc.name
        tmp_doc.close()
        os.chmod(dest, 0o600)

    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for sp in (
        os.path.join(repo_root, "skills", "odoo-uat-reporter", "scripts"),
        os.path.expanduser("~/.gemini/config/skills/odoo-uat-reporter/scripts"),
    ):
        if os.path.isdir(sp) and sp not in sys.path:
            sys.path.insert(0, sp)
    from odoo_docx_builder import UATDocxReport

    rep = UATDocxReport(
        f"Engineering Audit & Readiness Report — {os.path.basename(root)}",
        f"Stacks: {', '.join(ctx['stacks'])} | Branch: {ctx.get('git_branch') or 'N/A'} | Verdict: {overall}",
    )
    rep.add_heading("1. Executive Summary")
    rep.add_table(
        ["Gate", "Status", "Summary"],
        [
            ["Code & SAST Verification", ver_status, _pick_summary(ver_out, -2, ver_status)],
            ["DevOps / Container Hygiene", ops_status, _pick_summary(ops_out, 1, ops_status)],
            ["Git Pre-Review Audit", git_status, _pick_summary(git_out, -2, git_status)],
            ["Live Web Multi-Viewport QA", web_status, _pick_summary(web_out, -1, web_status) if web_out else "No --url supplied (skipped)"],
        ],
        [2.2, 1.0, 4.0],
        status_col=1,
    )
    rep.add_heading("2. Codebase Inventory")
    rep.add_table(
        ["Property", "Detected Value"],
        [
            ["Path", root],
            ["Stacks", ", ".join(ctx["stacks"])],
            ["Configs", ", ".join(ctx["configs"]) or "None"],
            ["Env Keys (names only)", ", ".join(ctx["env_keys"][:15]) or "None"],
            ["Sample Entrypoints", ", ".join(ctx["entrypoints"][:12]) or "None"],
        ],
        [2.2, 5.0],
    )
    if web_out and shot_dir:
        rep.add_heading("3. Multi-Viewport Visual Evidence")
        for lbl, fn in [("Desktop (1440x900)", "super_audit_desktop.png"), ("Tablet (768x1024)", "super_audit_tablet.png"), ("Mobile (390x844)", "super_audit_mobile.png")]:
            shot = os.path.join(shot_dir, fn)
            if os.path.isfile(shot):
                rep.add_evidence(shot, f"{lbl} — {url}")
    summary = rep.save_and_verify(dest)
    return f"AUDIT REPORT GENERATED: {summary['path']} ({summary['bytes']} bytes) | VERDICT: {overall}"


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


def super_slo_probe(url: str, requests_count: int = 10, p95_budget_ms: int = 500) -> str:
    """Measure p50/p95/p99 HTTP latency and error rate against an endpoint."""
    ok_url, url_msg = security_guard.validate_url(url)
    if not ok_url:
        return url_msg

    n = max(1, min(int(requests_count), 100))
    latencies: List[int] = []
    errors = 0

    for _ in range(n):
        t0 = time.time()
        try:
            status, _, _ = security_guard.safe_http_request(url, method="GET", timeout=10, max_bytes=4096)
            ms = int((time.time() - t0) * 1000)
            latencies.append(ms)
            if status >= 500:
                errors += 1
        except Exception:
            latencies.append(int((time.time() - t0) * 1000))
            errors += 1

    latencies.sort()
    p50 = latencies[int(0.50 * (len(latencies) - 1))]
    p95 = latencies[int(0.95 * (len(latencies) - 1))]
    p99 = latencies[int(0.99 * (len(latencies) - 1))]
    err_rate = round((errors / n) * 100.0, 2)
    verdict = "FAIL" if (errors > 0 or p95 > p95_budget_ms) else "PASS"

    return json.dumps(
        {
            "url": url,
            "requests": n,
            "errors": errors,
            "error_rate_pct": err_rate,
            "min_ms": latencies[0],
            "p50_ms": p50,
            "p95_ms": p95,
            "p99_ms": p99,
            "max_ms": latencies[-1],
            "p95_budget_ms": p95_budget_ms,
            "VERDICT": verdict,
        },
        indent=2,
    )


def _find_skills_dir() -> Optional[str]:
    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for cand in (
        os.path.join(repo_root, "skills"),
        os.path.expanduser("~/.gemini/config/skills"),
        os.path.expanduser("~/.agents/skills"),
        os.path.expanduser("~/.claude/skills"),
    ):
        if os.path.isdir(cand):
            return cand
    return None


def super_route(task: str, target_path: str = ".", limit: int = 5) -> str:
    """Route a task + repository stack to the top matching skills and MCP tools."""
    ok_t, target_or_err = security_guard.validate_dir_or_file(target_path)
    root = target_or_err if ok_t else os.path.abspath(".")
    disc = json.loads(super_discover(root))
    stacks = disc.get("stacks", ["Generic"])
    task_low = (task or "").lower()
    task_tokens = {w for w in re.findall(r"[a-z0-9]{2,}", task_low) if w not in {"the", "and", "for", "with", "this", "that", "from", "into"}}
    is_odoo = ("Odoo Addon" in stacks) or any(k in task_tokens for k in ("odoo", "qweb", "owl", "erp", "ir", "stock", "account"))

    stack_tokens = set()
    for st in stacks:
        stack_tokens.update(re.findall(r"[a-z0-9]{2,}", st.lower()))

    skills_dir = _find_skills_dir()
    scored = []
    if skills_dir:
        for entry in sorted(os.listdir(skills_dir)):
            sfile = os.path.join(skills_dir, entry, "SKILL.md")
            if not os.path.isfile(sfile):
                continue
            with open(sfile, "r", encoding="utf-8", errors="ignore") as f:
                head = f.read(1200)
            name_low = entry.lower()
            desc = ""
            m_desc = re.search(r"(?im)^description:\s*(.+)$", head)
            if m_desc:
                desc = m_desc.group(1).strip()
            hay = f"{name_low} {desc.lower()}"
            hay_tokens = set(re.findall(r"[a-z0-9]{2,}", hay))

            if name_low.startswith("odoo-") and not is_odoo:
                continue

            score = 0
            for tok in task_tokens:
                if tok in name_low:
                    score += 5
                elif tok in hay_tokens:
                    score += 2
            for stok in stack_tokens:
                if stok in name_low:
                    score += 4
                elif stok in hay_tokens:
                    score += 1
            if "android" in stack_tokens and "android" in name_low:
                score += 4
            if "laravel" in stack_tokens and "laravel" in name_low:
                score += 5
            if "codeigniter" in stack_tokens and "codeigniter" in name_low:
                score += 5
            if "next" in stack_tokens or "react" in stack_tokens:
                if any(k in name_low for k in ("react", "frontend", "responsive")):
                    score += 4
            if score > 0:
                scored.append((score, entry, desc[:140]))

    scored.sort(key=lambda item: (-item[0], item[1]))
    top_n = max(1, min(int(limit), 10))
    recommended_skills = [
        {"skill": name, "score": sc, "description": desc}
        for sc, name, desc in scored[:top_n]
    ]

    tools = ["super_context", "super_verify"]
    if any(k in task_low for k in ("security", "audit", "vuln", "owasp", "secret", "sast", "injection", "xss", "csrf", "auth")):
        tools.append("super_sec_audit")
    if any(k in task_low for k in ("ui", "web", "css", "layout", "mobile", "browser", "screenshot")):
        tools.extend(["super_web_audit", "super_web_capture"])
    if any(k in task_low for k in ("db", "sql", "postgres", "sqlite", "index", "migration")) and "sql injection" not in task_low:
        tools.append("super_db_check")
    if any(k in task_tokens for k in ("api", "endpoint", "latency", "slo", "health")):
        tools.extend(["super_api_test", "super_slo_probe"])
    if any(k in task_low for k in ("memory", "remember", "preference", "decision")):
        tools.extend(["memory_search", "memory_save"])
    if is_odoo:
        tools.extend(["odoo_pre_upgrade_audit", "odoo_validate_xml", "odoo_pylint"])

    return json.dumps(
        {
            "task": task,
            "path": root,
            "detected_stacks": stacks,
            "recommended_skills": recommended_skills,
            "recommended_tools": list(dict.fromkeys(tools)),
        },
        indent=2,
    )







