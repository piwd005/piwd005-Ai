#!/usr/bin/env python3
"""
Odoo AI Developer MCP Server
Thin MCP facade delegating to optional `odoo_engines/` submodules and guarded by `piwd005_core`.
"""

import os
import sys
from typing import Optional

from mcp.server.mcpserver import MCPServer

_CUR_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_CUR_DIR))
for _p in reversed((
    _CUR_DIR,
    os.path.join(os.path.dirname(_CUR_DIR), "super-dev"),
    os.path.join(_REPO_ROOT, "src"),
)):
    if os.path.isdir(_p):
        if _p in sys.path:
            sys.path.remove(_p)
        sys.path.insert(0, _p)
for _fb in (
    os.path.expanduser("~/.gemini/config/plugins/super-dev"),
    os.path.expanduser("~/.local/share/piwd005-ai/src"),
):
    if os.path.isdir(_fb) and _fb not in sys.path:
        sys.path.append(_fb)

from odoo_engines import generators, runtime_tools, static_tools  # noqa: E402
from piwd005_core import audit_log  # noqa: E402

server = MCPServer("odoo-dev")

# Backward-compatible helper exports
_resolve_contained_path = static_tools._resolve_contained_path
_connect_odoo_rpc = runtime_tools._connect_odoo_rpc
_odoo_model_inspect_impl = runtime_tools._odoo_model_inspect_impl
_odoo_capture_page_impl = runtime_tools._odoo_capture_page_impl
_odoo_audit_database_impl = runtime_tools._odoo_audit_database_impl


@server.tool()
def odoo_pylint(path: str) -> str:
    """Run pylint with pylint-odoo plugin on an authorized Python file or module directory."""
    return audit_log.audited_call("odoo_pylint", "verify", static_tools.odoo_pylint, path, target=path)


@server.tool()
def odoo_validate_manifest(manifest_path: str) -> str:
    """Validate an authorized Odoo __manifest__.py file for syntax, required keys, and contained file references."""
    return audit_log.audited_call("odoo_validate_manifest", "read", static_tools.odoo_validate_manifest, manifest_path, target=manifest_path)


@server.tool()
def odoo_validate_xml(xml_path: str) -> str:
    """Validate Odoo XML view/data files for well-formedness, tag deprecations, and XPath syntax compilation."""
    return audit_log.audited_call("odoo_validate_xml", "read", static_tools.odoo_validate_xml, xml_path, target=xml_path)


@server.tool()
def odoo_version_compat_check(path: str, target_version: str = "18.0") -> str:
    """Static heuristic scan of Python/XML/JS code for cross-version breaking changes and deprecated APIs."""
    return audit_log.audited_call("odoo_version_compat_check", "read", static_tools.odoo_version_compat_check, path, target_version=target_version, target=path)


@server.tool()
def odoo_rpc_ping(host: str = "localhost", port: int = 8069, protocol: str = "jsonrpc") -> str:
    """Connect to an approved Odoo instance via OdooRPC to verify connectivity, server version, and databases."""
    return audit_log.audited_call("odoo_rpc_ping", "read", runtime_tools.odoo_rpc_ping, host=host, port=port, protocol=protocol, target=f"{host}:{port}")


@server.tool()
def odoo_model_inspect(model_name: str, db: str, host: str = "localhost", port: int = 8069) -> str:
    """Query live field definitions for an Odoo model on an approved instance (authenticates via ODOO_UAT_USER/ODOO_UAT_PASSWORD env vars)."""
    return audit_log.audited_call("odoo_model_inspect", "read", runtime_tools._odoo_model_inspect_impl, model_name=model_name, db=db, host=host, port=port, target=f"{host}:{port}/{db}/{model_name}")


@server.tool()
def odoo_read_file(file_path: str, max_rows: int = 20, max_pages: int = 15) -> str:
    """Read, parse, and summarize approved workspace business files (PDF, Excel, Word, CSV, images, text)."""
    return audit_log.audited_call("odoo_read_file", "read", static_tools.odoo_read_file, file_path, max_rows=max_rows, max_pages=max_pages, target=file_path)


