"""Centralized MCP Security Gateway for filesystem, SSRF/redirect, DNS, DB, HTTP methods, and secret redaction."""

import contextvars
import ipaddress
import os
import re
import socket
import shlex
import subprocess
import tempfile
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import parse_qs, unquote, urlparse

MAX_READ_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_HTTP_BYTES = 512 * 1024        # 512 KB cap for HTTP response previews/specs
MAX_URL_LEN = 2048
MAX_REDIRECTS = 5

SENSITIVE_DIR_PARTS = (".ssh", ".aws", ".gnupg", ".kube", ".docker", ".git")
SENSITIVE_FILENAMES = {
    ".env", ".netrc", ".pgpass", ".git-credentials", ".npmrc", ".pypirc",
    ".odoorc", ".openerp_serverrc", "odoo.conf", "pg_hba.conf", "pgpass.conf",
    "secrets.conf", "credentials.conf",
    "secrets.yaml", "secrets.yml", "secrets.json",
    "terraform.tfstate", "terraform.tfstate.backup",
    "token.json", "service-account.json", "kubeconfig",
    "id_rsa", "id_ed25519", "id_ecdsa", "id_dsa",
    "shadow", "gshadow", "sudoers", "credentials.json",
}
SENSITIVE_EXTS = {".pem", ".key", ".p12", ".pfx", ".jks", ".ovpn", ".tfstate"}

SECRET_PATTERNS = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"), "[REDACTED_PRIVATE_KEY]"),
    (re.compile(r"\b(AKIA[0-9A-Z]{16})\b"), "[REDACTED_AWS_KEY]"),
    (re.compile(r"\b(AIza[0-9A-Za-z_-]{35})\b"), "[REDACTED_GOOGLE_KEY]"),
    (re.compile(r"\b((?:sk|rk)_(?:live|test)_[0-9A-Za-z]{16,})\b"), "[REDACTED_STRIPE_KEY]"),
    (re.compile(r"\b(rzp_(?:live|test)_[0-9A-Za-z]{10,})\b"), "[REDACTED_RAZORPAY_KEY]"),
    (re.compile(r"\b(github_pat_[0-9A-Za-z_]{20,})\b"), "[REDACTED_GITHUB_PAT]"),
    (re.compile(r"\b(ghp_[A-Za-z0-9]{20,})\b"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"\b(glpat-[0-9A-Za-z_-]{16,})\b"), "[REDACTED_GITLAB_TOKEN]"),
    (re.compile(r"\b(xox[baprs]-[0-9A-Za-z-]{10,})\b"), "[REDACTED_SLACK_TOKEN]"),
    (re.compile(r"\b(npm_[0-9A-Za-z]{20,})\b"), "[REDACTED_NPM_TOKEN]"),
    (re.compile(r"\b(hf_[0-9A-Za-z]{20,})\b"), "[REDACTED_HF_TOKEN]"),
    (re.compile(r"\b(SG\.[0-9A-Za-z_-]{16,}\.[0-9A-Za-z_-]{16,})\b"), "[REDACTED_SENDGRID_KEY]"),
    (re.compile(r"\b(\d{6,12}:AA[0-9A-Za-z_-]{25,})\b"), "[REDACTED_TELEGRAM_TOKEN]"),
    (re.compile(r"\b(sk-[A-Za-z0-9_-]{16,})\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"), "[REDACTED_JWT]"),
    (re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._\-]{12,}"), r"\1[REDACTED_TOKEN]"),
    (
        re.compile(
            r"""(?i)((?:["']?[A-Za-z0-9_.-]*(?:password|passwd|pwd|secret|api_?key|access_?key|access_?token|refresh_?token|auth_?token|client_?secret|private_?key|authorization|cookie)["']?)\s*[:=]\s*)(?:"[^"\r\n]+"|'[^'\r\n]+'|[^'"\s,;}{]+)"""
        ),
        r"\1[REDACTED]",
    ),
    (re.compile(r"((?:postgres(?:ql)?|mysql|mariadb|redis|rediss|mongodb(?:\+srv)?|amqps?)://[^:\s/]+:)([^@\s]+)(@)"), r"\1[REDACTED]\3"),
]

_PRIVATE_TMP_DIR: Optional[Path] = None


def redact_secrets(text: str) -> str:
    """Redact credentials, private keys, tokens, JWTs, and DB URL passwords on a best-effort basis."""
    if not text:
        return text
    out = str(text)
    for pat, repl in SECRET_PATTERNS:
        out = pat.sub(repl, out)
    return out


