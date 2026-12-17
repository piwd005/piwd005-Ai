"""Polyglot AST & pattern Static Application Security Testing (SAST) engine."""

import ast
import os
import re
from typing import Dict, List

from piwd005_core import security


_TAINT_ATTR_SOURCES = frozenset({
    "args", "form", "json", "data", "values", "GET", "POST", "query_params",
    "headers", "cookies", "params", "body", "argv",
})
_SANITIZER_FUNCS = frozenset({"int", "float", "bool", "quote", "escape", "urlencode"})


class SecurityVisitor(ast.NodeVisitor):
    """AST + intra-procedural taint visitor to detect security vulnerabilities in Python source code."""

    def __init__(self, filename: str):
        self.filename = filename
        self.findings: List[Dict[str, object]] = []
        self._tainted_stack: List[Dict[str, str]] = [{}]

    @property
    def _tainted(self) -> Dict[str, str]:
        return self._tainted_stack[-1]

    def _expr_taint_reason(self, node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return self._tainted.get(node.id, "")
        if isinstance(node, ast.Subscript):
            return self._expr_taint_reason(node.value)
        if isinstance(node, ast.Attribute):
            if node.attr in _TAINT_ATTR_SOURCES:
                if isinstance(node.value, ast.Name) and node.value.id in ("request", "req", "sys"):
                    return f"{node.value.id}.{node.attr}"
            return self._expr_taint_reason(node.value)
        if isinstance(node, ast.JoinedStr):
            for v in node.values:
                if isinstance(v, ast.FormattedValue):
                    r = self._expr_taint_reason(v.value)
                    if r:
                        return r
            return "f-string interpolation"
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mod)):
            left_r = self._expr_taint_reason(node.left)
            right_r = self._expr_taint_reason(node.right)
            if left_r or right_r:
                return left_r or right_r
            if isinstance(node.left, ast.Constant) and isinstance(node.left.value, str):
                up = node.left.value.upper()
                if any(kw in up for kw in ("SELECT ", "INSERT ", "UPDATE ", "DELETE ")):
                    return "dynamic SQL formatting"
        if isinstance(node, ast.Call):
            fn = node.func.id if isinstance(node.func, ast.Name) else (node.func.attr if isinstance(node.func, ast.Attribute) else "")
            if fn in _SANITIZER_FUNCS:
                return ""
            if fn == "input":
                return "input()"
            if fn == "format":
                for a in list(node.args) + [kw.value for kw in node.keywords]:
                    ar = self._expr_taint_reason(a)
                    if ar:
                        return ar
                if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Constant) and isinstance(node.func.value.value, str):
                    up = node.func.value.value.upper()
                    if any(kw in up for kw in ("SELECT ", "INSERT ", "UPDATE ", "DELETE ")):
                        return "str.format() SQL formatting"
            base_r = self._expr_taint_reason(node.func)
            if base_r:
                return base_r
            for a in node.args:
                ar = self._expr_taint_reason(a)
                if ar:
                    return ar
        return ""

    def visit_FunctionDef(self, node: ast.FunctionDef):
        scope: Dict[str, str] = {}
        for arg in node.args.args + node.args.kwonlyargs:
            if arg.arg.lower() in ("request", "req", "user_input", "payload", "raw_query", "sql_query", "user_cmd"):
                scope[arg.arg] = f"param:{arg.arg}"
        self._tainted_stack.append(scope)
        self.generic_visit(node)
        self._tainted_stack.pop()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        scope: Dict[str, str] = {}
        for arg in node.args.args + node.args.kwonlyargs:
            if arg.arg.lower() in ("request", "req", "user_input", "payload", "raw_query", "sql_query", "user_cmd"):
                scope[arg.arg] = f"param:{arg.arg}"
        self._tainted_stack.append(scope)
        self.generic_visit(node)
        self._tainted_stack.pop()

    def visit_Assign(self, node: ast.Assign):
        reason = self._expr_taint_reason(node.value)
        for tgt in node.targets:
            if isinstance(tgt, ast.Name):
                if reason:
                    self._tainted[tgt.id] = reason
                else:
                    self._tainted.pop(tgt.id, None)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign):
        if isinstance(node.target, ast.Name) and node.value is not None:
            reason = self._expr_taint_reason(node.value)
            if reason:
                self._tainted[node.target.id] = reason
            else:
                self._tainted.pop(node.target.id, None)
        self.generic_visit(node)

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
                "message": f"Use of dangerous dynamic execution function '{func_name}()'. Use safe parsing (e.g. ast.literal_eval or json.loads).",
            })

        # 2. Server-Side Template Injection
        if func_name == "render_template_string" and node.args:
            taint_src = self._expr_taint_reason(node.args[0])
            if taint_src or isinstance(node.args[0], (ast.JoinedStr, ast.BinOp)):
                self.findings.append({
                    "severity": "CRITICAL",
                    "line": node.lineno,
                    "type": "Template Injection (SSTI)",
                    "message": "render_template_string() called with dynamic/tainted template. Use static templates with render_template().",
                })

        # 3. Insecure deserialization
        if func_name in ("loads", "load") and isinstance(getattr(node, "func", None), ast.Attribute):
            val = node.func.value
            if isinstance(val, ast.Name) and val.id == "pickle":
                self.findings.append({
                    "severity": "CRITICAL",
                    "line": node.lineno,
                    "type": "Insecure Deserialization",
                    "message": "pickle.load()/loads() allows Remote Code Execution on untrusted input. Use JSON.",
                })
            elif isinstance(val, ast.Name) and val.id == "yaml" and func_name == "load":
                has_safe = any(kw.arg == "Loader" and "Safe" in ast.dump(kw.value) for kw in node.keywords)
                if not has_safe:
                    self.findings.append({
                        "severity": "HIGH",
                        "line": node.lineno,
                        "type": "Insecure Deserialization",
                        "message": "yaml.load() without SafeLoader allows arbitrary code execution. Use yaml.safe_load().",
                    })
            elif isinstance(val, ast.Name) and val.id == "torch" and func_name == "load":
                has_weights_only = any(
                    kw.arg == "weights_only" and isinstance(kw.value, ast.Constant) and kw.value.value is True
                    for kw in node.keywords
                )
                if not has_weights_only:
                    self.findings.append({
                        "severity": "HIGH",
                        "line": node.lineno,
                        "type": "AI/ML Unsafe Model Load",
                        "message": "torch.load() without weights_only=True uses pickle and can execute arbitrary code. Pass weights_only=True or use safetensors.",
                    })

        # 4. Command injection & TLS bypass & unsafe temp/archive
        if func_name == "system" and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "os":
            self.findings.append({
                "severity": "CRITICAL",
                "line": node.lineno,
                "type": "Command Injection",
                "message": "os.system() uses a shell. Use subprocess.run([...], shell=False) with parameterized arguments.",
            })
        if func_name == "mktemp" and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "tempfile":
            self.findings.append({
                "severity": "HIGH",
                "line": node.lineno,
                "type": "Insecure Temp File",
                "message": "tempfile.mktemp() is vulnerable to TOCTOU race conditions. Use tempfile.NamedTemporaryFile or mkstemp().",
            })
        if func_name in ("md5", "sha1") and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "hashlib":
            used_for_sec_false = any(
                kw.arg == "usedforsecurity" and isinstance(kw.value, ast.Constant) and kw.value.value is False
                for kw in node.keywords
            )
            if not used_for_sec_false:
                self.findings.append({
                    "severity": "MEDIUM",
                    "line": node.lineno,
                    "type": "Weak Hash Algorithm",
                    "message": f"hashlib.{func_name}() is cryptographically weak. Use SHA-256+ or Argon2id/bcrypt for secrets/passwords.",
                })
        for kw in node.keywords:
            if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                self.findings.append({
                    "severity": "CRITICAL",
                    "line": node.lineno,
                    "type": "Command Injection",
                    "message": "subprocess invoked in shell mode. Pass an argument list with shell=False.",
                })
            elif kw.arg == "verify" and isinstance(kw.value, ast.Constant) and kw.value.value is False:
                self.findings.append({
                    "severity": "HIGH",
                    "line": node.lineno,
                    "type": "TLS Verification Disabled",
                    "message": "verify=False disables TLS certificate validation and exposes connections to MITM attacks.",
                })

        # 5. SQL Injection via direct formatting (.format, f-string, %, +) OR tainted variable flow in .execute()/.executemany()
        if func_name in ("execute", "executemany") and node.args:
            arg0 = node.args[0]
            if isinstance(arg0, ast.JoinedStr):
                self.findings.append({
                    "severity": "CRITICAL",
                    "line": node.lineno,
                    "type": "SQL Injection",
                    "message": "SQL query formed using Python f-string in .execute(). Use parameterized queries (e.g. %s or ?).",
                })
            elif isinstance(arg0, ast.BinOp) and isinstance(arg0.op, (ast.Add, ast.Mod)):
                self.findings.append({
                    "severity": "CRITICAL",
                    "line": node.lineno,
                    "type": "SQL Injection",
                    "message": "SQL query formed using string concatenation/formatting (%) in .execute(). Use parameterized queries.",
                })
            elif isinstance(arg0, ast.Call) and isinstance(arg0.func, ast.Attribute) and arg0.func.attr == "format":
                self.findings.append({
                    "severity": "CRITICAL",
                    "line": node.lineno,
                    "type": "SQL Injection",
                    "message": "SQL query formed using .format() in .execute(). Use parameterized queries (e.g. %s or ?).",
                })
            elif isinstance(arg0, ast.Name) and arg0.id in self._tainted:
                src = self._tainted[arg0.id]
                self.findings.append({
                    "severity": "CRITICAL",
                    "line": node.lineno,
                    "type": "Tainted SQL Injection",
                    "message": f"Tainted variable '{arg0.id}' (from {src}) flows into .{func_name}(). Use parameterized SQL bindings.",
                })

        self.generic_visit(node)


