---
name: git-workflow-and-pr-review
description: "Principal Engineering Git workflows & Code Review mastery: high-signal PR reviews, git bisect root-cause debugging, safe rebase/cherry-pick/hotfix strategies, semantic versioning, and zero-regression release checklists. Use when reviewing PRs, running git bisect, or preparing releases."
---

# Principal Git Workflows & Code Review Standard

Use this skill when reviewing pull requests, hunting regressions with Git history, managing release branches, or auditing diffs before commit/deploy.

---

## 1. High-Signal PR Review Checklist

Inspect every diff across 6 non-negotiable axes:
1. **Correctness & Edge Cases**: Empty lists, `None`/`null`, timezone boundaries, concurrent writes, partial failures.
2. **Data & Migration Safety**: No destructive DDL (`DROP COLUMN`, `NOT NULL` without default/backfill); backward-compatible during rolling deploys.
3. **Performance & Complexity**: Zero N+1 queries, bounded batch sizes, proper indexes on new filter/join columns, no synchronous blocking I/O on request threads.
4. **Security & Secrets**: Auth/RBAC checks on every route/method, parameterized queries, output escaping, zero hardcoded tokens/keys.
5. **Maintainability & Scope**: Minimal, cohesive diff; shared logic extracted cleanly without premature abstraction.
6. **Test Proof**: Tests fail before the fix and pass after; edge cases and failure paths covered.

---

## 2. Fast Regression Hunting (`git bisect`)

When a bug works in an older commit and fails on `HEAD`:
```bash
git bisect start
git bisect bad HEAD
git bisect good <known-good-tag-or-sha>
# Run automated reproducer on each step:
git bisect run pytest tests/test_regression.py -k test_case
git bisect reset
```

---

## 3. Safe Branch & Release Hygiene

- **Protected Production Branches**: Never rewrite shared history (`push --force`) on `main`/`master`/release branches.
- **Hotfix Discipline**: Branch from the production tag, apply the minimal targeted fix, tag patch release (`vX.Y.Z+1`), and cherry-pick forward to `main`.
- **Pre-Review Self-Audit**: Always run `git status`, `git diff --stat`, and targeted tests before handing off a diff.