def get_private_tmp_dir() -> Path:
    """Create or return an isolated 0700 private session temp directory (never shared /tmp)."""
    global _PRIVATE_TMP_DIR
    if _PRIVATE_TMP_DIR is not None and _PRIVATE_TMP_DIR.is_dir():
        return _PRIVATE_TMP_DIR
    base = Path.home() / ".local" / "share" / "piwd005-ai" / "tmp"
    try:
        base.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(base, 0o700)
        session_dir = Path(tempfile.mkdtemp(prefix="session_", dir=str(base)))
    except OSError:
        session_dir = Path(tempfile.mkdtemp(prefix="piwd005_session_"))
    os.chmod(session_dir, 0o700)
    _PRIVATE_TMP_DIR = session_dir.resolve()
    return _PRIVATE_TMP_DIR


def _is_overly_broad_root(candidate: Path) -> bool:
    """Reject overly broad root paths such as /, /tmp, /etc, /usr, $HOME, or ~/Downloads."""
    try:
        resolved = candidate.resolve()
    except OSError:
        return True
    home_resolved = Path.home().resolve()
    raw_broad = [
        Path("/"),
        Path("/etc"),
        Path("/usr"),
        Path("/var"),
        Path("/bin"),
        Path("/sbin"),
        Path("/lib"),
        Path("/boot"),
        Path("/root"),
        Path("/tmp"),
        Path("/var/tmp"),
        Path("/private/tmp"),
        Path("/private/var/tmp"),
        Path(tempfile.gettempdir()),
        home_resolved,
        home_resolved / "Downloads",
    ]
    broad = set()
    for bp in raw_broad:
        broad.add(bp)
        try:
            broad.add(bp.resolve())
        except OSError:
            pass
    return resolved in broad


_MCP_CLIENT_ROOTS: List[Path] = []


def set_mcp_roots(roots: List[str]) -> None:
    """Register MCP client-declared workspace roots (filtered against broad system roots)."""
    global _MCP_CLIENT_ROOTS
    cleaned: List[Path] = []
    for raw in roots or []:
        if not isinstance(raw, str) or not raw.strip():
            continue
        p_str = raw.strip()
        if p_str.startswith("file://"):
            p_str = unquote(urlparse(p_str).path)
        cand = Path(os.path.expanduser(p_str))
        if not _is_overly_broad_root(cand):
            try:
                rc = cand.resolve()
                if not _is_overly_broad_root(rc) and rc not in cleaned:
                    cleaned.append(rc)
            except OSError:
                pass
    _MCP_CLIENT_ROOTS = cleaned


def get_allowed_roots() -> list[Path]:
    """Return canonical authorized workspace roots (never broad /tmp, $HOME, or ~/Downloads)."""
    home = Path.home()
    candidates: List[Path] = [
        *_MCP_CLIENT_ROOTS,
        Path.cwd(),
        home / "Documents",
        home / "Projects",
        home / "workspace",
        home / "piwd005-Ai",
    ]
    for env_name in ("PIWD005_MCP_ROOTS", "PIWD005_ALLOWED_ROOTS"):
        env_roots = os.environ.get(env_name, "")
        for r in env_roots.split(":"):
            if r.strip():
                cand = Path(os.path.expanduser(r.strip()))
                if not _is_overly_broad_root(cand):
                    candidates.append(cand)
    resolved = []
    for c in candidates:
        try:
            rc = c.resolve()
            if not _is_overly_broad_root(rc) and rc not in resolved:
                resolved.append(rc)
        except OSError:
            pass
    return resolved


def _is_under_any(target: Path, roots: list[Path]) -> bool:
    for r in roots:
        if target == r or r in target.parents:
            return True
    return False


def _check_sensitive_path(resolved: Path) -> Optional[str]:
    parts = set(resolved.parts)
    if parts & set(SENSITIVE_DIR_PARTS) or "/.gemini/config" in str(resolved):
        return "Security Block: Access to sensitive credential/config/git directory is denied."
    fname = resolved.name.lower()
    if (
        fname in SENSITIVE_FILENAMES
        or fname.endswith("_history")
        or ((fname.startswith(".env.") or fname.endswith(".env")) and fname not in (".env.example", ".env.sample"))
        or (fname.endswith(".conf") and any(tok in fname for tok in ("secret", "credential", "password", "odoo")))
    ):
        return f"Security Block: Reading sensitive file '{resolved.name}' is denied."
    if resolved.suffix.lower() in SENSITIVE_EXTS:
        return f"Security Block: Reading private key/certificate/config file '{resolved.name}' is denied."
    return None


