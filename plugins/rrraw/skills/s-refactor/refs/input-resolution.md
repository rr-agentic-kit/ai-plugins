# s-refactor input resolution

**Audience:** Parent **rr-builder** when `lane: refactor`. Normalize flags into `payload.refactor`.

## Flags (from parent `--refactor`)

Grammar and validation: **`refs/params.md`** (canonical scope rules — do not duplicate MR recipe here).

| Flag | Field | Default |
|------|-------|---------|
| `--scope MR\|PR\|all\|full` | `scope` | `MR` |
| `--base <branch>` | `base` | `null` |
| `--max-epochs N` | `max_epochs` | **5** |
| `--epoch-cap N` | `max_epochs` | **5** (alias) |
| `--commit` | `effective.commit` | **false** |
| `--push` | `effective.push` | **false** (implies commit if dirty) |
| `--auto` / `--manual` | `effective.auto` | **false** |
| `--sonar-seed PATH` | `sonar_seed` | `null` (set by **s-ci** `--fix --sonar`, not by rr-builder) |
| repo-relative paths | `paths` | `[]` (after scope resolution) |

## Parent payload mapping

| Parent field | Param block field |
|--------------|-------------------|
| `payload.refactor.scope` | `scope` |
| `payload.refactor.base` | `base` |
| `payload.refactor.paths` | `paths` |
| `payload.refactor.max_epochs` | `max_epochs` |
| `payload.refactor.sonar_seed` | `sonar_seed` |

Scope resolution (MR merge-base recipe, production-source filter, positional narrowers, empty-diff clarify): **`refs/params.md`** § Scope.

## Orchestrate refactor stage (parent-built payload)

When builder runs **refactor** stage (not handoff), parent pre-resolves scope:

1. MR file list (`change_context.py files --target mr` — see **`refs/params.md`**).
2. Intersect with files touched during current step **build** + **review** (`git diff` since pre-build snapshot or merge-base + step path hints from `{NNNN}-{step}.plan.md`).
3. Empty intersection → parent **skips** refactor with note; sets `step_refactor_done: true` without loading this skill.
4. Non-empty → pass as `payload.refactor.paths` + `scope: MR`.

## Validation

| Condition | Result |
|-----------|--------|
| Invalid `--max-epochs` / `--epoch-cap` | **Stopped:** `invalid --max-epochs` |
| Invalid `--sonar-seed` | **Stopped:** `invalid --sonar-seed` |
| Unknown flag | **Stopped:** one-line error |
| Conflicting scope selectors | **Stopped:** `conflicting scope selectors` |
| Non-existent path | **Stopped:** one-line error |
| `--refactor` + another lane flag | Parent stops: `one lane flag only` |

## Output block

```yaml
refactor:
  scope: MR | all
  base: null
  paths: []
  max_epochs: 5
  sonar_seed: null
  effective:
    auto: false
    commit: false
    push: false
    fix: true
    skip_hooks: false
```

Parent sets `payload.lane: refactor` and ignores `drive` / `scope` orchestrate axes.
