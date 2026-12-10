"""Structured engineering memory with collision-safe project scopes, verification gates, supersede lifecycle, and hybrid semantic search."""

import hashlib
import json
import math
import os
import re
import sqlite3
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from piwd005_core import security

VALID_KINDS = ("preference", "architecture", "decision", "fix", "regression", "runbook", "doc", "suggestion", "note")
VALID_LIFECYCLES = ("active", "superseded", "deprecated")
VALID_VERIFICATION = ("unverified", "verified")

_CONCEPT_CLUSTERS: Tuple[Tuple[str, ...], ...] = (
    ("auth", "authentication", "login", "jwt", "oauth", "oauth2", "session", "rbac", "permission", "token"),
    ("db", "database", "postgres", "postgresql", "sqlite", "mysql", "sql", "query", "index", "btree", "b-tree", "fk", "foreign", "migration", "alembic", "schema", "join", "joins"),
    ("perf", "performance", "slow", "latency", "speed", "fast", "optimize", "cache", "redis", "n+1", "pagination", "cursor", "keyset", "timeout", "bottleneck", "bottlenecks", "scan", "tuning"),
    ("sec", "security", "sast", "owasp", "sqli", "injection", "xss", "csrf", "ssrf", "secret", "tls", "ssl", "encrypt", "argon2", "bcrypt"),
    ("mobile", "android", "kotlin", "compose", "flutter", "dart", "webview", "responsive", "viewport", "overflow", "390x844", "touch"),
    ("devops", "docker", "dockerfile", "compose", "k8s", "kubernetes", "ci", "cd", "deploy", "container", "healthcheck", "nonroot"),
    ("api", "rest", "endpoint", "route", "fastapi", "django", "laravel", "codeigniter", "openapi", "http", "idempotency", "webhook"),
    ("test", "tests", "testing", "pytest", "unittest", "playwright", "e2e", "uat", "coverage", "lint", "ruff", "verify"),
    ("deadlock", "lock", "concurrency", "race", "transaction", "for", "update", "sort"),
)

_TOKEN_TO_CONCEPTS: Dict[str, List[str]] = {}
for _cid, _words in enumerate(_CONCEPT_CLUSTERS):
    _cname = f"__concept_{_cid}"
    for _w in _words:
        _TOKEN_TO_CONCEPTS.setdefault(_w, []).append(_cname)

_EVIDENCE_HINT_RE = re.compile(
    r"(?i)(?:pytest|unittest|ruff|semgrep|gitleaks|playwright|go\s+test|cargo\s+test|npm\s+test|phpunit|artisan\s+test|gradlew|dotnet\s+test|mvn\s+test|super-dev|odoo-dev|passed|pass\b|exit\s*0|verified_by:|supersedes:|commit\s+[0-9a-f]{7}|https?://|\.[a-z]{1,4}(?::\d+)?|/[\w.-]+)"
)


def project_scope_for(project_path: str = ".") -> str:
    """Compute a collision-resistant project scope '<basename>__<sha256[:8]>' from canonical path."""
    canon = os.path.realpath(os.path.abspath(project_path or "."))
    base = sanitize_scope(os.path.basename(canon) or "project")
    digest = hashlib.sha256(canon.encode("utf-8")).hexdigest()[:8]
    return f"{base}__{digest}"


def _validate_evidence(evidence: str) -> Tuple[bool, str]:
    clean = (evidence or "").strip()
    if len(clean) < 12:
        return False, "Verification evidence must be at least 12 characters with concrete test/command/file proof."
    compact = re.sub(r"\s+", "", clean.lower())
    if len(set(compact)) < 5:
        return False, "Verification evidence appears trivial/repetitive; supply concrete command, test, or file reference."
    if not _EVIDENCE_HINT_RE.search(clean):
        return False, (
            "Verification evidence must reference a concrete check, command, file path, commit, or test result "
            "(e.g. 'pytest -q -> 12 passed', 'tests/test_auth.py:42', 'commit abc1234')."
        )
    return True, clean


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
                project_root TEXT NOT NULL DEFAULT '',
                kind TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                tags TEXT NOT NULL DEFAULT '',
                provenance TEXT NOT NULL DEFAULT '',
                evidence_type TEXT NOT NULL DEFAULT 'none',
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
            ("project_root", "ALTER TABLE memories ADD COLUMN project_root TEXT NOT NULL DEFAULT '';"),
            ("provenance", "ALTER TABLE memories ADD COLUMN provenance TEXT NOT NULL DEFAULT '';"),
            ("evidence_type", "ALTER TABLE memories ADD COLUMN evidence_type TEXT NOT NULL DEFAULT 'none';"),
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


