# Pack: cohesion (phase 4)

**Band:** `cohesion` · **Phase:** 4 · **Mandatory LLM** (tool emptiness ≠ skip)

## Load (only if not already in session)

1. `skills/s-coder/refs/srp-cohesion.md` — red/green/gray zones; its new-vs-live table is for reviews
2. `skills/s-coder/refs/testability.md` — when pure logic is mixed with I/O

Limits per rule: `skills/s-refactor/refs/finding-bar.md` § Rule list, column *Row only when*.

## Checklist

- [ ] Classify each scoped type: **red** / **green** / **gray** per `srp-cohesion.md`
- [ ] Green → no row
- [ ] Red (fat CP015 / domain god-object, **not** LOC-only) or gray → row, cite **CP015** or **CP022**
- [ ] Method mixes deterministic rules with I/O in one body → **CP015** when it holds 2+ of its concerns, else **CP004** in Phase 2; note `testability: extract-pure-core` or `introduce-port` in `description`
- [ ] Inheritance used to share behavior → composition (**CP001**)
- [ ] Layer, option or flag that nobody uses (**CP010**)
- [ ] Domain type only in a technical-layer folder (**CP012**); shared module with domain logic or fewer than 3 users (**CP014**)
- [ ] Caller branches on a driver, vendor or dialect id (**CP024**); layer or ownership boundary crossed (**AR001**)
- [ ] **Exclude** size-only `god_class` (LOC/fan-out) — Phase **3** only
- [ ] Do not split small non-duplicating types
- [ ] Empty array valid only after a real Phase 4 pass (all types green, no boundary or over-engineering row)

## Output shape

`{file, line, phase: 4, type: "mixed_responsibility"|"boundary"|"over_engineering", rule, description}`
