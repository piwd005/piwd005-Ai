#!/usr/bin/env python3
"""Universal Super-Dev Polyglot MCP Server (17 automated tools across all stacks)."""

import os
import sys
from typing import Optional
from mcp.server.mcpserver import MCPServer

CUR_DIR = os.path.dirname(os.path.abspath(__file__))
if CUR_DIR not in sys.path:
    sys.path.insert(0, CUR_DIR)

import super_engine

server = MCPServer("super-dev")


@server.tool()
def super_doctor() -> str:
    """Run polyglot workstation diagnostic check (Python, Node, PHP, Composer, Playwright, DB, Git, Skills)."""
    return super_engine.super_doctor()


@server.tool()
def super_discover(path: str = ".") -> str:
    """Auto-detect project stacks (Odoo, Laravel, Next/React, Python, Android), configs, and test commands."""
    return super_engine.super_discover(path)


@server.tool()
def super_context(path: str = ".") -> str:
    """Zero-guesswork polyglot codebase map (git branch, commits, stacks, entrypoints, env key names)."""
    return super_engine.super_context(path)


@server.tool()
def super_verify(path: str = ".", run_tests: bool = False) -> str:
    """Run deterministic SAST + PHP/Python syntax + native linters + optional test suite execution."""
    if run_tests and os.environ.get("PIWD005_ALLOW_MCP_TEST_EXEC") != "1":
        return "Safety Block: Executing repository test suites via MCP requires PIWD005_ALLOW_MCP_TEST_EXEC=1 (or run super-dev verify --test directly in CLI)."
    return super_engine.super_verify(path, run_tests=run_tests)


@server.tool()
def super_sec_audit(path: str = ".") -> str:
    """Run Universal SAST security audit (OWASP Top 10, SQLi, XSS, eval/shell, hardcoded secrets)."""
    return super_engine.super_sec_audit(path)


@server.tool()
def super_web_capture(url: str, viewport: str = "desktop", output: Optional[str] = None, wait_ms: int = 3000) -> str:
    """Capture single-viewport Playwright screenshot and detect WSOD or console/page errors."""
    return super_engine.super_web_capture(url, output=output, viewport=viewport, wait_ms=wait_ms)


@server.tool()
def super_web_audit(url: str, out_docx: Optional[str] = None, wait_ms: int = 2000) -> str:
    """Run Desktop+Tablet+Mobile Playwright QA with timing, 4xx/5xx, WCAG a11y checks, and optional .docx report."""
    return super_engine.super_web_audit(url, out_docx=out_docx, wait_ms=wait_ms)


@server.tool()
def super_api_test(url: str, method: str = "GET", data: Optional[str] = None) -> str:
    """Test a single HTTP API endpoint for status code, latency, and JSON validity."""
    return super_engine.super_api_test(url, method=method, data=data)


@server.tool()
def super_api_suite(base_url: str, endpoints: Optional[str] = None) -> str:
    """Probe OpenAPI /openapi.json GET routes or comma-separated endpoints for 5xx and latency."""
    return super_engine.super_api_suite(base_url, endpoints=endpoints)


@server.tool()
def super_slo_probe(url: str, requests_count: int = 10, p95_budget_ms: int = 500) -> str:
    """Measure empirical p50/p95/p99 HTTP latency and error rate against an endpoint."""
    return super_engine.super_slo_probe(url, requests_count=requests_count, p95_budget_ms=p95_budget_ms)


@server.tool()
def super_git_audit(path: str = ".") -> str:
    """Scan git diff for secrets, conflict markers, and debug leftovers."""
    return super_engine.super_git_audit(path)


@server.tool()
def super_diff_risk(path: str = ".") -> str:
    """Analyze git diff blast radius & risk score (LOW/MEDIUM/HIGH/CRITICAL) and recommend checks."""
    return super_engine.super_diff_risk(path)


@server.tool()
def super_ops_audit(path: str = ".") -> str:
    """Audit Dockerfile, docker-compose, and .env tracking for DevOps/SRE hygiene."""
    return super_engine.super_ops_audit(path)


@server.tool()
def super_db_check(target: str) -> str:
    """Inspect a SQLite file or PostgreSQL DSN for unindexed foreign keys and lock contention."""
    return super_engine.super_db_check(target)


@server.tool()
def super_audit_report(path: str = ".", out_docx: Optional[str] = None, url: Optional[str] = None, run_tests: bool = False) -> str:
    """Run unified Context + Verify + Ops + Git (+ optional Web QA) and build executive .docx report."""
    if run_tests and os.environ.get("PIWD005_ALLOW_MCP_TEST_EXEC") != "1":
        return "Safety Block: Executing repository test suites via MCP requires PIWD005_ALLOW_MCP_TEST_EXEC=1."
    return super_engine.super_audit_report(path, out_docx=out_docx, url=url, run_tests=run_tests)


@server.tool()
def super_blueprint(name: str, blueprint_type: str = "fullstack", stack: str = "FastAPI + React + PostgreSQL") -> str:
    """Generate an Architectural Pre-Flight Blueprint (C4, ER model, state machine, API matrix)."""
    return super_engine.super_blueprint(name, blueprint_type=blueprint_type, stack=stack)


@server.tool()
def super_test_gen(source_file: str, output_path: Optional[str] = None) -> str:
    """Generate starter unit tests for Python (pytest), PHP (Laravel/PHPUnit), or TypeScript/JS."""
    return super_engine.super_test_gen(source_file, output_path=output_path)


if __name__ == "__main__":
    server.run()
