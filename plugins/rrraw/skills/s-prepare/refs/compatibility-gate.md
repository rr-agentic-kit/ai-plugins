# Compatibility gate (L2 done-when)

**Audience:** Before marking a task `detailed` on the summary.

## PASS when all true

1. **Requirements mapped** — `requirement_ids` (or explicit prep unlock) cite pinned kernel requirements.
2. **Mechanism cited** — tech ADR, feature delta, `dec-NNN` entry and/or concrete paths/symbols so implementers do not invent stack/integration. A user-facing task also cites its UX-shape.
3. **Constitution intact** — Obligations do not violate standing Bind/Prevent/Rule from constitution INDEX.
4. **Non-hollow** — Steps are actionable; not a single “implement X” with no mechanism.

## FAIL

| Signal | Action |
|--------|--------|
| Hollow “implement X” without mechanism, or a user-facing task without UX-shape | Keep `pending`; run the tech gate ([tech-decisions.md](tech-decisions.md)) or deepen steps. Not a product gap |
| Missing requirement map | Fix frontmatter / Goal |
| Product intent (scope, AC) that no pin covers | Stop — route product gap to **rr-requirements** |
| Violates constitution | Rewrite Obligations / Non-goals |

On FAIL: do not mark `detailed`; do not advance to next L2 until fixed or human stops the run. Exception: a task blocked by a `pending` topic stays `outlined`; go on with tasks that do not depend on it.
