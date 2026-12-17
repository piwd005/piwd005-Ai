---
name: hypothesis-root-cause-debugging
description: >
  Evidence-first root-cause debugging discipline with single-hypothesis isolation,
  caller blast-radius checks, and a strict 3-strike architectural escalation gate
  to prevent low/medium models from symptom-patching loops.
  Use when diagnosing bugs or test failures without symptom patching.
license: MIT
---

# Hypothesis Root-Cause Debugging

Never patch a symptom blindly or retry variations of a broken guess.

## When to Activate

- Investigating failing tests, production errors, stack traces, flaky UI/E2E runs, race conditions, or regressions.
- Any time a model is tempted to tweak a line without explaining the causal chain.

## Mandatory Debugging Loop

1. **Reproduce Deterministically First**
   - Run the narrowest failing test or command and record the exact exit code, error type, and first application-level stack frame (`file:line`).
2. **Trace Callers & Sibling Paths**
   - Read 40–100 lines around the failing frame and grep every caller/sibling. A bug in one caller often exists in sibling callers of the shared helper.
3. **Form ONE Falsifiable Hypothesis Before Editing**
   - Write down: *"Because `<condition>` at `file:line`, `<behavior>` occurs; changing `<root cause>` will make `<exact check>` pass."*
4. **Apply One Minimal Root-Cause Fix**
   - Fix at the shared root cause, not via a try/except swallow or caller-only band-aid.
5. **Run Proof + Regression Guard**
   - Re-run the failing check PLUS surrounding unit/integration tests and add/keep a regression test covering the exact failure mode.

## 3-Strike Escalation Gate (Anti-Thrashing Rule)

- Count failed edit-and-test attempts on the same issue.
- **After 2 failed attempts (Strike 3)**:
  1. **STOP editing code.**
  2. Run `super_diff_risk` / `git diff` to see accumulated drift; revert speculative edits if confused.
  3. Re-read the architecture assumptions from scratch or invoke `super_ask` / `root-cause-debugger` / a `reasoning`-tier model with ONLY the exact failing trace and minimal excerpt.
