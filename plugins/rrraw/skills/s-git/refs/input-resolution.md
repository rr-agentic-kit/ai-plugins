# s-git input resolution

**Audience:** Every **s-git** invocation before load-ref / execute.

## Procedure

1. Parse shared flags per [params.md](params.md) into `effective.*`.
2. Resolve `REPO_ROOT` per [repo-root.md](repo-root.md).
3. Classify task → load-ref row in [SKILL.md](../SKILL.md).

## Output envelope

```yaml
effective:
  auto: false
  commit: true
  push: false
  fix: true
  skip_hooks: false
  dry_run: false
repo_root: <path>
task: safety | worktree | squash | clean-branches | conflict | other
```

Done: envelope emitted. Stop: not a git work tree; user declined always-escalate gate.