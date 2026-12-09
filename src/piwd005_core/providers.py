"""Provider-independent AI model orchestration, capability routing, cost/latency tracking, and fallback policy."""

import json
import os
import statistics
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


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
    ModelProfile("anthropic", "claude-haiku-4-5", "fast", 200000, 0.80, 4.00, True, True, False, 30, 2),
    ModelProfile("anthropic", "claude-sonnet-4-6", "balanced", 200000, 3.00, 15.00, True, True, False, 60, 2),
    ModelProfile("anthropic", "claude-opus-4-6", "reasoning", 200000, 15.00, 75.00, True, True, False, 90, 2),
    ModelProfile("openai", "gpt-4o-mini", "fast", 128000, 0.15, 0.60, True, True, False, 30, 2),
    ModelProfile("openai", "o3", "reasoning", 200000, 10.00, 40.00, True, True, False, 90, 2),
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
    latencies_ms: List[float] = field(default_factory=list)


class ProviderOrchestrator:
    """Provider-independent routing, cost/latency budgeting, retry/fallback planning."""

    def __init__(self, profiles: Optional[List[ModelProfile]] = None):
        self.profiles = list(profiles) if profiles is not None else self._load_profiles()
        self.telemetry: Dict[str, ProviderTelemetry] = {}

    @staticmethod
    def _load_profiles() -> List[ModelProfile]:
        raw_cfg = os.environ.get("PIWD005_PROVIDER_CONFIG", "").strip()
        if raw_cfg and os.path.isfile(os.path.expanduser(raw_cfg)):
            try:
                data = json.loads(open(os.path.expanduser(raw_cfg), "r", encoding="utf-8").read())
                return [ModelProfile(**item) for item in data.get("models", [])] or list(DEFAULT_PROFILES)
            except Exception:
                pass
        return list(DEFAULT_PROFILES)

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
        """Select primary + ordered fallback models respecting privacy, tools, context, and cost."""
        tier = task_complexity if task_complexity in ("fast", "balanced", "reasoning") else "balanced"
        tier_rank = {"fast": 1, "balanced": 2, "reasoning": 3}
        min_rank = tier_rank[tier]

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

        def score(p: ModelProfile) -> tuple:
            exact_tier = 0 if p.tier == tier else (1 if tier_rank[p.tier] >= min_rank else 3)
            pref = 0 if (preferred_provider and p.provider == preferred_provider.lower()) else 1
            return (exact_tier, pref, p.output_cost_per_1m, -p.context_window, p.provider, p.model)

        ordered = sorted(eligible, key=score)
        return {
            "policy": {
                "complexity": tier,
                "privacy_mode": privacy_mode,
                "requires_tools": requires_tools,
                "requires_structured": requires_structured,
                "min_context": min_context,
                "retry_policy": {"strategy": "exponential_backoff", "base_delay_s": 0.5, "max_delay_s": 8.0},
            },
            "primary": asdict(ordered[0]) if ordered else None,
            "fallbacks": [asdict(m) for m in ordered[1:4]],
            "eligible_count": len(ordered),
        }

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
        prof = next((p for p in self.profiles if p.provider == provider and p.model == model), None)
        if prof:
            cost = (max(0, input_tokens) / 1_000_000.0) * prof.input_cost_per_1m + (
                max(0, output_tokens) / 1_000_000.0
            ) * prof.output_cost_per_1m
            stat.total_cost_usd += cost
        med = statistics.median(stat.latencies_ms) if stat.latencies_ms else 0.0
        return {
            "model": key,
            "calls": stat.calls,
            "failures": stat.failures,
            "median_latency_ms": round(med, 2),
            "total_cost_usd": round(stat.total_cost_usd, 6),
        }