def _semantic_features(text: str) -> Counter:
    """Build hybrid word + engineering-concept + char-trigram feature weights for meaning-based matching."""
    low = (text or "").lower()
    words = re.findall(r"[a-z0-9_+#.-]{2,}", low)
    feats: Counter = Counter()
    for w in words:
        feats[w] += 2.0
        for concept in _TOKEN_TO_CONCEPTS.get(w, ()):
            feats[concept] += 2.5
        if len(w) >= 4:
            for i in range(len(w) - 2):
                feats[f"~{w[i:i + 3]}"] += 0.4
    return feats


def _cosine_sim(a: Counter, b: Counter) -> float:
    if not a or not b:
        return 0.0
    common = set(a.keys()) & set(b.keys())
    if not common:
        return 0.0
    dot = sum(a[k] * b[k] for k in common)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    if na <= 0.0 or nb <= 0.0:
        return 0.0
    return dot / (na * nb)


def memory_save(
    title: str,
    content: str,
    kind: str = "note",
    scope: str = "global",
    tags: str = "",
    provenance: str = "",
    confidence: float = 0.7,
    verified: bool = False,
    project_root: str = "",
    tool_attested: bool = False,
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
    clean_root = os.path.realpath(os.path.abspath(project_root)) if project_root.strip() else ""
    if not clean_title or not clean_content:
        return "Error: Both title and content are required."

    conf = max(0.0, min(1.0, float(confidence)))
    if verified:
        if eff_kind == "suggestion":
            return (
                "Safety Block: Cannot mark an unverified suggestion as 'verified'. "
                "Save it as unverified first and call memory_promote_verified() with concrete test/command evidence."
            )
        ok_ev, ev_msg = _validate_evidence(clean_prov)
        if not ok_ev:
            return f"Safety Block: {ev_msg}"
        ver_status = "verified"
        ev_type = "tool_attested" if tool_attested else "user_supplied"
    else:
        ver_status = "unverified"
        ev_type = "tool_attested" if (tool_attested and clean_prov) else ("user_supplied" if clean_prov else "none")

    now = datetime.now(timezone.utc).isoformat()
    with open_db() as (conn, has_fts):
        cur = conn.execute(
            """
            INSERT INTO memories (scope, project_root, kind, title, content, tags, provenance, evidence_type, confidence, verification_status, lifecycle, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)
            """,
            (clean_scope, clean_root, eff_kind, clean_title, clean_content, clean_tags, clean_prov, ev_type, conf, ver_status, now, now),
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
            "evidence_type": ev_type,
            "lifecycle": "active",
        },
        indent=2,
    )