_SCAN_EXTS = (
    ".py", ".js", ".ts", ".jsx", ".tsx", ".go", ".rs", ".sql", ".php", ".phtml",
    ".json", ".yaml", ".yml", ".kt", ".kts", ".java", ".dart", ".c", ".cc", ".cpp",
    ".h", ".hpp", ".tf", ".rb", ".cs",
)

_SECRET_PATTERNS = [
    (
        re.compile(
            r"""(?:["'][A-Za-z0-9_.-]*(?:api[_-]?key|access[_-]?key|secret|token|password|passwd|auth[_-]?token|jwt[_-]?secret|client[_-]?secret|private[_-]?key)[A-Za-z0-9_.-]*["']\s*:\s*|(?:^|[\s,({])[A-Za-z0-9_.-]*(?:api[_-]?key|access[_-]?key|secret|token|password|passwd|auth[_-]?token|jwt[_-]?secret|client[_-]?secret|private[_-]?key)[A-Za-z0-9_.-]*\s*[:=]\s*)(['"])(?!changeme|example|placeholder|\*+|\[REDACTED|\$\{)(?:(?!\1)[^\r\n]){8,}\1""",
            re.IGNORECASE,
        ),
        "Exposed Secret / API Key",
    ),
    (re.compile(r"""-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"""), "Hardcoded Private Key"),
    (re.compile(r"""github_pat_[0-9A-Za-z_]{20,}"""), "GitHub Fine-Grained Token"),
    (re.compile(r"""ghp_[A-Za-z0-9]{20,}"""), "GitHub Personal Access Token"),
    (re.compile(r"""glpat-[0-9A-Za-z_-]{16,}"""), "GitLab Personal Access Token"),
    (re.compile(r"""xox[baprs]-[0-9A-Za-z-]{10,}"""), "Slack Token"),
    (re.compile(r"""npm_[0-9A-Za-z]{20,}"""), "npm Access Token"),
    (re.compile(r"""hf_[0-9A-Za-z]{20,}"""), "HuggingFace Token"),
    (re.compile(r"""SG\.[0-9A-Za-z_-]{16,}\.[0-9A-Za-z_-]{16,}"""), "SendGrid API Key"),
    (re.compile(r"""rzp_(?:live|test)_[0-9A-Za-z]{10,}"""), "Razorpay Key"),
    (re.compile(r"""AKIA[0-9A-Z]{16}"""), "AWS Access Key ID"),
]

