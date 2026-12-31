# Task run (isolation cell SoT)

**Audience:** `rr-builder` orchestrate when `drive: auto` ∧ `scope: task|slice` (includes lone `--task` / `--slice`). Parent loads **this ref** instead of [isolated-step-run.md](isolated-step-run.md). Stage contracts live in [stage-contracts.md](stage-contracts.md); parent gates and cursor algorithm live in [slice-pipeline.md](slice-pipeline.md).

## When it applies

| Predicate | Detail |
|-----------|--------|
| Mode | `payload.mode: orchestrate` (not `--feature` / `--adhoc`, not handoff) |
| Drive × scope | `drive: auto` ∧ `scope: task` \| `slice` |
| Granularity | `pipeline_granularity` on `{NNNN}.md` is `task`, or not set yet: the default for a new task, locked at the first task-plan write |
| Cursor | Inside a remaining **task** (not slice-validate / delivered) |

**Out of this cell:** `--feature` / `--adhoc` (parent-inline), `--manual`, `--auto --next`, `--auto --step`, explicit lane handoffs. Parity for feature and adhoc mode is a tracked follow-up.

**Mid-flight:** A task started under `pipeline_granularity: step` finishes its in-flight step with step-mode rules ([slice-pipeline.md](slice-pipeline.md) task-step contracts). After that step closes, the task plan covers only **remaining** steps; earlier step sidecars stay as evidence.

## Pipeline shape (task granularity)

One task plan → **build** per unit (light verify only inside build) → one **refactor** over task diff → one **review** over task diff → one **task-validate** over task diff → optional **ship** → **pr-validate** when tip pushed.

```mermaid
flowchart TD
  gate0[Parent: plan gate, decision gate] --> start[Branch and plan, ledger block, context pack]
  start --> plan[Task plan: NNNN.plan.md]
  plan --> units{More build units?}
  units -->|yes| build[Build Task per unit: code, tests, unit hooks, commit]
  build --> gate[Parent dirty-tree gate]
  gate --> units
  units -->|no| refactor[Refactor once over task diff]
  refactor --> review[Review Task: s-review fix all endless over task diff]
  review --> validate[Task-validate]
  validate -->|forge miss| ship[Parent ship via s-ci]
  ship --> validate
  validate -->|PASS and tip pushed| prv[pr-validate Task]
  prv --> stop[Ledger: unit end. Stop at scope task, or next task under slice]
```

Under this cell, plan `ship_after: step_validate` is treated as **`task_validate`** — one ship and one pr-validate at the end of the task.

## Ownership

| Owner | Owns |
|-------|------|
| **Parent** | resolve / mode / load; **plan gate**; **decision gate**; the **ledger** and what follows from a stop ([run-ledger.md](run-ledger.md)); the **context pack** ([context-pack.md](context-pack.md)); spawn phase Tasks per isolation table (incl. `ship` on `needs_ship`); **dirty-tree gate** after each return; `task-summary.md` mirror fields; **slice-validate** + delivered (`scope: slice` only) |
| **Phase executor** | `plan` \| `build` \| `refactor` \| `review` \| `validate` \| `ship` \| `pr_validate` per [executors/phase.md](executors/phase.md). Spec: [templates/phase-task.template.md](templates/phase-task.template.md). Returns `ok` \| `needs_ship` \| `recoverable` \| `failed`. Executor `ok` does **not** imply CI green. |

Parent (model class **`orchestrator`**, `refs/agent-model-classes.md`) does **not** run any phase (`plan`, `build`, `refactor`, `review`, `validate`, `ship`, `pr_validate`) inline under this cell ([routing.md](routing.md) anti-pattern).

### Parent read-fence (orchestrator context hygiene)

