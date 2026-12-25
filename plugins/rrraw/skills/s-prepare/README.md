# s-prepare

Cuts a frozen slice into ordered tasks that a builder can carry out. Part of the How phase; `rr-planner` loads it.

## Why

Before code is written, a slice needs small tasks that each deliver something, real dependencies, technical decisions with a source, and a plan for the PRs. None of that may invent product intent or product law. This skill is done when the task summary is complete and every task file is written. Then it stops and does not go on to **s-coder**.

## What

Works in this order:

1. The gate for technical decisions: what is still open when a task needs it. A tech ADR is written only then
2. L1, the ordered summary
3. L2, the details of each task
4. L3, the division into PRs

It writes the global task registry and one task folder per slice.

**Out of scope:** product scope, AC and constitution; stack fit, UI structure and foundation (`rr-planner`); application code; opening PRs.

## When

### Use when

- **rr-planner** has planned the foundation and the brief of a slice, and the slice needs tasks
- You want to run only this step by hand
- A slice was frozen again and its tasks no longer match its requirements

### Avoid when

- Authoring product Plan docs → **rr-requirements**
- Planning a slice from the start, or a single task → **rr-planner**
- Implementing code → **s-coder**
- Opening PR/MR → **s-ci**

## Philosophy

- **Decide late, on record.** A slice may arrive with How decisions still open. They are settled from the backlog, and an ADR is written only when L1 or L2 would otherwise invent a mechanism.
- **Existing code wins on mechanism.** On a brownfield product the design is read from the code, not made up against it.
- **Something usable early.** UI work is cut by journey step, from screen to data. The first task after the foundation is a thin path through the whole system.
- **Stop after L3.** Preparing is not implementing.
- **Global task ids.** They keep counting across slices, through the registry.

## UX

### Invoke

**rr-planner** loads it in its prepare stage. You can also call `/s-prepare` yourself; the two briefs that the planner writes may then be missing. **rr-builder** does not load it; the builder stops when the tasks are not ready.

### Intake

It reads the frozen slice (`slice.yaml`) and works out the posture: greenfield, brownfield, docs_ahead or conflict. A parent should pass the path of the slice.

### Clarify

You are asked, as options, about structural decisions that are due now and hard to reverse, and to confirm L1 (order, size of the tasks, requirement map, posture). L2 writes all tasks in one go and pauses after each only when the parent asks for it.

### Output

- A task summary per slice, with decision checkpoints
- Numbered task files. Each says what the person meets (Experience), which events it sends (Emits), which workbench stories it needs (Stories) and how a risky change is held back (Guardrails)
- Tech ADRs and feature deltas under `docs/rr/{track}/solution/` when a decision needed one, and an updated `docs/rr/decisions.yaml`

### Close

Mark prepare complete; stop. Do not chain **s-coder**.

## Constraints

- Never auto-invoked (`disable-model-invocation: true`): a parent reads it, or a person calls it
- The slice is not frozen → stop and go to **rr-requirements**
- Code and docs contradict each other (posture `conflict`) → stop or ask; never settle on a middle way silently
- The dependencies in L1 must not form a cycle
- The cascade validator does not read its files; the delivery plan check of `rr-planner` does

## Notes

- Slice: `docs/rr/slices/{slice_id}/slice.yaml` (`slice_id` from the `slice:` block in `docs/rr/{track}/requirements/_state/status.yaml`; track from `docs/rr/status.yaml`)
- Tasks: `docs/rr/tasks/registry.yaml` + `docs/rr/tasks/{slice_id}/` (`task-summary.md`, `{NNNN}.md`)
- Pack layout: `SKILL.md`, `refs/` (input, sequencing, tech-decisions, grain, PR, templates, compatibility, phase contracts)
- Lexicon: plugin `GLOSSARY.md` / `ACRONYMS.md`