_PY_DJANGO_PATTERNS = [
    (re.compile(r"""^\s*DEBUG\s*=\s*True\b"""), "HIGH", "Django Debug Enabled", "DEBUG = True detected; configure DEBUG from environment variables (default False)."),
]

_JS_VULN_PATTERNS = [
    (re.compile(r"""dangerouslySetInnerHTML\s*=\s*\{\s*\{\s*__html\s*:"""), "HIGH", "XSS Risk", "Use of dangerouslySetInnerHTML without verified DOMPurify sanitization."),
    (re.compile(r"""\bdocument\.write\s*\("""), "HIGH", "XSS Risk", "Use of document.write() can introduce DOM-based XSS."),
    (re.compile(r"""\binnerHTML\s*=\s*`.*?\$\{.*?\}"""), "HIGH", "DOM XSS", "Dynamic template interpolation into innerHTML. Use textContent or React safe binding."),
    (re.compile(r"""rejectUnauthorized\s*:\s*false\b"""), "HIGH", "TLS Verification Disabled", "rejectUnauthorized: false disables Node.js TLS certificate verification."),
]

_PHP_VULN_PATTERNS = [
    (re.compile(r"""\$this->db->query\s*\(\s*["'].*?\$[a-zA-Z_].*?["']\s*\)"""), "CRITICAL", "CodeIgniter SQL Injection", "Raw string interpolation in $this->db->query(). Use Query Builder or bound parameters."),
    (re.compile(r"""(?:DB::raw|whereRaw|havingRaw|orderByRaw|selectRaw)\s*\(\s*["'].*?\$[a-zA-Z_].*?["']\s*\)"""), "CRITICAL", "Laravel SQL Injection", "Raw variable interpolation in DB::raw()/whereRaw(). Use parameter bindings."),
    (re.compile(r"""\{!!\s*\$[a-zA-Z_].*?\s*!!\}"""), "HIGH", "Blade XSS Vulnerability", "Unescaped output {!! $var !!} in Blade template. Use {{ $var }} or sanitize."),
    (re.compile(r"""\bunserialize\s*\(\s*\$[a-zA-Z_]"""), "CRITICAL", "Insecure PHP Deserialization", "Unsafe unserialize() on dynamic input allows Object Injection / RCE. Use json_decode()."),
    (re.compile(r"""\b(?:eval|shell_exec|passthru)\s*\(\s*\$[a-zA-Z_]"""), "CRITICAL", "PHP Dynamic Code/Shell Execution", "Dynamic variable passed to eval()/shell_exec()/passthru() introduces RCE."),
    (re.compile(r"""\$config\['csrf_protection'\]\s*=\s*(?:FALSE|false|0)\s*;"""), "HIGH", "CodeIgniter CSRF Disabled", "CSRF protection explicitly disabled in config.php."),
]

