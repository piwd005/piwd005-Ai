---
name: cost-aware-model-tiering
description: >
  Playbook for minimizing expensive flagship reasoning model spend while elevating
  low (fast) and medium (balanced) models to senior/principal output reliability
  using deterministic tools, bounded context, and cascade escalation.
  Use when routing tasks across fast, balanced, and reasoning model tiers.
license: MIT
---

# Cost-Aware Model Tiering & Low/Medium Elevation

Great engineering comes from deterministic discovery, crisp specs, and automated verification — not burning flagship reasoning tokens on grepping and boilerplate.

## 1. Deterministic Tools Before LLM Tokens (0 LLM Cost)

Always run deterministic local tools BEFORE calling a paid reasoning step:
- `memory_project_brief` — load prior decisions/fixes so you don't re-discover them.
- `super_route` / `super-dev route` — select top skills, tools, and right-sized model tier.
- `super_intelligence` / `super_context` — extract AST symbols, endpoints, DB models, and git state without reading entire repositories.
- `super_sec_audit`, `super_verify`, `super_diff_risk` — catch bugs mechanically instead of paying an LLM to eyeball syntax/lint/SAST.

## 2. Tier Assignment Matrix (Lowest Tier That Guarantees Correctness)

- **`fast` (Low Tier — Haiku / Flash / GPT-4o-mini / local Ollama)**:
  - File search/reading, concise explanations, docstrings, typo/lint fixes, AST test stubs (`super_test_gen`), and implementing an explicit `<10-line` Micro-Spec backed by `pytest`/`ruff`/`super_verify`.
- **`balanced` (Medium Tier — Sonnet / GPT-4.1 / local Qwen-Coder)**:
  - Standard single- or multi-file feature implementation, API endpoints, React/OWL UI updates, SQL queries, and routine bug fixes verified by automated tests + SAST.
- **`reasoning` (High Tier — Opus / Gemini Pro / o3 / DeepSeek-R1)**:
  - Reserved strictly for: ambiguous system architecture/RFCs, distributed race conditions or PostgreSQL deadlocks, security threat modeling, risky schema/data migrations, or unresolved Strike-3 escalations.

## 3. Making Low & Medium Models Perform Like High Models

Low/medium models match high models when four rules are enforced:
1. **Bounded Excerpts (`<= 150 lines`)**: Use `super_ask --compact` or `StartLine`/`EndLine` slices instead of stuffing whole files into context.
2. **Spec-Before-Edit (`first-principles-planner`)**: Never prompt a fast model with a vague goal; give/generate exact `file:symbol` targets and acceptance tests first.
3. **Closed-Loop Verification**: Always run `super-dev verify --run-tests`, `ruff`, or Playwright QA after edits so fast models self-correct against real compiler/test errors.
4. **Cascade Escalation (`auto_escalate`)**: Start on `fast`/`balanced` with `super_model_route --max-cost`; escalate to `reasoning` ONLY when verification fails after 2 focused attempts.
