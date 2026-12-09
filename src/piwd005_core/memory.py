"""Structured engineering memory with provenance, confidence, verification gates, lifecycle, and FTS5 search."""

import json
import os
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from piwd005_core import security

VALID_KINDS = ("preference", "architecture", "decision", "fix", "regression", "runbook", "doc", "suggestion", "note")
VALID_LIFECYCLES = ("active", "superseded", "deprecated")
VALID_VERIFICATION = ("unverified", "verified")


def resolve_db_path(db_path: Optional[str] = None) -> Path:
    raw = db_path or os.environ.get("PIWD005_MEMORY_DB") or "~/.local/share/piwd005-ai/memory.db"
    p = Path(os.path.expanduser(raw))
    resolved_parent = p.parent.resolve() if p.parent.exists() else p.parent
    if security._is_overly_broad_root(resolved_parent) or str(resolved_parent).startswith(("/tmp", "/private/tmp")):
        priv = security.get_private_tmp_dir()
        if priv not in resolved_parent.parents and resolved_parent != priv:
            raise PermissionError(f"Security Block: Memory DB directory '{p.parent}' is overly broad or shared.")
    p.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    return p


@contextmanager
def open_db(db_path: Optional[str] = None):
    path = resolve_db_path(db_path)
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
                provenance TEXT NOT NULL DEFAULT '',
                confidence REAL NOT NULL DEFAULT 0.6,
                verification_status TEXT NOT NULL DEFAULT 'unverified',
                lifecycle TEXT NOT NULL DEFAULT 'active',
                superseded_by INTEGER,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
        """)
        existing_cols = {r[1] for r in conn.execute("PRAGMA table_info(memories)").fetchall()}
        migrations = (
            ("provenance", "ALTER TABLE memories ADD COLUMN provenance TEXT NOT NULL DEFAULT '';"),
            ("confidence", "ALTER TABLE memories ADD COLUMN confidence REAL NOT NULL DEFAULT 0.6;"),
            ("verification_status", "ALTER TABLE memories ADD COLUMN verification_status TEXT NOT NULL DEFAULT 'unverified';"),
            ("lifecycle", "ALTER TABLE memories ADD COLUMN lifecycle TEXT NOT NULL DEFAULT 'active';"),
            ("superseded_by", "ALTER TABLE memories ADD COLUMN superseded_by INTEGER;"),
        )
        for col, ddl in migrations:
            if col not in existing_cols:
                conn.execute(ddl)

        conn.execute("CREATE INDEX IF NOT EXISTS idx_memories_scope_kind ON memories(scope, kind);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_memories_status ON memories(verification_status, lifecycle);")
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


def sanitize_scope(scope: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9._:/-]", "_", (scope or "global").strip())
    return clean[:120] or "global"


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
    """Save a structured memory entry with provenance, confidence, and strict verification guard."""
    eff_kind = (kind or "note").strip().lower()
    if eff_kind not in VALID_KINDS:
        return f"Error: Invalid memory kind '{kind}'. Allowed: {', '.join(VALID_KINDS)}."
    clean_title = security.redact_secrets((title or "").strip())[:240]
    clean_content = security.redact_secrets((content or "").strip())[:8000]
    clean_tags = security.redact_secrets((tags or "").strip())[:400]
    clean_prov = security.redact_secrets((provenance or "").strip())[:400]
    clean_scope = sanitize_scope(scope)
    if not clean_title or not clean_content:
        return "Error: Both title and content are required."

    conf = max(0.0, min(1.0, float(confidence)))
    # Unverified AI suggestions or memories lacking provenance/evidence cannot be marked verified directly.
    if verified and (eff_kind == "suggestion" or len(clean_prov) < 6):
        return (
            "Safety Block: Cannot mark an unverified suggestion or provenance-free memory as 'verified'. "
            "Save it as unverified first and call memory_promote_verified() with concrete test/command evidence."
        )
    ver_status = "verified" if verified else "unverified"

    now = datetime.now(timezone.utc).isoformat()
    with open_db() as (conn, has_fts):
        cur = conn.execute(
            """
            INSERT INTO memories (scope, kind, title, content, tags, provenance, confidence, verification_status, lifecycle, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)
            """,
            (clean_scope, eff_kind, clean_title, clean_content, clean_tags, clean_prov, conf, ver_status, now, now),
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
            "confidence": conf,
            "verification_status": ver_status,
            "lifecycle": "active",
        },
        indent=2,
    )


def memory_promote_verified(memory_id: int, evidence: str, confidence: float = 0.95) -> str:
    """Promote an active memory to 'verified' only when concrete verification evidence is supplied."""
    clean_ev = security.redact_secrets((evidence or "").strip())[:500]
    if len(clean_ev) < 8:
        return "Safety Block: Refusing promotion to 'verified' without concrete test/verification evidence (>= 8 chars)."
    mid = int(memory_id)
    now = datetime.now(timezone.utc).isoformat()
    conf = max(0.5, min(1.0, float(confidence)))
    with open_db() as (conn, _):
        row = conn.execute("SELECT id, kind, provenance FROM memories WHERE id = ?", (mid,)).fetchone()
        if not row:
            return json.dumps({"status": "not_found", "id": mid})
        if row["kind"] == "suggestion":
            return "Safety Block: Change kind from 'suggestion' (or store a verified fix/decision) before promoting."
        new_prov = f"{row['provenance']} | verified_by: {clean_ev}".strip(" |")
        conn.execute(
            "UPDATE memories SET verification_status = 'verified', confidence = ?, provenance = ?, updated_at = ? WHERE id = ?",
            (conf, new_prov[:400], now, mid),
        )
        conn.commit()
    return json.dumps({"status": "promoted", "id": mid, "verification_status": "verified", "confidence": conf}, indent=2)


def memory_search(query: str, scope: str = "", kind: str = "", include_inactive: bool = False, limit: int = 10) -> str:
    """Search stored personal/project engineering memories via FTS5 BM25 or LIKE fallback."""
    q = (query or "").strip()
    if not q:
        return memory_list(scope=scope, kind=kind, include_inactive=include_inactive, limit=limit)

    n = max(1, min(int(limit), 50))
    eff_scope = sanitize_scope(scope) if scope.strip() else ""
    eff_kind = kind.strip().lower()
    tokens = re.findall(r"[A-Za-z0-9_]{2,}", q)

    rows: List[Dict[str, object]] = []
    with open_db() as (conn, has_fts):
        if has_fts and tokens:
            fts_expr = " OR ".join(f'"{t}"*' for t in tokens[:8])
            sql = """
                SELECT m.id, m.scope, m.kind, m.title, m.content, m.tags, m.provenance, m.confidence, m.verification_status, m.lifecycle, m.updated_at
                FROM memories_fts f
                JOIN memories m ON m.id = f.rowid
                WHERE memories_fts MATCH ?
            """
            params: List[object] = [fts_expr]
            if not include_inactive:
                sql += " AND m.lifecycle = 'active'"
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
            sql = """
                SELECT id, scope, kind, title, content, tags, provenance, confidence, verification_status, lifecycle, updated_at
                FROM memories WHERE (title LIKE ? OR content LIKE ? OR tags LIKE ?)
            """
            params = [like, like, like]
            if not include_inactive:
                sql += " AND lifecycle = 'active'"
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


def memory_list(scope: str = "", kind: str = "", include_inactive: bool = False, limit: int = 20) -> str:
    """List recent memories filtered optionally by scope, kind, and lifecycle."""
    n = max(1, min(int(limit), 50))
    sql = """
        SELECT id, scope, kind, title, content, tags, provenance, confidence, verification_status, lifecycle, updated_at
        FROM memories WHERE 1=1
    """
    params: List[object] = []
    if not include_inactive:
        sql += " AND lifecycle = 'active'"
    if scope.strip():
        sql += " AND scope = ?"
        params.append(sanitize_scope(scope))
    if kind.strip():
        sql += " AND kind = ?"
        params.append(kind.strip().lower())
    sql += " ORDER BY updated_at DESC, id DESC LIMIT ?"
    params.append(n)
    with open_db() as (conn, _):
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    return json.dumps({"count": len(rows), "results": rows}, indent=2)


def memory_delete(memory_id: int) -> str:
    """Delete a memory entry cleanly from main and FTS tables."""
    mid = int(memory_id)
    with open_db() as (conn, has_fts):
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


def memory_project_brief(project_path: str = ".", limit: int = 10) -> str:
    """Return global preferences plus active project-scoped architecture/decisions/fixes."""
    proj_name = sanitize_scope(os.path.basename(os.path.abspath(project_path or ".")))
    n = max(1, min(int(limit), 30))
    with open_db() as (conn, _):
        proj_rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT id, scope, kind, title, content, tags, provenance, confidence, verification_status, lifecycle, updated_at
                FROM memories WHERE scope = ? AND lifecycle = 'active' ORDER BY updated_at DESC LIMIT ?
                """,
                (proj_name, n),
            ).fetchall()
        ]
        pref_rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT id, scope, kind, title, content, tags, provenance, confidence, verification_status, lifecycle, updated_at
                FROM memories WHERE scope = 'global' AND kind = 'preference' AND lifecycle = 'active' ORDER BY updated_at DESC LIMIT ?
                """,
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
