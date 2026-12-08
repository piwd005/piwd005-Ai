"""Centralized MCP Security Gateway for filesystem, SSRF, DB, HTTP methods, and secret redaction."""

import glob
import ipaddress
import os
import re
import socket
import tempfile
from pathlib import Path
from urllib.parse import urlparse

MAX_READ_BYTES = 10 * 1024 * 1024  # 10 MB

SENSITIVE_DIR_PARTS = (".ssh", ".aws", ".gnupg", ".kube", ".docker")
SENSITIVE_FILENAMES = {
    ".env", ".netrc", ".pgpass", "id_rsa", "id_ed25519", "id_ecdsa",
    "shadow", "gshadow", "sudoers", "credentials.json",
}
SENSITIVE_EXTS = {".pem", ".key", ".p12", ".pfx", ".jks"}

SECRET_PATTERNS = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"), "[REDACTED_PRIVATE_KEY]"),
    (re.compile(r"\b(AKIA[0-9A-Z]{16})\b"), "[REDACTED_AWS_KEY]"),
    (re.compile(r"\b(sk-[A-Za-z0-9_-]{16,})\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"\b(ghp_[A-Za-z0-9]{20,})\b"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._\-]{12,}"), r"\1[REDACTED_TOKEN]"),
    (re.compile(r"(?i)((?:password|passwd|pwd|secret|api_key|apikey|access_token|refresh_token|authorization|cookie)\s*[:=]\s*['\"]?)([^'\"\s,;}{]+)"), r"\1[REDACTED]"),
    (re.compile(r"(postgres(?:ql)?://[^:\s]+:)([^@\s]+)(@)"), r"\1[REDACTED]\3"),
]


def redact_secrets(text: str) -> str:
    if not text:
        return text
    out = str(text)
    for pat, repl in SECRET_PATTERNS:
        out = pat.sub(repl, out)
    return out


def get_allowed_roots(allow_tmp: bool = True) -> list[Path]:
    home = Path.home()
    candidates = [
        Path.cwd(),
        home / "Documents",
        home / "piwd005-Ai",
    ]
    for p in glob.glob(str(home / "prierp*")):
        candidates.append(Path(p))
    if allow_tmp:
        candidates.append(Path(tempfile.gettempdir()))
        candidates.append(Path("/tmp"))
    env_roots = os.environ.get("PIWD005_ALLOWED_ROOTS", "")
    for r in env_roots.split(":"):
        if r.strip():
            candidates.append(Path(r.strip()))
    resolved = []
    for c in candidates:
        try:
            resolved.append(c.resolve())
        except OSError:
            pass
    return resolved


def _is_under_any(target: Path, roots: list[Path]) -> bool:
    for r in roots:
        if target == r or r in target.parents:
            return True
    return False


def validate_read_path(file_path: str, allow_tmp: bool = True, max_bytes: int = MAX_READ_BYTES) -> tuple[bool, str]:
    try:
        resolved = Path(os.path.expanduser(file_path)).resolve(strict=True)
    except FileNotFoundError:
        return False, f"Error: File '{file_path}' does not exist."
    except OSError as exc:
        return False, f"Error resolving path: {redact_secrets(str(exc))}"

    if not resolved.is_file():
        return False, f"Error: '{file_path}' is not a regular file."

    if os.environ.get("PIWD005_ALLOW_SENSITIVE") != "1":
        parts = set(resolved.parts)
        if parts & set(SENSITIVE_DIR_PARTS) or "/.gemini/config" in str(resolved):
            return False, "Security Block: Access to sensitive credential/config directory is denied."
        fname = resolved.name.lower()
        if fname in SENSITIVE_FILENAMES or (fname.startswith(".env.") and fname not in (".env.example", ".env.sample")):
            return False, f"Security Block: Reading sensitive file '{resolved.name}' is denied."
        if resolved.suffix.lower() in SENSITIVE_EXTS:
            return False, f"Security Block: Reading private key/certificate file '{resolved.name}' is denied."

    roots = get_allowed_roots(allow_tmp=allow_tmp)
    if not _is_under_any(resolved, roots):
        return False, f"Security Block: Path '{resolved}' is outside approved workspace roots."

    size = resolved.stat().st_size
    if size > max_bytes:
        return False, f"Security Block: File size ({size} bytes) exceeds max allowed limit ({max_bytes} bytes)."

    return True, str(resolved)


