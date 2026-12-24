# emits-check

**Owner:** The check of the `code` lane that a task's product events are sent as planned.

**Load when:** `code` is in the lanes and the brief has a `TASK:` line ([brief-sources.md](brief-sources.md) § Task).

**Does not:** Define events and properties (`refs/planning/measurement.md`) or how to send them (`skills/s-coder/refs/instrumentation.md`). Check the tests for them: that is the `test` lane.

## Which events

| Review | Look at |
|--------|---------|
| Of one step | The events in **Emits** of `{NNNN}-{step}.plan.md` |
| Of a task | The table in **Emits** of `{NNNN}.md` |

Once per epoch, over the whole diff. A row goes into the assess file of the chunk that holds its place.

- `TASK: not checked (<reason>)` in the brief → one line `Emits: not checked (<reason>)`, and nothing else here.
- `n/a: <reason>` → nothing to check, and no line about it.
- An older step plan without the section → from the table of the task, the events whose place under **Where** this step builds.
- The task has no such section either (an older file) → one line under the table of findings: `Emits: not checked (the task has no such section)`.
- What a dependent task delivers does not count: `skills/rr-builder/refs/task-validate.md` § Rubric, **Changed after the start**.

## Check

Read `docs/rr/{track}/requirements/metrics.yaml` once, `{track}` from the task. For each event:

1. It is sent at the product fact and in the place under **Where**.
2. The name is the one in `metrics.yaml`, and so is every property: all of them, none added, each of the stated type.
3. Event `none` → the data source under **Where** exists and holds what the KPI's formula needs.

A miss is one row **CP035** (`skills/s-coder/refs/compliance-rubric.md`). It points to the line of the diff where the fact happens; when no changed line has it, to the place named under **Where**.

`metrics.yaml` missing, or without the event → check 1 and the name against the task, and write `Emits: properties not checked (<reason>)`.

A `not checked` line goes into the Code section of the report. It does not change the review decision: task-validate has a row of its own for it.

## Done when

- Every event in scope is met, has a CP035 row, or has a `not checked` line
