# recipe-context-engineer parameters

**Audience:** Every invocation. Mirror of rrraw shared contract (plugin-local paths — no cross-plugin refs).

## Shared flag meanings (CE)

| Flag | Meaning |
|------|---------|
| `--auto` | Autonomy on: skip approval gates; resolve to safe defaults; see [auto-policy.md](auto-policy.md) |
| `--manual` | Autonomy off: AskQuestion on material gates |
| `--learn` | Learn action only (no autonomy change alone) |
| `--auto-learn` | **Alias:** `--auto --learn` (composition; not a third mode) |
| `--improve` | Improve action (declared path required); compose with `--auto` for autonomy |
| `--optimize` | **Alias:** `--improve` (same action + same `--auto` composition; not a third mode) |
| `--blind` | Test action only: force execute-then-judge probes (`actions/test.md`); default when this session wrote the target |

**Forbidden on this skill:** effective `--commit` / `--push` (never `git commit` / forge ship from CE).

## Declared defaults

```yaml
defaults:
  auto: false       # opt-in --auto / --auto-learn chain
  commit: false     # forbidden
  push: false       # forbidden
  fix: false        # action id fix, not shared --fix flag
  skip_hooks: false
  dry_run: false
  blind: false      # test action only; on by default when this session wrote the target
  max_epochs: null
```

Gate skips under effective `auto`, safe defaults, and the always-escalate floor: [auto-policy.md](auto-policy.md).
