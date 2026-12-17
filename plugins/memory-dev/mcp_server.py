#!/usr/bin/env python3
"""
Personal Engineering Memory MCP Server (piwd005-Ai)
Delegates to piwd005_core.memory for provenance-tracked, verification-gated,
FTS5-indexed SQLite engineering knowledge with automatic secret redaction.
"""

import os
import sys
from mcp.server.mcpserver import MCPServer

_CUR_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_CUR_DIR))
_LOCAL_SRC = os.path.join(_ROOT, "src")
if os.path.isdir(_LOCAL_SRC):
    if _LOCAL_SRC in sys.path:
        sys.path.remove(_LOCAL_SRC)
    sys.path.insert(0, _LOCAL_SRC)
_FB_SRC = os.path.expanduser("~/.local/share/piwd005-ai/src")
if os.path.isdir(_FB_SRC) and _FB_SRC not in sys.path:
    sys.path.append(_FB_SRC)

from piwd005_core import audit_log, memory  # noqa: E402

server = MCPServer("memory-dev")


@server.tool()
def memory_save(
    title: str,
    content: str,
    kind: str = "note",
    scope: str = "global",
    tags: str = "",
    provenance: str = "",
    confidence: float = 0.7,
    verified: bool = False,
) -> str:
    """Save structured engineering knowledge with provenance, confidence, and verification guard (secrets redacted)."""
    return audit_log.audited_call(
        "memory_save",
        "mutating",
        memory.memory_save,
        title,
        content,
        kind=kind,
        scope=scope,
        tags=tags,
        provenance=provenance,
        confidence=confidence,
        verified=verified,
        target=scope,
    )


@server.tool()
def memory_promote_verified(memory_id: int, evidence: str, confidence: float = 0.95) -> str:
    """Promote an unverified memory to 'verified' only when concrete test/command evidence is supplied."""
    return audit_log.audited_call(
        "memory_promote_verified",
        "mutating",
        memory.memory_promote_verified,
        memory_id,
        evidence,
        confidence=confidence,
        target=str(memory_id),
    )


@server.tool()
def memory_search(query: str, scope: str = "", kind: str = "", include_inactive: bool = False, limit: int = 10) -> str:
    """Search stored personal/project engineering memories via FTS5 BM25 or LIKE fallback."""
    return audit_log.audited_call(
        "memory_search",
        "read",
        memory.memory_search,
        query,
        scope=scope,
        kind=kind,
        include_inactive=include_inactive,
        limit=limit,
        target=scope or "global",
    )


@server.tool()
def memory_list(scope: str = "", kind: str = "", include_inactive: bool = False, limit: int = 20) -> str:
    """List recent memories filtered optionally by scope, kind, and lifecycle."""
    return audit_log.audited_call(
        "memory_list",
        "read",
        memory.memory_list,
        scope=scope,
        kind=kind,
        include_inactive=include_inactive,
        limit=limit,
        target=scope or "global",
    )


@server.tool()
def memory_delete(memory_id: int) -> str:
    """Delete a stored memory entry by numeric ID."""
    return audit_log.audited_call("memory_delete", "destructive", memory.memory_delete, memory_id, target=str(memory_id))


@server.tool()
def memory_supersede(
    old_id: int,
    title: str,
    content: str,
    kind: str = "",
    tags: str = "",
    provenance: str = "",
    confidence: float = 0.8,
    verified: bool = False,
) -> str:
    """Replace an outdated memory with a new active entry while preserving history as 'superseded'."""
    return audit_log.audited_call(
        "memory_supersede",
        "mutating",
        memory.memory_supersede,
        old_id,
        title,
        content,
        kind=kind,
        tags=tags,
        provenance=provenance,
        confidence=confidence,
        verified=verified,
        target=str(old_id),
    )


@server.tool()
def memory_record_fix(
    title: str,
    content: str,
    project_path: str = ".",
    evidence: str = "",
    files: str = "",
    tags: str = "",
) -> str:
    """Record a collision-safe project fix memory with provenance and verification check."""
    return audit_log.audited_call(
        "memory_record_fix",
        "mutating",
        memory.memory_record_fix,
        title,
        content,
        project_path=project_path,
        evidence=evidence,
        files=files,
        tags=tags,
        target=project_path,
    )


@server.tool()
def memory_project_brief(project_path: str = ".", limit: int = 10) -> str:
    """Return global preferences plus active project-scoped architecture/decisions/fixes."""
    return audit_log.audited_call("memory_project_brief", "read", memory.memory_project_brief, project_path, limit=limit, target=project_path)


if __name__ == "__main__":
    server.run()
