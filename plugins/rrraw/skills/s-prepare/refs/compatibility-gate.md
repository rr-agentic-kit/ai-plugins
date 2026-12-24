# Compatibility gate (L2 done-when)

**Audience:** Before marking a task `detailed` on the summary.

## PASS when all true

1. **Requirements mapped** — `requirement_ids`, or `unlocks` of a task that only prepares, cite pinned kernel requirements, or the summary lists the task, or one that depends on it, under **Kept** ([summary-template.md](summary-template.md)).
2. **Mechanism cited** — tech ADR, feature delta, `dec-NNN` entry and/or concrete paths/symbols so implementers do not invent stack/integration. A user-facing task also cites its UX-shape.
3. **Constitution intact** — Obligations do not violate standing Bind/Prevent/Rule from constitution INDEX.
4. **Non-hollow** — Steps are actionable; not a single “implement X” with no mechanism.
5. **Sections complete** — Experience, Emits, Stories and Guardrails are all there, each filled where [task-template.md](task-template.md) requires it, else one line `n/a: <reason>`.
6. **Names resolve** — Every anchor, screen, state, event, KPI and `dec-NNN` the task names exists in the file it comes from.
7. **Checkable** — Verify / done has an item for each Experience AC, event, story and guardrail of the task.
8. **Row and file agree** — on the fields they share ([summary-template.md](summary-template.md)).

## FAIL

| Signal | Action |
|--------|--------|
| Hollow “implement X” without mechanism, or a user-facing task without UX-shape | Keep `pending`; run the tech gate ([tech-decisions.md](tech-decisions.md)) or deepen steps. Not a product gap |
| Missing requirement map | Fix frontmatter / Goal |
| Product intent (scope, AC) that no pin covers | Stop — route product gap to **rr-requirements** |
| Violates constitution | Rewrite Obligations / Non-goals |
| A required section is missing or `n/a` | Fill it. The UX flow lacks what it needs → `s-ux --plan --slice`, then go on |
| An event or KPI is missing from `metrics.yaml` | Stop — route to **rr-requirements** `--measure` |

On FAIL: do not mark `detailed`; do not advance to next L2 until fixed or human stops the run. Exception: a task blocked by a `pending` topic stays `outlined`; go on with tasks that do not depend on it.
