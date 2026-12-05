# s-git parameters

**Audience:** Standalone **s-git** invoke and any peer that delegates local commit/push. Meanings: [`../../../refs/shared/params.md`](../../../refs/shared/params.md).

## Declared defaults

```yaml
defaults:
  auto: false       # task-routed; --auto resolves non-floor confirms
  commit: true      # when committing
  push: false       # non-force push on --push; force always escalate
  fix: true         # hook repair (pre-commit / pre-push)
  skip_hooks: false
  dry_run: false
  max_epochs: null
```

## Flags

| Flag | Effective when |
|------|----------------|
| `--auto` / `--manual` | Override `defaults.auto` per [auto-policy.md](../../../refs/shared/auto-policy.md) |
| `--commit` / documented opt-out | Force commit pole |
| `--push` | Force push pole (implies commit if dirty) |
| `--fix` / `--no-fix` | Hook auto-repair (default **on**) |
| `--skip-hooks` | Allow `--no-verify` (default **off**) |
| `--dry-run` | Show plan only |

## Safe defaults (effective `auto`)

| Situation | Resolve to |
|-----------|------------|
| Load-ref task classification with one clear row | Load that ref |
| Single safe repo root from script | Use it |
| Dirty-tree clean option with documented default in ref | Default option |

## Manual ask posture

Confirm before: destructive discard/rewrite ([safety.md](safety.md)), ambiguous load-ref with no row, large hooked stage when `finish_commit_preflight` warns.

## Commit protocol

**Read** [commit.md](commit.md) before any `git commit` or authorized `git push` from this skill.