def memory_promote_verified(memory_id: int, evidence: str, confidence: float = 0.95, tool_attested: bool = False) -> str:
    """Promote an active memory to 'verified' only when concrete verification evidence is supplied."""
    clean_ev = security.redact_secrets((evidence or "").strip())[:500]
    ok_ev, ev_msg = _validate_evidence(clean_ev)
    if not ok_ev:
        return f"Safety Block: Refusing promotion to 'verified' — {ev_msg}"
    mid = int(memory_id)
    now = datetime.now(timezone.utc).isoformat()
    conf = max(0.5, min(1.0, float(confidence)))
    ev_type = "tool_attested" if tool_attested else "user_supplied"
    with open_db() as (conn, _):
        row = conn.execute("SELECT id, kind, provenance FROM memories WHERE id = ?", (mid,)).fetchone()
        if not row:
            return json.dumps({"status": "not_found", "id": mid})
        if row["kind"] == "suggestion":
            return "Safety Block: Change kind from 'suggestion' (or store a verified fix/decision) before promoting."
        new_prov = f"{row['provenance']} | verified_by: {clean_ev}".strip(" |")
        conn.execute(
            "UPDATE memories SET verification_status = 'verified', evidence_type = ?, confidence = ?, provenance = ?, updated_at = ? WHERE id = ?",
            (ev_type, conf, new_prov[:400], now, mid),
        )
        conn.commit()
    return json.dumps(
        {
            "status": "promoted",
            "id": mid,
            "verification_status": "verified",
            "evidence_type": ev_type,
            "confidence": conf,
        },
        indent=2,
    )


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
    mid = int(old_id)
    with open_db() as (conn, _):
        old_row = conn.execute("SELECT * FROM memories WHERE id = ?", (mid,)).fetchone()
        if not old_row:
            return json.dumps({"status": "not_found", "id": mid})
        eff_kind = (kind or old_row["kind"]).strip().lower()
        eff_scope = old_row["scope"]
        eff_root = old_row["project_root"]
        eff_tags = tags if tags.strip() else old_row["tags"]
        eff_prov = f"{provenance} | supersedes:#{mid}".strip(" |")

    saved_raw = memory_save(
        title=title,
        content=content,
        kind=eff_kind,
        scope=eff_scope,
        tags=eff_tags,
        provenance=eff_prov,
        confidence=confidence,
        verified=verified,
        project_root=eff_root,
    )
    try:
        saved_obj = json.loads(saved_raw)
    except Exception:
        return saved_raw
    new_id = int(saved_obj["id"])
    now = datetime.now(timezone.utc).isoformat()
    with open_db() as (conn, _):
        conn.execute(
            "UPDATE memories SET lifecycle = 'superseded', superseded_by = ?, updated_at = ? WHERE id = ?",
            (new_id, now, mid),
        )
        conn.commit()
    return json.dumps(
        {
            "status": "superseded",
            "old_id": mid,
            "new_id": new_id,
            "scope": eff_scope,
            "kind": eff_kind,
            "verification_status": saved_obj["verification_status"],
        },
        indent=2,
    )


def memory_record_fix(
    title: str,
    content: str,
    project_path: str = ".",
    evidence: str = "",
    files: str = "",
    tags: str = "",
    tool_attested: bool = False,
) -> str:
    """Record a project-scoped fix memory with collision-safe scope and optional verified evidence."""
    scope = project_scope_for(project_path)
    prov_parts = []
    if files.strip():
        prov_parts.append(f"files: {files.strip()}")
    if evidence.strip():
        prov_parts.append(evidence.strip())
    prov = " | ".join(prov_parts)
    ok_ev, _ = _validate_evidence(prov)
    return memory_save(
        title=title,
        content=content,
        kind="fix",
        scope=scope,
        tags=tags,
        provenance=prov,
        confidence=0.9 if ok_ev else 0.7,
        verified=ok_ev,
        project_root=project_path,
        tool_attested=tool_attested,
    )


