# s-prepare

Cuts a frozen slice into ordered tasks that a builder can carry out. Part of the How phase; `rr-planner` loads it.

## Why

Execute needs capability atoms, real dependencies, cited tech ADRs, and a PR map before code — without inventing PRD intent or product law. Done when the slice task-summary is complete, every task file is detailed, and prepare stops (no auto-chain to **s-coder**).

## What

Owns the tech-decision gate (what is still open when a task needs it; lazy tech ADRs), L1 ordered summary, L2 task detail, L3 PR division. Artifacts: global task registry + per-slice task folder.

**Out of scope:** product scope, AC and constitution; stack fit, UI structure and foundation (`rr-planner`); application code; forge PR open.

## When

### Use when

- **rr-planner** has planned the foundation and the brief of a slice, and the slice needs tasks
- **rr-builder** meets a slice without complete tasks (`--prepare`, or its prepare stage)
- A slice was frozen again and its tasks no longer match its requirements

### Avoid when

- Authoring product Plan docs → **rr-requirements**
- Planning a slice from the start → **rr-planner**
- Implementing code → **s-coder**
- Opening PR/MR → **s-ci**

## Philosophy

- **Decide late, on record** — a slice may arrive with How decisions still open; settle them from the backlog, and mint an ADR only when L1/L2 would invent mechanism
- **Code wins on brownfield mechanism** — reverse-derive; do not redesign against live call graph
- **Something usable early** — UI work is cut by journey step, from screen to data. The first task after the foundation is a thin path through the whole system
- **Stop after L3** — prepare ≠ implement
- **Global task ids** — monotonic across slices via registry

## UX

### Invoke

**rr-planner** loads it in its prepare stage. **rr-builder** loads it on `--prepare` or in its own prepare stage, and then the planner's files may be missing. A manual `/s-prepare` works too.

### Intake

Resolve execute-slice kernel + posture (greenfield / brownfield / docs_ahead / conflict). Prefer an explicit kernel path from parent.

### Clarify

AskQuestion (or text-mode same options) for structural decisions that are due now and hard to reverse, and for L1 validation (DAG, grain, requirement map, posture). L2 batches by default; pause after each L2 only when parent requests.

### Output

Per-slice task-summary with decision checkpoints + numbered task files. Each task says what the person meets (Experience), which events it sends (Emits), which workbench stories it needs (Stories) and how a risky change is held back (Guardrails); tech ADRs and feature deltas under `docs/rr/{track}/solution/` when a decision needed one; updated `docs/rr/decisions.yaml`.

### Close

Mark prepare complete; stop. Do not chain **s-coder**.

## Constraints

- Never auto-invoked (`disable-model-invocation: true`): a parent reads it, or a person calls it
- Missing freeze → stop / **rr-requirements**
- Conflict posture (code vs docs) → stop or AskQuestion; never silent average
- L1 `depends_on` must be a DAG
- Out of cascade validator scope

## Notes

- Kernel: `docs/rr/slices/{slice_id}/slice.yaml` (`slice_id` from the `slice:` block in `docs/rr/{track}/requirements/_state/status.yaml`; track from `docs/rr/status.yaml`)
- Tasks: `docs/rr/tasks/registry.yaml` + `docs/rr/tasks/{slice_id}/` (`task-summary.md`, `{NNNN}.md`)
- Pack layout: `SKILL.md`, `refs/` (input, sequencing, tech-decisions, grain, PR, templates, compatibility, phase contracts)
- Lexicon: plugin `GLOSSARY.md` / `ACRONYMS.md`