def validate_read_path(file_path: str, max_bytes: int = MAX_READ_BYTES) -> Tuple[bool, str]:
    """Authorize reading an existing regular file within approved roots without sensitive files."""
    if not file_path or len(file_path) > 4096:
        return False, "Security Block: Invalid file path."
    try:
        resolved = Path(os.path.expanduser(file_path)).resolve(strict=True)
    except FileNotFoundError:
        return False, f"Error: File '{file_path}' does not exist."
    except OSError as exc:
        return False, f"Error resolving path: {redact_secrets(str(exc))}"

    if not resolved.is_file():
        return False, f"Error: '{file_path}' is not a regular file."

    sens_err = _check_sensitive_path(resolved)
    if sens_err:
        return False, sens_err

    roots = get_allowed_roots()
    if _PRIVATE_TMP_DIR is not None:
        roots.append(_PRIVATE_TMP_DIR)
    if not _is_under_any(resolved, roots):
        return False, f"Security Block: Path '{resolved}' is outside approved workspace roots."

    size = resolved.stat().st_size
    if size > max_bytes:
        return False, f"Security Block: File size ({size} bytes) exceeds max allowed limit ({max_bytes} bytes)."

    return True, str(resolved)


def validate_dir_or_file(target_path: str) -> Tuple[bool, str]:
    """Authorize inspecting a file or directory within approved workspace roots."""
    if not target_path or len(target_path) > 4096:
        return False, "Security Block: Invalid target path."
    try:
        resolved = Path(os.path.expanduser(target_path)).resolve(strict=True)
    except FileNotFoundError:
        return False, f"Error: Path '{target_path}' does not exist."
    except OSError as exc:
        return False, f"Error resolving path: {redact_secrets(str(exc))}"

    sens_err = _check_sensitive_path(resolved)
    if sens_err:
        return False, sens_err

    roots = get_allowed_roots()
    if _PRIVATE_TMP_DIR is not None:
        roots.append(_PRIVATE_TMP_DIR)
    if not _is_under_any(resolved, roots):
        return False, f"Security Block: Path '{resolved}' is outside approved workspace roots."

    return True, str(resolved)


def read_bounded_text(file_path: str, max_bytes: int = MAX_READ_BYTES) -> Tuple[bool, str]:
    """Open file with O_NOFOLLOW and enforce max_bytes while streaming to prevent TOCTOU OOM."""
    ok, resolved_or_err = validate_read_path(file_path, max_bytes=max_bytes)
    if not ok:
        return False, resolved_or_err
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(resolved_or_err, flags)
    except OSError as exc:
        return False, f"Error opening file safely: {redact_secrets(str(exc))}"
    try:
        st = os.fstat(fd)
        if st.st_size > max_bytes:
            return False, f"Security Block: File size exceeds max allowed limit ({max_bytes} bytes)."
        with os.fdopen(fd, "rb") as f:
            raw = f.read(max_bytes + 1)
        if len(raw) > max_bytes:
            return False, f"Security Block: File stream exceeded max allowed limit ({max_bytes} bytes)."
        return True, raw.decode("utf-8", errors="replace")
    except OSError as exc:
        return False, f"Error reading file safely: {redact_secrets(str(exc))}"


def validate_write_path(
    file_path: str,
    must_not_exist: bool = False,
    screenshot_only: bool = False,
) -> Tuple[bool, str]:
    """Authorize a destination path inside approved roots or private screenshot directory."""
    if not file_path or len(file_path) > 4096:
        return False, "Security Block: Invalid write path."
    try:
        raw_path = Path(os.path.expanduser(file_path))
        if raw_path.is_symlink():
            return False, f"Security Block: Refusing symlink destination '{raw_path}'."
        resolved = raw_path.resolve()
    except OSError as exc:
        return False, f"Error resolving write path: {redact_secrets(str(exc))}"

    sens_err = _check_sensitive_path(resolved)
    if sens_err:
        return False, sens_err

    if screenshot_only:
        shot_roots = [
            (Path.home() / ".gemini" / "antigravity" / "screenshots").resolve(),
            get_private_tmp_dir(),
        ]
        custom = os.environ.get("PIWD005_SHOT_DIR")
        if custom:
            cand = Path(os.path.expanduser(custom))
            if not _is_overly_broad_root(cand):
                shot_roots.append(cand.resolve())
        for root in get_allowed_roots():
            shot_roots.append(root)
        if not _is_under_any(resolved, shot_roots):
            return False, f"Security Block: Screenshot output '{resolved}' must stay inside approved screenshot/workspace directory."
    else:
        roots = get_allowed_roots()
        roots.append(get_private_tmp_dir())
        if not _is_under_any(resolved, roots):
            return False, f"Security Block: Write path '{resolved}' is outside approved workspace roots."

    if must_not_exist and resolved.exists():
        return False, f"Safety Block: Destination '{resolved}' already exists. Pass overwrite=True or choose a new path."

    return True, str(resolved)


