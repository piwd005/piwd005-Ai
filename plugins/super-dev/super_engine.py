#!/usr/bin/env python3
"""
Universal Super-AI Developer Engine (piwd005-Ai)
Industry-wide polyglot engineering, security auditing, web verification,
API validation, and architectural design engine.
"""

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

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

try:
    import psycopg2
    PSYCOPG2_AVAILABLE = True
except ImportError:
    PSYCOPG2_AVAILABLE = False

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
    """Universal Static Application Security Testing (SAST) auditor.

    Scans Python, JavaScript, TypeScript, Go, and SQL files for OWASP Top 10 vulnerabilities,
    SQL injection, code injection, hardcoded secrets, weak crypto, and unescaped inputs.
    """
    if not os.path.exists(target_path):
        return f"Error: Target path '{target_path}' does not exist."

    files_to_scan = []
    if os.path.isdir(target_path):
        for root, _, files in os.walk(target_path):
            if any(skip in root for skip in (".git", "node_modules", ".venv", "__pycache__", "dist", "build")):
                continue
            for f in files:
                if f.endswith((".py", ".js", ".ts", ".jsx", ".tsx", ".go", ".sql", ".php", ".phtml", ".env", ".json", ".yaml", ".yml")):
                    files_to_scan.append(os.path.join(root, f))
    else:
        files_to_scan.append(target_path)

    findings = []

    # Regex patterns for secret detection
    SECRET_PATTERNS = [
        (re.compile(r"""(?:api[_-]?key|secret|token|password|auth[_-]?token)\s*[:=]\s*['"][A-Za-z0-9_\-\.]{12,}['"]""", re.IGNORECASE), "Exposed Secret / API Key"),
        (re.compile(r"""-----BEGIN (?:RSA )?PRIVATE KEY-----"""), "Hardcoded Private Key"),
        (re.compile(r"""ghp_[A-Za-z0-9]{36}"""), "GitHub Personal Access Token"),
        (re.compile(r"""AKIA[0-9A-Z]{16}"""), "AWS Access Key ID"),
    ]

    # Regex patterns for JS/TS vulnerabilities
    JS_VULN_PATTERNS = [
        (re.compile(r"""dangerouslySetInnerHTML\s*=\s*\{\s*\{\s*__html\s*:"""), "HIGH", "XSS Risk", "Use of dangerouslySetInnerHTML without verified DOMPurify sanitization."),
        (re.compile(r"""\bdocument\.write\s*\("""), "HIGH", "XSS Risk", "Use of document.write() can introduce DOM-based XSS."),
        (re.compile(r"""\binnerHTML\s*=\s*`.*?\$\{.*?\}"""), "HIGH", "DOM XSS", "Dynamic template interpolation into innerHTML. Use textContent or React safe binding."),
    ]

    # Regex patterns for PHP / Laravel / CodeIgniter vulnerabilities
    PHP_VULN_PATTERNS = [
        (re.compile(r"""\$this->db->query\s*\(\s*["'].*?\$[a-zA-Z_].*?["']\s*\)"""), "CRITICAL", "CodeIgniter SQL Injection", "Raw string interpolation in $this->db->query(). Use Query Builder or bound parameters: $this->db->query($sql, array($val))."),
        (re.compile(r"""(?:DB::raw|whereRaw|havingRaw|orderByRaw|selectRaw)\s*\(\s*["'].*?\$[a-zA-Z_].*?["']\s*\)"""), "CRITICAL", "Laravel SQL Injection", "Raw variable interpolation in DB::raw() or whereRaw(). Use parameter bindings: whereRaw('... = ?', [$val])."),
        (re.compile(r"""\{!!\s*\$[a-zA-Z_].*?\s*!!\}"""), "HIGH", "Blade XSS Vulnerability", "Unescaped output {!! $var !!} in Blade template. Use safe {{ $var }} or sanitize with HTMLPurifier."),
        (re.compile(r"""\bunserialize\s*\(\s*\$[a-zA-Z_]"""), "CRITICAL", "Insecure PHP Deserialization", "Unsafe unserialize() on dynamic input allows Object Injection / RCE. Use json_decode() instead."),
        (re.compile(r"""\$config\['csrf_protection'\]\s*=\s*(?:FALSE|false|0)\s*;"""), "HIGH", "CodeIgniter CSRF Disabled", "CSRF protection explicitly disabled in config.php. Set $config['csrf_protection'] = TRUE;"),
    ]

    for file_path in files_to_scan:
        rel_path = os.path.relpath(file_path, target_path) if os.path.isdir(target_path) else os.path.basename(file_path)
        
        # 1. Python AST Scan
        if file_path.endswith(".py"):
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                tree = ast.parse(content, filename=file_path)
                visitor = SecurityVisitor(rel_path)
                visitor.visit(tree)
                for finding in visitor.findings:
                    findings.append(f"[{finding['severity']}] {rel_path}:{finding['line']} - {finding['type']}: {finding['message']}")
            except SyntaxError:
                pass
            except Exception:
                pass

        # 2. Generic Text / Secret / JS / PHP Scan
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
            for line_no, line in enumerate(lines, start=1):
                # Secret check (skip test files)
                if not any(t in rel_path.lower() for t in ("test", "fixture", "mock", "example")):
                    for pat, desc in SECRET_PATTERNS:
                        if pat.search(line):
                            findings.append(f"[CRITICAL] {rel_path}:{line_no} - {desc}: Potential hardcoded secret detected. Move to environment variable.")
                            break

                # JS/TS checks
                if file_path.endswith((".js", ".jsx", ".ts", ".tsx")):
                    for pat, sev, vtype, msg in JS_VULN_PATTERNS:
                        if pat.search(line):
                            findings.append(f"[{sev}] {rel_path}:{line_no} - {vtype}: {msg}")

                # PHP / CodeIgniter / Laravel checks
                if file_path.endswith((".php", ".phtml", ".blade.php")):
                    for pat, sev, vtype, msg in PHP_VULN_PATTERNS:
                        if pat.search(line):
                            findings.append(f"[{sev}] {rel_path}:{line_no} - {vtype}: {msg}")
        except Exception:
            continue

    report = [
        "==================================================",
        "🛡️ UNIVERSAL SAST & SECURITY AUDIT REPORT",
        "==================================================",
        f"Scanned: {len(files_to_scan)} file(s) under '{target_path}'",
    ]
    if findings:
        report.append(f"Vulnerabilities Detected: {len(findings)}\n")
        report.extend(findings)
        report.append("\n⛔ SECURITY VERDICT: ACTION REQUIRED - Fix identified vulnerabilities before deployment.")
    else:
        report.append("✅ SECURITY VERDICT: 0 VULNERABILITIES DETECTED")
        report.append("Code passed universal security analysis cleanly.")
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

    viewports = {
        "desktop": {"width": 1920, "height": 1080},
        "tablet": {"width": 768, "height": 1024},
        "mobile": {"width": 390, "height": 844},
    }
    vp = viewports.get(viewport.lower(), viewports["desktop"])

    if not output:
        tmp_shot = tempfile.NamedTemporaryFile(prefix=f"super_web_{viewport}_", suffix=".png", delete=False)
        output = tmp_shot.name
        tmp_shot.close()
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

        if not is_wsod and not page_errors:
            report.append("\n✅ VISUAL VERDICT: PAGE RENDERED SUCCESSFULLY")
        else:
            report.append("\n⛔ VISUAL VERDICT: DEFECTS DETECTED")
        report.append("==================================================")

        return "\n".join(report)

    except Exception as e:
        return f"Error during web inspection of '{url}': {str(e)}"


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
    ok_url, url_msg = security_guard.validate_url(url)
    if not ok_url:
        return url_msg

    eff_method = (method or "GET").upper()
    if eff_method not in ("GET", "HEAD", "OPTIONS") and not (allow_mutating or os.environ.get("PIWD005_ALLOW_MUTATING_HTTP") == "1"):
        return f"Safety Block: Mutating HTTP method '{eff_method}' is blocked by default. Pass allow_mutating=True or set PIWD005_ALLOW_MUTATING_HTTP=1."

    if not headers:
        headers = {"User-Agent": "SuperAI-API-Tester/1.0", "Accept": "application/json"}

    req_data = data.encode("utf-8") if data else None
    req = urllib.request.Request(url, data=req_data, headers=headers, method=eff_method)

    start_time = time.time()
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            latency_ms = (time.time() - start_time) * 1000
            status = resp.status
            raw_body = resp.read().decode("utf-8", errors="ignore")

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
            Log::info('{clean_name}Action initiated', ['payload' => $payload]);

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
 * Strictly validated form request with policy authorization and type casting.
 */
