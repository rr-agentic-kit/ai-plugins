# Test-lane assess (Load when `test` ∈ lanes)

**Audience:** **s-review** step 6 assess when `test` is in the selected lanes. Do not Load for code/security-only chunks.

## Required Loads (same parallel turn)

1. **`Read`** `skills/s-tester/refs/executors/assess.md` — **required**. Skimming `shared-heuristics` / report-template alone is insufficient.
2. **`Read`** co-named peers the assess agent indexes: `skills/s-tester/refs/shared-heuristics.md` (including **Production fidelity and predicate isolation** and **Guard-predicate coverage**) and `skills/s-tester/refs/severity-triage.md`. When brief acceptance signals include extract/install/package, also Read the in-scope CI artifact builder + extract/install tests under review in that same turn.
3. **MUST `Task`** to the assess agent per `skills/s-tester/refs/agent-index.md` before writing `test-assess*.md`. Do not invent ADEQUATE / `pass` without that Task.

## Hard stop

Do not emit ADEQUATE / `pass` for extract / refuse / install / replace gates covered only by soft fixtures (Hard MISSING anti-trigger in s-tester severity-triage).
