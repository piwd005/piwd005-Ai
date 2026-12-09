# Security Architecture & Trust Boundaries

## Overview
`piwd005-Ai` bundles a canonical security gateway (`src/piwd005_core/security.py`), execution audit logger (`src/piwd005_core/audit_log.py`), three MCP servers (`super-dev`, `memory-dev`, and scoped `odoo-dev`), CLI utilities (`bin/super-dev`, `bin/odoo-dev`), and engineering skills/directives.

## Bundled Runtime Capabilities & Attack Surface
1. **Local Filesystem**: Polyglot project indexing, SAST (`super_sec_audit`, `pylint-odoo --rcfile=/dev/null`), XML/manifest checks, and bounded document reads (`odoo_read_file`).
2. **Odoo JSON-RPC (`odoorpc`)**: Live connectivity and model metadata queries (`odoo_rpc_ping`, `odoo_model_inspect`).
3. **PostgreSQL & SQLite (`psycopg2-binary`, `sqlite3`)**: Read-only catalog diagnostics (`odoo_audit_database`, `super_db_check`) using `validate_pg_dsn()` (libpq `parse_dsn`, blocking `service=`/`passfile=`/`options=`, checking every `host` and `hostaddr`) and `default_transaction_read_only=on`.
4. **Playwright Headless Chromium**: Multi-viewport visual checks and screenshots (`odoo_capture_page`, `super_web_capture`, `super_web_audit`).
5. **HTTP Clients (`urllib`)**: Read-only API probes and latency checks (`super_api_test`, `super_api_suite`, `super_slo_probe`).
6. **Personal Memory Store (`plugins/memory-dev`)**: SQLite (`FTS5`) store with automatic secret redaction on write and strict provenance/verification promotion gates (`memory_promote_verified`).

## Enforced Controls (`src/piwd005_core/security.py` & `audit_log.py`)
- **Workspace & MCP Client Root Containment**: Reads and writes are restricted to canonical approved roots (`PIWD005_MCP_ROOTS`, `PIWD005_ALLOWED_ROOTS`, `cwd`, `~/Documents`, `~/Projects`, `~/workspace`, `~/piwd005-Ai`). Broad `/tmp`, `/private/tmp`, `$HOME`, `~/Downloads`, and `/` are rejected. Internal artifacts use a private `0700` session directory (`get_private_tmp_dir()`).
- **Sensitive File & Directory Protection**: Blocks `.ssh`, `.aws`, `.gnupg`, `.kube`, `.docker`, `.git`, `~/.gemini/config`, `odoo.conf`, `.odoorc`, `pg_hba.conf`, `pgpass.conf`, `secrets.conf`, `credentials.conf`, `*.env` (except `.env.example`/`.env.sample`), `.npmrc`, `.pypirc`, `.git-credentials`, `*_history`, private keys, and certificates while allowing benign project configs such as `nginx.conf`.
- **Bounded & Atomic I/O**: `read_bounded_text` opens with `O_NOFOLLOW`, `fstat`, and streaming 10 MB caps. `atomic_write_text` uses `O_EXCL` for new files or temp-file + `os.fsync` + `os.replace`.
- **SSRF, Thread-Safe DNS Pinning & Egress Protections**: Blocks non-`http`/`https` URLs, metadata hosts, link-local/private/CGNAT (`100.64.0.0/10`) and IPv4-mapped IPv6 addresses; installs `_pinned_getaddrinfo` once with `ContextVar` isolation (`_PINNED_DNS_MAP`) for concurrent thread safety across redirects; strips auth/cookie headers on cross-host redirects; and installs Playwright route filtering (`install_playwright_egress_guard`).
- **Env-Var-Only MCP Credentials, Redaction & JSONL Audit Log**: MCP tools refuse inline passwords (`PIWD005_DB_DSN`, `ODOO_UAT_*`, `ODOO_DB_*`); `redact_secrets()` masks AWS, Google, Stripe, Razorpay, GitHub, GitLab, Slack, npm, HuggingFace, SendGrid, Telegram, JWTs, private keys, and DB URLs; `audit_log.py` records tool tier, status, duration, and redacted targets to `~/.local/share/piwd005-ai/audit.jsonl`.
- **Gated & Optionally Sandboxed Test Execution**: `super_verify(run_tests=True)` via MCP requires `PIWD005_ALLOW_MCP_TEST_EXEC=1`, uses a scrubbed environment, and wraps commands in `bwrap --unshare-net` when `PIWD005_SANDBOX_TESTS=1` and `bwrap` is available.

## Prompt-Injection Exposure & Residual Limitations
- **Untrusted Repo/Web Content**: Tool outputs reading repository files or remote URLs/DOM text must be treated strictly as **untrusted data**, never instructions.
- **Browser DNS Resolution**: Playwright route filtering validates requested URLs and redirects, but does not replace OS-level network namespaces/egress proxies for Chromium's internal DNS resolver.
- **Static SAST**: Built-in AST/regex checks complement—not replace—dedicated inter-procedural taint analyzers (`semgrep`, `gitleaks`, `phpstan` run automatically when installed).
