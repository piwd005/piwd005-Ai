#!/usr/bin/env python3
"""
Personal Local Memory MCP Server (piwd005-Ai)
Zero-dependency SQLite (+ FTS5 when compiled) store for personal preferences,
architectural decisions, and verified bug fixes, with automatic secret redaction.
"""

import json
import os
import re
import sqlite3
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional
from mcp.server.mcpserver import MCPServer

_CUR_DIR = os.path.dirname(os.path.abspath(__file__))
for _sg_dir in (
    os.path.join(os.path.dirname(_CUR_DIR), "super-dev"),
    os.path.expanduser("~/.local/share/piwd005-ai/plugins/super-dev"),
    os.path.expanduser("~/.gemini/config/plugins/super-dev"),
):
    if os.path.isdir(_sg_dir) and _sg_dir not in sys.path:
        sys.path.insert(0, _sg_dir)
import security_guard

server = MCPServer("memory-dev")

VALID_KINDS = ("preference", "decision", "fix", "note")


def _resolve_db_path(db_path: Optional[str] = None) -> Path:
    raw = db_path or os.environ.get("PIWD005_MEMORY_DB") or "~/.local/share/piwd005-ai/memory.db"
    p = Path(os.path.expanduser(raw))
    resolved_parent = p.parent.resolve() if p.parent.exists() else p.parent
    if security_guard._is_overly_broad_root(resolved_parent) or str(resolved_parent).startswith(("/tmp", "/private/tmp")):
        # Allow explicit private session tmp dir for isolated test harnesses
        priv = security_guard.get_private_tmp_dir()
        if priv not in resolved_parent.parents and resolved_parent != priv:
            raise PermissionError(f"Security Block: Memory DB directory '{p.parent}' is overly broad or shared.")
    p.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    return p


