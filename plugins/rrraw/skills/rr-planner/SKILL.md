---
name: rr-planner
description: /rr-planner — how to build a frozen slice; stack and library fit, UI structure, foundation, ordered tasks, open design decisions. No code.
disable-model-invocation: true
---

# rr-planner

**Human overview:** [README.md](README.md)

## Purpose

Settle **how** to build what **rr-requirements** froze, and hand over a delivery plan: ordered tasks that can be built without inventing stack, mechanism or UI. **Success** = **rr-builder** can start the first task and finds every decision it needs on record. The skill proposes options and defaults; the user picks.

## When to use

- Plan the build of a frozen slice (no flag)
- Check whether the stack fits, or whether to build a part or use a library (`--assess`)
- Plan the UI structure and the foundation that screens stand on (`--shape`)
- Cut a slice into tasks; continue after a decision was settled or the slice was frozen again (`--prepare`)
- See and settle the design decisions that are due (`--decisions`)

## When not to use

| Need | Use instead |
|------|-------------|
| Features, requirements, AC, KPIs, freezing a slice | **rr-requirements** |
| Absorb a new idea or requirement | **rr-requirements** `--intake` |
| Build; mint and build a single task (`--feature`, `--adhoc`) | **rr-builder** |
| Only a usability check or a UI inventory | **s-ux** |
| Problem, market, viability | **rr-discovery** |

## Actions

Exactly one per run. No flag → the default flow: **assess → shape → prepare → check**.

| Action | Needs | Writes |
|--------|-------|--------|
| *(no flag)* | A frozen slice | Everything below except the triage of design notes |
| `--assess` | A PRD | `docs/rr/{track}/solution/solution-brief.md` |
| `--shape` | A PRD | § Foundation of the solution brief; the UX structure files, through **s-ux** |
| `--prepare` | A frozen slice | `docs/rr/slices/{slice_id}/brief.md`; the tasks, through **s-prepare**. Ends with **check** |
| `--decisions` | `docs/rr/decisions.yaml` or `docs/rr/inbox/tech.md` | Settled entries in `docs/rr/decisions.yaml` |

Every action may add or settle entries in `docs/rr/decisions.yaml`. None edits the PRD, `metrics.yaml`, `slice.yaml`, the constitution, a `status.yaml` or application source, and none mints a version. File contracts: `refs/planning/output-formats.md`.

## Procedure

TodoWrite `merge: false` with `resolve`, the stages of the action, and `close`.

**Delivery channels:** prefer AskQuestion. Without the tool, or with `--text-mode`, ask the same options as a numbered list in chat. When nobody can answer, do not stall: a decision stays `open` as [decisions.md](refs/decisions.md) says; for any other question take the recommended default and list it at close. Skills loaded from here ask inside the rounds of decisions.md, not in a second set.

**Runs again cheaply:** a stage whose output still fits updates only what changed. Each ref says how to tell.

1. **resolve** — Follow [input-resolution.md](refs/input-resolution.md). Done: payload emitted, or stopped with the route it names.
2. **assess** — Follow [assess.md](refs/assess.md). Done: the solution brief covers every feature in scope.
3. **shape** — Follow [shape.md](refs/shape.md) with [foundation.md](refs/foundation.md). Done: every foundation part has a status, and a scope with a UI has its structure file.
4. **prepare** — With `--prepare`, first run **shape** when there is no solution brief or [shape.md](refs/shape.md) § Still fits finds a file of a UI slice out of date. Write `brief.md` per [slice-brief.md](refs/slice-brief.md). Load `skills/s-prepare/SKILL.md` with the kernel path; it stops after its own last step. Then fill § Task map and refresh § Decisions of `brief.md`. Done: `prepare_status: complete`, or s-prepare stopped on open decisions → skip **check** and go to **close**.
5. **check** — Run § Check. Fix a miss in the file that owns it, then run the whole list again: at most 2 rounds. Done: every row passes, or the misses that remain are listed.
6. **decisions** — Only for `--decisions`: follow [decisions.md](refs/decisions.md) § Procedure instead of steps 2–5. Done: every due entry is settled, or listed with its decider.
7. **close** — Name the files written, the `assumed` entries under "assumed defaults (change anytime)", what s-ux and s-prepare returned for the close, and one Next Up:

   | State | Next Up |
   |-------|---------|
   | Check passed | `rr-builder` |
   | An `open` decision blocks a task | `rr-planner --decisions`, then `rr-planner --prepare`. Name each `dec-NNN`, its decider and the blocked tasks |
   | Check still has misses | The misses, and who can resolve them. Not `rr-builder` |
   | A product gap: scope, AC, KPI | `rr-requirements --change` |
   | `--assess`, `--shape` or `--decisions`, and a frozen slice without tasks | `rr-planner` |
   | The same, and no frozen slice | `rr-requirements --freeze-slice` |

   Done: exactly one Next Up offered.

