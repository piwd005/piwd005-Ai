---
name: first-principles-planner
description: >
  Think-before-code architecture and micro-spec decomposition skill that lets
  high, medium, and low models execute complex engineering tasks without
  guessing paths, breaking invariants, or thrashing across edits.
  Use when decomposing complex multi-file changes into a compact micro-spec.
license: MIT
---

# First-Principles Planner

Think before editing so every implementation turn hits the target in one pass.

## When to Activate

- Starting a non-trivial feature, bug fix touching more than 1 file, refactor, or schema change.
- Using a `fast` or `balanced` model where ambiguous instructions would otherwise cause hallucinated symbols or trial-and-error edits.
- Separating planning tokens from implementation tokens (Planner-Worker Split).

## Mandatory 5-Step Pre-Edit Protocol

1. **Ground in Real Code First (Zero Guessing)**
   - Run `super_intelligence`, `super_context`, or targeted `rg` / bounded `view_file` slices (`StartLine`..`EndLine <= 150`).
   - Load `memory_project_brief` to recover past architectural decisions and constraints.
2. **State the Invariants (What Must Remain True)**
   - List 3–5 concrete invariants: API contract stability, DB transaction/FK boundaries, security trust boundaries, UI state/responsive constraints, and error-handling behavior.
3. **Enumerate Edge Cases Before Writing Code**
   - Empty / null / missing relations, concurrent writes / idempotency, malformed external input, partial failure / rollback, backwards compatibility.
4. **Write a Compact Micro-Spec (Max 10 Lines)**
   - Exact files and symbol names to modify.
   - Data flow change (`caller -> callee -> persistence/response`).
   - Exact verification command that proves the change works (`pytest ...`, `ruff ...`, `super-dev verify ...`).
5. **Execute & Verify Atomically**
   - Apply the smallest root-cause diff (`Ponytail` ladder).
   - Run the exact verification command immediately after the final edit.

## Planner-Worker Split (Cut High-Model Cost)

- Let a `reasoning` model (or thorough discovery pass) output ONLY the 10-line Micro-Spec above rather than writing boilerplate.
- Let a `fast` or `balanced` model (or `cost-aware-implementer` subagent) execute the Micro-Spec against real files and run `super_verify` / `pytest` / `ruff` to self-correct deterministically.