def memory_search(query: str, scope: str = "", kind: str = "", include_inactive: bool = False, limit: int = 10) -> str:
    """Hybrid meaning-based (concept + char-trigram cosine) and FTS5 BM25 memory search."""
    q = (query or "").strip()
    if not q:
        return memory_list(scope=scope, kind=kind, include_inactive=include_inactive, limit=limit)

    n = max(1, min(int(limit), 50))
    eff_scope = sanitize_scope(scope) if scope.strip() else ""
    eff_kind = kind.strip().lower()
    tokens = re.findall(r"[A-Za-z0-9_]{2,}", q)

    fts_ids: Dict[int, float] = {}
    candidates: List[Dict[str, object]] = []
    with open_db() as (conn, has_fts):
        if has_fts and tokens:
            fts_expr = " OR ".join(f'"{t}"*' for t in tokens[:8])
            fts_sql = """
                SELECT m.id, bm25(memories_fts) AS rank
                FROM memories_fts f
                JOIN memories m ON m.id = f.rowid
                WHERE memories_fts MATCH ?
            """
            fts_params: List[object] = [fts_expr]
            if not include_inactive:
                fts_sql += " AND m.lifecycle = 'active'"
            if eff_scope:
                fts_sql += " AND m.scope = ?"
                fts_params.append(eff_scope)
            if eff_kind:
                fts_sql += " AND m.kind = ?"
                fts_params.append(eff_kind)
            fts_sql += " ORDER BY rank LIMIT 100"
            for r in conn.execute(fts_sql, fts_params).fetchall():
                fts_ids[int(r["id"])] = 1.0 / (1.0 + abs(float(r["rank"] or 0.0)))

        sql = """
            SELECT id, scope, project_root, kind, title, content, tags, provenance, evidence_type, confidence, verification_status, lifecycle, superseded_by, updated_at
            FROM memories WHERE 1=1
        """
        params: List[object] = []
        if not include_inactive:
            sql += " AND lifecycle = 'active'"
        if eff_scope:
            sql += " AND scope = ?"
            params.append(eff_scope)
        if eff_kind:
            sql += " AND kind = ?"
            params.append(eff_kind)
        sql += " ORDER BY updated_at DESC LIMIT 500"
        candidates = [dict(r) for r in conn.execute(sql, params).fetchall()]

    q_vec = _semantic_features(q)
    q_concepts = {k for k in q_vec if k.startswith("__concept_")}
    scored: List[Tuple[float, Dict[str, object]]] = []
    for row in candidates:
        doc_text = f"{row['title']} {row['content']} {row['tags']} {row['kind']}"
        d_vec = _semantic_features(doc_text)
        sem_sim = _cosine_sim(q_vec, d_vec)
        cov = (len(q_concepts & set(d_vec.keys())) / len(q_concepts)) if q_concepts else 0.0
        fts_score = fts_ids.get(int(row["id"]), 0.0)
        q_low = q.lower()
        substr_hit = 0.25 if (q_low in str(row["title"]).lower() or q_low in str(row["content"]).lower()) else 0.0
        ver_bonus = 0.05 if row["verification_status"] == "verified" else 0.0
        matched = sem_sim >= 0.08 or cov > 0.0 or fts_score > 0.0 or substr_hit > 0.0
        total = (0.45 * sem_sim) + (0.30 * cov) + (0.25 * fts_score) + substr_hit + (ver_bonus if matched else 0.0)
        if matched and (sem_sim >= 0.08 or cov >= 0.5 or fts_score > 0.0 or substr_hit > 0.0):
            item = dict(row)
            item["relevance_score"] = round(total, 4)
            scored.append((total, item))

    scored.sort(key=lambda pair: (-pair[0], str(pair[1]["updated_at"]), int(pair[1]["id"])))
    rows = [item for _, item in scored[:n]]
    return json.dumps({"query": q, "count": len(rows), "results": rows}, indent=2)


def memory_list(scope: str = "", kind: str = "", include_inactive: bool = False, limit: int = 20) -> str:
    """List recent memories filtered optionally by scope, kind, and lifecycle."""
    n = max(1, min(int(limit), 50))
    sql = """
        SELECT id, scope, project_root, kind, title, content, tags, provenance, evidence_type, confidence, verification_status, lifecycle, superseded_by, updated_at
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
    """Return global preferences plus active collision-safe project-scoped architecture/decisions/fixes."""
    canon_root = os.path.realpath(os.path.abspath(project_path or "."))
    canon_scope = project_scope_for(canon_root)
    legacy_name = sanitize_scope(os.path.basename(canon_root))
    n = max(1, min(int(limit), 30))
    with open_db() as (conn, _):
        proj_rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT id, scope, project_root, kind, title, content, tags, provenance, evidence_type, confidence, verification_status, lifecycle, updated_at
                FROM memories
                WHERE lifecycle = 'active'
                  AND (scope = ? OR (scope = ? AND project_root IN ('', ?)))
                ORDER BY updated_at DESC, id DESC LIMIT ?
                """,
                (canon_scope, legacy_name, canon_root, n),
            ).fetchall()
        ]
        pref_rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT id, scope, project_root, kind, title, content, tags, provenance, evidence_type, confidence, verification_status, lifecycle, updated_at
                FROM memories WHERE scope = 'global' AND kind = 'preference' AND lifecycle = 'active'
                ORDER BY updated_at DESC, id DESC LIMIT ?
                """,
                (n,),
            ).fetchall()
        ]
    return json.dumps(
        {
            "project": canon_scope,
            "project_path": canon_root,
            "global_preferences": pref_rows,
            "project_memories": proj_rows,
        },
        indent=2,
    )
