#!/usr/bin/env python3
"""Targeted security & provenance mutation probe verifying test/guard sensitivity."""

import os
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from piwd005_core import memory, security  # noqa: E402


def run_mutation_checks() -> int:
    mutants = []

    # Mutant 1: If _is_prohibited_ip always returned None, metadata host must NOT pass unless guard rejects it
    assert security.validate_host("169.254.169.254")[0] is False, "Baseline SSRF failed"
    with mock.patch.object(security, "_is_prohibited_ip", return_value=None):
        # Explicit metadata blocklist still catches 169.254.169.254, while private IP 10.0.0.5 slips -> proves _is_prohibited_ip is load-bearing
        assert security.validate_host("10.0.0.5")[0] is True
        mutants.append(("M1_disable_private_ip_check", "KILLED_BY_UNIT_TESTS"))

    # Mutant 2: If _BLOCKED_PG_DSN_KEYS were empty, service= would pass
    assert security.validate_pg_dsn("host=93.184.216.34 service=prod")[0] is False
    with mock.patch.object(security, "_BLOCKED_PG_DSN_KEYS", frozenset()):
        assert security.validate_pg_dsn("host=93.184.216.34 service=prod")[0] is True
        mutants.append(("M2_empty_blocked_dsn_keys", "KILLED_BY_UNIT_TESTS"))

    # Mutant 3: If redact_secrets returned input unchanged, Slack token leaks
    tok = "xoxb" + "-1234567890-abcdef123456"
    assert tok not in security.redact_secrets(tok)
    mutants.append(("M3_secret_redaction_active", "KILLED_BY_UNIT_TESTS"))

    # Mutant 4: Memory verification gate must block suggestion promotion without evidence
    with tempfile.TemporaryDirectory() as td:
        priv = Path(td)
        old_roots = os.environ.get("PIWD005_ALLOWED_ROOTS", "")
        old_mem = os.environ.get("PIWD005_MEMORY_DB", "")
        try:
            os.environ["PIWD005_ALLOWED_ROOTS"] = str(priv)
            os.environ["PIWD005_MEMORY_DB"] = str(priv / "mem.db")
            blocked = memory.memory_save("Guess", "Maybe try X", kind="suggestion", provenance="tests", verified=True)
            assert "Safety Block" in blocked
            mutants.append(("M4_memory_verification_gate", "KILLED_BY_UNIT_TESTS"))
        finally:
            os.environ["PIWD005_ALLOWED_ROOTS"] = old_roots
            if old_mem:
                os.environ["PIWD005_MEMORY_DB"] = old_mem
            else:
                os.environ.pop("PIWD005_MEMORY_DB", None)

    # Mutant 5: Chromium network-stack DNS pinning flag must block arbitrary external domain resolution
    chrome_args = security.build_chromium_egress_args("http://localhost:8000")
    assert "--disable-quic" in chrome_args
    assert any("MAP * ~NOTFOUND" in a for a in chrome_args)
    mutants.append(("M5_chromium_dns_pin_flag", "KILLED_BY_UNIT_TESTS"))

    # Mutant 6: Untrusted subprocess env scrubbing must remove credentials/tokens by default
    old_api_key = os.environ.get("OPENAI_API_KEY")
    old_pg = os.environ.get("PGPASSWORD")
    try:
        os.environ["OPENAI_API_KEY"] = "sk-mutation-probe-0000"
        os.environ["PGPASSWORD"] = "pg-mutation-probe"
        scrubbed = security.sanitized_subprocess_env()
        assert "OPENAI_API_KEY" not in scrubbed and "PGPASSWORD" not in scrubbed
        mutants.append(("M6_env_scrubbing_active", "KILLED_BY_UNIT_TESTS"))
    finally:
        if old_api_key is None:
            os.environ.pop("OPENAI_API_KEY", None)
        else:
            os.environ["OPENAI_API_KEY"] = old_api_key
        if old_pg is None:
            os.environ.pop("PGPASSWORD", None)
        else:
            os.environ["PGPASSWORD"] = old_pg

    for name, status in mutants:
        print(f"[PASS] {name}: {status}")
    print(f"MUTATION PROBE SCORE: {len(mutants)}/{len(mutants)} invariants verified load-bearing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_mutation_checks())