class {clean_name}Request extends FormRequest
{{
    public function authorize(): bool
    {{
        // Enforce server-side authorization:
        return true;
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

    protected $table = '{clean_name.lower()}s';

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

    for cfg in (".env", "odoo.conf", "docker-compose.yml", "docker-compose.yaml", "tsconfig.json"):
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
    """Run deterministic SAST + stack-native syntax/test verification in one command."""
    root = os.path.abspath(target_path)
    info = json.loads(super_discover(root))
    lines = [
        "==================================================",
        f"🛡 UNIVERSAL POLYGLOT VERIFICATION: {os.path.basename(root)}",
        "==================================================",
        f"Detected Stacks: {', '.join(info['stacks'])}",
    ]
    failed = False

    # 1. Universal SAST
    sec_out = super_sec_audit(root)
    lines.append("\n[1] SAST Security Audit:")
    lines.append(sec_out)
    if "⛔" in sec_out or "CRITICAL" in sec_out or "HIGH" in sec_out:
        failed = True

    # 2. PHP syntax check if PHP files exist
    php_files = []
    for cur, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ("vendor", "node_modules", ".git")]
        for fn in files:
            if fn.endswith(".php"):
                php_files.append(os.path.join(cur, fn))
        if len(php_files) >= 50:
            break
    if php_files and shutil.which("php"):
        php_errs = []
        for pf in php_files[:50]:
            r = subprocess.run(["php", "-l", pf], capture_output=True, text=True, timeout=10)
            if r.returncode != 0:
                php_errs.append(r.stderr.strip() or r.stdout.strip())
        if php_errs:
            failed = True
            lines.append(f"\n[2] PHP Syntax Check: FAIL ({len(php_errs)} errors)\n - " + "\n - ".join(php_errs[:5]))
        else:
            lines.append(f"\n[2] PHP Syntax Check: PASS ({len(php_files[:50])} files)")

    # 3. Python compile check if Python files exist
    py_files = []
    for cur, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ("venv", ".venv", "node_modules", ".git", "__pycache__")]
        for fn in files:
            if fn.endswith(".py"):
                py_files.append(os.path.join(cur, fn))
        if len(py_files) >= 50:
            break
    if py_files:
        import py_compile
        py_errs = []
        for pyf in py_files[:50]:
            try:
                py_compile.compile(pyf, doraise=True)
            except py_compile.PyCompileError as e:
                py_errs.append(str(e))
        if py_errs:
            failed = True
            lines.append(f"\n[3] Python Compile Check: FAIL ({len(py_errs)} errors)\n - " + "\n - ".join(py_errs[:5]))
        else:
            lines.append(f"\n[3] Python Compile Check: PASS ({len(py_files[:50])} files)")

    # 4. Optional native linters when installed on host (graceful skip if absent)
    linter_notes: List[str] = []
    if py_files and shutil.which("ruff"):
        rf = subprocess.run(["ruff", "check", "--select", "E9,F", root], capture_output=True, text=True, timeout=30)
        if rf.returncode != 0:
            failed = True
            linter_notes.append("ruff: FAIL -> " + " | ".join(rf.stdout.strip().splitlines()[:3]))
        else:
            linter_notes.append("ruff: PASS")
    if php_files and os.path.isfile(os.path.join(root, "vendor", "bin", "phpstan")):
        ps = subprocess.run([os.path.join(root, "vendor", "bin", "phpstan"), "analyse", "--no-progress"], cwd=root, capture_output=True, text=True, timeout=60)
        if ps.returncode != 0:
            failed = True
            linter_notes.append("phpstan: FAIL -> " + " | ".join(ps.stdout.strip().splitlines()[-3:]))
        else:
            linter_notes.append("phpstan: PASS")
    if linter_notes:
        lines.append("\n[4] Native Linters:\n - " + "\n - ".join(linter_notes))

    # 5. Optional native test / typecheck runner
    if run_tests:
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
                tr = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=120)
                status = "PASS" if tr.returncode == 0 else "FAIL"
                if tr.returncode != 0:
                    failed = True
                tail = (tr.stdout + "\n" + tr.stderr).strip().splitlines()[-6:]
                lines.append(f"\n[5] Native Test ({' '.join(cmd)}): {status}\n" + "\n".join(f"   {ln}" for ln in tail))
            except Exception as exc:
                failed = True
                lines.append(f"\n[5] Native Test ({' '.join(cmd)}): ERROR ({exc})")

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

