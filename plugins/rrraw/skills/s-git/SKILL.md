---
name: s-git
description: Local git — merge/catch-up, bump unmerged locals, fix conflicts, clean merged branches, worktrees, squash, safety (not PR/MR ship).
---

# s-git

**Human overview:** [README.md](README.md)

**Scripts:** helper CLIs — [scripts/README.md](scripts/README.md).

## Purpose

Steer **local** git operations and which ref to load. Do not replace upstream Git documentation. Destructive commands follow [refs/safety.md](refs/safety.md).

**Boundary:** Local commits and pre-PR history rewrite live here. Remote push only via a loaded squash ref — never when intent is open/update PR/MR → **s-ci**. Force-push in the squash ref is still pre-forge squash (s-git).

## When to use

- Merge parent or explicit target into the current branch (`--merge`)
- Fix conflicts already in the work tree without merging (`--fix-conflicts`)
- Branches, rebase, stash, amend, reflog recovery
- Worktrees for isolated worker steps
- Squash onto a base branch (local / pre-forge)
- Delete merged **local** branches (`--clean`)
- Catch up **unmerged** local branches (`--update` / `--bump`)
- Any `git` mutation when **not** opening or updating a PR/MR
- Change context for a git target (changed files, blast radius, callers, impacted tests) — other skills Load [refs/change-context.md](refs/change-context.md)

## When not to use

- Creating or updating a **PR/MR**, pipeline debug, reviews, CI YAML, publish, or deploy → **s-ci** (that skill may commit/push as part of ship; still **Read** [refs/safety.md](refs/safety.md) before rewrite/force-push)
- Implement, refactor, tests, security audit, or local code review → **rr-builder**
- Forge-specific `gh` / `glab` API flows → nested **s-ci/github** or **s-ci/gitlab**

## Procedure

TodoWrite `merge: false` with ids `resolve`, `resolve-root`, `load-ref`, `execute` when the task has 3+ verifiable git steps; omit for a single command.

1. **resolve** — [refs/input-resolution.md](refs/input-resolution.md) (runs `resolve_input.py`; flag catalog stays in [refs/params.md](refs/params.md)). Done: `effective.*` envelope (`auto` default **on**); halt if stdout `stop=` is non-empty.
2. **resolve-root** — [refs/repo-root.md](refs/repo-root.md). Done: `REPO_ROOT` set; `git -C "$REPO_ROOT"`.
3. **load-ref** — Read the matching row below. When **effective `commit`** or **effective `push`** applies this run, also **Read** [refs/commit.md](refs/commit.md). Done: ref(s) loaded.

| Task | Flags (examples) | Read |
|------|------------------|------|
| Merge from target | `--merge`, `--auto-merge`, `--target` | [refs/merge-from-target.md](refs/merge-from-target.md) |
| Merge conflicts (existing state) | `--fix-conflicts` | [refs/conflict-resolution.md](refs/conflict-resolution.md) |
| Commit / push / hook-fix (any mutating finish commit) | (any finish commit) | [refs/commit.md](refs/commit.md) |
| Risk, force-push, recovery | | [refs/safety.md](refs/safety.md) |
| Delegated worktrees | | [refs/worktree-lifecycle.md](refs/worktree-lifecycle.md) |
| Local squash onto base (forge without native squash-on-merge) | | [refs/squash-before-merge.md](refs/squash-before-merge.md) |
| Delete merged local branches | `--clean` | [refs/clean-local-branches.md](refs/clean-local-branches.md) |
| Update unmerged local branches | `--update`, `--bump`, `--update-branches`, `--bump-branches` | [refs/update-local-branches.md](refs/update-local-branches.md) |
| Change context (files, impact, callers, tests) | (any skill needing diff context) | [refs/change-context.md](refs/change-context.md) |

**Fallback (no matching row):** AskQuestion to classify the task, or load [refs/safety.md](refs/safety.md) before any destructive git.

4. **execute** — Follow the loaded ref(s). Honor **effective autonomy** per `refs/shared/auto-policy.md`.

**Done when:** command finished or user declined.

| Stop | When |
|------|------|
| User declined | Confirm before discard/rewrite (skipped under **effective `auto`** only when the skill safe-default table allows — safety floor still applies) |
| Safety gate | [refs/safety.md](refs/safety.md) blocks |
| Envelope stop | `CONFLICTING_FLAGS`, `new_branch_requires_commit`, `no_conflicts` from resolve |
| Commit stop | [refs/commit.md](refs/commit.md) Stop (e.g. detached HEAD); **Commit tip branch** when `divert_required` or **effective `new_branch`** |
| Conflict finish | [refs/conflict-resolution.md](refs/conflict-resolution.md) finish Stop; warn on large hooked stages; quiet await; no full status/hook dumps |
| `--fix-conflicts` merge | Must not call `git merge` |

Any **effective commit** must honor [refs/commit.md](refs/commit.md).

## Invariants

- Destructive git risk/confirm rules: [refs/safety.md](refs/safety.md) — do not restate them here.
- Commit tip branch (commit sub-flag `--new-branch` / `--commit-new-branch`), message / `--fix` / push: [refs/commit.md](refs/commit.md) — do not restate them here.
- Plugin paths are relative to the **rrraw** plugin root.

## Orchestration

Single-shot when one git command. Multi-step: TodoWrite ids above. No slash-command chaining. Enumerable forks (load-ref fallback): Prefer AskQuestion; text-mode same options; no stall. Task agents: N/A — this skill does not spawn or inject Task agents.
