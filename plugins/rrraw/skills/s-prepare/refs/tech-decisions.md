# Tech decisions (lazy ADR)

**Audience:** Tech-decision gate (before/alongside L1–L2); also **rr-planner** when it records a settled decision or writes a single task (`skills/rr-planner/refs/mint.md`). Settles the How decisions a slice still arrives with. Product scope and constitution stay **rr-requirements**.

## Inventory (always)

List the decision *topics* the slice needs: stack, integration, data model, migration, boundaries, feature mechanism, and UX-shape for user-facing features. Start from the backlog entries loaded at resolve, then add what the tasks need. Before adding a topic, check all backlog entries of the track; never record a decision twice. Record on `task-summary.md` as `pending_tech`:

| Field | Meaning |
|-------|---------|
| `topic` | Short decision name, with its `dec-NNN` id when it has a backlog entry |
| `blocked_task_ids` | Global ids that cannot detail without the decision |
| `status` | `pending` \| `forced` \| `resolved` |

## Settle a topic

1. Look for an existing answer: constitution, cited ADR, pinned delta, `decided` entry, live code. Found → cite it; `resolved`.
2. None → class, `due`, default and ask rule per `refs/planning/decision-horizons.md`. For a slice, read *current horizon* as `pins.horizon`. The ask rule holds → ask with 2–3 options. It does not → proceed on the default. Write the outcome to the backlog entry; add one when missing.
3. `open` with nobody to answer, or already asked in this run by the parent → `pending`; do not ask again. Detail the tasks that do not depend on it; then prepare stops (SKILL.md step 4).
4. Record a settled design where implementers look: tech choice → `ADR-n` when forced (below); feature mechanism or UX-shape → `docs/rr/{track}/solution/deltas/<feature-id>.md` (`skills/rr-requirements/refs/doc-standards/feature-delta.md`). Cite the file from the task. A topic that runs on an assumed default counts as `resolved`: cite its `dec-NNN` and put the detail in the task's Steps, not in a delta. Do not edit the frozen `slice.yaml`.
5. The answer differs from what `detailed` tasks were written on → look for the `dec-NNN`, and for the one it replaces, in their `decision_ids`, `adr_refs` and text. A task that is not started (`step_plan_done` is not `true`, `builder_stage` empty or `prepare`) goes back to `outlined` in the summary, and `prepare_status` to `l2`, unless it is `l1`; the next prepare run writes it again under the same id and `pr_group`. Name the started ones to the user.

**Done when:** every topic is `resolved` or `pending`. L1 fills `blocked_task_ids` once the tasks have ids.

An answer that would change scope, an AC or the constitution is a product gap: stop and route it to **rr-requirements**. A missing mechanism, stack or UX-shape is not.

## When to persist `ADR-n`

**Do not** mint/persist until the decision **must** be made — i.e. when L1 ordering or an L2 task would otherwise invent mechanism, or when two irreversible options block that step.

When forced:

1. Write/revise `ADR-n` in `docs/rr/{track}/solution/architecture.md` and/or `docs/rr/{track}/solution/adrs/` per `skills/rr-requirements/refs/doc-standards/architecture.md` + decision-lite
2. Brownfield: reverse-derive from live code; cite paths/symbols
3. Cite the ADR from blocked task files (`adr_refs`)
4. Update `pending_tech` → `resolved`

## AskQuestion

Only when the ask rule holds. Prefer AskQuestion; text-mode lists the same options and continues without stalling.

## Ownership

| Layer | Owner |
|-------|--------|
| Product scope, AC, constitution | **rr-requirements** |
| How decisions of the track, before tasks need them (`owner_skill: rr-planner`) | **rr-planner** |
| What is still open when a task of this slice needs it: stack, mechanism, UX-shape, tech ADR gaps | **s-prepare** (lazy), also when it is called by hand; for a single task **rr-planner** |
| Implement | **s-coder** (later) |

## Non-goals

- Pre-pass dump of every possible ADR
- Changing product scope or AC
- Deciding topics no task of this slice needs
- Opening PRs
