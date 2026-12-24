# Task summary template

**Path:** `docs/rr/tasks/{slice_id}/task-summary.md`

## Frontmatter

```yaml
---
slice_id: slice-001
track: "0.1"
kernel_path: docs/rr/slices/slice-001/slice.yaml
inputs_sum: "2837465120"   # phase-l1.md § Inputs sum; only s-prepare writes it, after comparing all tasks
posture: greenfield   # greenfield | brownfield | docs_ahead | conflict
prepare_status: l1 | l2 | complete
builder_stage: null | prepare | plan | build | refactor | review | step_validate | ship | task_validate | slice_validate | delivered
active_ship_branch: null | string   # last ship head (feat/…)
ship_base_branch: null | string     # default branch or prior open PR tip
pending_tech: []   # empty = no topics yet; else list of maps:
# pending_tech:
#   - topic: auth-session-store
#     blocked_task_ids: [3]
#     status: pending   # pending | forced | resolved
doc_drift: null
---
```

## Ordered task table

| id | title | depends_on | requirement_ids | status | pr_group | outcome | kind | horizon |
|----|-------|------------|-----------------|--------|----------|---------|------|---------|
| 1 | … | [] | […] | outlined \| detailed \| done | null \| g1 | one-line | foundation \| ui \| other | H0 |

Rows are in build order. A task that only prepares others has `[]` as `requirement_ids` and names the ids it unlocks in `outcome`. So has a task that is under **Kept** from the start; its `outcome` says what it is for. The row and the frontmatter of `{NNNN}.md` share `depends_on`, `requirement_ids`, `pr_group`, `kind` and `horizon`: change both in one edit. `status` counts in the row; a task sent back to `outlined` keeps its old file until it is written again. `kind` and `horizon` as in [task-template.md](task-template.md). A summary written without these two columns stays valid; add them when you add rows, and leave the cells of old rows empty.

**Foundation:** one line under the table, only when the solution brief has no usable status ([sequencing.md](sequencing.md) § Foundation first): each part of `skills/rr-planner/refs/foundation.md` § Parts with its status.

**Plan of the slice:** one line under the table, `on feat/0005-pin`, when the slice was planned on that branch and the tasks here have to land without it. When the branches meet, both tables are kept and this line goes.

**Kept:** a list with one line per task that stays although the slice asks for nothing it delivers. No such task → leave it out.

| Line | The task |
|------|----------|
| `7: PRD-1.2, started` | Delivers an id that the slice no longer has, and the reason it stays |
| `12: fix, PRD-2.4` | Restores what this AC describes, whether the slice pins it or not. No AC describes it → the source, as for a guardrail: `12: fix, <source>` |
| `13: guardrail, <source>` | Limits or prevents a harm; the source is the incident (`skills/rr-planner/refs/guardrails.md`): the path of the report, or title and date of a pasted one |
| `14: feedback, show-1` | Changes something that was built, after this show (`skills/rr-planner/refs/replan.md`) |

**Goes on as planned:** one line per difference between a started or closed task and the slice as it is now, when the user leaves that task as it is: `2: AC-3.1 also allows a gift card`. `--prepare` proposes a task for it; the user does not want one → `, declined` at the end of the line. None → leave the list out.

Optional column / note: `doc_drift` when brownfield posture marked drift.

## Pending tech

Mirror [tech-decisions.md](tech-decisions.md) inventory until resolved. Shape: YAML list of maps (`topic`, `blocked_task_ids`, `status`); `[]` means no topics yet.

## Decision checkpoints

Rules: [sequencing.md](sequencing.md) § Decision checkpoints. Columns are fixed; no row → `none` instead of the table.

| before_task | decision | due | decider | status |
|-------------|----------|-----|---------|--------|
| 5 | dec-021 | H1 | user | open \| assumed \| decided |

## PR map (L3)

| pr_group | task_ids | rationale |
|----------|----------|-----------|
| g1 | [1, 2] | … |

Optional stacking note under the map (prose): e.g. “stacked PRs via `Ship.base: prior_open_pr` on step plans” — concrete branches stay in `{NNNN}-{step}.plan.md`.

## Registry pointer

Global ids SoT: `docs/rr/tasks/registry.yaml` (`next_id` + optional index). This summary does not restart ids per slice.
