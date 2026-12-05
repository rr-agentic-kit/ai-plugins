# s-ci input resolution

**Audience:** Every **s-ci** invocation. Shared meanings: [`../../../refs/shared/params.md`](../../../refs/shared/params.md) · [`../../../refs/shared/auto-policy.md`](../../../refs/shared/auto-policy.md).

## Declared defaults

```yaml
defaults:
  auto: false       # standalone; inherits parent --auto when rr-builder ships under drive: auto
  commit: true      # ship + PR-scoped --fix --sonar
  push: true        # same contexts as commit
  fix: true         # --fix --pr / --fix --sonar shapes
  skip_hooks: false
  dry_run: false
  max_epochs: 5     # --fix --sonar PR-scoped re-enter cap
```

## Effective inheritance

When invoked from **rr-builder** ship / pr-validate / forge landing with `drive: auto`, treat **effective `auto: true`** for confirms that ship.md already authorized — still honor always-escalate floor.

## Commit protocol

Before any commit or push in ship or PR-scoped Sonar fix loops: **Read** `skills/s-git/refs/commit.md`. Hook **`--fix`** defaults **on**.

## Safe defaults (effective `auto`)

| Situation | Resolve to |
|-----------|------------|
| Single open PR for current branch on upsert ship | Update that PR |
| `detect-remote` github \| gitlab | Load matching nested skill |
| PR-scoped `--fix --sonar` with one open PR | PR-scoped loop until clean or epoch cap |
| Draft ship with user already chose disk gate path | Regenerate title/body per pr-mr-templates |

## Manual ask posture

AskQuestion: unknown forge; ambiguous `owner/repo`; draft ship next-steps; Sonar `no_open_pr` without branch override; issue create without draft approval; pull-dependabot escalate paths.