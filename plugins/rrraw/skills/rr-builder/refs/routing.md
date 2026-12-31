# rr-builder routing

**Audience:** `rr-builder` after [input-resolution.md](input-resolution.md).

A removed flag never gets here: [input-resolution.md](input-resolution.md) § Removed flags stops the run first.

## Feature and adhoc mode

When `payload.mode: feature` or `adhoc`:

1. **Read** [feature.md](feature.md); for `adhoc` first [adhoc.md](adhoc.md), which has what differs.
2. **rr-planner** plans the task: a `Task` that Reads `skills/rr-planner/SKILL.md`, or that SKILL.md in this session. It cannot be built now (feature.md step 2) → ask or stop; do **not** enter the run loop.
3. Settle the branch, then enter the task run loop from [slice-pipeline.md](slice-pipeline.md) with forced `scope=task` and durable paths under the returned `artifact_root`.
4. **Hard stop** at task-validate done-when — do **not** treat as a nested-skill handoff; do **not** advance to slice-validate / delivered.

## Show mode

When `payload.mode: show`: **Read** [show.md](show.md) and follow § `--show`. It builds nothing: no plan gate, no ledger, no run loop.

## Handoff load table

**SoT for lane → nested-SKILL.md mapping.** SKILL.md carries a one-line pointer to this table only — update this table first when lanes change. Exact one nested `SKILL.md` **Read**. Stop at that skill’s done-when. Do **not** re-enter orchestration or advance `builder_stage` past the handoff lane.

**Path pattern:** every `Load` below is a top-level specialist skill — `skills/s-<lane>/SKILL.md`.

| `payload.lane` | Load | Notes |
|----------------|------|-------|
| `coder` | `skills/s-coder/SKILL.md` | Implement/refactor only for scoped request |
| `tester` | `skills/s-tester/SKILL.md` | Forward test payload; parent does not re-parse conflicts |
| `security` | `skills/s-security/SKILL.md` | Report-only |
| `review` | `skills/s-review/SKILL.md` | Nested `--code|--test|--security|--ux|--all|--fix|--ci|--endless` per `skills/s-review/refs/params.md` |
| `refactor` | `skills/s-refactor/SKILL.md` | Fixed-point behavior-invariant refactor; `Task` `refactor-collector` only when >50 files per `skills/s-refactor/refs/agent-index.md` |
| `ux` | `skills/s-ux/SKILL.md` | One of its modes; pass its flags on, `--slice <slice_id>` included. `--evaluate` returns a report and writes none: save it as `.ai/ux/<runId>/evaluate.md`, name the screenshot directory beside it, keep `.ai/ux/` out of git ([ux-validate.md](ux-validate.md) § Procedure), and repeat its verdict as it is. `incomplete` is not a pass |
| `add_endless_test` | `skills/s-test-endless/SKILL.md` | Coverage-first multi-epoch loop; `Task` for gateway + leaf agents per `skills/s-test-endless/refs/orchestration.md` |

After review `--ci` findings: **Read** `skills/s-ci/SKILL.md` for forge POST. Do not open PR from other lanes.

Local worktree / destructive git during review `--fix`: **Read** `skills/s-git/refs/` as s-review already directs — does not replace standalone **s-git**.

## Orchestrate stage → load

**SoT for stage contracts, Loads, execute-source?, and done-when:** [stage-contracts.md](stage-contracts.md). Parent gates, cursor, and run loop: [slice-pipeline.md](slice-pipeline.md). Do **not** maintain a parallel Loads matrix here.

