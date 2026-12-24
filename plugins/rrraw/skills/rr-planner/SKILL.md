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
| *(no flag)* | A frozen slice | What `--assess`, `--shape` and `--prepare` write |
| `--assess` | A PRD | `docs/rr/{track}/solution/solution-brief.md`; marks in `docs/rr/inbox/tech.md` |
| `--shape` | A PRD | § Foundation of the solution brief; the UX structure files, through **s-ux** |
| `--prepare` | A frozen slice | `docs/rr/slices/{slice_id}/brief.md`; the tasks, through **s-prepare**; what `--assess` and `--shape` write, when it is missing or out of date. Ends with **check** |
| `--decisions` | `docs/rr/decisions.yaml` or `docs/rr/inbox/tech.md` | Settled entries in `docs/rr/decisions.yaml`; marks in `docs/rr/inbox/tech.md`; the settled design in an ADR or feature delta; what rests on it in both briefs and in `task-summary.md` |

Every action may add or settle entries in `docs/rr/decisions.yaml`. None edits the PRD, `metrics.yaml`, `slice.yaml`, the constitution, a `status.yaml` or application source, and none mints a version. File contracts: `refs/planning/output-formats.md`.

## Procedure

TodoWrite `merge: false` with `resolve`, the stages of the action, and `close`.

**Delivery channels:** prefer AskQuestion. Without the tool, or with `--text-mode`, ask the same options as a numbered list in chat. When nobody can answer, do not stall: a decision stays `open` as [decisions.md](refs/decisions.md) says; for any other question take the recommended default and list it at close. Skills loaded from here ask inside the rounds of decisions.md, not in a second set. Pass them the `dec-NNN` ids already asked in this run: nobody is asked twice.

**Runs again cheaply:** a stage whose output still fits updates only what changed. Each ref says how to tell.

1. **resolve** — Follow [input-resolution.md](refs/input-resolution.md). Done: payload emitted, or stopped with the route it names.
2. **assess** — Follow [assess.md](refs/assess.md). Done: the solution brief covers every feature in scope.
3. **shape** — Follow [shape.md](refs/shape.md) with [foundation.md](refs/foundation.md). Done: every foundation part has a status, and a scope with a UI has its structure file.
4. **prepare** — With `--prepare`, first bring its inputs up to date: run **assess** when [assess.md](refs/assess.md) § Still fits fails; run **shape** when § Foundation is `n/a` or [shape.md](refs/shape.md) § Still fits finds a file of a UI slice missing or out of date; otherwise only check the part statuses again ([foundation.md](refs/foundation.md) § Status). Write `brief.md` per [slice-brief.md](refs/slice-brief.md). Load `skills/s-prepare/SKILL.md` with the kernel path; it stops after its own last step. Then fill § Task map and refresh § Decisions of `brief.md`. Done: `prepare_status: complete`, or s-prepare stopped on open decisions → skip **check** and go to **close**.
5. **check** — Run the command of § Check and the manual rows of [check.md](refs/check.md). Fix each issue by its code, in the file that owns it, and run all of it again: at most 2 cycles, then stop and list what remains. Done: no miss is left, or the misses that remain are listed.
6. **decisions** — Only for `--decisions`: follow [decisions.md](refs/decisions.md) § Procedure instead of steps 2–5. Done: every due entry is settled, or listed with its decider.
7. **close** — Name the files written, the `assumed` entries under "assumed defaults (change anytime)", what s-ux and s-prepare returned for the close, the `unchecked` tasks as not checked, and one Next Up:

   | State | Next Up |
   |-------|---------|
   | A product gap | Scope or AC: `rr-requirements --change`. KPI or event: `rr-requirements --measure` |
   | An `open` decision of **rr-requirements** or **rr-discovery** blocks the slice | That skill, with the `dec-NNN` |
   | An `open` decision was asked in this run and nobody could answer | The brief for its decider ([decisions.md](refs/decisions.md) § Nobody can answer); once there is an answer, `rr-planner --decisions` |
   | Another `open` decision blocks a task | `rr-planner --decisions`. Name each `dec-NNN`, its decider and the blocked tasks |
   | Check still has misses, other than an `outlined` row | The misses, and who can resolve them. Not `rr-builder` |
   | No PRD | `rr-requirements --prd` |
   | No frozen slice | `rr-requirements --freeze-slice` |
   | The slice has no tasks | `rr-planner` |
   | A row is `outlined`, `prepare_status` is not `complete`, or `inputs_sum` no longer matches (`skills/s-prepare/refs/phase-l1.md` § Inputs sum) | `rr-planner --prepare` |
   | The slice has tasks and **check** did not run in this run | `rr-planner --prepare`. It also reaches **check** when nothing is left to prepare |
   | **Check** passed in this run | `rr-builder`. Name the started tasks that rest on something this run changed |

   The first row that fits wins. Done: exactly one Next Up offered.

### Check

The gate before Next Up. [check.md](refs/check.md) holds the codes with their fixes and the rows to read by hand.

```bash
sh scripts/validate_planning.sh --delivery-plan {slice_id}
```

It prints one JSON object: `ok`, `issues` (broken rules, by code), `errors` (what could not be checked) and `unchecked` (tasks in an older format). An issue, an error, a manual row that fails and a script that did not run are misses; `unchecked` is not.

## Shared refs (load on demand)

| Ref | When |
|-----|------|
| [input-resolution.md](refs/input-resolution.md) | Every run |
| [assess.md](refs/assess.md) | **assess**; `--prepare`, to see whether the solution brief still fits |
| [shape.md](refs/shape.md) | **shape**; `--prepare`, to see whether the UI files still fit |
| [foundation.md](refs/foundation.md) | **shape**; **assess** when the scope has a UI; **check** |
| [slice-brief.md](refs/slice-brief.md) | **prepare**, **check** |
| [check.md](refs/check.md) | **check** |
| [decisions.md](refs/decisions.md) | Before any question that settles a decision; `--decisions` |
| `refs/planning/decision-horizons.md` | With decisions.md: classes, horizons, ask rule, file format |
| `refs/planning/measurement.md` | **prepare**, **check**: KPIs and events of the slice |
| `refs/planning/contracts.md` § research | Before the research `Task` |
| `skills/s-ux/SKILL.md` | **shape**, when the scope has a UI |
| `skills/s-prepare/SKILL.md` | **prepare** |
| `skills/s-prepare/refs/tech-decisions.md` | After a decision is settled: § Settle a topic, steps 4 and 5 |

Ref missing → stop with a one-line reason. Do not invent the procedure.

## Agent delegation

| Agent | Path | Model class | Contract |
|-------|------|-------------|----------|
| research | `agents/planning/research.md` | `judge` (`refs/agent-model-classes.md`) | `refs/planning/contracts.md` § research, with [assess.md](refs/assess.md) as the method |

No `Task` tool → do the scan in this session by the same method.
