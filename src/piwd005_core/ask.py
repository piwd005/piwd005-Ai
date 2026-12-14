"""Memory-grounded engineering Q&A orchestrator (`super-dev ask` / `super_ask`)."""

import json
import os
from typing import Any, Dict

from . import intelligence, memory, providers, router, security


def build_grounded_prompt(question: str, target_path: str = ".") -> Dict[str, Any]:
    """Assemble project intelligence, routed skills, global preferences, and relevant memories into a grounded prompt."""
    ok_t, target_or_err = security.validate_dir_or_file(target_path)
    root = target_or_err if ok_t else os.path.abspath(".")
    intel = intelligence.analyze_project_intelligence(root)
    code_ctx = intelligence.extract_relevant_code_context(root, question, intel=intel)
    route_info = json.loads(router.route_task(question, root, limit=5))
    brief = json.loads(memory.memory_project_brief(root, limit=8))
    mem_hits = json.loads(memory.memory_search(question, limit=6))

    system_prompt = (
        "You are Piwd005-Ai, a principal polyglot software engineer. "
        "Answer accurately using the supplied project context, source-code excerpts, symbol definitions, global user preferences, and verified engineering memories. "
        "Never invent unseen files, symbols, or test results."
    )
    ctx_sections = [
        f"Question: {question.strip()}",
        f"Project Path: {root}",
        f"Detected Stacks: {', '.join(intel.get('stacks', []))}",
        f"Databases: {', '.join(intel.get('databases', [])) or 'None'}",
        f"Recommended Skills: {', '.join(s['skill'] for s in route_info.get('recommended_skills', [])) or 'None'}",
        f"Sample Endpoints: {', '.join(intel.get('api_endpoints', [])[:10]) or 'None'}",
        f"Sample DB Models: {', '.join(intel.get('db_models', [])[:10]) or 'None'}",
    ]
    matched_syms = code_ctx.get("matched_symbols", [])
    if matched_syms:
        ctx_sections.append("Matched Symbols:\n" + "\n".join(f"- {s}" for s in matched_syms[:15]))
    matched_deps = code_ctx.get("matched_dependencies", {})
    if matched_deps:
        ctx_sections.append("Relevant File Dependencies:\n" + "\n".join(f"- {fn}: {', '.join(deps)}" for fn, deps in matched_deps.items()))
    excerpts = code_ctx.get("excerpts", [])
    if excerpts:
        blocks = [
            f"[{ex['file']}:L{ex['start_line']}-L{ex['end_line']}]\n{ex['code']}"
            for ex in excerpts
        ]
        ctx_sections.append("Relevant Source Code Excerpts:\n" + "\n\n".join(blocks))
    prefs = brief.get("global_preferences", [])
    if prefs:
        ctx_sections.append("Global Preferences:\n" + "\n".join(f"- {p['title']}: {p['content'][:220]}" for p in prefs[:5]))
    proj_mems = brief.get("project_memories", [])
    if proj_mems:
        ctx_sections.append("Project Memories:\n" + "\n".join(f"- [{m['verification_status']}] {m['title']}: {m['content'][:220]}" for m in proj_mems[:5]))
    hits = mem_hits.get("results", [])
    if hits:
        ctx_sections.append("Semantic Memory Matches:\n" + "\n".join(f"- [{h['scope']}/{h['kind']}] {h['title']}: {h['content'][:220]}" for h in hits[:5]))

    return {
        "question": question,
        "path": root,
        "system": system_prompt,
        "prompt": "\n\n".join(ctx_sections),
        "detected_stacks": intel.get("stacks", []),
        "global_preferences_count": len(prefs),
        "project_memories_count": len(proj_mems),
        "semantic_matches_count": len(hits),
        "matched_symbols_count": len(matched_syms),
        "code_excerpts_count": len(excerpts),
        "matched_files": [ex["file"] for ex in excerpts],
        "recommended_skills": [s["skill"] for s in route_info.get("recommended_skills", [])],
    }


def super_ask(
    question: str,
    target_path: str = ".",
    task_complexity: str = "balanced",
    privacy_mode: str = "standard",
    preferred_provider: str = "",
    execute: bool = True,
    dry_run: bool = False,
) -> str:
    """Answer an engineering question grounded in saved preferences, project memories, and codebase intelligence."""
    q = (question or "").strip()
    if not q:
        return json.dumps({"status": "error", "detail": "Question must not be empty."}, indent=2)

    grounded = build_grounded_prompt(q, target_path)
    orch = providers.ProviderOrchestrator()
    avail = orch.available_providers()
    if dry_run or not execute or not any(avail.values()):
        plan = orch.select_chain(
            task_complexity=task_complexity,
            privacy_mode=privacy_mode,
            preferred_provider=preferred_provider,
            requires_tools=False,
            requires_structured=False,
        )
        return json.dumps(
            {
                "status": "grounded_context_only",
                "reason": "dry_run" if dry_run else ("execute_disabled" if not execute else "no_provider_credentials_configured"),
                "grounded": {
                    "path": grounded["path"],
                    "detected_stacks": grounded["detected_stacks"],
                    "recommended_skills": grounded["recommended_skills"],
                    "global_preferences_count": grounded["global_preferences_count"],
                    "project_memories_count": grounded["project_memories_count"],
                    "semantic_matches_count": grounded["semantic_matches_count"],
                    "matched_symbols_count": grounded["matched_symbols_count"],
                    "code_excerpts_count": grounded["code_excerpts_count"],
                    "matched_files": grounded["matched_files"],
                },
                "prompt_preview": grounded["prompt"],
                "routing_plan": plan,
            },
            indent=2,
        )

    res = orch.invoke_model(
        prompt=grounded["prompt"],
        system=grounded["system"],
        task_complexity=task_complexity,
        privacy_mode=privacy_mode,
        preferred_provider=preferred_provider,
        max_tokens=1500,
        dry_run=False,
    )
    return json.dumps(
        {
            **res,
            "grounded": {
                "path": grounded["path"],
                "detected_stacks": grounded["detected_stacks"],
                "recommended_skills": grounded["recommended_skills"],
                "global_preferences_count": grounded["global_preferences_count"],
                "project_memories_count": grounded["project_memories_count"],
                "semantic_matches_count": grounded["semantic_matches_count"],
                "matched_symbols_count": grounded["matched_symbols_count"],
                "code_excerpts_count": grounded["code_excerpts_count"],
                "matched_files": grounded["matched_files"],
            },
        },
        indent=2,
    )
