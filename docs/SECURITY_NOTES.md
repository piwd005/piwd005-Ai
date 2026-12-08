# Security Architecture & Trust Boundaries

## Overview
`piwd005-Ai` bundles two local MCP servers (`odoo-dev` and `super-dev`), CLI utilities (`bin/odoo-dev`, `bin/super-dev`), and markdown engineering skills/directives.

## Bundled Runtime Capabilities & Attack Surface
Unlike instruction-only repositories, the `plugins/` runtime tools interact with:
1. **Local Filesystem**: Static analysis (`pylint-odoo` with `--rcfile=/dev/null`), XML/manifest checks, and document parsing (`odoo_read_file`).
2. **Odoo JSON-RPC (`odoorpc`)**: Live connectivity and model metadata queries (`odoo_rpc_ping`, `odoo_model_inspect`).
3. **PostgreSQL (`psycopg2-binary`)**: Read-only catalog diagnostics (`odoo_audit_database`, `super_db_check`) using `default_transaction_read_only=on` and `statement_timeout=10000`.
4. **Playwright Headless Chromium**: Multi-viewport visual checks and Odoo page screenshots (`odoo_capture_page`, `super_web_capture`, `super_web_audit`).
5. **HTTP Clients (`urllib`)**: Read-only API probes and latency checks (`super_api_test`, `super_api_suite`, `super_slo_probe`).

## Enforced Controls (`plugins/super-dev/security_guard.py`)
- **Workspace Containment**: Reads and writes are restricted to canonical approved workspace roots (`cwd`, `~/Documents`, `~/piwd005-Ai`, `~/prierp*`, or scoped `PIWD005_ALLOWED_ROOTS`). Shared `/tmp`, `$HOME`, and `/` are never trusted by default. Internal artifacts use a private `0700` session directory (`get_private_tmp_dir()`).
- **Sensitive File & Directory Protection**: Unconditionally blocks `.ssh`, `.aws`, `.gnupg`, `.kube`, `.docker`, `.git`, `~/.gemini/config`, `odoo.conf`, `.odoorc`, `*.env` (except `.env.example`/`.env.sample`), `.npmrc`, `.pypirc`, `.git-credentials`, `*_history`, private keys, and certificates. `odoo_read_file` additionally enforces an explicit extension allowlist.
- **Bounded & Atomic I/O**: `read_bounded_text` opens with `O_NOFOLLOW`, `fstat`, and streaming 10 MB caps. `atomic_write_text` uses `O_EXCL` for new files or temp-file + `os.fsync` + `os.replace`.
- **SSRF & Egress Protections**: Blocks non-`http`/`https` URLs, metadata hosts, link-local/private/CGNAT (`100.64.0.0/10`) and IPv4-mapped IPv6 addresses, strips `Authorization`/`Cookie`/`Proxy-Authorization` headers on cross-host redirects, and installs Playwright network route filtering (`install_playwright_egress_guard`).
- **Localhost Default Policy**: `PIWD005_ALLOW_LOCAL` defaults to `1` to support local Odoo/dev servers; set `PIWD005_ALLOW_LOCAL=0` in untrusted environments.
- **Credentials & Redaction**: CLI and MCP tools read `ODOO_UAT_USER`/`ODOO_UAT_PASSWORD` from environment variables rather than hardcoding defaults. `redact_secrets()` masks common keys, tokens, JWTs, quoted secrets, and DB URLs on a best-effort basis.
- **Gated Native Test Execution**: `super_verify(run_tests=True)` via MCP is blocked unless `PIWD005_ALLOW_MCP_TEST_EXEC=1` and executes with a minimal scrubbed environment.

## Residual Limitations
- `safe_http_request` validates hostnames before connecting and on each redirect hop at the Python layer; full DNS-rebinding immunity requires OS-level egress firewalling or network namespaces.
- Native test execution runs under the host user unless invoked inside a container/sandbox.
- Static SAST (`super_sec_audit`) combines Python AST inspection with regex signatures and does not perform cross-file taint tracking.