| Stage | Pointer |
|-------|---------|
| **plan gate** | No load: [slice-pipeline.md](slice-pipeline.md) § Plan gate. Not ready → stop, **rr-planner** |
| **before a task** | [slice-pipeline.md](slice-pipeline.md) § Decision gate and § Branch and plan; [run-ledger.md](run-ledger.md); [context-pack.md](context-pack.md) |
| **plan** | [plan-knowledge.md](plan-knowledge.md) + [plan-schema.md](plan-schema.md) |
| **build** | Full `skills/s-coder/SKILL.md` **and** `skills/s-tester/SKILL.md` |
| **refactor** | Full `skills/s-refactor/SKILL.md` — scope = MR ∩ **build-touched** paths; see [slice-pipeline.md](slice-pipeline.md) |
| **review** | Full `skills/s-review/SKILL.md` with forced `--fix --all --endless` |
| **step_validate** / **task_validate** | [task-validate.md](task-validate.md); task-validate of a `ui` task first [ux-validate.md](ux-validate.md) |
| **ship** | [ship.md](ship.md) then `skills/s-ci/SKILL.md` |
| **pr_validate** | [pr-validate.md](pr-validate.md) then `skills/s-ci/SKILL.md` |
| **slice_validate** | [slice-validate.md](slice-validate.md); a slice with a UI first [ux-validate.md](ux-validate.md) |
| **delivered** | Stop — point to **s-ci** for residual unshipped work |

Run loop (auto/manual × next/step/task/slice, readiness, cursor): [slice-pipeline.md](slice-pipeline.md).

### Review lane delegation (inside s-review)

When `s-review` runs assess:

| Lane | Nested skill |
|------|--------------|
| `code` | `skills/s-coder/SKILL.md` |
| `test` | `skills/s-tester/SKILL.md` |
| `security` | `skills/s-security/SKILL.md` |
| `ux` (UI diff, or `--ux`) | `skills/s-ux/SKILL.md` `--evaluate`, as `skills/s-review/refs/ux-lane.md` says |

Review orchestration (brief, chunk, Challenge, merge report) stays in **s-review**; lane rubrics stay in nested skills.

## Anti-patterns

- Loading all nested `SKILL.md` files in one turn (preload-all).
- Re-entering **orchestrate** after an explicit handoff in the same run.
- Writing application source during **plan** stage.
- Dumping s-coder Required Knowledge / language matrices on **plan** (use [plan-knowledge.md](plan-knowledge.md) only).
- Inventing plan/build/refactor/review/ship/pr-validate completion from prose — use `step_*_done` fields ([slice-pipeline.md](slice-pipeline.md)).
- Loading `skills/s-prepare/SKILL.md`, or writing a task or a summary row, because a plan is missing — stop at the plan gate instead.
- Building past the plan gate because the change “looks unrelated”.
- Settling a decision at the decision gate, or writing to `solution/` — both belong to **rr-planner**.
- Reporting something as passed that was not checked: [task-validate.md](task-validate.md) § Verdicts.
- Opening PR/MR inside builder without **s-ci** — boundary SoT: [anti-overlap.md](anti-overlap.md) s-ci section.
- Emitting shippable **step-validate** / **task-validate** PASS without an open PR for `Ship.branch`.
- Advancing past shippable validate with sidecars absent from tip and no carry-to-next — rules SoT: [task-validate.md](task-validate.md) Forge landing (isolation cell: dirty porcelain is always a hard-stop).
- Advancing past a landed open tip with failing/pending CI — rules SoT: [pr-validate.md](pr-validate.md).
- Parent-inline implement of a task-step under **Isolated step run** (`auto` × `task|slice`) — spawn [executors/step.md](executors/step.md) instead ([slice-pipeline.md](slice-pipeline.md)).
- Requiring Forge/PR when `ship_after: never` was confirmed (non-shippable).
- Skipping planned **ship** when shippable validate fails the Forge/PR gate (`ship_after` is not `never`).
- Shipping only *after* validate PASS when the forge gate is what blocks PASS (wrong order).
- Serial-loading co-named plan allowlist / build nested `SKILL.md` Reads that [plan-knowledge.md](plan-knowledge.md) / [slice-pipeline.md](slice-pipeline.md) mark for one parallel turn.
- Using **rr-builder** for exec-summary / PRD authoring → **rr-requirements**.
- **`Task`** for refactor fix worker (fix is inline only per `skills/s-refactor/refs/inline-fix.md`).

### Nested Task (isolation cell)

Under Isolated step run, the **step executor** is the parent session for nested lane skills. Leaf Tasks those skills already document (`refactor-collector`, s-tester `generalPurpose` executors, s-test-endless catalog leaves, etc.) stay allowed. Forbidden from the step executor: re-invoke **rr-builder**; spawn sibling step Tasks; run `--add-endless-test`.
