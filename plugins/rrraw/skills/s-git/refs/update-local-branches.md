# Update unmerged local branches

**When:** Catch up local branches not yet merged into `origin/master` or `origin/main`. Per branch: merge tracking remote when ahead, then merge parent tip from `resolve_parent_branch.py` (per-branch `--branch` or forced `--target`). Not PR/MR ship → **s-ci**. Not delete merged locals → **`--clean`**.

**Script:** `skills/s-git/scripts/update-unmerged-local-branches.sh` — [scripts/README.md](../scripts/README.md).

## Flags

`--update`, `--bump`, `--update-branches`, `--bump-branches` → `task: update-branches`. Script: `--plan` | `--apply`; `--base <name>`; `--target <ref>` (force same parent for all); `--push`; `--skip-hooks` only when **effective `skip_hooks`**.

Defaults: **effective `commit: true`**, **effective `push: false`**, **effective `auto: true`**. Honor **effective `dry_run`** as plan-only (`--plan`).

## Worktree / skip

- Dirty linked worktree for branch `B` → `status=skipped`, `reason=dirty-worktree`, continue other branches.
- Dirty primary when `B` must checkout there → `status=skipped`, `reason=dirty-primary`.
- Merge or rebase in progress in operate path → skip with `merge-in-progress`.
- Parent resolve fails → skip with `parent-resolve-failed`.
- Push fails after successful local update → `status=error`, `reason=push-failed`, continue.

## Apply loop

1. Primary worktree clean for `--apply` (unless testing `--skip-validation`).
2. `git fetch origin --prune` (unless `--skip-validation`).
3. `--plan` — classify candidates + planned `pull` / `merge-parent`; no mutations.
4. `--apply` — sequential per branch; idempotent for tips already containing upstream + parent.
5. On `status=conflict` (exit `2`) with `worktree=` and `conflict_branch=`:
   - **Read** [conflict-resolution.md](conflict-resolution.md) under **effective `auto`** (version script + high-confidence rows).
   - Finish commit per [commit.md](commit.md).
   - Re-run `--apply` for remaining branches (conflict branch resumes when clean).
6. On unresolvable conflict after auto path → `git merge --abort` when safe, skip+report, continue (do not stop entire run except script exit `2` while conflicted state remains for agent).

## Order (mandatory per branch)

1. If `@{upstream}` is ahead of `B` → merge tracking into `B` (finish commit).
2. If parent tip is ahead of `B` → merge parent into `B` (finish commit).
3. **effective `push`** → non-force `git push` when upstream exists.