_ANDROID_VULN_PATTERNS = [
    (re.compile(r"""setJavaScriptEnabled\s*\(\s*true\s*\)"""), "MEDIUM", "Android WebView JS Enabled", "Verify WebView only loads trusted HTTPS origins when JavaScript is enabled."),
    (re.compile(r"""addJavascriptInterface\s*\("""), "HIGH", "Android WebView JS Bridge", "addJavascriptInterface exposes native methods to web content; validate origins carefully."),
    (re.compile(r"""(?:ALLOW_ALL_HOSTNAME_VERIFIER|TrustAllX509TrustManager|checkServerTrusted\s*\([^)]*\)\s*\{\s*\})"""), "CRITICAL", "Android Insecure TLS Validation", "Disabled TLS certificate/hostname verification exposes traffic to MITM attacks."),
    (re.compile(r"""android:usesCleartextTraffic\s*=\s*["']true["']"""), "HIGH", "Android Cleartext Traffic", "usesCleartextTraffic=\"true\" permits unencrypted HTTP; enforce HTTPS."),
    (re.compile(r"""android:debuggable\s*=\s*["']true["']"""), "HIGH", "Android Debuggable Manifest", "Hardcoded android:debuggable=\"true\" must not ship in release builds."),
    (re.compile(r"""MODE_WORLD_(?:READABLE|WRITEABLE)"""), "HIGH", "Android World-Accessible Storage", "Use private app storage or FileProvider instead of world-accessible modes."),
]

