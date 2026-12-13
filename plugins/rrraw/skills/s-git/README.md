# s-git

Local git specialist: merge/catch-up, conflict fix, safety, worktrees, squash, merged-branch cleanup. Human index only — runtime policy is [SKILL.md](SKILL.md). Model-invocable for ambient local-git work (not PR/MR ship).

## Why

Agents mutate local git history and worktrees without silent `--force`, accidental `clean -fd`, or orphaned worktrees — while deferring PR/MR ship to s-ci.

## What

Owns repo-root resolution, **merge from parent or `--target`**, **`--fix-conflicts`** (no merge), **`--update` / `--bump`** unmerged local branches, destructive-git safety, **commit tip branch** (protected divert and optional **`--new-branch`** / `--commit-new-branch`) with `<type>/<slug>` naming, worktree lifecycle, local squash onto base, **`--clean`** merged local branches, conflict-resolution routing, and version-field conflict auto-resolve (latest semver). Also owns **change context** for other skills: one script resolves a git target and returns changed files, blast radius, callers, and impacted tests from a local code graph ([refs/change-context.md](refs/change-context.md)). Default **auto on** (`--manual` for confirm-heavy runs).

**Out of scope:** Forge PR/MR lifecycle, CI/publish/deploy, and application code implement/review (owned by sibling skills).

## When

### Use when

- Catch up from the detected base branch or `--target` (`--merge`, `--auto-merge`)
- Conflict markers or unmerged paths already present (`--fix-conflicts`)
- Local commits, rebase, stash, amend, reflog recovery
- Worktrees, merge conflicts (incl. version-field auto-resolve), local squash, unmerged local branch catch-up (`--update` / `--bump`), merged local branch cleanup (`--clean`)
- Any `git` mutation when **not** opening or updating a PR/MR

### Avoid when

- User intent is open/update PR/MR, CI YAML, publish, or deploy — even if local commits remain → `s-ci`
- User intent is implement/refactor/tests/security audit/local code review and git is incidental → `rr-builder`

## Philosophy

- Confirm before history rewrite or discarding uncommitted work (**effective `auto`** skips only when safe defaults apply)
- Never land commits on trunk or `release/*` — **Commit tip branch** per commit ref; with commit, use `--commit --new-branch` or `--commit-new-branch` for a fresh `<type>/<slug>` tip on any branch
- Local history only — forge PR/MR ship belongs to s-ci
- Prefer indexed helper CLIs over reinvented shell chains
- Eval-first: fix FAIL audit ids; preserve local-git specialist outcome
- Quiet finish commits — no full status or hook-stream dumps into context

## Design notes

- **Trunk vs release enforcement:** `main`/`master` are hook-denied (`git_branch_guard`) **and** skill-diverted. `release/*` is skill-divert only — hook expand was skipped to avoid blocking humans/agents who intentionally work on a release tip; honor the skill or commits can still land there.
- **Preflight owns tip class:** `finish_commit_preflight.py` emits `tip_class` / `divert_required` so agents do not re-invent branch matching.

## UX

### Invoke

Ambient match on local git / merge-catch-up / bump-locals / fix-conflicts / worktree / conflict / squash / clean-merged tasks; not for PR/MR ship. Flags: `--merge`, `--fix-conflicts`, `--clean`, `--update` / `--bump`, `--target`, `--auto-merge`, `--commit` (sub: `--new-branch`; shorthand `--commit-new-branch`), `--push`, `--auto` / `--manual`.

### Intake

Resolve envelope via `resolve_input.py` per input-resolution ref; `REPO_ROOT` via repo-root ref; load one task ref from the SKILL table.

### Clarify

Load-ref fallback and dirty-tree clean options: Prefer AskQuestion; text-mode same options; no stall. Confirm before destructive discard/rewrite unless **effective `auto`** safe-default applies.

### Output

Command finished or user declined; helper stdout is `key=value` (see scripts README).

### Close

Stop on declined confirm, safety gate, `CONFLICTING_FLAGS`, `new_branch_requires_commit`, `no_conflicts`, or conflict finish Stop — do not continue into s-ci ship.

## Constraints

- **Safety:** Confirm before history rewrite or discarding work (safety ref)
- **Commit tip branch:** Never `git commit` on `main`/`master` or `release/*` without `<type>/<slug>` divert first; commit sub-flag `--new-branch` / `--commit-new-branch` creates a tip on any branch. Trunk also fail-closed via plugin `git_branch_guard` hook; release is skill-honor only
- **Boundary:** Remote push only via loaded squash ref; never when intent is forge PR/MR → s-ci
- **Scripts:** Prefer indexed helper CLIs (invoke/stdout in scripts README)
- **Paths:** Plugin-root relative only
- **Eval-first:** Fix FAIL audit ids only; preserve local-git specialist outcome

## Notes

Policy / helpers:

- `refs/safety.md`, `refs/commit.md`, `refs/input-resolution.md`
- `scripts/README.md` (`resolve_input.py`, squash, clean, update-unmerged, preflight, …)

```
s-git/
├── SKILL.md
├── README.md
├── refs/      # merge-from-target, conflict-resolution, commit, params, input-resolution, …
└── scripts/   # resolve_input, squash, clean, update-unmerged-local-branches, resolve_repo_root,
               # resolve_parent_branch, finish_commit_preflight, resolve_version_conflicts
```
