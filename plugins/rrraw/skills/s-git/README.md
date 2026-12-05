# s-git

Local git specialist: merge/catch-up, conflict fix, safety, worktrees, squash, merged-branch cleanup. Human index only — runtime policy is [SKILL.md](SKILL.md). Model-invocable for ambient local-git work (not PR/MR ship).

## Why

Agents mutate local git history and worktrees without silent `--force`, accidental `clean -fd`, or orphaned worktrees — while deferring PR/MR ship to s-ci.

## What

Owns repo-root resolution, **merge from parent or `--target`**, **`--fix-conflicts`** (no merge), **`--update` / `--bump`** unmerged local branches, destructive-git safety, **commit tip branch** (protected divert and optional **`--new-branch`** / `--commit-new-branch`) with `<type>/<slug>` naming, worktree lifecycle, local squash onto base, **`--clean`** merged local branches, conflict-resolution routing, and version-field conflict auto-resolve (latest semver). Default **auto on** (`--manual` for confirm-heavy runs).

**Out of scope:** PR/MR create/update, forge APIs, pipeline debug, publish/deploy (→ s-ci); implement/review code (→ rr-builder).

## When

### Use when

- Catch up from `main`/`master` or `--target` (`--merge`, `--auto-merge`)
- Conflict markers or unmerged paths already present (`--fix-conflicts`)
- Local commits, rebase, stash, amend, reflog recovery
- Worktrees, merge conflicts (incl. version-field auto-resolve), local squash, unmerged local branch catch-up (`--update` / `--bump`), merged local branch cleanup (`--clean`)
- Any `git` mutation when **not** opening or updating a PR/MR

### Avoid when

- Intent is open/update PR/MR, CI YAML, publish, or deploy → `s-ci`
- Implement, refactor, tests, security audit, or local code review → `rr-builder`

## Philosophy

- Confirm before history rewrite or discarding uncommitted work (**effective `auto`** skips only when safe defaults apply)
- Never land commits on trunk or `release/*` — **Commit tip branch** per [refs/commit.md](refs/commit.md); with commit, use `--commit --new-branch` or `--commit-new-branch` for a fresh `<type>/<slug>` tip on any branch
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

Resolve envelope per [refs/input-resolution.md](refs/input-resolution.md); `REPO_ROOT` via [refs/repo-root.md](refs/repo-root.md); load one task ref from the SKILL table.

### Clarify

Load-ref fallback and dirty-tree clean options: Prefer AskQuestion; text-mode same options; no stall. Confirm before destructive discard/rewrite unless **effective `auto`** safe-default applies.

### Output

Command finished or user declined; helper stdout is `key=value` (see scripts README).

### Close

Stop on declined confirm, safety gate, `CONFLICTING_FLAGS`, `new_branch_requires_commit`, `no_conflicts`, or conflict finish Stop — do not continue into s-ci ship.

## Constraints

- **Safety:** Confirm before history rewrite or discarding work — [refs/safety.md](refs/safety.md)
- **Commit tip branch:** Never `git commit` on `main`/`master` or `release/*` without `<type>/<slug>` divert first; commit sub-flag `--new-branch` / `--commit-new-branch` creates a tip on any branch — [refs/commit.md](refs/commit.md). Trunk also fail-closed via plugin `git_branch_guard` hook; release is skill-honor only.
- **Boundary:** Remote push only via loaded squash ref; never when intent is forge PR/MR → s-ci
- **Scripts:** Helper CLIs — [scripts/README.md](scripts/README.md)
- **Paths:** Plugin-root relative only
- **Eval-first:** Fix FAIL audit ids only; preserve local-git specialist outcome

## Notes

```
s-git/
├── SKILL.md
├── README.md
├── refs/      # merge-from-target, conflict-resolution, commit, params, …
└── scripts/   # squash, clean, update-unmerged-local-branches, resolve_repo_root,
               # resolve_parent_branch, finish_commit_preflight, resolve_version_conflicts
```