The orchestrator exists strictly to coordinate, never to accumulate implementation context across a long `--slice` run. It **never** Reads application source, diffs, test output, review reports, or CI logs. It consumes only Task returns (at most ~15 lines each), the planning files it needs for the gates and the pack (`{NNNN}.md`, `task-summary.md`, `decisions.yaml`), `ledger.md`, the frontmatter and the last line of `{NNNN}.ux-validate.md` for the PR text, and the JSON of a script. Of `brief.md` and the cited sections it reads the size, not the text. Token budget is not measurable in-session — enforcement is via this read-fence plus full phase isolation below.

## Isolation policy (all phases isolated)

Set `model` per `refs/agent-model-classes.md` at plugin root when spawning each Task. Every phase runs in its own Task so the `orchestrator` context stays flat over multi-task slices.

| Phase | Model class | Dispatch |
|-------|-------------|----------|
| **plan** | `expert` | Always Task |
| **build** | `expert` | Always Task — one sequential Task per build unit |
| **refactor** | `executor` | Always Task (skip without spawn if build-touched diff is empty) |
| **review** | `executor` | Always Task |
| **task-validate** | `executor` | Always Task (incl. [ux-validate.md](ux-validate.md) for `kind: ui`) |
| **ship** | `tool` | Always Task — on `needs_ship` from validate |
| **pr-validate** | `tool` (`executor` leaf on CI fix) | Always Task |
| **slice `ux-validate`**, **preview checkpoint** | `executor` | Always Task — [ux-validate.md](ux-validate.md) § Prompt |

**Budget target:** Parent `orchestrator` context ≤ ~200k tokens (enforced via read-fence + zero inline phase work; not measured in-session).

## Loop

```
parent (orchestrator): plan gate, then slice-pipeline.md § Decision gate (stop when one fails)
  → settle the branch, then slice-pipeline.md § Branch and plan
  → ledger block of the task (run-ledger.md), context pack (context-pack.md)
  → spawn plan Task (expert) → {NNNN}.plan.md → dirty-tree gate
  → while build_unit_index < unit count:
       spawn build Task (expert) for current unit
       ← ok | failed
       dirty-tree gate
  → spawn refactor Task (executor) over task diff (skip if empty)
       ← ok | recoverable (refactor_partial) | failed
       dirty-tree gate
  → spawn review Task (executor) over task diff → dirty-tree gate
  → spawn task-validate Task (executor)
       ← ok | needs_ship | recoverable (forge_down) | failed
       needs_ship → spawn ship Task (tool) → parent updates summary mirrors → spawn task-validate Task (executor) → dirty-tree gate
  → if open tip landed → spawn pr-validate Task (tool; executor leaf on CI fix)
       ← ok | recoverable (forge_down, pipeline_pending) | failed
  → ledger: unit end; first preview checkpoint when due (show.md)
  → scope task → stop; scope slice → from the plan gate on for the next task; none left → slice-validate → delivered
  → run-ledger.md § Finish
```

`recoverable` at any point → [run-ledger.md](run-ledger.md) § Auto-resume, then the same phase again. `failed` → § Terminal there.

### Dirty-tree gate

After each Task return (and after parent post-ship commit), parent runs `git status --porcelain`.

| Porcelain | Action |
|-----------|--------|
| **Non-empty** | Hard-stop: list dirty paths; do **not** spawn next phase; do **not** silent-commit. Carry-to-next does **not** waive this gate ([task-validate.md](task-validate.md) isolation exception). |
| **Only files of § Parent-owned edits, On the base**, after a merge with pull | Continue. |
| **Empty** | Continue. |

**Success path:** phase executor **commits** work (app source + durable sidecars + cursor flags) **before** returning `ok` or `needs_ship`.

**Failure path:** executor must **not** commit; dirty tree expected; parent stops. A dirty tree is never `recoverable`, whatever the return says.

### Parent-owned edits

Also valid for Isolated step run.

**Planning files:** after the plan gate, and before the first phase or step Task of a task, the parent settles the task's branch itself ([feature-branch.md](feature-branch.md)) and follows [slice-pipeline.md](slice-pipeline.md) § Branch and plan. It passes the settled `branch` to the executor.

