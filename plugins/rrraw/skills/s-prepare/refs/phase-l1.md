# Phase L1 — agent-shaped contract

**Audience:** Parent session today; future Task agent without rewriting this contract.

## Inject (caller → phase)

| Field | Required |
|-------|----------|
| `kernel_path`, `slice_id`, `track`, `posture` | yes |
| Pin excerpts (requirement ids, delta paths list, constitution INDEX cites) | yes |
| `pending_tech` snapshot | yes (may be empty) |
| Refs to load | `task-grain.md`, `sequencing.md`, `summary-template.md`, `tech-decisions.md` (read-only) |

## Load (phase must Read)

1. Kernel + listed deltas (paths from inject)
2. Constitution INDEX
3. `docs/rr/tasks/registry.yaml` — mint per [task-template.md](task-template.md) **Id allocation** (stdout→value; no path-list dumps)
4. Injected refs above

## Work

Only for a slice without a validated summary; otherwise resume per SKILL.md step 3.

1. Decompose Capabilities into ordered capability atoms (grain rubric).
2. Allocate global ids; build DAG `depends_on`; run sequencing **Cycle probe** → PASS or FAIL+cycle.
3. Write `docs/rr/tasks/{slice_id}/task-summary.md` with `prepare_status: l1`.
4. Fill `blocked_task_ids` of each `pending` topic; add topics the L1 order brings up.

## Output

| Artifact | Required |
|----------|----------|
| `task-summary.md` with outlined rows | yes |
| Updated `registry.yaml` `next_id` | yes if ids minted |
| Forced `ADR-n` or feature delta only if L1 order invents mechanism otherwise | optional |

## Stop

Return to parent. Parent **validates L1** with human/session before L2, then sets `prepare_status: l2`. Do not write `{NNNN}.md` in this phase.
