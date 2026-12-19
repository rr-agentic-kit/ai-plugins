# s-tools parameters

**Audience:** Standalone **s-tools** invoke. Shared meanings where noted: [`../../../refs/shared/params.md`](../../../refs/shared/params.md) and [`../../../refs/shared/auto-policy.md`](../../../refs/shared/auto-policy.md).

This file is the **flag catalog + declared defaults**. Routing (action/tools resolution, AskQuestion gates) lives in [SKILL.md](../SKILL.md).

## Declared defaults

```yaml
defaults:
  auto: false       # --auto on; --manual forces confirms before destructive overwrite
  dry_run: false
  action: null      # must resolve to setup or validate
  tools: []         # empty → multi-select AskQuestion
```

## Action flags (exclusive)

| Flag | Effective action | Notes |
|------|------------------|--------|
| `--setup` | `setup` | Create or patch toward ref defaults |
| `--update` | `setup` | Alias of `--setup` |
| `--validate` | `validate` | Audit only — no writes |

**Conflict:** `--setup` / `--update` together with `--validate` → **stop:** `CONFLICTING_FLAGS` (resolve one action).

If **no** action flag after parse → AskQuestion (Setup/update | Validate | Cancel) before load-ref.

## Tool flags (combinable)

| Flag | Loads |
|------|--------|
| `--lefthook` | [lefthook.md](lefthook.md) |
| `--mise` | [mise.md](mise.md) |
| `--sonar` | [sonar.md](sonar.md) |

If **no** tool flag after action is known → AskQuestion multi-select (Lefthook | Mise | Sonar | All). **All** = all three refs.

NL hints: “hooks” / “pre-commit” → `--lefthook`; “mise” / “jdx” → `--mise`; “sonar” / “sonarcloud” → `--sonar`.

## Shared flags

| Flag | Effect |
|------|--------|
| `--auto` | **effective `auto: true`** — skip confirm when ref allows safe-default overwrite |
| `--manual` | **effective `auto: false`** — confirm before overwriting existing target files |
| `--dry-run` | **effective `dry_run: true`** — emit planned edits only; no Write |

`--dry-run` with `--validate` is allowed (validate is already read-only; dry-run is a no-op redundancy — treat as validate only).

## Effective envelope (mental model)

After intake:

```yaml
effective:
  action: setup | validate
  tools: [lefthook, mise, sonar]   # subset
  auto: bool
  dry_run: bool
```

## Safe defaults (effective `auto`)

| Situation | Resolve to |
|-----------|------------|
| Target file missing | Create from ref annotated example (setup) |
| Narrow append (e.g. add `timeout` to one job) | Apply without confirm |
| Replace entire `lefthook.yml` / `sonar-project.properties` | Confirm unless user passed `--auto` |
| `mise.lock` drift | Prefer `mise install` instruction in report over silent lock rewrite unless user asked setup |

## Manual ask posture

Confirm before: full-file replace, deleting jobs/tools entries, narrowing `sonar.sources` when it would drop analyzed paths, or any change the validate checklist flagged as high-risk in the tool ref.