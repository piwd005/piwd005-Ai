"""Provider-independent AI model orchestration, capability routing, cost/latency tracking, and fallback policy."""

import json
import os
import statistics
import time
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import memory, security

RETRY_BASE_DELAY_S = 0.2
RETRY_MAX_DELAY_S = 1.0
_DEFAULT_MODELS_PATH = Path(__file__).resolve().with_name("models.json")


@dataclass(frozen=True)
class ModelProfile:
    provider: str
    model: str
    tier: str  # fast | balanced | reasoning
    context_window: int
    input_cost_per_1m: float
    output_cost_per_1m: float
    supports_tools: bool = True
    supports_structured_output: bool = True
    local_only: bool = False
    timeout_s: int = 45
    max_retries: int = 2


DEFAULT_PROFILES: List[ModelProfile] = [
    ModelProfile("anthropic", "claude-haiku-4-5", "fast", 200000, 1.00, 5.00, True, True, False, 30, 2),
    ModelProfile("anthropic", "claude-sonnet-4-6", "balanced", 200000, 3.00, 15.00, True, True, False, 60, 2),
    ModelProfile("anthropic", "claude-opus-4-6", "reasoning", 200000, 15.00, 75.00, True, True, False, 90, 2),
    ModelProfile("openai", "gpt-4o-mini", "fast", 128000, 0.15, 0.60, True, True, False, 30, 2),
    ModelProfile("openai", "gpt-4.1", "balanced", 1000000, 2.00, 8.00, True, True, False, 60, 2),
    ModelProfile("openai", "o3", "reasoning", 200000, 2.00, 8.00, True, True, False, 90, 2),
    ModelProfile("gemini", "gemini-2.5-flash", "fast", 1000000, 0.15, 0.60, True, True, False, 30, 2),
    ModelProfile("gemini", "gemini-2.5-pro", "reasoning", 1000000, 1.25, 10.00, True, True, False, 90, 2),
    ModelProfile("ollama", "qwen2.5-coder:14b", "balanced", 32768, 0.0, 0.0, True, True, True, 60, 1),
    ModelProfile("openrouter", "deepseek/deepseek-r1", "reasoning", 64000, 0.55, 2.19, False, False, False, 60, 1),
]


@dataclass
class ProviderTelemetry:
    calls: int = 0
    failures: int = 0
    total_cost_usd: float = 0.0
    savings_vs_reasoning_usd: float = 0.0
    latencies_ms: List[float] = field(default_factory=list)


