#!/usr/bin/env python3
"""
Universal Super-AI Developer Engine Facade (piwd005-Ai).
Delegates cleanly to modular engines in `src/piwd005_core/`.
"""

import importlib.util
import json
import os
import sys
from typing import Dict, Optional

_CUR_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_CUR_DIR))
for _p in reversed((
    _CUR_DIR,
    os.path.join(_REPO_ROOT, "src"),
)):
    if os.path.isdir(_p):
        if _p in sys.path:
            sys.path.remove(_p)
        sys.path.insert(0, _p)
_FB_SRC = os.path.expanduser("~/.local/share/piwd005-ai/src")
if os.path.isdir(_FB_SRC) and _FB_SRC not in sys.path:
    sys.path.append(_FB_SRC)

import security_guard  # noqa: E402, F401
from piwd005_core import (  # noqa: E402
    api_probe,
    ask,
    design,
    intelligence,
    memory,  # noqa: F401
    providers,
    router,
    sast,
    verifier,
    web_qa,
)

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    sync_playwright = None
    PLAYWRIGHT_AVAILABLE = False

PSYCOPG2_AVAILABLE = importlib.util.find_spec("psycopg2") is not None
SecurityVisitor = sast.SecurityVisitor


def super_doctor() -> str:
    return verifier.super_doctor()


def super_sec_audit(target_path: str) -> str:
    return sast.run_sec_audit(target_path)


def super_web_capture(url: str, output: Optional[str] = None, viewport: str = "desktop", wait_ms: int = 3000) -> str:
    pw_fn = sync_playwright if PLAYWRIGHT_AVAILABLE else None
    return web_qa.super_web_capture(url, output=output, viewport=viewport, wait_ms=wait_ms, sync_playwright_fn=pw_fn)


def super_web_audit(
    url: str,
    out_docx: Optional[str] = None,
    wait_ms: int = 2000,
    shot_dir: Optional[str] = None,
    no_url_db: bool = False,
    issues_only: bool = False,
) -> str:
    pw_fn = sync_playwright if PLAYWRIGHT_AVAILABLE else None
    return web_qa.super_web_audit(
        url,
        out_docx=out_docx,
        wait_ms=wait_ms,
        shot_dir=shot_dir,
        sync_playwright_fn=pw_fn,
        no_url_db=no_url_db,
        issues_only=issues_only,
    )


def super_uat_verify(
    results_json_path: str,
    docx_path: str,
    shot_dir: Optional[str] = None,
    no_url_db: bool = False,
    forbidden_terms: Optional[list[str]] = None,
) -> tuple[bool, list[str]]:
    return web_qa.super_uat_verify(
        results_json_path,
        docx_path,
        shot_dir=shot_dir,
        no_url_db=no_url_db,
        forbidden_terms=forbidden_terms,
    )


def super_api_test(url: str, method: str = "GET", headers: Optional[Dict[str, str]] = None, data: Optional[str] = None, allow_mutating: bool = False) -> str:
    return api_probe.super_api_test(url, method=method, headers=headers, data=data, allow_mutating=allow_mutating)


def super_api_suite(base_url: str, endpoints: Optional[str] = None, allow_mutating: bool = False, allow_4xx: bool = False) -> str:
    return api_probe.super_api_suite(base_url, endpoints=endpoints, allow_mutating=allow_mutating, allow_4xx=allow_4xx)


def super_slo_probe(url: str, requests_count: int = 10, p95_budget_ms: int = 500) -> str:
    return api_probe.super_slo_probe(url, requests_count=requests_count, p95_budget_ms=p95_budget_ms)


def super_blueprint(name: str, blueprint_type: str = "fullstack", stack: str = "FastAPI + React + PostgreSQL", target_path: Optional[str] = None) -> str:
    return design.super_blueprint(name, blueprint_type=blueprint_type, stack=stack, target_path=target_path)


def super_php_scaffold(framework: str, component_type: str, name: str, output_dir: Optional[str] = None, overwrite: bool = False) -> str:
    return design.super_php_scaffold(framework, component_type, name, output_dir=output_dir, overwrite=overwrite)


def super_test_gen(source_file: str, output_path: Optional[str] = None) -> str:
    return design.super_test_gen(source_file, output_path=output_path)


def super_audit_report(
    target_path: str = ".",
    out_docx: Optional[str] = None,
    url: Optional[str] = None,
    run_tests: bool = False,
    no_url_db: bool = False,
    issues_only: bool = False,
    approve_tests: bool = False,
) -> str:
    pw_fn = sync_playwright if PLAYWRIGHT_AVAILABLE else None
    return design.super_audit_report(
        target_path=target_path,
        out_docx=out_docx,
        url=url,
        run_tests=run_tests,
        sync_playwright_fn=pw_fn,
        no_url_db=no_url_db,
        issues_only=issues_only,
        approve_tests=approve_tests,
    )


def super_discover(target_path: str = ".") -> str:
    return json.dumps(intelligence.discover_project(target_path), indent=2)


def super_intelligence(target_path: str = ".") -> str:
    return json.dumps(intelligence.analyze_project_intelligence(target_path), indent=2)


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
    """Compute a provider-independent routing plan or invoke configured provider adapters when execute=True."""
    orch = providers.ProviderOrchestrator()
    if execute and prompt.strip():
        result = orch.invoke_model(
            prompt=prompt,
            system=system,
            task_complexity=task_complexity,
            privacy_mode=privacy_mode,
            preferred_provider=preferred_provider,
            max_cost_per_1m_out=max_cost_per_1m_out,
            auto_escalate=auto_escalate,
        )
        return json.dumps(result, indent=2)
    plan = orch.select_chain(
        task_complexity=task_complexity,
        requires_tools=requires_tools,
        min_context=int(min_context),
        privacy_mode=privacy_mode,
        preferred_provider=preferred_provider,
        max_cost_per_1m_out=max_cost_per_1m_out,
    )
    return json.dumps(plan, indent=2)


def super_ask(
    question: str,
    target_path: str = ".",
    task_complexity: str = "balanced",
    privacy_mode: str = "standard",
    preferred_provider: str = "",
    execute: bool = True,
    dry_run: bool = False,
    compact: bool = False,
    auto_escalate: bool = False,
) -> str:
    return ask.super_ask(
        question=question,
        target_path=target_path,
        task_complexity=task_complexity,
        privacy_mode=privacy_mode,
        preferred_provider=preferred_provider,
        execute=execute,
        dry_run=dry_run,
        compact=compact,
        auto_escalate=auto_escalate,
    )


def super_verify(target_path: str = ".", run_tests: bool = False, approve_tests: bool = False) -> str:
    return verifier.super_verify(target_path=target_path, run_tests=run_tests, approve_tests=approve_tests)


def super_git_audit(target_path: str = ".") -> str:
    return verifier.super_git_audit(target_path=target_path)


def super_ops_audit(target_path: str = ".") -> str:
    return verifier.super_ops_audit(target_path=target_path)


def super_diff_risk(target_path: str = ".") -> str:
    return verifier.super_diff_risk(target_path=target_path)


def super_db_check(target: str = "", dsn_env: str = "PIWD005_DB_DSN", _block_inline_secret: bool = False) -> str:
    return verifier.super_db_check(target=target, dsn_env=dsn_env, _block_inline_secret=_block_inline_secret)


def super_context(target_path: str = ".") -> str:
    return verifier.super_context(target_path=target_path)


def super_route(task: str, target_path: str = ".", limit: int = 5) -> str:
    return router.route_task(task, target_path=target_path, limit=limit)