def validate_write_path(
    file_path: str,
    must_not_exist: bool = False,
    screenshot_only: bool = False,
) -> tuple[bool, str]:
    try:
        resolved = Path(os.path.expanduser(file_path)).resolve()
    except OSError as exc:
        return False, f"Error resolving write path: {redact_secrets(str(exc))}"

    if screenshot_only:
        shot_roots = [
            (Path.home() / ".gemini" / "antigravity" / "screenshots").resolve(),
            Path(tempfile.gettempdir()).resolve(),
            Path("/tmp").resolve(),
        ]
        custom = os.environ.get("PIWD005_SHOT_DIR")
        if custom:
            shot_roots.append(Path(custom).resolve())
        if not _is_under_any(resolved, shot_roots):
            return False, f"Security Block: Screenshot output '{resolved}' must stay inside approved screenshot directory."
    else:
        roots = get_allowed_roots(allow_tmp=True)
        if not _is_under_any(resolved, roots):
            return False, f"Security Block: Write path '{resolved}' is outside approved workspace roots."

    if must_not_exist and resolved.exists():
        return False, f"Safety Block: Destination '{resolved}' already exists. Pass overwrite/explicit path to replace."

    return True, str(resolved)


def _is_local_host(host: str) -> bool:
    return host.lower() in ("localhost", "127.0.0.1", "::1")


def _allowed_hosts(extra_env: str = "PIWD005_ALLOWED_HOSTS") -> set[str]:
    hosts = set()
    for var in ("PIWD005_ALLOWED_HOSTS", "PIWD005_ODOO_HOSTS", "PIWD005_DB_HOSTS", extra_env):
        for h in os.environ.get(var, "").split(","):
            if h.strip():
                hosts.add(h.strip().lower())
    return hosts


def validate_host(host: str, allowlist_env: str = "PIWD005_ALLOWED_HOSTS", default_local: bool = True) -> tuple[bool, str]:
    if not host or any(c in host for c in (" ", "/", "@", "\n", "\r")):
        return False, "Security Block: Invalid hostname."
    hl = host.lower()
    if hl in ("169.254.169.254", "metadata.google.internal", "0.0.0.0"):
        return False, f"Security Block: Host '{host}' is blocked (metadata/unspecified)."
    if default_local and _is_local_host(hl) and os.environ.get("PIWD005_ALLOW_LOCAL", "1") != "0":
        return True, host
    if hl in _allowed_hosts(allowlist_env):
        return True, host
    try:
        infos = socket.getaddrinfo(host, None)
        for info in infos:
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_link_local or ip.is_multicast or ip.is_unspecified:
                return False, f"Security Block: Resolved IP {ip} is link-local/restricted."
            if ip.is_loopback and os.environ.get("PIWD005_ALLOW_LOCAL", "1") == "0":
                return False, "Security Block: Localhost connections disabled (PIWD005_ALLOW_LOCAL=0)."
            if ip.is_private and not ip.is_loopback:
                return False, f"Security Block: Private network IP {ip} requires explicit allowlisting in {allowlist_env}."
    except socket.gaierror:
        return False, f"Security Block: Could not resolve host '{host}'."
    return True, host


def validate_url(url: str, for_credentials: bool = False) -> tuple[bool, str]:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False, f"Security Block: URL scheme '{parsed.scheme}' is not allowed (only http/https)."
    if not parsed.hostname:
        return False, "Security Block: URL missing hostname."

    host = parsed.hostname.lower()
    if for_credentials:
        is_local = _is_local_host(host) and os.environ.get("PIWD005_ALLOW_LOCAL", "1") != "0"
        explicit = host in _allowed_hosts("PIWD005_ODOO_HOSTS")
        if not (is_local or explicit):
            return False, f"Security Block: Refusing to submit credentials to unapproved host '{host}'. Set PIWD005_ODOO_HOSTS to allow."
        if not is_local and parsed.scheme != "https":
            return False, "Security Block: Remote credential submission requires HTTPS."
        return True, url

    ok, msg = validate_host(host, default_local=True)
    if not ok:
        return False, msg
    return True, url