def atomic_write_text(
    file_path: str,
    content: str,
    must_not_exist: bool = False,
    mode: int = 0o644,
) -> Tuple[bool, str]:
    """Atomically write text to an authorized path using exclusive creation or temp-file + fsync + replace."""
    ok, dest_or_err = validate_write_path(file_path, must_not_exist=must_not_exist)
    if not ok:
        return False, dest_or_err

    dest = Path(dest_or_err)
    dest.parent.mkdir(parents=True, exist_ok=True)

    if must_not_exist:
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
        try:
            fd = os.open(dest, flags, mode)
        except FileExistsError:
            return False, f"Safety Block: Destination '{dest}' already exists."
        except OSError as exc:
            return False, f"Error creating '{dest}': {redact_secrets(str(exc))}"
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(content)
                f.flush()
                os.fsync(f.fileno())
            return True, str(dest)
        except Exception as exc:
            try:
                dest.unlink(missing_ok=True)
            except OSError:
                pass
            return False, f"Error writing '{dest}': {redact_secrets(str(exc))}"

    tmp_fd, tmp_name = tempfile.mkstemp(prefix=".piwd_tmp_", dir=str(dest.parent))
    try:
        os.chmod(tmp_name, mode)
        with os.fdopen(tmp_fd, "w", encoding="utf-8") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_name, dest)
        return True, str(dest)
    except Exception as exc:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        return False, f"Error atomically writing '{dest}': {redact_secrets(str(exc))}"


def _is_local_host(host: str) -> bool:
    return host.lower() in ("localhost", "127.0.0.1", "::1")


def _allowed_local_ports() -> Optional[set[int]]:
    raw = os.environ.get("PIWD005_LOCAL_PORTS", "").strip()
    if not raw:
        return None
    ports: set[int] = set()
    for part in raw.split(","):
        tok = part.strip()
        if tok.isdigit():
            p = int(tok)
            if 1 <= p <= 65535:
                ports.add(p)
    return ports


def _local_host_allowed(port: Optional[int] = None, allow_local: bool = False) -> bool:
    if allow_local:
        return True
    raw_flag = os.environ.get("PIWD005_ALLOW_LOCAL")
    if raw_flag == "0":
        return False
    allowed_ports = _allowed_local_ports()
    if raw_flag == "1":
        if allowed_ports is None:
            return True
        return port is not None and port in allowed_ports
    # Default: localhost is disabled unless PIWD005_ALLOW_LOCAL=1 or port is in PIWD005_LOCAL_PORTS
    if allowed_ports is not None and port is not None and port in allowed_ports:
        return True
    return False


def _allowed_hosts(extra_env: str = "PIWD005_ALLOWED_HOSTS") -> set[str]:
    hosts = set()
    for var in ("PIWD005_ALLOWED_HOSTS", "PIWD005_ODOO_HOSTS", "PIWD005_DB_HOSTS", extra_env):
        for h in os.environ.get(var, "").split(","):
            if h.strip():
                hosts.add(h.strip().lower())
    return hosts


def _is_prohibited_ip(ip_obj: ipaddress._BaseAddress, allow_local: bool = False, port: Optional[int] = None) -> Optional[str]:
    """Return reason string if IP is link-local, metadata, CGNAT, reserved, private, or mapped."""
    mapped = getattr(ip_obj, "ipv4_mapped", None)
    if mapped is not None:
        return _is_prohibited_ip(mapped, allow_local=allow_local, port=port)
    if ip_obj.is_link_local or ip_obj.is_multicast or ip_obj.is_unspecified or ip_obj.is_reserved:
        return f"Resolved IP {ip_obj} is link-local/restricted."
    if isinstance(ip_obj, ipaddress.IPv4Address) and ip_obj in ipaddress.IPv4Network("100.64.0.0/10"):
        return f"Resolved IP {ip_obj} is in carrier-grade NAT range (100.64.0.0/10)."
    if ip_obj.is_loopback and not _local_host_allowed(port=port, allow_local=allow_local):
        return "Localhost connections disabled by default (set PIWD005_ALLOW_LOCAL=1 or PIWD005_LOCAL_PORTS)."
    if ip_obj.is_private and not ip_obj.is_loopback:
        return f"Private network IP {ip_obj} requires explicit allowlisting."
    return None


_PINNED_DNS_MAP: contextvars.ContextVar[Optional[Dict[str, str]]] = contextvars.ContextVar("piwd005_pinned_dns", default=None)
_ORIG_GETADDRINFO = socket.getaddrinfo


