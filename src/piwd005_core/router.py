"""Domain-pack & skill/tool orchestrator for Piwd005-Ai."""

import json
import os
import re
from typing import Any, Dict, List, Optional

from piwd005_core import intelligence, packs, providers, security


def _find_skills_dir() -> Optional[str]:
    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for cand in (
        os.path.join(repo_root, "skills"),
        os.path.expanduser("~/.gemini/config/skills"),
        os.path.expanduser("~/.agents/skills"),
        os.path.expanduser("~/.claude/skills"),
    ):
        if os.path.isdir(cand):
            return cand
    return None


def route_task(task: str, target_path: str = ".", limit: int = 3) -> str:
    """Route task + active packs into targeted skills (progressive top-N), MCP tools, and model tier."""
    ok_t, target_or_err = security.validate_dir_or_file(target_path)
    root = target_or_err if ok_t else os.path.abspath(".")
    disc = intelligence.discover_project(root)
    stacks = disc.get("stacks", ["Generic"])
    active_packs = packs.detect_active_packs(root)
    active_pack_ids = {p["id"] for p in active_packs}
    pack_allowed_skills = {sk for p in active_packs for sk in p.get("skills", [])}
    skill_owner_map = packs.all_pack_skill_map()

    task_low = (task or "").lower()
    task_tokens = {
        w for w in re.findall(r"[a-z0-9]{2,}", task_low)
        if w not in {"the", "and", "for", "with", "this", "that", "from", "into"}
    }
    is_odoo = ("platform-odoo" in active_pack_ids) or ("Odoo Addon" in stacks) or any(
        k in task_low for k in ("odoo", "qweb", "ir.model", "__manifest__.py", "pylint-odoo", "odoorpc")
    )

    stack_tokens = set()
    for st in stacks:
        stack_tokens.update(re.findall(r"[a-z0-9]{2,}", st.lower()))

    skills_dir = _find_skills_dir()
    scored: List[tuple] = []
    if skills_dir:
        for entry in sorted(os.listdir(skills_dir)):
            sfile = os.path.join(skills_dir, entry, "SKILL.md")
            if not os.path.isfile(sfile):
                continue
            with open(sfile, "r", encoding="utf-8", errors="ignore") as f:
                head = f.read(1200)
            name_low = entry.lower()
            desc = ""
            m_desc = re.search(r"(?im)^description:\s*(.+)$", head)
            if m_desc:
                desc = m_desc.group(1).strip()
            hay_tokens = set(re.findall(r"[a-z0-9]{2,}", f"{name_low} {desc.lower()}"))

            if name_low.startswith("odoo") and not is_odoo:
                continue

            owners = skill_owner_map.get(entry, [])
            is_core = entry in packs.CORE_SKILLS
            pack_active_for_skill = bool(set(owners) & active_pack_ids) or (entry in pack_allowed_skills)
            explicit_skill_mention = any(part in task_low for part in name_low.split("-") if len(part) >= 4)
            if owners and not is_core and not pack_active_for_skill and not explicit_skill_mention:
                continue

            score = 0
            for tok in task_tokens:
                if tok in name_low:
                    score += 5
                elif tok in hay_tokens:
                    score += 2
            for stok in stack_tokens:
                if stok in name_low:
                    score += 4
                elif stok in hay_tokens:
                    score += 1
            if pack_active_for_skill and score > 0:
                score += 2
            if "android" in stack_tokens and "android" in name_low:
                score += 4
            if "laravel" in stack_tokens and "laravel" in name_low:
                score += 5
            if "codeigniter" in stack_tokens and "codeigniter" in name_low:
                score += 5
            if ("next" in stack_tokens or "react" in stack_tokens) and any(
                k in name_low for k in ("react", "frontend", "responsive")
            ):
                score += 4
            if any(k in stack_tokens for k in ("go", "rust", "java", "flutter", "net")) and any(
                k in name_low for k in ("clean-architecture", "universal-fullstack", "universal-architect", "owasp", "postgres")
            ):
                score += 3
            if name_low == "first-principles-planner" and any(
                k in task_low for k in ("plan", "design", "architect", "spec", "implement", "refactor", "build", "feature")
            ):
                score += 4
            if name_low == "hypothesis-root-cause-debugging" and any(
                k in task_low for k in ("debug", "bug", "error", "traceback", "fail", "crash", "regression", "deadlock", "flaky")
            ):
                score += 5
            if name_low == "cost-aware-model-tiering" and any(
                k in task_low for k in ("cost", "token", "budget", "cheap", "tier", "model", "escalat", "quota", "fast model", "low model")
            ):
                score += 6
            if name_low == "query-clarity-and-design" and any(
                k in task_low for k in ("clarif", "ambigu", "requirement", "scope", "brainstorm", "understand", "design lock", "spec")
            ):
                score += 5
            if name_low == "test-driven-implementation" and any(
                k in task_low for k in ("tdd", "test-first", "unit test", "red green", "implement", "feature", "endpoint", "validator")
            ):
                score += 4
            if name_low == "verification-and-two-stage-review" and any(
                k in task_low for k in ("review", "verify", "quality", "diff", "pre-mortem", "pr ", "audit")
            ):
                score += 5
            if is_odoo:
                if name_low == "odoo19-senior-dev" and any(k in task_low for k in ("19", "odoo 19", "modern", "upgrade")):
                    score += 5
                if name_low == "odoo-guidelines" and any(k in task_low for k in ("xml", "view", "orm", "model", "manifest")):
                    score += 5
                if name_low == "odoo-security" and any(k in task_low for k in ("security", "acl", "rule", "sudo", "audit")):
                    score += 5
            if score > 0:
                scored.append((score, entry, desc[:140]))

    scored.sort(key=lambda item: (-item[0], item[1]))
    top_n = max(1, min(int(limit), 10))
    recommended_skills = [
        {"skill": name, "score": sc, "description": desc, "tier": "core" if name in packs.CORE_SKILLS else "pack"}
        for sc, name, desc in scored[:top_n]
    ]

    tools = ["super_context", "super_intelligence", "super_verify"]
    if any(k in task_low for k in ("security", "audit", "vuln", "owasp", "secret", "sast", "injection", "xss", "csrf", "auth")):
        tools.append("super_sec_audit")
    if any(k in task_low for k in ("ui", "web", "css", "layout", "mobile", "browser", "screenshot")):
        tools.extend(["super_web_audit", "super_web_capture"])
    if any(k in task_low for k in ("db", "sql", "postgres", "sqlite", "index", "migration")) and "sql injection" not in task_low:
        tools.append("super_db_check")
    if any(k in task_tokens for k in ("api", "endpoint", "latency", "slo", "health")):
        tools.extend(["super_api_test", "super_slo_probe"])
    if any(k in task_low for k in ("memory", "remember", "preference", "decision")):
        tools.extend(["memory_search", "memory_save"])
    if is_odoo:
        tools.extend(["odoo_pre_upgrade_audit", "odoo_validate_xml", "odoo_pylint"])

    reasoning_terms = (
        "architect",
        "deadlock",
        "race condition",
        "concurrency",
        "refactor",
        "security",
        "audit",
        "migration",
        "threat model",
        "distributed",
        "outbox",
    )
    fast_terms = (
        "typo",
        "docstring",
        "format",
        "lint",
        "rename",
        "boilerplate",
        "stub",
        "explain",
        "summarize",
        "readme",
        "comment",
        "status",
        "health check",
    )
    is_reasoning = any(k in task_low for k in reasoning_terms)
    is_fast = (not is_reasoning) and any(k in task_low for k in fast_terms)
    complexity = "reasoning" if is_reasoning else ("fast" if is_fast else "balanced")

    orch = providers.ProviderOrchestrator()
    model_plan = orch.select_chain(task_complexity=complexity)
    primary = model_plan.get("primary") or {}

    if any(k in task_low for k in ("debug", "bug", "error", "traceback", "fail", "crash", "regression")):
        recommended_subagent = "root-cause-debugger"
    elif any(k in task_low for k in ("review", "code review", "pr review", "two-stage", "spec compliance")):
        recommended_subagent = "spec-and-code-reviewer"
    elif complexity == "reasoning":
        recommended_subagent = "principal-thinker-planner"
    elif is_odoo:
        recommended_subagent = "odoo-elite-developer"
    else:
        recommended_subagent = "cost-aware-implementer"

    ref_reason = orch.select_chain(task_complexity="reasoning").get("primary") or {}
    ref_out_cost = float(ref_reason.get("output_cost_per_1m", 0.0) or 0.0)
    sel_out_cost = float(primary.get("output_cost_per_1m", 0.0) or 0.0)
    if ref_out_cost > 0 and sel_out_cost <= ref_out_cost:
        savings_pct = round(((ref_out_cost - sel_out_cost) / ref_out_cost) * 100.0, 1)
    else:
        savings_pct = 0.0

    payload: Dict[str, Any] = {
        "task": task,
        "path": root,
        "detected_stacks": stacks,
        "active_packs": [p["id"] for p in active_packs],
        "progressive_load_limit": top_n,
        "recommended_skills": recommended_skills,
        "recommended_tools": list(dict.fromkeys(tools)),
        "recommended_model_tier": complexity,
        "primary_model": model_plan.get("primary"),
        "cost_strategy": {
            "recommended_tier": complexity,
            "recommended_subagent": recommended_subagent,
            "planner_worker_split": complexity == "reasoning",
            "estimated_output_savings_vs_reasoning_pct": savings_pct,
            "preflight_zero_token_tools": ["memory_project_brief", "super_intelligence", "super_context"],
            "escalation_rule": "Run deterministic tools first; execute spec on fast/balanced + super_verify and escalate to reasoning only after 2 failed attempts (3-Strike Gate).",
        },
    }
    return json.dumps(payload, indent=2)
