# s-git helper scripts

Bash/Python helpers for input-envelope resolve, local squash, merged-branch cleanup, repo-root resolve, finish-commit / tip-divert preflight, and version-conflict auto-resolve. Invoke from the **target git repo** (cwd = repo root) unless `--repo` / `--candidate` is passed. Paths below are relative to the **rrraw plugin root**.

## Invoke

```bash
# Input envelope (effective.* / task / stop)
python3 skills/s-git/scripts/resolve_input.py -- --merge --target main
python3 skills/s-git/scripts/resolve_input.py --repo <path> -- --fix-conflicts
python3 skills/s-git/scripts/resolve_input.py --tokens '--clean --manual'

# Repo root resolve/validate
python3 skills/s-git/scripts/resolve_repo_root.py
python3 skills/s-git/scripts/resolve_repo_root.py --candidate <path>

# Merge parent / target resolve
python3 skills/s-git/scripts/resolve_parent_branch.py
python3 skills/s-git/scripts/resolve_parent_branch.py --target <ref>
python3 skills/s-git/scripts/resolve_parent_branch.py --repo <path>

# Finish-commit / tip-divert preflight (any effective commit)
python3 skills/s-git/scripts/finish_commit_preflight.py
python3 skills/s-git/scripts/finish_commit_preflight.py --repo <path>

# Squash onto base
bash skills/s-git/scripts/squash-onto-base.sh --verify-only [<source-branch>]
bash skills/s-git/scripts/squash-onto-base.sh --force-push [<source-branch>]

# Clean merged local branches
bash skills/s-git/scripts/clean-merged-local-branches.sh --worktree-status
bash skills/s-git/scripts/clean-merged-local-branches.sh --plan
bash skills/s-git/scripts/clean-merged-local-branches.sh --delete

# Update unmerged local branches (pull tracking, merge parent)
bash skills/s-git/scripts/update-unmerged-local-branches.sh --plan
bash skills/s-git/scripts/update-unmerged-local-branches.sh --apply
bash skills/s-git/scripts/update-unmerged-local-branches.sh --apply --push

# Change context for a git target (graph-backed; contract: refs/change-context.md)
python3 skills/s-git/scripts/change_context.py files --target mr
python3 skills/s-git/scripts/change_context.py review --target mr --out .ai/review/<runId>/change-context.json
python3 skills/s-git/scripts/change_context.py callers --symbol path/to/mod.py::fn
python3 skills/s-git/scripts/change_context.py tests --target worktree

# Version-field merge conflicts (latest semver)
python3 skills/s-git/scripts/resolve_version_conflicts.py --plan
python3 skills/s-git/scripts/resolve_version_conflicts.py --apply
```

Policy gates and when-to-run: `skills/s-git/refs/input-resolution.md`, `skills/s-git/refs/commit.md`, `skills/s-git/refs/merge-from-target.md`, `skills/s-git/refs/squash-before-merge.md`, `skills/s-git/refs/clean-local-branches.md`, `skills/s-git/refs/update-local-branches.md`, `skills/s-git/refs/conflict-resolution.md`, `skills/s-git/refs/repo-root.md`, `skills/s-git/refs/safety.md`.

## resolve_input.py

Parse user tokens into the `effective.*` / `task` / `stop` envelope ([refs/input-resolution.md](../refs/input-resolution.md)).

| Flag | Meaning |
|------|---------|
| `-- <tokens…>` | Positional skill/shared flags after a bare `--` |
| `--tokens '…'` | Quoted flag string when argv split is awkward |
| `--repo <path>` | Git repo root for `repo_root` + `no_conflicts` preflight (default: cwd) |
| `--skip-conflict-check` | Skip empty-unmerged check for `--fix-conflicts` |

**Stdout:** `status=ok|error`, `task`, `stop` (empty or `CONFLICTING_FLAGS` / `new_branch_requires_commit` / `no_conflicts`), `target`, `repo_root`, `effective_auto|commit|push|new_branch|fix|skip_hooks|dry_run=yes|no`, optional `unknown`. Bare NL `commit` / `push` (and glue `and` / `then`) set the matching poles and are **not** left in `unknown`. **Exit:** `0` ok (including non-empty `stop` — agent must halt); `1` parse/repo error.

Smoke: `bash skills/s-git/scripts/tests/test_resolve_input.sh`.

## resolve_repo_root.py


| Flag | Meaning |
|------|---------|
| (none) | Emit cwd git toplevel |
| `--candidate <path>` | Validate user-supplied path is the work-tree root |

**Stdout:** `status=ok|error`, `repo_root` (ok), or `error`/`message`/`remediation`. **Exit:** `0` ok; `1` error.

## resolve_parent_branch.py

| Flag | Meaning |
|------|---------|
| (none) | Implicit parent from a differently named `HEAD` upstream, else `rr-ci resolve-base`; default-base (`master` then `main`) on integration branches or without origin refs |
| `--target <ref>` | Explicit merge source short name or ref |
| `--branch <name>` | Resolve parent as if that local branch were HEAD |
| `--repo <path>` | Git repo root (default: cwd) |

**Stdout:** `status=ok|error`, `head`, `parent` (short name), `target` (ref to merge), `source=explicit|upstream|resolve-base|default-base`, `target_kind=upstream|origin|local`. **Exit:** `0` ok; `1` error.

Picks the newest tip among upstream → `origin/<name>` → local `refs/heads/<name>` for the resolved parent short name.

## finish_commit_preflight.py

