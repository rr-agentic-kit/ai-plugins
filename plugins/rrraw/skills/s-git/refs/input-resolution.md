# s-git input resolution

**Audience:** Every **s-git** invocation before load-ref / execute.

## Procedure

1. Parse skill-local task flags and shared flags per [params.md](params.md) into `effective.*` and `task`.
2. **CONFLICTING_FLAGS** — If more than one of `--merge`, `--fix-conflicts`, `--clean`, and the update/bump branch flags (`--update`, `--bump`, `--update-branches`, `--bump-branches`) → stop (`CONFLICTING_FLAGS`); do not combine workflows.
3. **Alias normalize** — `--auto-merge` / `--merge-auto` ⇒ `task: merge` and **effective `auto: true`**. `--commit-new-branch` (shorthand **`--commit --new-branch`**) ⇒ **effective `commit: true`** and **effective `new_branch: true`**. `--new-branch` alone ⇒ **effective `new_branch: true`** only (does not enable commit).
4. **Commit composition** — When **effective `push: true`** and work remains uncommitted after a successful step → set **effective `commit: true`** (shared `--push` rule in [`../../../refs/shared/params.md`](../../../refs/shared/params.md)).
5. **Commit sub-flags** — When **effective `new_branch: true`** and **effective `commit: false`** → stop (`new_branch_requires_commit`).
6. Resolve `REPO_ROOT` per [repo-root.md](repo-root.md).
7. **`--fix-conflicts` preflight** — When `task: conflict` only: if `git diff --name-only --diff-filter=U` is empty and no conflict markers are in play → stop (`no_conflicts`); do not invent a merge.
8. Classify any remaining NL intent → load-ref row in [SKILL.md](../SKILL.md).

## Output envelope

```yaml
effective:
  auto: true
  commit: true
  push: false
  new_branch: false   # commit sub-flag; valid only when commit is true
  fix: true
  skip_hooks: false
  dry_run: false
target: <ref | null>   # merge source when task is merge
repo_root: <path>
task: merge | conflict | clean-branches | update-branches | safety | worktree | squash | other
```

Done: envelope emitted. Stop: `CONFLICTING_FLAGS`, `new_branch_requires_commit`, `no_conflicts`, not a git work tree; user declined always-escalate gate.