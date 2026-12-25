# rr-main role map

**Audience:** `orient` / `explain` when filtering “most useful” invokes. Not every flag — curated cheat sheets. Pointers only; peer README owns Procedure.

## Roles

Phases: **Why** `rr-discovery` → **What** `rr-requirements` → **How** `rr-planner` → **Do** `rr-builder`.

| Role | Who | Default lens |
|------|-----|--------------|
| `founder-pm` | Founder / PM | Why and What: prove the bet → freeze a slice |
| `engineer` | Implementer | How and Do: plan the slice → build slice / feature / lane |
| `operator` | Ship / forge / local git | CI, PR/MR, deploy, local git |

When orient has no role and a short filter helps, AskQuestion once: Founder-PM | Engineer | Operator | Skip filter.

## Founder-PM

| Phase | Invoke | When |
|-------|--------|------|
| Why | `rr-discovery --setup` | Bootstrap / repair `docs/` framework |
| Why | `rr-discovery --discover` | New or continue Discover through BRD |
| Why | `rr-discovery --challenge` | Pre-mortem / red-team on Discover stems |
| What | `rr-requirements --prd` | Compose PRD+ after frozen business-case |
| What | `rr-requirements --intake` | Absorb idea / coverage into Plan docs+select |
| What | `rr-requirements --freeze-slice` | Freeze the selected slice to `docs/rr/slices/{slice_id}/slice.yaml` |
| What | `rr-requirements --challenge` | Challenge Plan targets |

Peer indexes: `skills/rr-discovery/README.md`, `skills/rr-requirements/README.md`.

## Engineer

| Phase | Invoke | When |
|-------|--------|------|
| How | `rr-planner` | Plan the build of a frozen slice; again after it was frozen with other requirements |
| How | `rr-planner --assess` / `--shape` | Check stack and libraries, or plan UI structure and foundation, also before a slice is frozen |
| How | `rr-planner --decisions` | See and settle the design decisions that are due |
| How | `rr-planner --prepare` | Tasks no longer match the slice, or `rr-builder` stopped because the plan is not ready |
| How | `rr-planner --intake` | From an idea to one planned task (docs through `rr-requirements`) |
| How | `rr-planner --protect` / `--replan` | Guardrail tasks after an incident; feedback on a shown version into the remaining tasks |
| Do | `rr-builder` (defaults) | Advance a planned slice (`auto` × `step`) |
| Do | `rr-builder --feature` | Plan one task through `rr-planner`, then build it → task-validate |
| Do | `rr-builder --adhoc` | The same for urgent / unplanned work (same gates) |
| Do | `rr-builder --coder` / `--tester` / `--review` / `--refactor` | Single-lane when scoped |

Peer indexes: `skills/rr-planner/README.md`, `skills/rr-builder/README.md`. Nested lanes are path-loaded by builder; prefer builder flags over raw `@s-*` unless the user already knows the lane.

## Operator

| Invoke | When |
|--------|------|
| `s-ci` | PR/MR ship, pipeline debug, Sonar fix, Dependabot pull |
| `s-git` | Local git only (rebase, worktree, squash, conflicts) |
| `s-gh` / `s-glab` | Forge-specific when already on that host |
| `s-deploy` / `s-publish` | Deploy or publish as listed in manifests |

Peer indexes: `skills/s-ci/README.md`, `skills/s-git/README.md`, and nested forge/publish/deploy READMEs under `skills/`.

## Anti-patterns

- Do not paste peer Procedure into the cheat sheet
- Do not list skills absent from `plugin.json` `skills[]`
- Do not imply Operator owns Discover/Plan freeze
