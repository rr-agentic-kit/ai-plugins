# identify-missing

Function-style executor for `--identify-missing`. No routing logic.

## Input

`PhaseInput` with `phase: "identify-missing"`.

Required:
- `payload.scope`
- `prior_outputs.assess` when available (else run inline gap scan)

Load [shared-heuristics.md](../shared-heuristics.md) for risk heuristic and exhaustive enumeration rules.
Load [coverage-exclusions.md](../coverage-exclusions.md) for excluded routing.

## Execution

1. Cross-check assess `scope_manifest.production_files` — draft three buckets per shared-heuristics § identify-missing reconciliation.
2. Route assess `non_testable` signals → `excluded[]` (not `items[]`).
3. Emit an `items[]` entry for every `missing_test` and `missing_coverage` signal from assess.
4. Assign `risk` and `priority` (1 = highest).
5. Suggest `suggested_test_path` following repo conventions from init context or detected layout.
6. Populate `uncovered_production_paths` with any production path lacking adequate coverage and without matching `items[]` entry.
7. Persist draft assess (+ this phase) JSON and run `python3 skills/s-tester/scripts/reconcile_missing.py --assess <assess.json> [--missing <missing.json>]`. Set `enumeration_complete: true` only when helper reports `ok` / `enumeration_complete: true`; otherwise `false` and include helper `errors`.
8. Sort `items[]` by priority ascending, then production_path lexicographically — no truncation.

## Output

`PhaseOutput` with `data` per [contracts.md](../contracts.md) § identify-missing.

Required fields: `enumeration_complete`, `items`, `excluded`, `summary_counts`, `uncovered_production_paths`.

| `status` | When |
|----------|------|
| `ok` | All production paths in `items[]`, `excluded[]`, or adequately tested; reconciliation holds; `enumeration_complete: true` |
| `partial` | `uncovered_production_paths.length > 0` |
| `failed` | Cannot enumerate scope |

## Constraints

- Inventory only; no file writes.
- Do not merge into plan steps (plan agent owns that).
- Do not truncate item list; emit all gaps in scope.