@server.tool()
def odoo_scaffold_module(addon_name: str, target_dir: str = ".", odoo_version: str = "19.0", model_name: str = "") -> str:
    """Scaffold a production-grade Odoo 19/20 addon module with models, views, security, and tests."""
    blk = audit_log.require_approval("odoo_scaffold_module", approval_env="PIWD005_APPROVE_MUTATING")
    if blk:
        return blk
    return audit_log.audited_call("odoo_scaffold_module", "mutating", generators.odoo_scaffold_module, addon_name=addon_name, target_dir=target_dir, odoo_version=odoo_version, model_name=model_name, target=addon_name)


@server.tool()
def odoo_capture_page(
    url: str = "http://localhost:8069",
    database: Optional[str] = None,
    action_url: Optional[str] = None,
    output_path: Optional[str] = None,
    wait_time_ms: int = 3000,
    full_page: bool = True,
    viewport_width: int = 1440,
    viewport_height: int = 900,
) -> str:
    """Capture a screenshot of an Odoo view/page and check for visual or JS console errors (uses ODOO_UAT_USER/ODOO_UAT_PASSWORD env vars if login is needed)."""
    return audit_log.audited_call(
        "odoo_capture_page",
        "read",
        runtime_tools._odoo_capture_page_impl,
        url=url,
        database=database,
        action_url=action_url,
        output_path=output_path,
        wait_time_ms=wait_time_ms,
        full_page=full_page,
        viewport_width=viewport_width,
        viewport_height=viewport_height,
        target=url,
    )


@server.tool()
def odoo_audit_file(file_path: str) -> str:
    """Perform deep static, AST, and semantic inspection of an individual Python, XML, or CSV file in an Odoo module."""
    return audit_log.audited_call("odoo_audit_file", "read", static_tools.odoo_audit_file, file_path, target=file_path)


@server.tool()
def odoo_audit_module_folder(path: str) -> str:
    """Audit an entire Odoo addon module folder or addons directory for architectural integrity."""
    return audit_log.audited_call("odoo_audit_module_folder", "read", static_tools.odoo_audit_module_folder, path, target=path)


@server.tool()
def odoo_audit_database(db: str, host: str = "localhost", port: int = 5432, rpc_port: int = 8069) -> str:
    """Audit an Odoo PostgreSQL database for missing FK indexes, orphaned XML IDs, and ledger balance (reads ODOO_DB_USER/ODOO_DB_PASSWORD env vars)."""
    return audit_log.audited_call("odoo_audit_database", "read", runtime_tools._odoo_audit_database_impl, db=db, host=host, port=port, rpc_port=rpc_port, target=f"{host}:{port}/{db}")


@server.tool()
def odoo_pre_upgrade_audit(path: str) -> str:
    """Run the complete Pre-Upgrade Safety Gate (Stage 1) on an Odoo module."""
    return audit_log.audited_call("odoo_pre_upgrade_audit", "verify", static_tools.odoo_pre_upgrade_audit, path, target=path)


@server.tool()
def odoo_doctor(host: str = "localhost", rpc_port: int = 8069) -> str:
    """Run an automated self-diagnostic check on the developer workstation and Odoo environment."""
    return audit_log.audited_call("odoo_doctor", "read", runtime_tools.odoo_doctor, host=host, rpc_port=rpc_port, target=f"{host}:{rpc_port}")


@server.tool()
def odoo_docgen(module_path: str, output_path: Optional[str] = None, overwrite: bool = False) -> str:
    """Auto-generate technical markdown documentation for an authorized Odoo module without overwriting README.md by default."""
    blk = audit_log.require_approval("odoo_docgen", approval_env="PIWD005_APPROVE_MUTATING")
    if blk:
        return blk
    return audit_log.audited_call("odoo_docgen", "mutating", generators.odoo_docgen, module_path, output_path=output_path, overwrite=overwrite, target=module_path)


@server.tool()
def odoo_generate_tests(model_path: str, output_path: Optional[str] = None, overwrite: bool = False) -> str:
    """Auto-generate Odoo TransactionCase unit tests matching the model's real AST fields, states, and action methods."""
    blk = audit_log.require_approval("odoo_generate_tests", approval_env="PIWD005_APPROVE_MUTATING")
    if blk:
        return blk
    return audit_log.audited_call("odoo_generate_tests", "mutating", generators.odoo_generate_tests, model_path, output_path=output_path, overwrite=overwrite, target=model_path)


if __name__ == "__main__":
    server.run(transport="stdio")
