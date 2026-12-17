---
name: test-driven-implementation
description: >
  Strict Red-Green-Refactor test-first implementation discipline: write a failing
  test or assertion before new production code, watch it fail, implement the minimal
  root-cause fix, and refactor only while green.
  Use when implementing features or fixes with Red-Green-Refactor TDD.
license: MIT
---

# Test-Driven Implementation (Red -> Green -> Refactor)

Production code written without watching a test fail first leaves untested assumptions behind.

## When to Activate

- Building new endpoints, business logic, validators, parsers, security guards, bug fixes, or behavioral refactors.
- Skip only for pure documentation edits, formatting-only diffs, or throwaway spikes (and state clearly if skipped).

## Mandatory 5-Step Cycle

1. **RED — Write the Failing Check First**
   - Translate the query's acceptance criteria and top edge cases (empty input, auth failure, invalid state, boundary value) into a concrete unit/integration test (`pytest`, `unittest`, PHPUnit, Vitest, `@odoo/hoot`).
2. **Verify RED — Watch It Fail for the Right Reason**
   - Run the new test alone and confirm it FAILS specifically because the behavior is missing or broken (not due to a syntax/import typo). If it unexpectedly passes, your test is not exercising the new behavior.
3. **GREEN — Write Minimal Production Code (`Ponytail`)**
   - Implement the simplest shared root-cause code needed to satisfy the failing test and invariants. Zero speculative abstractions or unrequested features.
4. **Verify GREEN — Observe Clean Pass**
   - Re-run the new test PLUS the full relevant suite (`super-dev verify --run-tests`, `pytest`, `ruff`) and confirm zero failures and zero skipped assertions.
5. **REFACTOR — Remove Duplication While Green**
   - Extract shared helpers or tighten types only after tests are green, then re-run tests + linters after your last edit.