def _pinned_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
    pin_map = _PINNED_DNS_MAP.get()
    if pin_map and isinstance(host, str):
        pinned_ip = pin_map.get(host.lower().rstrip("."))
        if pinned_ip:
            ip_obj = ipaddress.ip_address(pinned_ip)
            fam = socket.AF_INET6 if ip_obj.version == 6 else socket.AF_INET
            if family in (0, fam):
                p_num = int(port) if isinstance(port, (int, str)) and str(port).isdigit() else 0
                socktype = type or socket.SOCK_STREAM
                sockproto = proto or socket.IPPROTO_TCP
                addr = (pinned_ip, p_num, 0, 0) if fam == socket.AF_INET6 else (pinned_ip, p_num)
                return [(fam, socktype, sockproto, "", addr)]
    return _ORIG_GETADDRINFO(host, port, family, type, proto, flags)


if socket.getaddrinfo is not _pinned_getaddrinfo:
    socket.getaddrinfo = _pinned_getaddrinfo


@contextmanager
def _pin_host_resolution(initial_host: str, initial_ip: Optional[str]):
    pin_map: Dict[str, str] = {}
    if initial_host and initial_ip:
        pin_map[initial_host.lower().rstrip(".")] = initial_ip
    token = _PINNED_DNS_MAP.set(pin_map)
    try:
        yield pin_map
    finally:
        _PINNED_DNS_MAP.reset(token)


def _resolve_validated_ip(
    host: str,
    allowlist_env: str = "PIWD005_ALLOWED_HOSTS",
    default_local: bool = False,
    port: Optional[int] = None,
    allow_local: bool = False,
) -> Tuple[bool, str, Optional[str]]:
    """Resolve host once, reject any prohibited IP, and return the pinned IP."""
    if not host or len(host) > 255 or any(c in host for c in (" ", "/", "@", "\n", "\r", "\t")):
        return False, "Security Block: Invalid hostname.", None
    hl = host.lower().rstrip(".").strip("[]")
    if hl in ("169.254.169.254", "metadata.google.internal", "metadata", "0.0.0.0") or hl.endswith(".internal"):
        if hl not in _allowed_hosts(allowlist_env):
            return False, f"Security Block: Host '{host}' is blocked (metadata/internal).", None
    eff_local = allow_local or _local_host_allowed(port=port, allow_local=False)
    if _is_local_host(hl) and (default_local or eff_local) and eff_local:
        return True, host, ("127.0.0.1" if hl in ("localhost", "127.0.0.1") else "::1")
    explicit = hl in _allowed_hosts(allowlist_env)
    try:
        literal_ip = ipaddress.ip_address(hl.split("%", 1)[0])
        if not explicit:
            reason = _is_prohibited_ip(literal_ip, allow_local=eff_local, port=port)
            if reason:
                return False, f"Security Block: {reason} ({allowlist_env}).", None
        return True, host, str(literal_ip)
    except ValueError:
        pass
    try:
        infos = _ORIG_GETADDRINFO(host, None)
        first_ip: Optional[str] = None
        for info in infos:
            ip_str = info[4][0].split("%", 1)[0]
            if first_ip is None:
                first_ip = ip_str
            if not explicit:
                ip = ipaddress.ip_address(ip_str)
                reason = _is_prohibited_ip(ip, allow_local=eff_local, port=port)
                if reason:
                    return False, f"Security Block: {reason} ({allowlist_env}).", None
        if first_ip is None:
            return False, f"Security Block: Could not resolve host '{host}'.", None
        return True, host, first_ip
    except socket.gaierror:
        if explicit:
            return True, host, None
        return False, f"Security Block: Could not resolve host '{host}'.", None


def validate_host(
    host: str,
    allowlist_env: str = "PIWD005_ALLOWED_HOSTS",
    default_local: bool = False,
    port: Optional[int] = None,
    allow_local: bool = False,
) -> Tuple[bool, str]:
    """Validate host against metadata blocklist, private IP checks, and explicit allowlists."""
    ok, msg, _ = _resolve_validated_ip(host, allowlist_env=allowlist_env, default_local=default_local, port=port, allow_local=allow_local)
    return ok, msg


_BLOCKED_PG_DSN_KEYS = frozenset({
    "service", "passfile", "pgpassfile", "sslkey", "sslcert", "sslrootcert", "sslcrl", "options"
})
_ALLOWED_PG_CONN_KEYS = frozenset({
    "dbname", "user", "password", "host", "hostaddr", "port", "sslmode", "application_name"
})