_GO_VULN_PATTERNS = [
    (re.compile(r"""exec\.Command\s*\(\s*["'](?:sh|bash)["']\s*,\s*["']-c["']"""), "HIGH", "Go Shell Command Injection", "Avoid exec.Command('sh', '-c', ...); pass executable and args separately."),
    (re.compile(r"""fmt\.Sprintf\s*\(\s*["'](?:SELECT|INSERT|UPDATE|DELETE)\b""", re.IGNORECASE), "CRITICAL", "Go SQL String Formatting", "Avoid fmt.Sprintf for SQL queries; use parameterized db.Query/Exec placeholders."),
]

_C_VULN_PATTERNS = [
    (re.compile(r"""\b(?:gets|strcpy|strcat|sprintf)\s*\("""), "HIGH", "C/C++ Unsafe Buffer Function", "Unbounded buffer function can overflow; use fgets/snprintf/strncpy or std::string."),
    (re.compile(r"""\bsystem\s*\("""), "HIGH", "C/C++ Shell Execution", "system() invokes a shell; prefer execve/posix_spawn with fixed arguments."),
]

_DART_VULN_PATTERNS = [
    (re.compile(r"""http://(?!(?:localhost|127\.0\.0\.1|10\.0\.2\.2)\b)"""), "MEDIUM", "Dart/Flutter Cleartext HTTP", "Non-local cleartext http:// URL detected; prefer https://."),
]

_K8S_VULN_PATTERNS = [
    (re.compile(r"""privileged\s*:\s*true"""), "CRITICAL", "Kubernetes Privileged Container", "Container runs with privileged: true; drop privileges and set securityContext."),
    (re.compile(r"""hostNetwork\s*:\s*true"""), "HIGH", "Kubernetes Host Network", "hostNetwork: true bypasses network namespace isolation."),
    (re.compile(r"""runAsNonRoot\s*:\s*false"""), "HIGH", "Kubernetes Root Container", "Enforce runAsNonRoot: true in pod/container securityContext."),
]

_TERRAFORM_VULN_PATTERNS = [
    (re.compile(r"""0\.0\.0\.0/0"""), "HIGH", "Terraform Open Network Exposure", "CIDR 0.0.0.0/0 detected; restrict ingress ranges to known IPs."),
    (re.compile(r"""publicly_accessible\s*=\s*true"""), "HIGH", "Terraform Public Resource", "publicly_accessible = true exposes database/compute directly to the internet."),
    (re.compile(r"""acl\s*=\s*["']public-read(?:-write)?["']"""), "HIGH", "Terraform Public Storage ACL", "Public S3 ACL detected; enforce private buckets and block public access."),
]