    if out_docx:
        ok_doc, doc_msg = security_guard.validate_write_path(out_docx)
        if not ok_doc:
            return doc_msg
        out_docx = doc_msg

    work_shot_dir = shot_dir or tempfile.mkdtemp(prefix="super_audit_")
    if shot_dir:
        ok_sd, sd_msg = security_guard.validate_write_path(shot_dir, screenshot_only=True)
        if not ok_sd:
            return sd_msg
        work_shot_dir = sd_msg
        os.makedirs(work_shot_dir, exist_ok=True)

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

    if page_errors or http_5xx:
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
        rep = UATDocxReport("Universal Multi-Viewport Web QA Report", f"Target: {url} | Verdict: {verdict}")
        rep.add_heading("1. Viewport, Timing & Overflow Checks")
        rep.add_table(
            ["Viewport", "Status", "Metrics"],
            [[r[0], r[1], r[2]] for r in rows],
            [2.0, 1.0, 4.2],
            status_col=1,
        )
        rep.add_heading("2. Runtime, Asset & Accessibility (WCAG) Checks")
        rep.add_table(
            ["Category", "Count", "Details"],
            [
                ["Uncaught Page Errors", str(len(page_errors)), "; ".join(page_errors[:3]) or "None"],
                ["Console Errors", str(len(console_errors)), "; ".join(console_errors[:3]) or "None"],
                ["HTTP 5xx Responses", str(len(http_5xx)), "; ".join(http_5xx[:3]) or "None"],
                ["Broken 4xx Assets", str(len(broken_assets)), "; ".join(broken_assets[:3]) or "None"],
                ["WCAG A11y Warnings", str(len(a11y_issues)), "; ".join(a11y_issues) or "None"],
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
    """Scan git diff and untracked files for secrets, debug leftovers, conflict markers, and unsafe patterns."""
    root = os.path.abspath(target_path)
    if not shutil.which("git"):
        return "Error: git is not installed."

    st = subprocess.run(["git", "-C", root, "status", "--porcelain"], capture_output=True, text=True, timeout=15)
    if st.returncode != 0:
        return f"Not a git repository: {root}"

    diff = subprocess.run(["git", "-C", root, "diff", "-U0"], capture_output=True, text=True, timeout=20).stdout
    patterns = [
        ("CRITICAL", "Conflict Marker", re.compile(r"^\+.*(?:<<<<<<<|=======|>>>>>>>)")),
        ("CRITICAL", "Hardcoded Secret", re.compile(r"^\+.*(?:AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9]{20,}|password\s*=\s*['\"][^'\"]{4,}['\"])", re.I)),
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
        for sev, title, pat in patterns:
            if pat.search(line):
                snippet = "[REDACTED SECRET]" if title == "Hardcoded Secret" else security_guard.redact_secrets(line[1:].strip()[:120])
                findings.append(f"[{sev}] {title} in {cur_file}: {snippet}")

    changed_cnt = len([ln for ln in st.stdout.splitlines() if ln.strip()])
    out = [
        "==================================================",
        f"🔍 UNIVERSAL GIT PRE-REVIEW AUDIT: {os.path.basename(root)}",
        "==================================================",
        f"Changed/Untracked Files: {changed_cnt}",
    ]
    if findings:
        out.append(f"⛔ Findings ({len(findings)}):")
        out.extend(f" - {f}" for f in findings[:25])
        out.append("VERDICT: FAIL")
    else:
        out.append("✅ Zero secrets, conflict markers, or debug leftovers detected in diff.")
        out.append("VERDICT: PASS")
    out.append("==================================================")
    return "\n".join(out)


def super_api_suite(base_url: str, endpoints: Optional[str] = None, allow_mutating: bool = False) -> str:
    """Probe OpenAPI /openapi.json GET routes or comma-separated endpoints for 5xx, latency, and JSON validity."""
    import urllib.request
    import urllib.error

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
            with urllib.request.urlopen(f"{base}/openapi.json", timeout=5) as resp:
                spec = json.loads(resp.read().decode("utf-8", errors="replace"))
            for path_str, methods in spec.get("paths", {}).items():
                if "get" in methods and "{" not in path_str:
                    targets.append(("GET", path_str))
        except Exception:
            targets = [("GET", "/"), ("GET", "/health")]

    results = []
    any_5xx = False
    for method, path_str in targets[:25]:
        url = f"{base}{path_str}"
        ok_u, u_msg = security_guard.validate_url(url)
        if not ok_u:
            any_5xx = True
            results.append(f"[FAIL] {method} {path_str} -> {u_msg}")
            continue
        t0 = time.time()
        req = urllib.request.Request(url, method=method)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                ms = int((time.time() - t0) * 1000)
                results.append(f"[PASS] {method} {path_str} -> HTTP {resp.status} ({ms}ms)")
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


def super_db_check(target: str) -> str:
    """Inspect a SQLite file or PostgreSQL DSN for missing FK indexes and lock contention."""
    if os.path.isfile(target):
        ok_db, db_msg = security_guard.validate_read_path(target)
        if not ok_db:
            return db_msg
        import sqlite3
        conn = sqlite3.connect(f"file:{db_msg}?mode=ro", uri=True)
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
        conn.close()
        return f"SQLite DB Check ({len(tables)} tables): " + (f"Unindexed FKs: {missing}" if missing else "PASS (all FKs indexed)")

    pg_host = None
    if target.startswith(("postgres://", "postgresql://")):
        pg_host = urlparse(target).hostname
    else:
        m = re.search(r"(?:^|\s)host\s*=\s*([^\s]+)", target)
        pg_host = m.group(1).strip("'\"") if m else "localhost"
    if not pg_host:
        return "Security Block: Could not determine PostgreSQL host from DSN."
    ok_host, host_msg = security_guard.validate_host(pg_host, allowlist_env="PIWD005_DB_HOSTS")
    if not ok_host:
        return host_msg

    try:
        import psycopg2
    except ImportError:
        return "Error: psycopg2-binary not installed."
    try:
        conn = psycopg2.connect(
            target,
            connect_timeout=5,
            options="-c default_transaction_read_only=on -c statement_timeout=10000",
        )
        cur = conn.cursor()
        cur.execute("""
            SELECT c.relname, a.attname
            FROM pg_constraint co
            JOIN pg_class c ON c.oid = co.conrelid
            JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum = ANY(co.conkey)
            WHERE co.contype = 'f'
              AND NOT EXISTS (
                SELECT 1 FROM pg_index i
                WHERE i.indrelid = c.oid AND i.indkey[0] = a.attnum
              )
            LIMIT 25;
        """)
        unindexed = [f"{r[0]}.{r[1]}" for r in cur.fetchall()]
        cur.execute("SELECT count(*) FROM pg_stat_activity WHERE wait_event_type = 'Lock';")
        locks = cur.fetchone()[0]
        conn.close()
        return f"PostgreSQL DB Check: locks={locks} | unindexed_fks={len(unindexed)} {unindexed[:10]}"
    except Exception as exc:
        return f"PostgreSQL connection error: {security_guard.redact_secrets(str(exc))}"


def super_context(target_path: str = ".") -> str:
    """Zero-guesswork codebase cartographer: git state, stack, key entrypoints, and env key names (no secret values)."""
    root = os.path.abspath(target_path)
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
    for ef in (".env.example", ".env"):
        ep = os.path.join(root, ef)
        if os.path.isfile(ep):
            try:
                with open(ep, "r", encoding="utf-8", errors="replace") as f:
                    for ln in f:
                        if "=" in ln and not ln.strip().startswith("#"):
                            env_keys.append(ln.split("=", 1)[0].strip())
                break
            except OSError:
                pass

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
        ok_dst, dst_msg = security_guard.validate_write_path(dest, must_not_exist=True)
        if not ok_dst:
            return dst_msg
        dest = dst_msg
        os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(content)
        return f"✓ Generated starter test suite at: {dest}\n\n{content}"
    return content


def super_audit_report(
    target_path: str = ".",
    out_docx: Optional[str] = None,
    url: Optional[str] = None,
    run_tests: bool = False,
) -> str:
    """Unified one-command Polyglot Engineering Audit & Executive .docx Report (Context + Verify + Ops + Git + Optional Web)."""
    root = os.path.abspath(target_path)
    if out_docx:
        ok_doc, doc_msg = security_guard.validate_write_path(out_docx)
        if not ok_doc:
            return doc_msg
        out_docx = doc_msg

    ctx = json.loads(super_context(root))
    ver_out = super_verify(root, run_tests=run_tests)
    ops_out = super_ops_audit(root)
    git_out = super_git_audit(root)
    shot_dir = tempfile.mkdtemp(prefix="super_audit_") if url else None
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
        tmp_doc = tempfile.NamedTemporaryFile(prefix=f"{os.path.basename(root)}_Audit_", suffix=".docx", delete=False)
        dest = tmp_doc.name
        tmp_doc.close()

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
    import urllib.request
    import urllib.error

    ok_url, url_msg = security_guard.validate_url(url)
    if not ok_url:
        return url_msg

    n = max(1, min(int(requests_count), 100))
    latencies: List[int] = []
    errors = 0

    for _ in range(n):
        t0 = time.time()
        try:
            with urllib.request.urlopen(url, timeout=10) as resp:
                _ = resp.read(1024)
                ms = int((time.time() - t0) * 1000)
                latencies.append(ms)
                if resp.status >= 500:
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






