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
| `--blind` | Test action only: execute-then-judge probes via `executors/blind-subject.md` + `executors/blind-judge.md` (`actions/test.md`); no effect on other actions |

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
  blind: false      # test action only
  max_epochs: null
```

## Safe defaults (effective `auto`)

| Situation | Resolve to |
|-----------|------------|
| `--auto-learn` absorb on PASS | Auto-approve write gate; skip post-learn-routing |
| `--auto` improve (`--improve` / `--optimize`) | Skip approve-apply-plan + post-improve-routing on PASS paths |
| `--auto` fix/redesign after learn chain | Skip post-fix/post-redesign routing → Next Up |
| Unresolvable absorb-into / cache-only | **Stop** (never invent source) |
| Write outside plugin source | **Stop** (always-escalate) |

## Manual ask posture

Default: path/action/type/invoke/skill-UX gates per `questioning.md`; improve approve-apply-plan; write approve-revise-abort unless `auto` mode.