def _parse_pg_dsn_params(target: str) -> Dict[str, str]:
    """Parse PostgreSQL URI or libpq key=value DSN into parameters using libpq when available."""
    raw = (target or "").strip()
    if not raw:
        return {}
    try:
        from psycopg2.extensions import parse_dsn  # type: ignore
        return {str(k).lower(): str(v) for k, v in parse_dsn(raw).items()}
    except Exception:
        pass

    params: Dict[str, str] = {}
    if raw.startswith(("postgres://", "postgresql://")):
        parsed = urlparse(raw)
        if parsed.hostname:
            params["host"] = parsed.hostname
        if parsed.port is not None:
            params["port"] = str(parsed.port)
        if parsed.username is not None:
            params["user"] = unquote(parsed.username)
        if parsed.password is not None:
            params["password"] = unquote(parsed.password)
        db = unquote(parsed.path.lstrip("/"))
        if db:
            params["dbname"] = db
        for k, vals in parse_qs(parsed.query, keep_blank_values=True).items():
            if vals:
                params[k.lower()] = vals[-1]
        return params

    for tok in shlex.split(raw):
        if "=" in tok:
            k, v = tok.split("=", 1)
            params[k.strip().lower()] = v
    return params


def dsn_has_inline_password(target: str) -> bool:
    """Return True if a PostgreSQL URI or libpq DSN carries an inline password."""
    try:
        params = _parse_pg_dsn_params(target)
    except ValueError:
        return "password=" in (target or "").lower()
    return bool(params.get("password"))


def validate_pg_dsn(target: str) -> Tuple[bool, str, Dict[str, object]]:
    """Validate every PostgreSQL DSN host/hostaddr endpoint and return sanitized read-only kwargs."""
    if not target or not isinstance(target, str) or len(target) > 2048:
        return False, "Security Block: Invalid or empty PostgreSQL DSN.", {}
    try:
        params = _parse_pg_dsn_params(target)
    except Exception as exc:
        return False, f"Security Block: Failed to parse PostgreSQL DSN ({redact_secrets(str(exc))}).", {}

    if not params:
        return False, "Security Block: Could not determine PostgreSQL connection parameters from DSN.", {}

    for key in params:
        if key in _BLOCKED_PG_DSN_KEYS:
            return False, f"Security Block: Unsafe PostgreSQL DSN parameter '{key}' is not permitted.", {}

    endpoints: List[str] = []
    for field_name in ("host", "hostaddr"):
        raw_val = params.get(field_name, "")
        if raw_val:
            for item in raw_val.split(","):
                ep = item.strip()
                if ep:
                    endpoints.append(ep)
    if not endpoints:
        endpoints = ["localhost"]

    raw_port = str(params.get("port") or "").strip()
    pg_port = int(raw_port) if raw_port.isdigit() else 5432
    for ep in endpoints:
        ok_ep, ep_msg = validate_host(ep, allowlist_env="PIWD005_DB_HOSTS", default_local=True, port=pg_port)
        if not ok_ep:
            return False, ep_msg, {}

    conn_kwargs: Dict[str, object] = {
        k: v for k, v in params.items() if k in _ALLOWED_PG_CONN_KEYS and v != ""
    }
    conn_kwargs["connect_timeout"] = 5
    conn_kwargs["options"] = "-c default_transaction_read_only=on -c statement_timeout=10000"
    return True, endpoints[0], conn_kwargs


def validate_url(url: str, for_credentials: bool = False, allow_local: bool = False) -> Tuple[bool, str]:
    """Validate URL scheme, length, host, and TLS requirements for credential submission."""
    if not url or len(url) > MAX_URL_LEN:
        return False, f"Security Block: URL missing or exceeds {MAX_URL_LEN} characters."
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False, f"Security Block: URL scheme '{parsed.scheme}' is not allowed (only http/https)."
    if not parsed.hostname:
        return False, "Security Block: URL missing hostname."
    if parsed.username or parsed.password:
        return False, "Security Block: Embedded URL userinfo credentials are not permitted."

    host = parsed.hostname.lower()
    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
    except ValueError:
        return False, "Security Block: Invalid URL port."
    if for_credentials:
        is_local = _is_local_host(host) and _local_host_allowed(port=port, allow_local=allow_local)
        explicit = host in _allowed_hosts("PIWD005_ODOO_HOSTS")
        if not (is_local or explicit):
            return False, f"Security Block: Refusing to submit credentials to unapproved host '{host}'. Set PIWD005_ODOO_HOSTS or PIWD005_ALLOW_LOCAL=1."
        if not is_local and parsed.scheme != "https":
            return False, "Security Block: Remote credential submission requires HTTPS."
        ok_cred_host, msg_cred_host = validate_host(host, allowlist_env="PIWD005_ODOO_HOSTS", default_local=True, port=port, allow_local=allow_local)
        if not ok_cred_host:
            return False, msg_cred_host
        return True, url

    ok, msg = validate_host(host, default_local=True, port=port, allow_local=allow_local)
    if not ok:
        return False, msg
    return True, url


