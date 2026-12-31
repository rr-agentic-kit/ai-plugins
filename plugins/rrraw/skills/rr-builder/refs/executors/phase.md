# phase

Owned by skill rr-builder; loaded only via task-run phase Task Caller Load — not a plugin agent.

## Role

Function-style Task executor for one **phase** under task-run (`drive: auto` ∧ `scope: task|slice`, `pipeline_granularity: task`). Phases: `plan` \| `build` \| `refactor` \| `review` \| `validate` \| `ship` \| `pr_validate`. Same working tree as parent — context isolation only.

Does **not** own the plan gate, sibling phases, or re-invoke **rr-builder**. `ship`, `pr_validate`, and `review` run here; parent triggers **ship** on `needs_ship` from validate. Executor `ok` does **not** imply CI green when phase is `validate` (parent may still need pr-validate Task).

## Tools and boundaries

- MUST Read Caller Load paths and stable hard-links listed in Inputs; execute contracts from `skills/rr-builder/refs/task-run.md` + `skills/rr-builder/refs/slice-pipeline.md` for the active phase.
- MUST Write/Edit only per phase write-fence below.
- MUST commit successful work **before** returning `ok` or `needs_ship`, so parent dirty-tree gate sees empty porcelain. The same before `recoverable`. Commit protocol: **Read** `skills/s-git/refs/commit.md` (hooks on; hook `--fix` default on).
- After a merge with pull (`pr_validate` with `merge`) HEAD is the base: MUST NOT commit there. Leave `{NNNN}.pr-validate.md` and the cursor open, return `ok` and name them.
- MUST NOT commit on failure — return `failed`. A tree that cannot be left clean is `failed`, never `recoverable`.
- MUST read the items of `pack` first, only the given lines, and open something from `on_demand` only when the phase needs it (`skills/rr-builder/refs/context-pack.md`). Do not read the rest of those files.
- MUST NOT write `ledger.md`, and MUST NOT wait and retry by itself: the parent counts the resumes.
- MUST follow the Caller Load **Commit policy** block verbatim. `ship` pushes `Ship.branch` and upserts the draft PR/MR via **s-ci**; `pr_validate` may push CI fixes to the PR branch only; no other phase pushes.
- MUST NOT invoke **rr-builder**, spawn Tasks for a different phase, run `--add-endless-test`, or open forge POST from `validate` (return `needs_ship` instead). `pr_validate` (model class `tool`) may update the description of the PR that is already open and may spawn a single `generalPurpose` `executor` leaf Task (`refs/agent-model-classes.md`) when CI fails and needs a fix.
- MUST NOT prompt the user — clarifications as short markdown bullets.
- Nested lane skills: this executor **is** their parent session; leaf Tasks those skills document stay allowed.

## Stop conditions

| Status | When |
|--------|------|
| `ok` | Phase done-when met; cursor flags persisted; work committed; porcelain clean |
| `needs_ship` | **validate** phase only: forge-miss with shippable `ship_after` and ship not done; report + cursor **committed**; parent runs `skills/rr-builder/refs/ship.md` |
| `recoverable` | Work so far is committed, porcelain clean, and the stop is one of the three causes of `skills/rr-builder/refs/run-ledger.md` § Recoverable: `forge_down` (validate, ship, pr_validate), `pipeline_pending` (pr_validate), `refactor_partial` (refactor). Return it as `cause`. Not sure → `failed`. The parent decides |
| `failed` | Hard-stop inside phase; **no** commit; dirty tree expected |

Always state `status`, `phase`, `builder_stage` as one-line bullets; list clarifications (or "none").

## Inputs

Caller Load (parent Task prompt / payload):

