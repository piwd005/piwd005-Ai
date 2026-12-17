#!/usr/bin/env python3
"""Universal Super-Dev Polyglot MCP Server (21 automated tools across all stacks)."""

import os
import sys
from typing import Optional
from mcp.server.mcpserver import MCPServer

CUR_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(CUR_DIR))
for _p in reversed((CUR_DIR, os.path.join(REPO_ROOT, "src"))):
    if os.path.isdir(_p):
        if _p in sys.path:
            sys.path.remove(_p)
        sys.path.insert(0, _p)
_FB_SRC = os.path.expanduser("~/.local/share/piwd005-ai/src")
if os.path.isdir(_FB_SRC) and _FB_SRC not in sys.path:
    sys.path.append(_FB_SRC)

import security_guard  # noqa: E402
import super_engine  # noqa: E402
from piwd005_core import audit_log  # noqa: E402

server = MCPServer("super-dev")


def _bound_wait(wait_ms: int) -> int:
    return max(0, min(int(wait_ms), 30000))


@server.tool()
def super_doctor() -> str:
    """Run workstation diagnostic check (Python, Node, PHP, Composer, Playwright, DB, Git, Skills)."""
    return audit_log.audited_call("super_doctor", "read", super_engine.super_doctor)


@server.tool()
def super_discover(path: str = ".") -> str:
    """Auto-detect project stacks, databases, cloud/infra, configs, and test commands."""
    ok, msg = security_guard.validate_dir_or_file(path)
    return audit_log.audited_call("super_discover", "read", super_engine.super_discover, msg, target=path) if ok else msg


@server.tool()
def super_intelligence(path: str = ".") -> str:
    """Deep incremental project intelligence: API endpoints, DB models, dependency graph, infra, and boundaries."""
    ok, msg = security_guard.validate_dir_or_file(path)
    return audit_log.audited_call("super_intelligence", "read", super_engine.super_intelligence, msg, target=path) if ok else msg


@server.tool()
def super_model_route(
    task_complexity: str = "balanced",
    requires_tools: bool = True,
    min_context: int = 16000,
    privacy_mode: str = "standard",
    preferred_provider: str = "",
    prompt: str = "",
    system: str = "",
    execute: bool = False,
    max_cost_per_1m_out: Optional[float] = None,
    auto_escalate: bool = False,
) -> str:
    """Select a provider-independent model routing chain or execute a prompt via configured provider adapters."""
    if execute and privacy_mode != "local_only" and os.environ.get("PIWD005_ALLOW_MODEL_EXEC") != "1":
        return "Safety Block: Live cloud model execution via MCP requires PIWD005_ALLOW_MODEL_EXEC=1 (or use privacy_mode='local_only' / super-dev model-route --execute in CLI)."
    tier = "mutating" if execute else "read"
    return audit_log.audited_call(
        "super_model_route",
        tier,
        super_engine.super_model_route,
        task_complexity=task_complexity,
        requires_tools=requires_tools,
        min_context=min_context,
        privacy_mode=privacy_mode,
        preferred_provider=preferred_provider,
        prompt=prompt,
        system=system,
        execute=execute,
        max_cost_per_1m_out=max_cost_per_1m_out,
        auto_escalate=auto_escalate,
    )


@server.tool()
def super_context(path: str = ".") -> str:
    """Codebase map: git branch, recent commits, stacks, entrypoints, and non-secret env template keys."""
    ok, msg = security_guard.validate_dir_or_file(path)
    return audit_log.audited_call("super_context", "read", super_engine.super_context, msg, target=path) if ok else msg


@server.tool()
def super_verify(path: str = ".", run_tests: bool = False) -> str:
    """Run heuristic/AST SAST + PHP/Python syntax + native linters + gated optional test execution."""
    ok, msg = security_guard.validate_dir_or_file(path)
    if not ok:
        return msg
    if run_tests:
        blk = audit_log.require_approval("super_verify --run-tests", approval_env="PIWD005_ALLOW_MCP_TEST_EXEC")
        if blk:
            return blk
    tier = "mutating" if run_tests else "verify"
    return audit_log.audited_call("super_verify", tier, super_engine.super_verify, msg, run_tests=run_tests, approve_tests=run_tests, target=path)


@server.tool()
def super_sec_audit(path: str = ".") -> str:
    """Run static pattern + Python AST security scan with explicit file coverage and error reporting."""
    ok, msg = security_guard.validate_dir_or_file(path)
    return audit_log.audited_call("super_sec_audit", "verify", super_engine.super_sec_audit, msg, target=path) if ok else msg


@server.tool()
def super_web_capture(url: str, viewport: str = "desktop", output: Optional[str] = None, wait_ms: int = 3000) -> str:
    """Capture single-viewport Playwright screenshot with egress filtering and detect WSOD or console/page errors."""
    return audit_log.audited_call("super_web_capture", "network", super_engine.super_web_capture, url, output=output, viewport=viewport, wait_ms=_bound_wait(wait_ms), target=url)


@server.tool()
def super_web_audit(url: str, out_docx: Optional[str] = None, wait_ms: int = 2000) -> str:
    """Run Desktop+Tablet+Mobile Playwright QA with timing, 4xx/5xx, automated a11y screening, and optional .docx report."""
    return audit_log.audited_call("super_web_audit", "network", super_engine.super_web_audit, url, out_docx=out_docx, wait_ms=_bound_wait(wait_ms), target=url)


@server.tool()
def super_api_test(url: str, method: str = "GET", data: Optional[str] = None) -> str:
    """Test a single HTTP API endpoint (read-only by default, redirect-validated, byte-capped) for status and latency."""
    return audit_log.audited_call("super_api_test", "network", super_engine.super_api_test, url, method=method, data=data, target=url)