def run_sec_audit(target_path: str) -> str:
    """Polyglot AST & pattern Static Application Security Testing (SAST) auditor."""
    ok_t, target_or_err = security.validate_dir_or_file(target_path)
    if not ok_t:
        return target_or_err
    target_path = target_or_err

    files_to_scan = []
    if os.path.isdir(target_path):
        for root, dirs, files in os.walk(target_path):
            dirs[:] = [d for d in dirs if d not in (".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".gradle", "target")]
            for f in files:
                if f.endswith(_SCAN_EXTS) or f == "AndroidManifest.xml":
                    files_to_scan.append(os.path.join(root, f))
    else:
        files_to_scan.append(target_path)

    findings = []
    scan_errors = []
    files_scanned = 0
    files_skipped = 0

    for file_path in files_to_scan:
        rel_path = os.path.relpath(file_path, target_path) if os.path.isdir(target_path) else os.path.basename(file_path)
        ok_read, content_or_err = security.read_bounded_text(file_path)
        if not ok_read:
            files_skipped += 1
            scan_errors.append(f"{rel_path}: {content_or_err}")
            continue

        files_scanned += 1
        content = content_or_err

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

        is_test_fixture = bool(
            re.search(
                r"(?:^|[/\\])(?:tests?|evals?|fixtures?|mocks?|examples?|specs?)(?:$|[/\\])|(?:^|[/\\])(?:test_[^/\\]+|[^/\\]+_(?:test|fixture|mock|example)\.[^/\\]+)$",
                rel_path,
                re.IGNORECASE,
            )
        )
        is_k8s_yaml = file_path.endswith((".yaml", ".yml")) and ("apiVersion:" in content and "kind:" in content)

        for line_no, line in enumerate(content.splitlines(), start=1):
            for pat, desc in _SECRET_PATTERNS:
                if pat.search(line):
                    sev = "LOW/TEST-FIXTURE" if is_test_fixture else "CRITICAL"
                    findings.append(f"[{sev}] {rel_path}:{line_no} - {desc}: Potential hardcoded secret pattern detected. Verify and move real secrets to environment variables.")
                    break

            if file_path.endswith(".py"):
                for pat, sev, vtype, msg in _PY_DJANGO_PATTERNS:
                    if pat.search(line):
                        findings.append(f"[{sev}] {rel_path}:{line_no} - {vtype}: {msg}")

            if file_path.endswith((".js", ".jsx", ".ts", ".tsx")):
                for pat, sev, vtype, msg in _JS_VULN_PATTERNS:
                    if pat.search(line):
                        findings.append(f"[{sev}] {rel_path}:{line_no} - {vtype}: {msg}")

            if file_path.endswith((".php", ".phtml", ".blade.php")):
                for pat, sev, vtype, msg in _PHP_VULN_PATTERNS:
                    if pat.search(line):
                        findings.append(f"[{sev}] {rel_path}:{line_no} - {vtype}: {msg}")

            if file_path.endswith((".kt", ".kts", ".java")) or os.path.basename(file_path) == "AndroidManifest.xml":
                for pat, sev, vtype, msg in _ANDROID_VULN_PATTERNS:
                    if pat.search(line):
                        findings.append(f"[{sev}] {rel_path}:{line_no} - {vtype}: {msg}")

            if file_path.endswith(".go"):
                for pat, sev, vtype, msg in _GO_VULN_PATTERNS:
                    if pat.search(line):
                        findings.append(f"[{sev}] {rel_path}:{line_no} - {vtype}: {msg}")

            if file_path.endswith((".c", ".cc", ".cpp", ".h", ".hpp")):
                for pat, sev, vtype, msg in _C_VULN_PATTERNS:
                    if pat.search(line):
                        findings.append(f"[{sev}] {rel_path}:{line_no} - {vtype}: {msg}")

            if file_path.endswith(".dart"):
                for pat, sev, vtype, msg in _DART_VULN_PATTERNS:
                    if pat.search(line):
                        findings.append(f"[{sev}] {rel_path}:{line_no} - {vtype}: {msg}")

            if is_k8s_yaml:
                for pat, sev, vtype, msg in _K8S_VULN_PATTERNS:
                    if pat.search(line):
                        findings.append(f"[{sev}] {rel_path}:{line_no} - {vtype}: {msg}")

            if file_path.endswith(".tf"):
                for pat, sev, vtype, msg in _TERRAFORM_VULN_PATTERNS:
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
        has_blocking = any(not f.startswith("[LOW/") for f in findings)
        report.append(f"Findings Detected: {len(findings)}\n")
        report.extend(findings)
        if has_blocking:
            report.append("\n⛔ SECURITY VERDICT: ACTION REQUIRED - Review and fix identified findings before deployment.")
        else:
            report.append("\nℹ SECURITY VERDICT: LOW / TEST-FIXTURE FINDINGS ONLY (No production blockers detected).")
    elif scan_errors:
        report.append(f"\n⚠️ SECURITY VERDICT: INCOMPLETE ({len(scan_errors)} file(s) failed to scan/parse)")
    else:
        report.append("✅ SECURITY VERDICT: NO ISSUES DETECTED BY ENABLED STATIC CHECKS")
        report.append("Note: Static/AST pattern checks do not replace full data-flow SAST or manual security review.")
    report.append("==================================================")
    return "\n".join(report)