class _ValidatingRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Custom urllib redirect handler that revalidates and pins every redirect destination."""

    def __init__(self, for_credentials: bool = False, pin_map: Optional[Dict[str, str]] = None, allow_local: bool = False):
        self.for_credentials = for_credentials
        self.pin_map = pin_map if pin_map is not None else {}
        self.allow_local = allow_local
        self.hops = 0

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.hops += 1
        if self.hops > MAX_REDIRECTS:
            raise urllib.error.URLError(f"Security Block: Exceeded max redirect limit ({MAX_REDIRECTS}).")
        ok, err_or_url = validate_url(newurl, for_credentials=self.for_credentials, allow_local=self.allow_local)
        if not ok:
            raise urllib.error.URLError(err_or_url)
        rparsed = urlparse(newurl)
        rhost = (rparsed.hostname or "").lower().rstrip(".")
        rport = rparsed.port or (443 if rparsed.scheme == "https" else 80)
        if rhost and rhost not in self.pin_map:
            ok_ip, _, pinned_ip = _resolve_validated_ip(rhost, default_local=True, port=rport, allow_local=self.allow_local)
            if ok_ip and pinned_ip:
                self.pin_map[rhost] = pinned_ip
        new_req = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new_req is not None and urlparse(newurl).netloc != urlparse(req.full_url).netloc:
            for hdr in ("Authorization", "Proxy-Authorization", "Cookie"):
                new_req.headers.pop(hdr, None)
                new_req.unredirected_hdrs.pop(hdr, None)
        return new_req


def safe_http_request(
    url: str,
    method: str = "GET",
    headers: Optional[Dict[str, str]] = None,
    data: Optional[str] = None,
    timeout: int = 15,
    max_bytes: int = MAX_HTTP_BYTES,
    allow_mutating: bool = False,
    allow_local: bool = False,
) -> Tuple[int, Dict[str, str], str]:
    """Perform SSRF-validated, DNS-pinned, proxy-disabled, redirect-checked, byte-bounded HTTP request."""
    ok_url, url_msg = validate_url(url, allow_local=allow_local)
    if not ok_url:
        raise ValueError(url_msg)

    eff_method = (method or "GET").upper()
    if eff_method not in ("GET", "HEAD", "OPTIONS") and not (
        allow_mutating or os.environ.get("PIWD005_ALLOW_MUTATING_HTTP") == "1"
    ):
        raise PermissionError(
            f"Safety Block: Mutating HTTP method '{eff_method}' is blocked by default. "
            "Pass allow_mutating=True or set PIWD005_ALLOW_MUTATING_HTTP=1."
        )

    parsed = urlparse(url)
    parsed_host = (parsed.hostname or "").lower().rstrip(".")
    parsed_port = parsed.port or (443 if parsed.scheme == "https" else 80)
    ok_ip, ip_msg, pinned_ip = _resolve_validated_ip(parsed_host, default_local=True, port=parsed_port, allow_local=allow_local)
    if not ok_ip:
        raise ValueError(ip_msg)

    eff_headers = headers or {"User-Agent": "SuperAI-Verifier/1.0", "Accept": "application/json"}
    req_data = data.encode("utf-8") if data else None
    req = urllib.request.Request(url, data=req_data, headers=eff_headers, method=eff_method)
    with _pin_host_resolution(parsed_host, pinned_ip) as pin_map:
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            _ValidatingRedirectHandler(pin_map=pin_map, allow_local=allow_local),
        )
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read(max_bytes)
            text = raw.decode("utf-8", errors="replace")
            return resp.status, dict(resp.headers), text


def install_playwright_egress_guard(context, allowed_netloc: Optional[str] = None) -> None:
    """Block browser navigations, redirects, and unauthorized subresource requests."""
    allow_cdn = os.environ.get("PIWD005_BROWSER_ALLOW_CDN") == "1"

    def _route_handler(route):
        req_url = route.request.url
        is_nav = route.request.is_navigation_request()
        if not is_nav and req_url.startswith(("data:", "blob:", "about:")):
            route.continue_()
            return
        if is_nav and req_url == "about:blank":
            route.continue_()
            return
        ok, _ = validate_url(req_url, for_credentials=False)
        if not ok:
            route.abort("blockedbyclient")
            return
        req_netloc = urlparse(req_url).netloc
        if allowed_netloc:
            if is_nav and req_netloc != allowed_netloc:
                route.abort("blockedbyclient")
                return
            if not is_nav and not allow_cdn and req_netloc != allowed_netloc:
                route.abort("blockedbyclient")
                return
        route.continue_()

    context.route("**/*", _route_handler)


def build_chromium_egress_args(target_url: str, allow_loopback_dev: bool = True) -> List[str]:
    """Build Chromium network-stack flags pinning validated target DNS and disabling QUIC/async-DNS/WebRTC leaks."""
    args = [
        "--disable-quic",
        "--dns-prefetch-disable",
        "--disable-features=AsyncDns",
        "--webrtc-ip-handling-policy=disable_non_proxied_udp",
    ]
    allow_cdn = os.environ.get("PIWD005_BROWSER_ALLOW_CDN") == "1"
    parsed = urlparse(target_url or "")
    host = (parsed.hostname or "").lower().rstrip(".")
    if not host:
        if not allow_cdn:
            args.append("--host-resolver-rules=MAP * ~NOTFOUND")
        return args
    if allow_loopback_dev and _is_local_host(host):
        rules = ["MAP localhost 127.0.0.1", "MAP 127.0.0.1 127.0.0.1"]
        if host not in ("localhost", "127.0.0.1"):
            ip_target = "::1" if host == "::1" else "127.0.0.1"
            rules.append(f"MAP {host} {ip_target}")
        if not allow_cdn:
            rules.append("MAP * ~NOTFOUND")
        args.append("--host-resolver-rules=" + ",".join(rules))
        return args
    ok_ip, _, pinned_ip = _resolve_validated_ip(host, default_local=allow_loopback_dev)
    if ok_ip and pinned_ip:
        rule = f"MAP {host} {pinned_ip}"
        if not allow_cdn:
            rule += ",MAP * ~NOTFOUND"
        args.append(f"--host-resolver-rules={rule}")
    elif not allow_cdn:
        args.append("--host-resolver-rules=MAP * ~NOTFOUND")
    return args


_SENSITIVE_ENV_KEY_RE = re.compile(
    r"(?:^|_)(?:KEY|KEYS|SECRET|SECRETS|TOKEN|TOKENS|PASSWORD|PASSWD|PWD|CREDENTIAL|CREDENTIALS|AUTH|AUTHORIZATION|COOKIE|COOKIES|PGPASS|PGPASSWORD|DATABASE_URL|REDIS_URL|MONGO_URL|MONGODB_URI|AMQP_URL|BROKER_URL|DB_URL|DB_URI|DSN|ASKPASS)(?:$|_)"
    r"|^(?:AWS|GCP|AZURE)_"
)
_INLINE_CRED_URI_RE = re.compile(r"://[^:\s/]+:[^@\s]+@")
_SAFE_GIT_IDENTITY_VARS = frozenset({
    "GIT_AUTHOR_NAME",
    "GIT_AUTHOR_EMAIL",
    "GIT_AUTHOR_DATE",
    "GIT_COMMITTER_NAME",
    "GIT_COMMITTER_EMAIL",
    "GIT_COMMITTER_DATE",
    "PWD",
})


def sanitized_subprocess_env(extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """Return process env with credentials/DB/Redis URLs stripped while preserving safe Git identity vars and PWD."""
    if os.environ.get("PIWD005_PRESERVE_TEST_ENV") == "1":
        env = dict(os.environ)
    else:
        env = {}
        for k, v in os.environ.items():
            ku = k.upper()
            if ku in _SAFE_GIT_IDENTITY_VARS and not _INLINE_CRED_URI_RE.search(v or ""):
                env[k] = v
                continue
            if _SENSITIVE_ENV_KEY_RE.search(ku) or _INLINE_CRED_URI_RE.search(v or ""):
                continue
            env[k] = v
    if extra:
        env.update(extra)
    return env


def safe_git_run(root: str, args: List[str], timeout: int = 15) -> subprocess.CompletedProcess:
    """Execute read-only git inspection with repo hooks/fsmonitor/external-diff disabled and scrubbed env."""
    cmd = [
        "git",
        "-C",
        root,
        "-c",
        "core.fsmonitor=false",
        "-c",
        "diff.external=",
        "-c",
        "core.hooksPath=/dev/null",
        "-c",
        "credential.helper=",
        *args,
    ]
    env = sanitized_subprocess_env({"GIT_TERMINAL_PROMPT": "0"})
    return subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=timeout)


