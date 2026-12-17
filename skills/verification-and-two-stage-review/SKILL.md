---
name: verification-and-two-stage-review
description: >
  Adversarial pre-mortem thinking, isolated two-stage review (Spec Compliance
  then Code Quality/Security), and fresh post-edit verification gate before
  claiming any task is complete.
  Use when verifying spec compliance, code quality, and fresh test proof.
license: MIT
---

# Verification & Two-Stage Review

Never mark work done just because edits look plausible. Prove both **what** was asked and **how safely** it was built.

## Stage 0 — Adversarial Pre-Mortem (Before Finalizing)

Ask yourself before running final checks:
- What happens if input is `None`, empty string, duplicate ID, negative/huge number, or unauthorized actor?
- Did I fix only one caller while sibling callers still carry the bug?
- Could any change introduce an N+1 query, missing DB index, unclosed resource, SSRF, or hardcoded secret?

## Stage 1 — Spec Compliance Review (Zero Dropped Gaps)

Walk the user's request sentence by sentence against `git diff`:
- Check off every requested file, endpoint, UI state (desktop + mobile), error behavior, and edge case.
- Flag any missing requirement, silent omission, or unrequested scope creep.

## Stage 2 — Code Quality & Security Review

Inspect the diff cleanly (or dispatch `spec-and-code-reviewer` with ONLY `git diff` + the requirements spec, without noisy session history):
- Verify clean modularity, zero duplicated logic, parameterized SQL, `shell=False`, bounded timeouts (`<= 5s-15s`), and zero secret patterns (`super-dev git-audit`).
- Classify findings as **Critical** (fix immediately before reporting), **Important** (fix before concluding), or **Minor**.

## Stage 3 — Fresh Execution Proof Gate

1. Re-run exact verification commands (`pytest`, `ruff`, `super-dev verify --run-tests`, `super-dev git-audit`, and `web-audit`/Playwright for UI) **after the final edit**.
2. Read the real exit code, pass counts, and screenshots before answering. Never extrapolate, edit numbers, or report an unrun check as `PASS`.
