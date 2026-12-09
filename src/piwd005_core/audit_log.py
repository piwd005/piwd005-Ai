"""JSONL execution audit logger and permission tier gates for Piwd005-Ai."""

import json
import os
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from piwd005_core import security

PERMISSION_TIERS = {
    "read": "Read-only inspection of approved workspace files or metadata.",
    "verify": "Static SAST, linting, compilation, or read-only checks.",
    "network": "SSRF-validated, DNS-pinned outbound HTTP/API/browser reads.",
    "mutating": "Writes artifacts, test files, or triggers opt-in test runners.",
    "destructive": "Requires explicit user approval (never auto-executed).",
}

_AUDIT_LOCK = threading.Lock()


def _resolve_audit_log_path() -> Optional[Path]:
    if os.environ.get("PIWD005_DISABLE_AUDIT_LOG") == "1":
        return None
    raw = os.environ.get("PIWD005_AUDIT_LOG") or "~/.local/share/piwd005-ai/audit.jsonl"
    p = Path(os.path.expanduser(raw))
    try:
        parent = p.parent.resolve() if p.parent.exists() else p.parent
        if str(parent).startswith(("/tmp", "/private/tmp")):
            priv = security.get_private_tmp_dir()
            if priv not in parent.parents and parent != priv:
                return None
        p.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        return p
    except OSError:
        return None


def log_tool_event(
    tool: str,
    tier: str = "read",
    status: str = "ok",
    duration_ms: float = 0.0,
    target: str = "",
    detail: str = "",
) -> None:
    """Append a redacted JSONL audit entry for an MCP or CLI execution."""
    path = _resolve_audit_log_path()
    if path is None:
        return
    entry: Dict[str, Any] = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "tool": str(tool)[:80],
        "tier": tier if tier in PERMISSION_TIERS else "read",
        "status": str(status)[:40],
        "duration_ms": round(float(duration_ms), 2),
        "target": security.redact_secrets(str(target))[:240],
    }
    if detail:
        entry["detail"] = security.redact_secrets(str(detail))[:240]
    line = json.dumps(entry, ensure_ascii=False) + "\n"
    try:
        with _AUDIT_LOCK:
            fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            with os.fdopen(fd, "a", encoding="utf-8") as f:
                f.write(line)
    except OSError:
        pass


def require_approval(action: str, approval_env: str = "PIWD005_APPROVE_MUTATING", explicit: bool = False) -> Optional[str]:
    """Return a Safety Block error unless explicit approval or env flag is set."""
    if explicit or os.environ.get(approval_env) == "1":
        return None
    return (
        f"Safety Block: Action '{action}' is gated for safety. "
        f"Provide explicit approval or set {approval_env}=1."
    )


def audited_call(tool: str, tier: str, fn: Callable[..., Any], *args: Any, target: str = "", **kwargs: Any) -> Any:
    """Invoke fn while timing and recording an audit JSONL event."""
    t0 = time.monotonic()
    status = "ok"
    detail = ""
    try:
        res = fn(*args, **kwargs)
        if isinstance(res, str) and (res.startswith(("Security Block", "Safety Block", "Error")) or "VERDICT: FAIL" in res):
            status = "blocked" if "Block" in res else "fail"
        return res
    except Exception as exc:
        status = "error"
        detail = str(exc)
        raise
    finally:
        log_tool_event(tool=tool, tier=tier, status=status, duration_ms=(time.monotonic() - t0) * 1000.0, target=target, detail=detail)
