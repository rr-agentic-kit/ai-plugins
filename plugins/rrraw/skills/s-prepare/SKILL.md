---
name: s-prepare
description: /s-prepare — cut a pin-complete slice into ordered tasks under docs/rr/tasks; loaded by rr-planner, or called by hand.
disable-model-invocation: true
---

# s-prepare

**Human overview:** [README.md](README.md)

## Purpose

Turn a pin-complete `slice.yaml` (execute-slice kernel) into buildable task artifacts under `docs/rr/tasks/` so a later builder run can execute each task without inventing PRD intent, stack/mechanism, or tech law. Settles the open How decisions the slice needs (stack, mechanism, UX-shape) and **lazy-writes** tech ADRs. Does **not** implement code.

## When to use

- Loaded by its parent **rr-planner** in the **prepare** stage, after the foundation and `brief.md` are planned
- Called by hand (`/s-prepare`), without a planner run
- After a slice was frozen again with other requirements

Both ways follow the same procedure. What only the planner writes (`solution-brief.md`, `brief.md`) may be missing in a call by hand; go on without it. **rr-builder** does not load this skill: it stops when a plan is not ready and names `rr-planner --prepare`.

## When not to use

| Need | Use instead |
|------|-------------|
| Product scope, requirements, AC, constitution | **rr-requirements** |
| Stack fit, library scan, UI structure and foundation of a slice | **rr-planner** |
| One task for a request, a fix or an incident | **rr-planner** `--feature`, `--adhoc`, `--protect` |
| Implement / refactor application source | **s-coder** |
| Open PR/MR or pipeline debug | **s-ci** |

## Shared refs

| Ref | When |
|-----|------|
| [refs/input-resolution.md](refs/input-resolution.md) | Every invoke — resolve kernel + posture |
| [refs/tech-decisions.md](refs/tech-decisions.md) | Tech-decision gate; lazy ADR |
| [refs/sequencing.md](refs/sequencing.md) | L1 `depends_on`, foundation and horizon order, decision checkpoints + L2 reorder checks |
| [refs/task-grain.md](refs/task-grain.md) | L1 atom sizing |
| [refs/summary-template.md](refs/summary-template.md) | Write / update `task-summary.md` |
| [refs/phase-l1.md](refs/phase-l1.md) | L1 inject/load contract |
| [refs/task-template.md](refs/task-template.md) | Write each `{NNNN}.md` |
| [refs/compatibility-gate.md](refs/compatibility-gate.md) | L2 done-when before marking `detailed` |
| [refs/pr-division.md](refs/pr-division.md) | L3 PR map |
| [refs/phase-l2l3.md](refs/phase-l2l3.md) | L2+L3 inject/load contract |
| `skills/rr-planner/refs/foundation.md` | L1: UI scope or not; foundation parts and their status |
| `skills/rr-planner/refs/shape.md` | resolve: § Still fits, for a slice with a UI |
| `skills/s-ux/SKILL.md` | resolve: a slice with a UI has no fitting `ux-flow.md` |

Missing required ref → **stop** with one-line reason; do not invent procedure from memory.

## Procedure

TodoWrite `merge: false` with ids `resolve`, `tech`, `l1`, `l2`, `l3` when the run spans 3+ steps.

**Delivery channels:** Prefer AskQuestion for load-bearing irreversible forks and L1 validation. Text-mode: same options as prose; do not stall waiting for a widget. The parent's question rounds and `auto` apply.

1. **resolve** — Load [input-resolution.md](refs/input-resolution.md). Load kernel (explicit path preferred; pathless → one `kernel_path` or stop). Read pinned deltas, constitution INDEX, cited ADRs, AC refs, and the decision backlog entries due for this slice. Classify **posture** token per [sequencing.md](refs/sequencing.md). Missing freeze → stop / **rr-requirements**. **Already-prepared probe:** read only `task-summary.md` frontmatter and the targeted row(s) (`task_id` when the parent passes one, else all rows); `prepare_status: complete` and every targeted row `detailed` or `done` with a `pr_group` → report one line (`already prepared`, ids, statuses) and **stop** — do not re-run tech/l1/l2/l3. Without a `task_id`, `inputs_sum` of the summary must also match ([phase-l1.md](refs/phase-l1.md) § Inputs sum). It does not → the slice, its AC or its flow may have changed → go on. A summary without `inputs_sum` is an older one → go on as well: step 3 compares it once and writes the sum. A slice with a UI and no fitting `ux-flow.md` → load `skills/s-ux/SKILL.md` with `--plan --slice <slice_id>` before step 2 ([input-resolution.md](refs/input-resolution.md) § UI slice). Done: session payload emitted (`kernel_path`, `slice_id`, `track`, `posture`, `pins`, `pending_tech`) per input-resolution Output, or the already-prepared stop.
2. **tech** — Inventory topics and apply mint rules per [tech-decisions.md](refs/tech-decisions.md). List `pending_tech` on summary. AskQuestion only when the ask rule holds. Done: every topic is `resolved` (decision or assumed default) or `pending` in the session payload.
3. **l1** — `task-summary.md` has a row → **resume**, whatever its status: keep its ids and rows, refresh `pending_tech` and the checkpoints, and compare it with the slice ([phase-l1.md](refs/phase-l1.md) § Slice frozen again). No row was added and `prepare_status` is not `l1` → set `prepare_status: l2` and go to l2 for the `outlined` rows; else validate the `outlined` rows as below. No summary, or one without rows → decompose capabilities into ordered capability atoms ([task-grain.md](refs/task-grain.md), [phase-l1.md](refs/phase-l1.md)). Allocate global ids via [task-template.md](refs/task-template.md) Id allocation (stdout→value). Write `task-summary.md` ([summary-template.md](refs/summary-template.md)). Run [sequencing.md](refs/sequencing.md) Cycle probe. **Pause** for L1 validation (AskQuestion or text-mode) — pass only if: Cycle probe PASS; every row grain-PASS; every row has `requirement_ids`, or names in `outcome` the ids it unlocks, or is under **Kept**; the order rules of sequencing.md hold; posture token noted on summary. PASS → set `prepare_status: l2`. Done: validated ordered summary or stop on reject.
4. **l2** — Detail tasks in dependency order ([phase-l2l3.md](refs/phase-l2l3.md)): research; write `{NNNN}.md` ([task-template.md](refs/task-template.md)); pass [compatibility-gate.md](refs/compatibility-gate.md); mark summary `detailed`. **Default: batch** remaining outlined tasks (`batch_l2: true`). Pause after each L2 only when parent sets `batch_l2: false` / `pause_each_l2`. Compatibility-gate still runs per task before `detailed`. Done: all L1 tasks detailed, or stop on gate fail. Tasks left because of a `pending` topic → **hard stop** before l3: name each `dec-NNN`, its decider and the tasks it blocks. `prepare_status` stays `l2`; the next prepare run resumes at step 3 once the entry is settled.
5. **l3** — PR division into summary + frontmatter `pr_group` ([pr-division.md](refs/pr-division.md)). Done when: every detailed task has `pr_group`; summary PR map written; `prepare_status: complete`. **Stop** — do not chain **s-coder**.

## Nested agents (future)

No `agents/` this pass. Run L1 and L2+L3 **in the parent session** using [phase-l1.md](refs/phase-l1.md) / [phase-l2l3.md](refs/phase-l2l3.md) inject/load contracts so a later Task extraction is mechanical. N/A for live Task spawn today.
