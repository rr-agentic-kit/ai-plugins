# s-git input resolution

**Audience:** Every **s-git** invocation before load-ref / execute.

## Procedure

1. Parse skill-local task flags and shared flags per [params.md](params.md) into `effective.*` and `task`.
2. **CONFLICTING_FLAGS** — If more than one of `--merge`, `--fix-conflicts`, `--clean` → stop (`CONFLICTING_FLAGS`); do not combine workflows.
3. **Alias normalize** — `--auto-merge` / `--merge-auto` ⇒ `task: merge` and **effective `auto: true`**.
4. Resolve `REPO_ROOT` per [repo-root.md](repo-root.md).
5. **`--fix-conflicts` preflight** — When `task: conflict` only: if `git diff --name-only --diff-filter=U` is empty and no conflict markers are in play → stop (`no_conflicts`); do not invent a merge.
6. Classify any remaining NL intent → load-ref row in [SKILL.md](../SKILL.md).

## Output envelope

```yaml
effective:
  auto: true
  commit: true
  push: false
  fix: true
  skip_hooks: false
  dry_run: false
target: <ref | null>   # merge source when task is merge
repo_root: <path>
task: merge | conflict | clean-branches | safety | worktree | squash | other
```

Done: envelope emitted. Stop: `CONFLICTING_FLAGS`, `no_conflicts`, not a git work tree; user declined always-escalate gate.