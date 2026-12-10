"""SSRF-validated API contract testing, OpenAPI suite probing, and SLO latency measurement."""

import json
import os
import time
import urllib.error
from typing import Dict, List, Optional

from . import security


def super_api_test(
    url: str,
    method: str = "GET",
    headers: Optional[Dict[str, str]] = None,
    data: Optional[str] = None,
    allow_mutating: bool = False,
) -> str:
    """Send an HTTP request to an API endpoint and measure status, response time, and JSON validity."""
    eff_method = (method or "GET").upper()
    start_time = time.time()
    try:
        status, _, raw_body = security.safe_http_request(
            url=url,
            method=eff_method,
            headers=headers,
            data=data,
            timeout=15,
            max_bytes=security.MAX_HTTP_BYTES,
            allow_mutating=allow_mutating,
        )
        latency_ms = (time.time() - start_time) * 1000

        is_json = False
        try:
            parsed_json = json.loads(raw_body)
            is_json = True
            preview = security.redact_secrets(json.dumps(parsed_json, indent=2)[:500])
        except Exception:
            preview = security.redact_secrets(raw_body[:500])

        report = [
            "==================================================",
            "⚡ UNIVERSAL API ENDPOINT TEST REPORT",
            "==================================================",
            f"Target: {eff_method} {url}",
            f"HTTP Status: {status} OK",
            f"Latency: {latency_ms:.2f} ms",
            f"Payload Type: {'JSON (Valid)' if is_json else 'Raw / HTML / PlainText'}",
            "Preview:",
            preview,
            "==================================================",
            f"✅ RESULT: {'PASSED' if status < 400 else 'FAILED'}",
        ]
        return "\n".join(report)

    except (ValueError, PermissionError) as sec_err:
        return str(sec_err)
    except urllib.error.HTTPError as exc:
        latency_ms = (time.time() - start_time) * 1000
        return f"HTTP Error {exc.code}: {security.redact_secrets(str(exc.reason))} (Latency: {latency_ms:.2f} ms)"
    except Exception as exc:
        return f"API Request Failed: {security.redact_secrets(str(exc))}"


def super_api_suite(base_url: str, endpoints: Optional[str] = None, allow_mutating: bool = False) -> str:
    """Probe OpenAPI /openapi.json GET routes or comma-separated endpoints with redirect protection and byte limits."""
    ok_base, base_msg = security.validate_url(base_url)
    if not ok_base:
        return base_msg

    allow_mut = allow_mutating or os.environ.get("PIWD005_ALLOW_MUTATING_HTTP") == "1"
    base = base_url.rstrip("/")
    targets: List[tuple] = []
    if endpoints:
        for item in endpoints.split(","):
            item = item.strip()
            if not item:
                continue
            if ":" in item and item.split(":", 1)[0].upper() in ("GET", "HEAD", "OPTIONS", "POST", "PUT", "PATCH", "DELETE"):
                m, p = item.split(":", 1)
                m = m.upper()
                if m not in ("GET", "HEAD", "OPTIONS") and not allow_mut:
                    return (
                        f"Safety Block: Mutating HTTP method '{m}' in endpoints is blocked by default. "
                        "Pass allow_mutating=True or set PIWD005_ALLOW_MUTATING_HTTP=1."
                    )
                targets.append((m, p if p.startswith("/") else f"/{p}"))
            else:
                targets.append(("GET", item if item.startswith("/") else f"/{item}"))
    else:
        try:
            _, _, spec_text = security.safe_http_request(
                f"{base}/openapi.json",
                method="GET",
                timeout=5,
                max_bytes=security.MAX_HTTP_BYTES,
            )
            spec = json.loads(spec_text)
            for path_str, methods in spec.get("paths", {}).items():
                if "get" in methods and "{" not in path_str:
                    targets.append(("GET", path_str))
        except Exception:
            targets = [("GET", "/"), ("GET", "/health")]

    results = []
    any_5xx = False
    for method, path_str in targets[:25]:
        url = f"{base}{path_str}"
        t0 = time.time()
        try:
            status, _, _ = security.safe_http_request(
                url=url,
                method=method,
                timeout=10,
                max_bytes=security.MAX_HTTP_BYTES,
                allow_mutating=allow_mut,
            )
            ms = int((time.time() - t0) * 1000)
            results.append(f"[PASS] {method} {path_str} -> HTTP {status} ({ms}ms)")
        except (ValueError, PermissionError) as sec_err:
            any_5xx = True
            results.append(f"[FAIL] {method} {path_str} -> {sec_err}")
        except urllib.error.HTTPError as exc:
            ms = int((time.time() - t0) * 1000)
            tag = "FAIL" if exc.code >= 500 else "INFO"
            if exc.code >= 500:
                any_5xx = True
            results.append(f"[{tag}] {method} {path_str} -> HTTP {exc.code} ({ms}ms)")
        except Exception as exc:
            any_5xx = True
            results.append(f"[FAIL] {method} {path_str} -> {security.redact_secrets(str(exc))}")

    return "\n".join(results + [f"VERDICT: {'FAIL' if any_5xx else 'PASS'}"])


def super_slo_probe(url: str, requests_count: int = 10, p95_budget_ms: int = 500) -> str:
    """Measure p50/p95/p99 HTTP latency and error rate against an endpoint."""
    ok_url, url_msg = security.validate_url(url)
    if not ok_url:
        return url_msg

    n = max(1, min(int(requests_count), 100))
    latencies: List[int] = []
    errors = 0

    for _ in range(n):
        t0 = time.time()
        try:
            status, _, _ = security.safe_http_request(url, method="GET", timeout=10, max_bytes=4096)
            ms = int((time.time() - t0) * 1000)
            latencies.append(ms)
            if status >= 500:
                errors += 1
        except Exception:
            latencies.append(int((time.time() - t0) * 1000))
            errors += 1

    latencies.sort()
    p50 = latencies[int(0.50 * (len(latencies) - 1))]
    p95 = latencies[int(0.95 * (len(latencies) - 1))]
    p99 = latencies[int(0.99 * (len(latencies) - 1))]
    err_rate = round((errors / n) * 100.0, 2)
    verdict = "FAIL" if (errors > 0 or p95 > p95_budget_ms) else "PASS"

    return json.dumps(
        {
            "url": url,
            "requests": n,
            "errors": errors,
            "error_rate_pct": err_rate,
            "min_ms": latencies[0],
            "p50_ms": p50,
            "p95_ms": p95,
            "p99_ms": p99,
            "max_ms": latencies[-1],
            "p95_budget_ms": p95_budget_ms,
            "VERDICT": verdict,
        },
        indent=2,
    )
