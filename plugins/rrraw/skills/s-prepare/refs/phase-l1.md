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

For a slice without a validated summary, here or on another branch (§ Inputs sum). A resumed one runs only § Slice frozen again.

1. Look for § Files without a row. Decompose Capabilities, without what those files cover, into ordered capability atoms (grain rubric), with each foundation task before the first one that uses it ([sequencing.md](sequencing.md) § Foundation first).
2. Give each atom its `kind` and `horizon` ([task-template.md](task-template.md)).
3. Allocate global ids; build DAG `depends_on`; run sequencing **Cycle probe** → PASS or FAIL+cycle.
4. Write `docs/rr/tasks/{slice_id}/task-summary.md` with `prepare_status: l1` and `inputs_sum`.
5. Fill `blocked_task_ids` of each `pending` topic; add topics the L1 order brings up. Write the checkpoints ([sequencing.md](sequencing.md) § Decision checkpoints).

## Inputs sum

`inputs_sum` in the summary tells whether what the tasks were cut from has changed since. Compute it from the project root:

```bash
cat docs/rr/slices/{slice_id}/slice.yaml docs/rr/{track}/requirements/prd.md docs/rr/slices/{slice_id}/ux-flow.md 2>/dev/null | cksum | cut -d' ' -f1
```

The same number → the slice, its AC and its flow are as they were: skip the `inputs_sum` row of § Slice frozen again, not its other rows. Another number says only that something changed, maybe elsewhere in the PRD: § Slice frozen again finds out what.

**No summary here, or one without `inputs_sum`** → the plan of the slice may be on another branch. This prints every branch that has it, as `branch:path`, the newest first:

```bash
git grep -l '^inputs_sum: *"*[0-9]' $(git for-each-ref --sort=-committerdate --format='%(if)%(symref)%(then)%(else)%(refname:short)%(end)' refs/heads refs/remotes) -- docs/rr/tasks/{slice_id}/task-summary.md
```

The first one is the remote copy of the branch you are on → that branch is behind: name `git pull`, and look again after it, before any route or question of the caller. Another one → name it, without `origin/`, and do not cut the slice again here, unless the user says that the plan there is abandoned.

## Files without a row

A task normally has a row, also one that was minted alone (`skills/rr-planner/refs/mint.md`). Two kinds of files have none.

| The file | Do |
|----------|----|
| Is started or closed, or has filled **Steps** and **Verify / done**: written by an older `rr-builder --feature` | The ids in its `requirement_ids` have a task. Leave it |
| Is a stub with little more than a goal (`rr-requirements --intake`) | Add an `outlined` row with its own id, placed by the order rules, and set `prepare_status: l1`. L2 writes the file in full |

## Slice frozen again

Compare the slice with all rows, after § Files without a row. *Started* and *closed*: [task-template.md](task-template.md) § State of a task.

| Found | Do |
|-------|----|
| A pinned id that is in no `requirement_ids` of a row or of a file that stays without one | Decompose it like above. Add `outlined` rows with new global ids, placed by the order rules. Set `prepare_status: l1` until they are validated |
| `inputs_sum` does not match, or the summary has none | Compare every `detailed` task with `slice.yaml` (its capabilities, constraints and non-goals too), its AC and `ux-flow.md` as they are now. No longer matches and not started → back to `outlined`; so does a `ui` task that is not started and cites no `eac-…`, although `ux-flow.md` now has one for it. A removed id, or a non-goal that says the same, does not count here: the rows below decide about it, and a task under **Kept** is already decided. Started or closed → next row. Then apply [sequencing.md](sequencing.md) § Order by horizon again: a later `pins.horizon` can ask for work that no row has. Add it as `outlined` rows and set `prepare_status: l1` |
| A started or closed task that no longer matches, and the difference has no task that depends on it and no line marked `declined` under **Goes on as planned** | It is not changed. Propose an `outlined` row for the difference: it depends on that task and has the pinned id that changed in its `requirement_ids`. The user confirms it with the L1 list. Yes → add it, set `prepare_status: l1`, and remove its line under **Goes on as planned**. No → that line, marked `declined`; `rr-requirements --change` corrects the AC. Nobody can answer → name task and difference |
| An `outlined` row, not under **Kept**, with only removed ids | Drop the task |
| An `outlined` row, not under **Kept**, with removed ids and pinned ones | Take the removed ids out of the row |
| A `detailed` task that is not started, with a removed id | Ask once per task. **Drop** it; **trim** it (take the id out, back to `outlined`); or **keep** it, listed under **Kept** in the summary with the reason. Nobody can answer → change nothing and name it |
| A started or closed task with a removed id | Keep it, list it under **Kept** as started, and name it to the user |
| A task with only `unlocks`, not under **Kept**, not started, that no other task depends on any more | Drop the task |

**Kept** covers only the ids that its line names: another id that is removed later is asked about like any other. An id that is pinned again is taken out of the line.

A `fix`, `guardrail` or `feedback` line under **Kept** names a task that never delivered a pinned id. No row above drops it. When `inputs_sum` does not match, compare it only with the AC or the source that its line names, and a `ui` task also with `ux-flow.md`. A source that is not a file, such as a pasted report, has nothing to compare.

**Drop a task:** remove its row, its file, and its id from every `depends_on`. The id is not used again.

Nothing differs → change nothing. A new row never changes the `depends_on` of a started task: when built work would need it, propose a task for that instead, as above. At the end write the new `inputs_sum`, but not while a question from this table is unanswered: then the next run asks again.

## Output

| Artifact | Required |
|----------|----------|
| `task-summary.md` with outlined rows | yes |
| Updated `registry.yaml` `next_id` | yes if ids minted |
| Forced `ADR-n` or feature delta only if L1 order invents mechanism otherwise | optional |

## Stop

Return to parent. Parent **validates L1** with human/session before L2, then sets `prepare_status: l2`. Do not write `{NNNN}.md` in this phase.