@server.tool()
def super_api_suite(base_url: str, endpoints: Optional[str] = None) -> str:
    """Probe OpenAPI /openapi.json GET routes or comma-separated endpoints for 5xx and latency."""
    return audit_log.audited_call("super_api_suite", "network", super_engine.super_api_suite, base_url, endpoints=endpoints, target=base_url)


@server.tool()
def super_slo_probe(url: str, requests_count: int = 10, p95_budget_ms: int = 500) -> str:
    """Measure empirical p50/p95/p99 HTTP latency and error rate against an endpoint (1..100 requests)."""
    n = max(1, min(int(requests_count), 100))
    return audit_log.audited_call("super_slo_probe", "network", super_engine.super_slo_probe, url, requests_count=n, p95_budget_ms=max(1, int(p95_budget_ms)), target=url)


@server.tool()
def super_git_audit(path: str = ".") -> str:
    """Scan unstaged/staged git diffs and untracked files for secrets, conflict markers, and debug leftovers."""
    ok, msg = security_guard.validate_dir_or_file(path)
    return audit_log.audited_call("super_git_audit", "verify", super_engine.super_git_audit, msg, target=path) if ok else msg


@server.tool()
def super_diff_risk(path: str = ".") -> str:
    """Analyze git diff blast radius & risk score (LOW/MEDIUM/HIGH/CRITICAL) and recommend checks."""
    ok, msg = security_guard.validate_dir_or_file(path)
    return audit_log.audited_call("super_diff_risk", "read", super_engine.super_diff_risk, msg, target=path) if ok else msg


@server.tool()
def super_ops_audit(path: str = ".") -> str:
    """Audit Dockerfile, docker-compose, and .env tracking for DevOps/SRE hygiene."""
    ok, msg = security_guard.validate_dir_or_file(path)
    return audit_log.audited_call("super_ops_audit", "verify", super_engine.super_ops_audit, msg, target=path) if ok else msg


@server.tool()
def super_db_check(target: str = "", dsn_env: str = "PIWD005_DB_DSN") -> str:
    """Diagnostic read-only inspection of a SQLite file or PostgreSQL DB (prefer PIWD005_DB_DSN env var over inline passwords)."""
    return audit_log.audited_call("super_db_check", "verify", super_engine.super_db_check, target, dsn_env=dsn_env, _block_inline_secret=True, target=dsn_env)


@server.tool()
def super_route(task: str, target_path: str = ".", limit: int = 5) -> str:
    """Recommend the top matching skills, MCP/CLI tools, and model tier for a given task and repository."""
    return audit_log.audited_call("super_route", "read", super_engine.super_route, task, target_path=target_path, limit=limit, target=target_path)


@server.tool()
def super_audit_report(path: str = ".", out_docx: Optional[str] = None, url: Optional[str] = None, run_tests: bool = False) -> str:
    """Run Context + Verify + Ops + Git (+ optional Web Screening) and build .docx report."""
    ok, msg = security_guard.validate_dir_or_file(path)
    if not ok:
        return msg
    if run_tests:
        blk = audit_log.require_approval("super_audit_report --run-tests", approval_env="PIWD005_ALLOW_MCP_TEST_EXEC")
        if blk:
            return blk
    return audit_log.audited_call("super_audit_report", "mutating", super_engine.super_audit_report, msg, out_docx=out_docx, url=url, run_tests=run_tests, approve_tests=run_tests, target=path)


@server.tool()
def super_ask(
    question: str,
    target_path: str = ".",
    task_complexity: str = "balanced",
    privacy_mode: str = "standard",
    preferred_provider: str = "",
    execute: bool = False,
    compact: bool = False,
    auto_escalate: bool = False,
) -> str:
    """Answer or prepare a prompt grounded in project intelligence, global preferences, and semantic memories."""
    ok, msg = security_guard.validate_dir_or_file(target_path)
    if not ok:
        return msg
    if execute and privacy_mode != "local_only" and os.environ.get("PIWD005_ALLOW_MODEL_EXEC") != "1":
        return "Safety Block: Live cloud model execution via MCP requires PIWD005_ALLOW_MODEL_EXEC=1 (or pass execute=False / privacy_mode='local_only')."
    tier = "mutating" if execute else "read"
    return audit_log.audited_call(
        "super_ask",
        tier,
        super_engine.super_ask,
        question,
        target_path=msg,
        task_complexity=task_complexity,
        privacy_mode=privacy_mode,
        preferred_provider=preferred_provider,
        execute=execute,
        dry_run=not execute,
        compact=compact,
        auto_escalate=auto_escalate,
        target=msg,
    )


@server.tool()
def super_blueprint(
    name: str,
    blueprint_type: str = "fullstack",
    stack: str = "FastAPI + React + PostgreSQL",
    target_path: Optional[str] = None,
) -> str:
    """Generate a stack-aware Architectural Pre-Flight Blueprint (C4, ER model, state machine, API matrix)."""
    return audit_log.audited_call("super_blueprint", "read", super_engine.super_blueprint, name, blueprint_type=blueprint_type, stack=stack, target_path=target_path, target=name)


@server.tool()
def super_test_gen(source_file: str, output_path: Optional[str] = None) -> str:
    """Generate starter unit test skeletons for Python (pytest), PHP (Laravel/PHPUnit), or TypeScript/JS."""
    if output_path:
        blk = audit_log.require_approval("super_test_gen write", approval_env="PIWD005_APPROVE_MUTATING")
        if blk:
            return blk
    return audit_log.audited_call("super_test_gen", "mutating" if output_path else "read", super_engine.super_test_gen, source_file, output_path=output_path, target=source_file)


if __name__ == "__main__":
    server.run()