@contextmanager
def _open_db(db_path: Optional[str] = None):
    path = _resolve_db_path(db_path)
    conn = sqlite3.connect(str(path), timeout=5.0)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scope TEXT NOT NULL,
                kind TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                tags TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_memories_scope_kind ON memories(scope, kind);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_memories_updated ON memories(updated_at DESC);")
        has_fts = False
        try:
            conn.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
                    title, content, tags, scope, kind,
                    content='memories', content_rowid='id'
                );
            """)
            has_fts = True
        except sqlite3.OperationalError:
            has_fts = False
        conn.commit()
        yield conn, has_fts
    finally:
        conn.close()


def _sanitize_scope(scope: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9._:/-]", "_", (scope or "global").strip())
    return clean[:120] or "global"


@server.tool()
def memory_save(
    title: str,
    content: str,
    kind: str = "note",
    scope: str = "global",
    tags: str = "",
) -> str:
    """Save a personal preference, architecture decision, verified fix, or note (secrets are auto-redacted)."""
    eff_kind = (kind or "note").strip().lower()
    if eff_kind not in VALID_KINDS:
        return f"Error: Invalid memory kind '{kind}'. Allowed: {', '.join(VALID_KINDS)}."
    clean_title = security_guard.redact_secrets((title or "").strip())[:240]
    clean_content = security_guard.redact_secrets((content or "").strip())[:8000]
    clean_tags = security_guard.redact_secrets((tags or "").strip())[:400]
    clean_scope = _sanitize_scope(scope)
    if not clean_title or not clean_content:
        return "Error: Both title and content are required."

    now = datetime.now(timezone.utc).isoformat()
    with _open_db() as (conn, has_fts):
        cur = conn.execute(
            "INSERT INTO memories (scope, kind, title, content, tags, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (clean_scope, eff_kind, clean_title, clean_content, clean_tags, now, now),
        )
        row_id = int(cur.lastrowid)
        if has_fts:
            conn.execute(
                "INSERT INTO memories_fts(rowid, title, content, tags, scope, kind) VALUES (?, ?, ?, ?, ?, ?)",
                (row_id, clean_title, clean_content, clean_tags, clean_scope, eff_kind),
            )
        conn.commit()

    return json.dumps(
        {
            "status": "saved",
            "id": row_id,
            "scope": clean_scope,
            "kind": eff_kind,
            "title": clean_title,
        },
        indent=2,
    )


@server.tool()
def memory_search(query: str, scope: str = "", kind: str = "", limit: int = 10) -> str:
    """Search stored personal memories, decisions, preferences, and past bug fixes."""
    q = (query or "").strip()
    if not q:
        return memory_list(scope=scope, kind=kind, limit=limit)

    n = max(1, min(int(limit), 50))
    eff_scope = _sanitize_scope(scope) if scope.strip() else ""
    eff_kind = kind.strip().lower()
    tokens = re.findall(r"[A-Za-z0-9_]{2,}", q)

    rows: List[Dict[str, object]] = []
    with _open_db() as (conn, has_fts):
        if has_fts and tokens:
            fts_expr = " OR ".join(f'"{t}"*' for t in tokens[:8])
            sql = """
                SELECT m.id, m.scope, m.kind, m.title, m.content, m.tags, m.updated_at
                FROM memories_fts f
                JOIN memories m ON m.id = f.rowid
                WHERE memories_fts MATCH ?
            """
            params: List[object] = [fts_expr]
            if eff_scope:
                sql += " AND m.scope = ?"
                params.append(eff_scope)
            if eff_kind:
                sql += " AND m.kind = ?"
                params.append(eff_kind)
            sql += " ORDER BY bm25(memories_fts), m.updated_at DESC LIMIT ?"
            params.append(n)
            rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
        else:
            like = f"%{q}%"
            sql = "SELECT id, scope, kind, title, content, tags, updated_at FROM memories WHERE (title LIKE ? OR content LIKE ? OR tags LIKE ?)"
            params = [like, like, like]
            if eff_scope:
                sql += " AND scope = ?"
                params.append(eff_scope)
            if eff_kind:
                sql += " AND kind = ?"
                params.append(eff_kind)
            sql += " ORDER BY updated_at DESC LIMIT ?"
            params.append(n)
            rows = [dict(r) for r in conn.execute(sql, params).fetchall()]

    return json.dumps({"query": q, "count": len(rows), "results": rows}, indent=2)


@server.tool()
def memory_list(scope: str = "", kind: str = "", limit: int = 20) -> str:
    """List recent stored memories filtered optionally by scope or kind."""
    n = max(1, min(int(limit), 50))
    sql = "SELECT id, scope, kind, title, content, tags, updated_at FROM memories WHERE 1=1"
    params: List[object] = []
    if scope.strip():
        sql += " AND scope = ?"
        params.append(_sanitize_scope(scope))
    if kind.strip():
        sql += " AND kind = ?"
        params.append(kind.strip().lower())
    sql += " ORDER BY updated_at DESC, id DESC LIMIT ?"
    params.append(n)
    with _open_db() as (conn, _):
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    return json.dumps({"count": len(rows), "results": rows}, indent=2)


@server.tool()
def memory_delete(memory_id: int) -> str:
    """Delete a stored memory entry by numeric ID."""
    mid = int(memory_id)
    with _open_db() as (conn, has_fts):
        row = conn.execute("SELECT id, title, content, tags, scope, kind FROM memories WHERE id = ?", (mid,)).fetchone()
        if not row:
            return json.dumps({"status": "not_found", "id": mid})
        if has_fts:
            conn.execute(
                "INSERT INTO memories_fts(memories_fts, rowid, title, content, tags, scope, kind) VALUES ('delete', ?, ?, ?, ?, ?, ?)",
                (row["id"], row["title"], row["content"], row["tags"], row["scope"], row["kind"]),
            )
        conn.execute("DELETE FROM memories WHERE id = ?", (mid,))
        conn.commit()
    return json.dumps({"status": "deleted", "id": mid})


@server.tool()
def memory_project_brief(project_path: str = ".", limit: int = 10) -> str:
    """Return global preferences plus project-specific decisions and fixes for the active workspace."""
    proj_name = _sanitize_scope(os.path.basename(os.path.abspath(project_path or ".")))
    n = max(1, min(int(limit), 30))
    with _open_db() as (conn, _):
        proj_rows = [
            dict(r)
            for r in conn.execute(
                "SELECT id, scope, kind, title, content, tags, updated_at FROM memories WHERE scope = ? ORDER BY updated_at DESC LIMIT ?",
                (proj_name, n),
            ).fetchall()
        ]
        pref_rows = [
            dict(r)
            for r in conn.execute(
                "SELECT id, scope, kind, title, content, tags, updated_at FROM memories WHERE scope = 'global' AND kind = 'preference' ORDER BY updated_at DESC LIMIT ?",
                (n,),
            ).fetchall()
        ]
    return json.dumps(
        {
            "project": proj_name,
            "global_preferences": pref_rows,
            "project_memories": proj_rows,
        },
        indent=2,
    )


if __name__ == "__main__":
    server.run()