### Check

Read the files; do not answer from memory. Tasks without a `kind` were written before these rules: rows 4–7 skip them.

| # | Passes when | Rule in |
|---|-------------|---------|
| 1 | The cycle probe says PASS | `skills/s-prepare/refs/sequencing.md` |
| 2 | Each id in `pins.requirement_ids` is in the `requirement_ids` of at least one task that is not `kind: foundation` | `skills/s-prepare/refs/task-grain.md` |
| 3 | Every row is `detailed` or `done` and has a `pr_group` | `skills/s-prepare/refs/summary-template.md` |
| 4 | Each task has the body sections of the template in their order, filled or `n/a: <reason>` | `skills/s-prepare/refs/task-template.md` |
| 5 | Each foundation part marked `build` that this slice needs has a task, no `ui` task comes before it, and each `ui` task that uses the part depends on it, directly or through others | [foundation.md](refs/foundation.md) |
| 6 | Tasks are in order of `horizon`, and none lies after `pins.horizon` | `skills/s-prepare/refs/sequencing.md` |
| 7 | Each event of the slice that is due by `pins.horizon` is in the **Emits** of a task | `refs/planning/measurement.md` § Names and the chain |
| 8 | No task lists a `decision_ids` entry that is `open` and due at or before the task's `horizon` | [decisions.md](refs/decisions.md) |
| 9 | `brief.md` has all its sections, its task map matches `task-summary.md`, and it is within budget | [slice-brief.md](refs/slice-brief.md) |
| 10 | `sh scripts/validate_planning.sh docs/rr/{track}/requirements` reports no error | `refs/planning/decision-horizons.md` § Validator surface |

An error of row 10 in a file this skill may not edit goes to its owner, not into a fix.

## Shared refs (load on demand)

| Ref | When |
|-----|------|
| [input-resolution.md](refs/input-resolution.md) | Every run |
| [assess.md](refs/assess.md) | **assess** |
| [shape.md](refs/shape.md) | **shape** |
| [foundation.md](refs/foundation.md) | **shape**; **assess** when the scope has a UI; **check** |
| [slice-brief.md](refs/slice-brief.md) | **prepare**, **check** |
| [decisions.md](refs/decisions.md) | Before any question that settles a decision; `--decisions` |
| `refs/planning/decision-horizons.md` | With decisions.md: classes, horizons, ask rule, file format |
| `refs/planning/measurement.md` | **prepare**, **check**: KPIs and events of the slice |
| `refs/planning/contracts.md` § research | Before the research `Task` |
| `skills/s-ux/SKILL.md` | **shape**, when the scope has a UI |
| `skills/s-prepare/SKILL.md` | **prepare** |

Ref missing → stop with a one-line reason. Do not invent the procedure.

## Agent delegation

| Agent | Path | Model class | Contract |
|-------|------|-------------|----------|
| research | `agents/planning/research.md` | `judge` (`refs/agent-model-classes.md`) | `refs/planning/contracts.md` § research, with [assess.md](refs/assess.md) as the method |

No `Task` tool → do the scan in this session by the same method.
