# Sequencing safeguards

**Audience:** L1 `depends_on`, foundation and horizon order, decision checkpoints, and L2 reorder checks. Primary failure mode: **wrong order** when docs and code disagree.

## Posture table

Canonical tokens (persist on summary / session): `greenfield` | `brownfield` | `docs_ahead` | `conflict`.

| Token | Detect | Sequencing rule |
|-------|--------|-----------------|
| `greenfield` | No/minimal application code for pinned capabilities | The foundation tasks it uses → walking skeleton → capability atoms, each with its own data, logic and UI ([task-grain.md](task-grain.md)). No layer gets a phase of its own at the end. Never schedule “integrate with X” before X exists in tree or as an earlier task. Prefer first real seam over doc-only prep. |
| `brownfield` | Code implements behavior not in Plan/ADRs (code ahead of docs) | **Code wins for mechanism discovery** — reverse-derive tech ADRs and steps from live paths/symbols; mark `doc_drift:` on summary; do not invent a parallel greenfield redesign. Sequence against actual call graph. |
| `docs_ahead` | Kernel clear (deltas and ADRs may still be missing); code absent for that surface | Follow docs/ADR order; cite planned paths; first tasks may mint files. |
| `conflict` | Code and docs contradict on mechanism | Stop or AskQuestion: adopt code (update ADR) vs adopt docs (task rewrites code). Do not silently average. Text-mode: same options. |

## Foundation first

Take the parts and their status from § Foundation of `solution-brief.md`, and compare each `build` and `not needed` with the code and this slice. No solution brief, § Foundation is `n/a`, or a status no longer holds → judge the parts of `skills/rr-planner/refs/foundation.md` § Parts yourself and put the result in the **Foundation** line of the summary; do not write the solution brief. A component kit that nobody chose is a topic of the tech gate.

- A part that this slice uses and that is missing becomes work of a `kind: foundation` task. Put parts that are only useful together in one task (tokens and kit), others in their own.
- A foundation task comes before the first task that uses its parts, and takes the `horizon` of that task. Every task that uses a part, `ui` or not, has the task that builds it in `depends_on`. A task that is already started cannot get a new dependency: report it instead.
- All parts exist, or none is needed → no foundation task.

## Order by horizon

- Rows are sorted by `horizon`, in the order of the posture's set (`refs/planning/decision-horizons.md` § Horizons). So a task never depends on one with a later horizon.
- Inside one horizon: the foundation tasks that the walking skeleton uses, the walking skeleton, then the rest by dependency.
- Each event of the slice that is due by `pins.horizon` has a task that emits it, unless the code already sends it or it belongs to a requirement outside this slice. The first task to emit an event has a `horizon` no later than the `due` of that event.
- **Brownfield, `B0`:** before the first task that changes what people already use, a test or a metric pins what it does today. None does → a `kind: other` task at `B0` adds it, and each task that changes this behavior depends on it.
- **Brownfield, `pins.horizon` at `B2` or later:** the change can be switched on for a share of users. It cannot → a task adds that, as part of the flag.
- No task lies after `pins.horizon`. Work that only a later horizon needs belongs to a later slice.

## Decision checkpoints

A checkpoint is the point in the task order where a decision has to be settled. It goes into the **Decision checkpoints** table of `task-summary.md` ([summary-template.md](summary-template.md)).

- One row per backlog entry that a task of this slice needs, that has `approval: confirm`, and that is not `decided` or `superseded`. Defaults with `approval: notify` need none.
- `before_task` is the first task in the order that needs the entry and whose `horizon` is at or after its `due`. No such task → no row.
- On resume, bring `status` up to date and keep the row. The backlog wins when the two differ.
- A checkpoint does not replace the stop on `pending` topics ([tech-decisions.md](tech-decisions.md)).

## DAG rules

- L1 `depends_on` must be a **DAG** of global task ids — refuse cycles. An id may belong to another slice; it is known when its file or row exists under `docs/rr/tasks/`.
- **Cycle probe (deterministic):** DFS each node with a recursion stack; on back-edge emit `FAIL` + the cycle path (ids only). No cycle → `PASS`. Do not invent alternate graph libraries; do not dump the full adjacency list into chat — emit only PASS or FAIL+cycle.
- L2 may split/reorder only by rewriting summary + reallocating **not-yet-detailed** ids.
- Never renumber committed `detailed` tasks without an explicit migrate note on the summary.

## Re-check

After each L2 write, re-apply the posture row. If a new conflict appears, pause — do not continue inventing order.