class ProviderOrchestrator:
    """Provider-independent routing, cost/latency budgeting, retry/fallback planning, and live invocation."""

    def __init__(self, profiles: Optional[List[ModelProfile]] = None, persist_telemetry: Optional[bool] = None):
        self.catalog_warnings: List[str] = []
        if profiles is not None:
            self.profiles = list(profiles)
        else:
            self.profiles, self.catalog_warnings = self._load_profiles_with_warnings()
        self.persist_telemetry = (
            persist_telemetry if persist_telemetry is not None else os.environ.get("PIWD005_PERSIST_TELEMETRY", "1") != "0"
        )
        self.telemetry: Dict[str, ProviderTelemetry] = {}
        if self.persist_telemetry:
            self._load_persisted_telemetry()

    @staticmethod
    def _check_catalog_freshness(data: Dict[str, Any], source_lbl: str) -> List[str]:
        warnings: List[str] = []
        raw_dt = str(data.get("catalog_updated") or "").strip()
        if not raw_dt:
            return warnings
        max_age = int(data.get("max_age_days") or 180)
        try:
            updated_dt = date.fromisoformat(raw_dt[:10])
            age_days = (datetime.now(timezone.utc).date() - updated_dt).days
            if age_days > max_age:
                warnings.append(
                    f"Model catalog ({source_lbl}) is {age_days} days old (updated {raw_dt}, max {max_age}d); "
                    "refresh models.json or set PIWD005_PROVIDER_CONFIG."
                )
        except ValueError:
            warnings.append(f"Model catalog ({source_lbl}) has invalid catalog_updated date '{raw_dt}'.")
        return warnings

    @classmethod
    def _load_profiles_with_warnings(cls) -> tuple[List[ModelProfile], List[str]]:
        raw_cfg = os.environ.get("PIWD005_PROVIDER_CONFIG", "").strip()
        candidates: List[tuple[Path, str]] = []
        if raw_cfg:
            candidates.append((Path(os.path.expanduser(raw_cfg)), raw_cfg))
        candidates.append((_DEFAULT_MODELS_PATH, "models.json"))
        for cfg_path, lbl in candidates:
            if cfg_path.is_file():
                try:
                    data = json.loads(cfg_path.read_text(encoding="utf-8"))
                    models = [ModelProfile(**item) for item in data.get("models", [])]
                    if models:
                        return models, cls._check_catalog_freshness(data, lbl)
                except Exception:
                    continue
        return list(DEFAULT_PROFILES), []

    @classmethod
    def _load_profiles(cls) -> List[ModelProfile]:
        profiles, _ = cls._load_profiles_with_warnings()
        return profiles

    def _load_persisted_telemetry(self) -> None:
        try:
            with memory.open_db() as (conn, _):
                rows = conn.execute(
                    "SELECT model_key, calls, failures, total_cost_usd, savings_vs_reasoning_usd, latencies_json FROM provider_telemetry"
                ).fetchall()
            for r in rows:
                try:
                    lats = [float(x) for x in json.loads(r["latencies_json"] or "[]")][-200:]
                except Exception:
                    lats = []
                self.telemetry[str(r["model_key"])] = ProviderTelemetry(
                    calls=int(r["calls"] or 0),
                    failures=int(r["failures"] or 0),
                    total_cost_usd=float(r["total_cost_usd"] or 0.0),
                    savings_vs_reasoning_usd=float(r["savings_vs_reasoning_usd"] or 0.0),
                    latencies_ms=lats,
                )
        except Exception:
            pass

    def _save_telemetry_row(self, key: str, stat: ProviderTelemetry) -> None:
        if not self.persist_telemetry:
            return
        try:
            now = datetime.now(timezone.utc).isoformat()
            lats_json = json.dumps(stat.latencies_ms[-200:])
            with memory.open_db() as (conn, _):
                conn.execute(
                    """
                    INSERT INTO provider_telemetry (model_key, calls, failures, total_cost_usd, savings_vs_reasoning_usd, latencies_json, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(model_key) DO UPDATE SET
                        calls = excluded.calls,
                        failures = excluded.failures,
                        total_cost_usd = excluded.total_cost_usd,
                        savings_vs_reasoning_usd = excluded.savings_vs_reasoning_usd,
                        latencies_json = excluded.latencies_json,
                        updated_at = excluded.updated_at
                    """,
                    (key, stat.calls, stat.failures, stat.total_cost_usd, stat.savings_vs_reasoning_usd, lats_json, now),
                )
                conn.commit()
        except Exception:
            pass

    @staticmethod
    def available_providers() -> Dict[str, bool]:
        """Report which provider adapters have credentials or local daemon configuration in environment."""
        return {
            "anthropic": bool(os.environ.get("ANTHROPIC_API_KEY", "").strip()),
            "openai": bool(os.environ.get("OPENAI_API_KEY", "").strip()),
            "gemini": bool(os.environ.get("GEMINI_API_KEY", "").strip() or os.environ.get("GOOGLE_API_KEY", "").strip()),
            "openrouter": bool(os.environ.get("OPENROUTER_API_KEY", "").strip()),
            "ollama": bool(os.environ.get("PIWD005_OLLAMA_HOST", "").strip() or os.environ.get("OLLAMA_HOST", "").strip()),
        }

    def select_chain(
        self,
        task_complexity: str = "balanced",
        requires_tools: bool = True,
        requires_structured: bool = True,
        min_context: int = 16000,
        privacy_mode: str = "standard",
        preferred_provider: str = "",
        max_cost_per_1m_out: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Select primary + ordered fallback models respecting configured credentials, privacy, tools, context, and cost."""
        tier = task_complexity if task_complexity in ("fast", "balanced", "reasoning") else "balanced"
        tier_rank = {"fast": 1, "balanced": 2, "reasoning": 3}
        min_rank = tier_rank[tier]
        avail = self.available_providers()
        any_configured = any(avail.values())

        eligible: List[ModelProfile] = []
        for p in self.profiles:
            if privacy_mode == "local_only" and not p.local_only:
                continue
            if requires_tools and not p.supports_tools:
                continue
            if requires_structured and not p.supports_structured_output:
                continue
            if p.context_window < min_context:
                continue
            if max_cost_per_1m_out is not None and p.output_cost_per_1m > max_cost_per_1m_out:
                continue
            eligible.append(p)

        pref_low = preferred_provider.lower().strip()

        def score(p: ModelProfile) -> tuple:
            pref = 0 if (pref_low and p.provider == pref_low) else 1
            configured = 0 if (not any_configured or avail.get(p.provider, False)) else 1
            exact_tier = 0 if p.tier == tier else (1 if tier_rank[p.tier] >= min_rank else 3)
            return (pref, configured, exact_tier, p.output_cost_per_1m, -p.context_window, p.provider, p.model)

        ordered = sorted(eligible, key=score)
        out: Dict[str, Any] = {
            "policy": {
                "complexity": tier,
                "privacy_mode": privacy_mode,
                "requires_tools": requires_tools,
                "requires_structured": requires_structured,
                "min_context": min_context,
                "max_cost_per_1m_out": max_cost_per_1m_out,
                "retry_policy": {
                    "strategy": "exponential_backoff",
                    "base_delay_s": RETRY_BASE_DELAY_S,
                    "max_delay_s": RETRY_MAX_DELAY_S,
                },
            },
            "primary": asdict(ordered[0]) if ordered else None,
            "fallbacks": [asdict(m) for m in ordered[1:5]],
            "eligible_count": len(ordered),
            "configured_providers": avail,
        }
        if self.catalog_warnings:
            out["catalog_warnings"] = list(self.catalog_warnings)
        return out

    def _reasoning_baseline_for(self, provider: str) -> Optional[ModelProfile]:
        same_prov = [p for p in self.profiles if p.provider == provider and p.tier == "reasoning"]
        if same_prov:
            return min(same_prov, key=lambda p: p.output_cost_per_1m)
        paid_reason = [p for p in self.profiles if p.tier == "reasoning" and p.output_cost_per_1m > 0]
        return min(paid_reason, key=lambda p: p.output_cost_per_1m) if paid_reason else None

    def record_invocation(
        self,
        provider: str,
        model: str,
        latency_ms: float,
        input_tokens: int = 0,
        output_tokens: int = 0,
        success: bool = True,
    ) -> Dict[str, Any]:
        key = f"{provider}:{model}"
        stat = self.telemetry.setdefault(key, ProviderTelemetry())
        stat.calls += 1
        if not success:
            stat.failures += 1
        stat.latencies_ms.append(max(0.0, float(latency_ms)))
        if len(stat.latencies_ms) > 200:
            stat.latencies_ms = stat.latencies_ms[-200:]
        prof = next((p for p in self.profiles if p.provider == provider and p.model == model), None)
        if prof:
            in_tok = max(0, input_tokens)
            out_tok = max(0, output_tokens)
            cost = (in_tok / 1_000_000.0) * prof.input_cost_per_1m + (out_tok / 1_000_000.0) * prof.output_cost_per_1m
            stat.total_cost_usd += cost
            ref = self._reasoning_baseline_for(provider)
            if ref and (prof.tier != "reasoning" or prof.output_cost_per_1m < ref.output_cost_per_1m):
                ref_cost = (in_tok / 1_000_000.0) * ref.input_cost_per_1m + (out_tok / 1_000_000.0) * ref.output_cost_per_1m
                stat.savings_vs_reasoning_usd += max(0.0, ref_cost - cost)
        self._save_telemetry_row(key, stat)
        med = statistics.median(stat.latencies_ms) if stat.latencies_ms else 0.0
        return {
            "model": key,
            "calls": stat.calls,
            "failures": stat.failures,
            "median_latency_ms": round(med, 2),
            "total_cost_usd": round(stat.total_cost_usd, 6),
            "savings_vs_reasoning_usd": round(stat.savings_vs_reasoning_usd, 6),
        }

    @staticmethod
    def _build_provider_request(provider: str, model: str, prompt: str, system: str, max_tokens: int) -> Optional[Dict[str, Any]]:
        msgs = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs.append({"role": "user", "content": prompt})

        if provider == "ollama":
            base = (os.environ.get("PIWD005_OLLAMA_HOST") or os.environ.get("OLLAMA_HOST") or "http://127.0.0.1:11434").rstrip("/")
            if not base.startswith(("http://", "https://")):
                base = "http://" + base
            return {
                "url": f"{base}/api/chat",
                "headers": {"Content-Type": "application/json"},
                "payload": {"model": model, "messages": msgs, "stream": False},
            }
        if provider == "openai":
            key = os.environ.get("OPENAI_API_KEY", "").strip()
            if not key:
                return None
            return {
                "url": "https://api.openai.com/v1/chat/completions",
                "headers": {"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
                "payload": {"model": model, "messages": msgs, "max_tokens": max_tokens},
            }
        if provider == "openrouter":
            key = os.environ.get("OPENROUTER_API_KEY", "").strip()
            if not key:
                return None
            return {
                "url": "https://openrouter.ai/api/v1/chat/completions",
                "headers": {"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
                "payload": {"model": model, "messages": msgs, "max_tokens": max_tokens},
            }
        if provider == "anthropic":
            key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
            if not key:
                return None
            body: Dict[str, Any] = {
                "model": model,
                "max_tokens": max_tokens,
                "messages": [{"role": "user", "content": prompt}],
            }
            if system:
                body["system"] = system
            return {
                "url": "https://api.anthropic.com/v1/messages",
                "headers": {"Content-Type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01"},
                "payload": body,
            }
        if provider == "gemini":
            key = (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()
            if not key:
                return None
            body = {
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"maxOutputTokens": max_tokens},
            }
            if system:
                body["systemInstruction"] = {"parts": [{"text": system}]}
            return {
                "url": f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                "headers": {"Content-Type": "application/json", "x-goog-api-key": key},
                "payload": body,
            }
        return None

    @staticmethod
    def _extract_provider_text(provider: str, parsed: Dict[str, Any]) -> Dict[str, Any]:
        if provider == "ollama":
            text = (parsed.get("message") or {}).get("content", "")
            return {
                "text": text,
                "input_tokens": int(parsed.get("prompt_eval_count", 0) or 0),
                "output_tokens": int(parsed.get("eval_count", 0) or 0),
            }
        if provider in ("openai", "openrouter"):
            choices = parsed.get("choices") or [{}]
            msg = choices[0].get("message") or {}
            usage = parsed.get("usage") or {}
            return {
                "text": msg.get("content", ""),
                "input_tokens": int(usage.get("prompt_tokens", 0) or 0),
                "output_tokens": int(usage.get("completion_tokens", 0) or 0),
            }
        if provider == "anthropic":
            blocks = parsed.get("content") or []
            text = "\n".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
            usage = parsed.get("usage") or {}
            return {
                "text": text,
                "input_tokens": int(usage.get("input_tokens", 0) or 0),
                "output_tokens": int(usage.get("output_tokens", 0) or 0),
            }
        if provider == "gemini":
            cands = parsed.get("candidates") or [{}]
            parts = ((cands[0].get("content") or {}).get("parts")) or []
            text = "\n".join(p.get("text", "") for p in parts if isinstance(p, dict) and "text" in p)
            usage = parsed.get("usageMetadata") or {}
            return {
                "text": text,
                "input_tokens": int(usage.get("promptTokenCount", 0) or 0),
                "output_tokens": int(usage.get("candidatesTokenCount", 0) or 0),
            }
        return {"text": "", "input_tokens": 0, "output_tokens": 0}

    def invoke_model(
        self,
        prompt: str,
        system: str = "",
        task_complexity: str = "balanced",
        privacy_mode: str = "standard",
        preferred_provider: str = "",
        max_tokens: int = 1024,
        dry_run: bool = False,
        max_cost_per_1m_out: Optional[float] = None,
        auto_escalate: bool = False,
    ) -> Dict[str, Any]:
        """Execute a prompt against configured providers with optional cost cap and cascade escalation to reasoning."""
        plan = self.select_chain(
            task_complexity=task_complexity,
            privacy_mode=privacy_mode,
            preferred_provider=preferred_provider,
            requires_tools=False,
            requires_structured=False,
            max_cost_per_1m_out=max_cost_per_1m_out,
        )
        candidates = [c for c in ([plan.get("primary")] + list(plan.get("fallbacks", []))) if c]
        if auto_escalate and task_complexity in ("fast", "balanced"):
            seen = {(c["provider"], c["model"]) for c in candidates}
            esc_plan = self.select_chain(
                task_complexity="reasoning",
                privacy_mode=privacy_mode,
                preferred_provider=preferred_provider,
                requires_tools=False,
                requires_structured=False,
                max_cost_per_1m_out=max_cost_per_1m_out,
            )
            for ec in [esc_plan.get("primary")] + list(esc_plan.get("fallbacks", [])):
                if ec and (ec["provider"], ec["model"]) not in seen:
                    ec_copy = dict(ec)
                    ec_copy["_escalated"] = True
                    candidates.append(ec_copy)
                    seen.add((ec["provider"], ec["model"]))
        if dry_run:
            return {"status": "dry_run", "candidates": candidates, "policy": plan["policy"], "auto_escalate": auto_escalate}

        avail = self.available_providers()
        attempts: List[Dict[str, Any]] = []
        failed_auth_providers: set[str] = set()
        tier_rank = {"fast": 1, "balanced": 2, "reasoning": 3}
        req_rank = tier_rank.get(task_complexity, 2)
        for cand in candidates:
            provider = cand["provider"]
            model = cand["model"]
            cand_rank = tier_rank.get(str(cand.get("tier") or "balanced"), 2)
            is_escalated = bool(cand.get("_escalated", False) or (auto_escalate and cand_rank > req_rank))
            if provider in failed_auth_providers:
                attempts.append({"provider": provider, "model": model, "status": "skipped_auth_failed"})
                continue
            if provider == "ollama" and privacy_mode != "local_only" and not avail.get("ollama", False):
                attempts.append({"provider": provider, "model": model, "status": "skipped_no_credentials"})
                continue
            req_spec = self._build_provider_request(provider, model, prompt, system, max_tokens=max_tokens)
            if req_spec is None:
                attempts.append({"provider": provider, "model": model, "status": "skipped_no_credentials"})
                continue

            timeout_s = min(int(cand.get("timeout_s", 45)), 90)
            retries = min(int(cand.get("max_retries", 1)), 2)
            non_retryable_codes = (400, 401, 403, 404)
            for try_idx in range(retries + 1):
                t0 = time.monotonic()
                try:
                    req_kwargs: Dict[str, Any] = {
                        "method": "POST",
                        "headers": req_spec["headers"],
                        "data": json.dumps(req_spec["payload"]),
                        "timeout": timeout_s,
                        "allow_mutating": True,
                    }
                    if provider == "ollama":
                        req_kwargs["allow_local"] = True
                    status_code, _, body = security.safe_http_request(req_spec["url"], **req_kwargs)
                    elapsed_ms = (time.monotonic() - t0) * 1000.0
                    if 200 <= status_code < 300:
                        parsed = json.loads(body)
                        extracted = self._extract_provider_text(provider, parsed)
                        text_out = (extracted.get("text") or "").strip()
                        if auto_escalate and not text_out:
                            self.record_invocation(provider, model, latency_ms=elapsed_ms, success=False)
                            attempts.append({"provider": provider, "model": model, "status": "empty_response_escalate", "latency_ms": round(elapsed_ms, 2)})
                            break
                        tel = self.record_invocation(
                            provider,
                            model,
                            latency_ms=elapsed_ms,
                            input_tokens=extracted["input_tokens"],
                            output_tokens=extracted["output_tokens"],
                            success=True,
                        )
                        attempts.append({"provider": provider, "model": model, "status": "ok", "latency_ms": round(elapsed_ms, 2)})
                        return {
                            "status": "ok",
                            "provider": provider,
                            "model": model,
                            "escalated": is_escalated,
                            "content": extracted["text"],
                            "telemetry": tel,
                            "attempts": attempts,
                        }
                    self.record_invocation(provider, model, latency_ms=elapsed_ms, success=False)
                    err_tag = "auth_error" if status_code in (401, 403) else f"http_{status_code}"
                    attempts.append({"provider": provider, "model": model, "status": err_tag, "http_status": status_code})
                    if status_code in (401, 403):
                        failed_auth_providers.add(provider)
                    if status_code in non_retryable_codes:
                        break
                except Exception as exc:
                    elapsed_ms = (time.monotonic() - t0) * 1000.0
                    self.record_invocation(provider, model, latency_ms=elapsed_ms, success=False)
                    http_code = getattr(exc, "code", None)
                    if http_code in non_retryable_codes:
                        err_tag = "auth_error" if http_code in (401, 403) else f"http_{http_code}"
                        attempts.append({"provider": provider, "model": model, "status": err_tag, "http_status": http_code})
                        if http_code in (401, 403):
                            failed_auth_providers.add(provider)
                        break
                    attempts.append({
                        "provider": provider,
                        "model": model,
                        "status": "error",
                        "detail": security.redact_secrets(str(exc))[:180],
                    })
                if try_idx < retries:
                    time.sleep(min(RETRY_BASE_DELAY_S * (2 ** try_idx), RETRY_MAX_DELAY_S))

        return {
            "status": "no_configured_provider_succeeded",
            "configured_providers": self.available_providers(),
            "attempts": attempts,
        }

