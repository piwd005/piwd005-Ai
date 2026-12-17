---
name: query-clarity-and-design
description: >
  Socratic query understanding, intent disambiguation, and compact design lock
  before coding. Prevents silent assumption filling on vague requests without
  stalling when user intent is already unambiguous.
  Use when clarifying ambiguous requests or locking scope before coding.
license: MIT
---

# Query Clarity & Design Lock

Never guess hidden requirements on an ambiguous prompt, and never stall with needless questions when the code already answers them.

## 1. Deconstruct Every Query First

Extract five fields internally (or briefly in your plan) before editing:
- **Objective**: What exact outcome does the user actually want?
- **In Scope**: Which files, endpoints, models, UI surfaces, or environments are affected?
- **Non-Goals**: What must NOT be changed or over-engineered?
- **Hidden Constraints**: Auth/RBAC, backwards compatibility, migrations, performance budgets, mobile/desktop parity, or git safety boundaries.
- **Proof Signal**: What concrete command, test, or screenshot proves completion?

## 2. Check Code & Memory Before Asking

Before asking the user anything:
1. Load `memory_project_brief` for prior decisions and workstation/repo conventions.
2. Run `super_intelligence`, `super_context`, or bounded `rg`/`view_file` checks — if the codebase already defines the naming, framework, schema, or pattern, adopt it silently without asking.

## 3. When to Clarify vs Proceed

- **Clarify First (`ask_question`) ONLY when** ambiguity is genuinely two-way (multiple valid business rules, irreversible/destructive DDL, conflicting constraints, or missing UX/architecture preference). Ask at most 2–3 concise multiple-choice questions — one topic each, recommending the safest option first.
- **Proceed Immediately when** the bug, target, or spec is clear: lock a 4–6 line Design Summary (`Goal -> Affected Symbols -> Invariants -> Edge Cases -> Proof Command`), validate edge cases against the codebase, and move straight into TDD + implementation.