**Own writes:** the parent's own writes (`task-summary.md` mirror fields, cursor fixes, `ledger.md`, and the report or show file that a Task of [ux-validate.md](ux-validate.md) § Prompt just returned) also dirty the tree. Commit them yourself — by path (`git add -- {paths}`, then `git commit -F - -- {paths}`), so that what a failed executor staged stays out; one docs-only commit with the same message policy and trailers handed to executors, no push — **before** the next dirty-tree gate or spawn. At the first plan handoff, overwrite stale summary values (`builder_stage`, `active_ship_branch`) left by a previous task with the active task's values; a stale mirror is not cursor evidence.

**On the base:** after a merge with pull ([pr-validate.md](pr-validate.md) § Merge) HEAD is the base branch. Nobody commits there, parent or executor. The parent first takes over what the merged branch has more ([run-ledger.md](run-ledger.md) § Travelling). These files stay open: `ledger.md`, the mirror fields of `task-summary.md`, the cursor in `{NNNN}.md`, its `pr-validate.md`, and the slice's `show-{n}.md`, `ux-validate.md` and `validate.md`. The dirty-tree gate accepts exactly these; [slice-pipeline.md](slice-pipeline.md) § Branch and plan step 3 commits them on the next task's branch. No next task → Finish names them.

### `needs_ship`

Executor may return `needs_ship` after writing/committing a forge-miss task-validate report. Parent spawns the `ship` phase Task (`model` class `tool`, `refs/agent-model-classes.md`) following [ship.md](ship.md) → **s-ci** (push + draft-PR upsert need no confirm under `drive: auto` — [ship.md](ship.md) **Stop / anti-trigger**), persists `active_ship_branch` / `ship_base_branch` on `task-summary.md` (and commits that mirror update per § Parent-owned edits), then spawns the `validate` phase Task (`model` class `executor`, `refs/agent-model-classes.md`) to re-run task-validate and commit cursor/validate (reusing `ux-validate.md` when its § Scope still matches the source), runs the dirty-tree gate, and spawns the **pr-validate** Task when an open tip was landed.

### Nested-skill leaf Tasks

The phase executor **is** the parent session for nested lane skills. Leaf Tasks those skills document (`refactor-collector`, s-tester `generalPurpose` executors, etc.) stay allowed. Executor MUST NOT re-invoke **rr-builder**, MUST NOT spawn sibling phase Tasks for a different phase, MUST NOT run `--add-endless-test`.

## Plan sizing

Each **build unit** must touch at most ~15 files. If a step in the remaining work is larger, the task plan **splits** it into multiple units so each build executor stays within ~200k context.

Task plan path: `{artifact_root}/{NNNN}.plan.md` — schema [plan-schema.md](plan-schema.md) **Task plan variant**.

## Cursor persistence (task-run fields)

Prefer extending `{NNNN}.md` frontmatter — no third parallel state file.

| Field | Where | Values / notes |
|-------|--------|----------------|
| `pipeline_granularity` | `{NNNN}.md` | `task` \| `step` — **locked** at first task-plan write; mid-flight step tasks keep `step` until that step closes |
| `builder_stage` | `{NNNN}.md` | Reused values: `prepare` \| `plan` \| `build` \| `refactor` \| `review` \| `task_validate` \| `ship` \| `pr_validate` \| `slice_validate` \| `delivered`. `prepare`: not started |
| `task_plan_done` | `{NNNN}.md` | `true` \| `false` |
| `build_unit_index` | `{NNNN}.md` | 0-based index into task plan **Build units** |
| `task_build_base_sha` | `{NNNN}.md` | Commit SHA at **first build unit** start (`git rev-parse HEAD` before first build commit). SoT for refactor build-touched scope |
| `task_refactor_done` | `{NNNN}.md` | `true` \| `false` |
| `task_review_done` | `{NNNN}.md` | `true` \| `false` |
| `task_ship_done` | `{NNNN}.md` | `true` \| `false`; treat as `true` when `ship_after: never` |
| `task_pr_validate_done` | `{NNNN}.md` | `true` \| `false`; treat as `true` when skipped (`never` / carry-to-next) |
| `builder_stage` (mirror) | `task-summary.md` | Parent-only: set at plan handoff, ship, forge-landing push (`pr_validate`) and task close; phase executors never write `task-summary.md` |
| `active_ship_branch` | `task-summary.md` | Last resolved ship head ([feature-branch.md](feature-branch.md) / task plan Ship) |
| `ship_base_branch` | `task-summary.md` | Last resolved PR/MR base |

