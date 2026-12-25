# SRP / cohesion checklist (CP022 / CP015)

Classify types with **red / green / gray**, then for **gray** apply **new vs live** in a review. Do **not** treat “≥2 domains” as an automatic fail.

## Zones

| Zone | When | Verdict |
|------|------|---------|
| **Red** | Clear domain god-object / fat **CP015** method (cohesion) — **Phase 4** finding | Finding (collapse / extract) |
| **Green** | Small class, **one** clear domain, readable, no duplicated product API | No finding — do not invent an SRP split |
| **Gray** | Small class that **repeats the same job** (compat forks / near-duplicate paths) | Apply **new vs live** below |

**Size / fan-out only** (>300 LOC, high coupling) is **Phase 3** (`god_class`) — do **not** re-emit as Phase 4 cohesion red. Phase **4** covers fat **CP015** / gray dual-API only.

**Hints only (not automatic fails):** `*Issuer` + repository inject; `save` then `sign` on a **single** path. Use them to look for gray duplication, not to force a split.

## Gray in a review (new vs live)

| Context | How to detect | Verdict |
|---------|---------------|---------|
| **New** | In the review **target** as added/changed; branch introducing the type; no/few callers in mainline yet | Finding — collapse the fork / one API. Cheap now. |
| **Already live** | Stable path, many callers, shipped behavior, compat methods exist for a reason | Suggestion: name the tradeoff (maintain cost vs risk). No big-bang rewrite. |

A refactor (**s-refactor**) does not use this table: it collapses gray duplication, new or live, when the output stays the same.

## Rule mapping

- Red size / fan-out → **CP022** via **Phase 3** (`god_class`)
- Gray duplication or cohesion red → **CP022** via **Phase 4** (`mixed_responsibility`)
- Fat service method (validate + domain + persist + events) → **CP015**; small-type forks → **CP022**

## Anti-patterns (model)

- Do **not** treat “≥2 domains named in docs” as red.
- Docs that assign “A and B” alone do not create a red finding. Docs + gray dual API on **new** code → still a finding. Docs + gray dual API on **live** code → Suggestion in a review, not drive-by rewrite.