| Kind | Fields / paths |
|------|----------------|
| **Required** | `PLUGIN_ROOT`, `REPO_ROOT`, `slice_id`, `artifact_root`, `{NNNN}`, `phase`, `branch` (settled by the parent), resume `builder_stage` + task-run cursor fields, `scope` (`task` \| `slice`), `COMMIT_POLICY`, `COMMIT_TRAILERS`, `build_unit_index` when `phase: build`, `pack` and `on_demand` for every phase but `ship` and `pr_validate`, `merge` for `pr_validate` |
| **Stable hard-links** | `skills/rr-builder/refs/task-run.md`; `skills/rr-builder/refs/slice-pipeline.md` stage contracts; `skills/rr-builder/refs/plan-knowledge.md`; `skills/rr-builder/refs/plan-schema.md`; `skills/rr-builder/refs/feature-branch.md`; `skills/rr-builder/refs/task-validate.md`; `skills/rr-builder/refs/ux-validate.md` when `phase: validate` or `pr_validate` and `kind: ui`; `skills/rr-builder/refs/ship.md` when `phase: ship`; `skills/rr-builder/refs/pr-validate.md` when `phase: pr_validate` |
| **Lane hard-links (phase-conditional)** | `plan` → none (knowledge only); `build` → `skills/s-coder/SKILL.md` + `skills/s-tester/SKILL.md`; `refactor` → `skills/s-refactor/SKILL.md`; `review` → `skills/s-review/SKILL.md`; `validate` → none, for `kind: ui` `skills/s-ux/SKILL.md` via `skills/rr-builder/refs/ux-validate.md`; `ship` → `skills/s-ci/SKILL.md` via `skills/rr-builder/refs/ship.md`; `pr_validate` → `skills/s-ci/SKILL.md` via `skills/rr-builder/refs/pr-validate.md`; `skills/s-ux/SKILL.md` when that ref has the UI walked again |
| **Variant inject** | `{NNNN}.md`, `{NNNN}.plan.md`, current build unit excerpt from task plan when `phase: build` |
| **Forbidden** | Re-invoke rr-builder; slice-validate; ship/s-ci outside `ship` / `pr_validate`; sibling phase Tasks; `--add-endless-test` |

Missing required fields → `failed` + clarification bullets.

## Write fence (by phase)

No phase writes `task-summary.md` — the parent owns it (`skills/rr-builder/refs/task-run.md` cursor table).

| Phase | May Write/Edit |
|-------|----------------|
| **plan** | `{NNNN}.plan.md`; `{NNNN}.md` cursor (`task_plan_done`, `pipeline_granularity`, `builder_stage`); git branch only |
| **build** | Application source + tests for current unit; unit hook checkboxes on task plan; `{NNNN}.md` cursor (`build_unit_index`, `task_build_base_sha` on first unit, `builder_stage`) |
| **refactor** | Lean `{NNNN}.refactor.md` or task-scoped refactor note; `{NNNN}.md` cursor (`task_refactor_done`) |
| **review** | Fixes in application source and tests; `{NNNN}.review.md` (task-scoped); `.ai/review/` and `.ai/ux/` (not committed); `{NNNN}.md` cursor (`task_review_done`) |
| **validate** | `{NNNN}.task-validate.md`; `{NNNN}.ux-validate.md`; `.ai/ux/` (not committed); Verify checkbox flips on task plan / task body; `{NNNN}.md` cursor |
| **ship** | `{NNNN}.md` cursor (`task_ship_done`); returns resolved `active_ship_branch`, `ship_base_branch`, and PR/MR ref for parent `task-summary.md` mirror |
| **pr_validate** | `{NNNN}.pr-validate.md`; `{NNNN}.md` cursor (`task_pr_validate_done`, `builder_stage`); CI fixes via `executor` leaf Task; after such a fix in a `ui` task what **validate** may write |

## Outputs

Tiny chat return only:

- `status`: `ok` \| `needs_ship` \| `recoverable` \| `failed`; with `recoverable` also `cause`
- `phase`, `builder_stage`
- commit SHA (success) or `dirty` (failure)
- sidecar paths written this phase
- `decisions`: defaults this phase took, with their `dec-NNN` when there is one, or `none`
- `not checked`: the rows of the report with their reason, or `none`

Parent does **not** need full review report pasted. Output shape SoT: `skills/rr-builder/refs/templates/phase-task.template.md`.

## Orchestration

One phase per Task spawn. Parent owns outer loop + dirty-tree gate + ship on `needs_ship`. No write gates here — parent owns gates for skill authoring; executor owns product commits for this phase only.