Update fields when a stage’s done-when passes — **before** looping or stopping.

## Probe order (task granularity)

Prefer `python3 <PLUGIN_ROOT>/scripts/builder_probe.py cursor --slice-dir "{artifact_root}" [--task "{NNNN}"] --granularity task` to resolve `active_task`, `next_stage`, and `cursor_fields` in one JSON call. First match wins — **next** stage for `scope: next` equivalent within task-run; head of remaining path for `scope: task` / `slice`.

1. **No pin-complete kernel / no `slice_id`** → stop or AskQuestion.
2. **Plan not ready or out of date** → **hard stop** ([slice-pipeline.md](slice-pipeline.md) § Plan gate). Under `scope: slice`, again before each next task. Then what § Cursor algorithm there asks before the first stage of a task.
3. **`task_plan_done` ≠ `true`** on the active task ([slice-pipeline.md](slice-pipeline.md) § Cursor algorithm) → **plan** (task plan `{NNNN}.plan.md`).
4. **`build_unit_index` < unit count** → **build** for current unit.
5. **All units built and `task_refactor_done` ≠ `true`** → **refactor** (task diff scope; see below).
6. **`task_refactor_done: true` and `task_review_done` ≠ `true`** → **review** (`--fix --all --endless`).
7. **`task_review_done: true`** → **task-validate** until PASS.
8. **While on task-validate** — [task-validate.md](task-validate.md) task-run inputs. Forge miss ∧ shippable ∧ `task_ship_done` ≠ `true` → spawn **ship** Task → spawn **task-validate** Task.
9. **PASS ∧ tip pushed** → **pr-validate** Task (skip when `never` / carry-to-next).
10. **Task boundary** — `scope: task` → stop; `scope: slice` → next task or **slice validate** → **delivered**.

### Task refactor scope

1. Resolve MR file list (s-review MR recipe).
2. Narrow to files touched since `task_build_base_sha` across all build units.
3. **Empty intersection** → skip with lean note; `task_refactor_done: true`.
4. Pass scope to **s-refactor** with `epoch_cap: 5`. `partial` with `confirmation_pending` → `task_refactor_done` stays `false`; recoverable `refactor_partial` ([run-ledger.md](run-ledger.md) § Auto-resume, which gives the `epoch_cap` of the repeat).

Missing `task_build_base_sha` when build ran → hard-stop cursor gap.

## Scope stop boundaries (task-run)

| `scope` | Stop when |
|---------|-----------|
| `task` | Active task reaches task-validate PASS + forge landing (+ pr-validate PASS when tip pushed). **Feature mode** (tracked follow-up) uses same boundary — no slice-validate. |
| `slice` | All remaining tasks complete task-run loop, then slice-validate PASS → delivered. With `payload.to`: [slice-pipeline.md](slice-pipeline.md) § Horizon limit. |

Under task-run, final stop requires `{NNNN}.task-validate.md` on tip (or carry-to-next) — **not** the step-mode "both sidecars" rule ([task-validate.md](task-validate.md)).

## Stage pointers

Detailed done-when for phases: [stage-contracts.md](stage-contracts.md). Task-run-specific validate/ship/pr-validate: [task-validate.md](task-validate.md), [ship.md](ship.md), [pr-validate.md](pr-validate.md). Feature branch: [feature-branch.md](feature-branch.md) **Task-run branch**.