Preflight for **any** effective commit (merge/rebase finish and ordinary commits). Also classifies HEAD for protected-tip divert (`skills/s-git/refs/commit.md`).

| Flag | Meaning |
|------|---------|
| `--repo <path>` | Git repo root (default: cwd) |
| `--warn-threshold <n>` | Warn when hooks likely and staged count ≥ n (default: 50) |

**Stdout:** `status=ok|error`, `branch`, `tip_class=trunk|release|other`, `divert_required=yes|no`, `staged_count`, `hooks_likely=yes|no`, `warn=yes|no`, `warn_threshold`. **Exit:** `0` ok; `1` error (incl. detached HEAD).

| `tip_class` | When |
|-------------|------|
| `trunk` | `main` or `master` (hook + skill divert) |
| `release` | name starts with `release/` (skill divert only) |
| `other` | all other branches |

**hooks_likely** detects Husky, lefthook, `.pre-commit-config.yaml`, lint-staged markers, and `package.json` `"lint-staged"`.

## squash-onto-base.sh

| Mode / flag | Meaning |
|-------------|---------|
| `--verify-only` | Clone, squash, tree-check; print summary; do not push |
| `--force-push` | Same checks, then force-with-lease after confirm; sync caller repo |
| `[<source-branch>]` | Defaults to current branch |
| `--yes` | Skip force-push confirmation |
| `--auto-cleanup` / `--no-cleanup` | Temp clone cleanup |
| `--integrate rebase\|none` | Rebase onto origin base before squash (default: none) |
| `--base <branch>` | Override base (else `rr-ci resolve-base`; required when the source is `main`/`master`/`develop`/`release/*` without an open PR) |

Env: `BASE_BRANCH`, `OUTPUT_BRANCH`, `COMMIT_MSG`, `COMMIT_SUBJECT`.

**Stdout:** `key=value` status block (`status=…`, optional `error`/`message`/`remediation`, tree SHAs). **Exit:** `0` success; non-zero on failure or skip (e.g. GitLab host skip).

## clean-merged-local-branches.sh

| Flag | Meaning |
|------|---------|
| `--worktree-status` | Emit `dirty` / `start_branch` / `base` / `start_merged` (allows dirty) |
| `--plan` | Classify only; print candidates |
| `--delete` | Classify then delete confirmed merged locals |
| `--base <name>` | Override base (default: auto master→main) |
| `--checkout-base` | When clean and HEAD ≠ base, checkout base before sync |
| `--skip-validation` | Skip pre-flight/pull (manual testing only) |

`--plan`/`--delete` require a clean worktree unless dirty-tree orchestration in the clean ref applies. **Stdout:** status/`key=value` classification. **Exit:** `0` success; `1` error.

## update-unmerged-local-branches.sh

| Flag | Meaning |
|------|---------|
| `--plan` | Classify candidates + planned pull/merge-parent; no mutations |
| `--apply` | Pull tracking when ahead, merge parent when ahead, optional push |
| `--base <name>` | Base for unmerged filter (default: auto master→main) |
| `--target <ref>` | Force explicit parent for every branch (`resolve_parent_branch --target`) |
| `--push` | Non-force push after successful per-branch update |
| `--skip-hooks` | `--no-verify` on merge commits when committing |
| `--skip-validation` | Skip fetch + primary clean check (manual testing only) |

Per-branch rows: `branch=`, `action=`, `status=ok|skipped|conflict|error`, optional `reason=`, `worktree=`. Summary: `status=ok|conflict|error`, `base=`, `mode=`, counts. **Exit:** `0` completed (no open conflict); `2` paused on conflict (agent auto-resolve); `1` preflight failure.

## resolve_version_conflicts.py

Auto-resolve **version** fields in unmerged conflict hunks — **latest semver wins**. Field-scoped; never whole-file ours/theirs. Allowed paths: `*/.cursor-plugin/plugin.json`, `*/.claude-plugin/plugin.json`, `pyproject.toml`, `marketplace.json`.

| Flag | Meaning |
|------|---------|
| `--plan` | Print planned resolutions; do not write |
| `--apply` | Write version resolutions into the work tree |
| `--repo <path>` | Git repo root (default: cwd) |
| `--file <path>` | Limit to path (repeatable); default = all unmerged allowed paths |

**Stdout:** `key=value` (`status=ok|partial|error`, `resolved`, `remaining`, `files_applied` / `files_planned`, `files_remaining`, `files_skipped`). **Exit:** `0` clean or nothing to do; `1` error; `2` versions fixed but non-version conflicts remain (continue conflict-resolution workflow).

## change_context.py

Views (`ensure`, `files`, `review`, `callers`, `tests`, `dead-code`, `hotspots`, `rename-preview`, `overview`) over a target (`mr` default, `staged`, `worktree`, `range`, `paths`, `all`). Contract, install-confirm gate, and error handling: [refs/change-context.md](../refs/change-context.md).

The engine is [code-review-graph](https://github.com/tirth8205/code-review-graph) (`>=2.4,<3`), invoked as a CLI from the `CrgCli` class only; `RR_CRG_BIN` overrides the binary path. `--target mr` resolves its base via `skills/s-ci/scripts` `rr-ci resolve-base`.

**Stdout:** `{command, ok, result, error}` JSON. **Exit:** `0` ok; `1` error (`crg_missing`, `install_failed`, `unsupported_version`, `bad_target`, `empty_target`, `graph_busy`, `graph_build_failed`, `graph_query_failed`, `ambiguous_symbol`, `symbol_not_found`); `2` usage. Tests: `tests/rrraw/unit/test_s_git_change_context.py`.
