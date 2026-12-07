# guard-predicates

**Owner:** On-demand assess probes when the diff adds or changes a **guard predicate** (`disabled` / `enabled`, early-return guard, status check such as `isActive(job)`). Especially when brief signals say an action must be blocked **while** something is active or **until** state arrives.

Load from [shared-heuristics.md](shared-heuristics.md) / [executors/assess.md](executors/assess.md) **only when** a changed guard (or brief naming one) is in scope — do not always-load with base heuristics.

Require evidence for **each side**, including the **pre-state** (nothing loaded, no snapshot yet, empty list).

Flag `missing_coverage` (**high** when the brief names the guard) when any apply:

- Tests reach only one side (e.g. only "enabled after failure"; nothing asserts "disabled while running")
- The pre-state window (state unknown yet) is not exercised, though the predicate treats it specially
- Assertions on the guarded control sit right after an in-flight request, so a request-in-progress flag alone would satisfy them

**Neutralize probe (stop-rule):** for each changed guard, ask: would every test still pass if the predicate were forced to `true`, and again to `false`? A yes for either side → `missing_coverage` or `mutation_gap` naming the side. Assess stays read-only, so answer by reading; a real scratch mutation (force the predicate, run only the scoped tests, restore with `git checkout -- <file>`) belongs to the parent session when the run allows source writes. Do not emit scope `pass` or review-lane ADEQUATE for a guard with a surviving side. Skip static guards; note `probe skipped: <reason>` when a run is unavailable.
