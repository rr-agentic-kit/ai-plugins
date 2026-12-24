# Phase L1 — agent-shaped contract

**Audience:** Parent session today; future Task agent without rewriting this contract.

## Inject (caller → phase)

| Field | Required |
|-------|----------|
| `kernel_path`, `slice_id`, `track`, `posture` | yes |
| Pin excerpts (requirement ids, delta paths list, constitution INDEX cites) | yes |
| `pending_tech` snapshot | yes (may be empty) |
| `ux-flow.md`, solution brief § Foundation, KPIs and events of the slice | when they exist |
| Refs to load | `task-grain.md`, `sequencing.md`, `summary-template.md`, `tech-decisions.md` (read-only), `skills/rr-planner/refs/foundation.md` |

## Load (phase must Read)

1. Kernel + listed deltas (paths from inject)
2. Constitution INDEX
3. `docs/rr/tasks/registry.yaml` — mint per [task-template.md](task-template.md) **Id allocation** (stdout→value; no path-list dumps)
4. Injected refs above

## Work

For a slice without a validated summary. A resumed one runs only § Slice frozen again.

1. Decompose Capabilities into ordered capability atoms (grain rubric), with each foundation task before the first one that uses it ([sequencing.md](sequencing.md) § Foundation first).
2. Give each atom its `kind` and `horizon` ([task-template.md](task-template.md)).
3. Allocate global ids; build DAG `depends_on`; run sequencing **Cycle probe** → PASS or FAIL+cycle.
4. Write `docs/rr/tasks/{slice_id}/task-summary.md` with `prepare_status: l1` and `slice_docs`.
5. Fill `blocked_task_ids` of each `pending` topic; add topics the L1 order brings up. Write the checkpoints ([sequencing.md](sequencing.md) § Decision checkpoints).

## Slice frozen again

Compare the slice with all rows, and with task files in the folder that have no row: `rr-builder --feature` writes such files, and the ids in their `requirement_ids` have a task. *Started* is defined in [tech-decisions.md](tech-decisions.md) § Settle a topic, step 5.

| Found | Do |
|-------|----|
| A pinned id that is in no `requirement_ids` | Decompose it like above. Add `outlined` rows with new global ids, placed by the order rules. Set `prepare_status: l1` until they are validated |
| `slice_docs` differs from `docs` of the slice | Compare every `detailed` task with its AC, the pins and `ux-flow.md` as they are now. No longer matches and not started → back to `outlined`. Started or `done` → name it to the user |
| An `outlined` row with only removed ids | Drop the task |
| An `outlined` row with removed and kept ids | Take the removed ids out of the row |
| A `detailed` task that is not started, with a removed id | Ask once per task. **Drop** it; **trim** it (take the id out, back to `outlined`); or **keep** it, listed under **Kept** in the summary with the reason. Nobody can answer → change nothing and name it |
| A started or `done` task with a removed id | Keep it, list it under **Kept** as started, and name it to the user |
| A task with only `unlocks`, not started, that no other task depends on any more | Drop the task |

**Drop a task:** remove its row, its file, and its id from every `depends_on`. The id is not used again.

Nothing differs → change nothing. A new row never changes the `depends_on` of a started task: when built work would need it, report that instead. At the end set `slice_docs` to the `docs` of the slice.

## Output

| Artifact | Required |
|----------|----------|
| `task-summary.md` with outlined rows | yes |
| Updated `registry.yaml` `next_id` | yes if ids minted |
| Forced `ADR-n` or feature delta only if L1 order invents mechanism otherwise | optional |

## Stop

Return to parent. Parent **validates L1** with human/session before L2, then sets `prepare_status: l2`. Do not write `{NNNN}.md` in this phase.
