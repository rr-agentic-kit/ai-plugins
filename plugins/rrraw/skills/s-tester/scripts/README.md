# s-tester scripts

Deterministic helpers — run via shell; do not load source as docs.

| Script | Role |
|--------|------|
| `resolve_input.py` | Flags/NL → `NormalizedPayload` JSON |
| `expand_scope.py` | Scope → sorted `production_files` / `test_files` |
| `coverage_verify.py` | Excluded paths absent from lcov/html → `coverage_verify` JSON |
| `reconcile_missing.py` | Three-bucket equation over assess (+ optional identify-missing) |
| `discover_stack.py` | Stack + conventions evidence for `--init` |
| `render_tester_report.py` | Lean findings JSON → md report |

## `resolve_input.py`

```bash
python3 skills/s-tester/scripts/resolve_input.py -- --assess --scope diff
python3 skills/s-tester/scripts/resolve_input.py --nl 'complete missing tests'
```

| Exit | Meaning |
|------|---------|
| 0 | NormalizedPayload JSON on stdout |
| 2 | PhaseError JSON (`AMBIGUOUS_ACTION`, …) — stop; do not invoke agents |

## `expand_scope.py`

```bash
python3 skills/s-tester/scripts/expand_scope.py --root . --scope diff
python3 skills/s-tester/scripts/expand_scope.py --root . --scope paths --paths a.py,b.py
```

**Stdout:** `{ production_files, test_files, all_files }` lexicographically sorted.

| Exit | Meaning |
|------|---------|
| 0 | JSON on stdout |
| 1 | I/O / git / arg error |

## `coverage_verify.py`

```bash
python3 skills/s-tester/scripts/coverage_verify.py --excluded a.py,b.py --lcov coverage/lcov.info
```

| Exit | Meaning |
|------|---------|
| 0 | `coverage_verify` JSON (`passed` may be false) |
| 1 | I/O / arg error |

## `reconcile_missing.py`

```bash
python3 skills/s-tester/scripts/reconcile_missing.py --assess assess.json [--missing missing.json]
```

| Exit | Meaning |
|------|---------|
| 0 | Reconciliation JSON (`ok` / `enumeration_complete`) |
| 1 | I/O / parse error |

## `discover_stack.py`

```bash
python3 skills/s-tester/scripts/discover_stack.py --root .
```

Agent still owns `open_questions`, philosophy, and `claude_md_patch`.

## `render_tester_report.py`

Lean envelope → markdown (schema: `refs/templates/reports/tester-report.schema.json`).

```bash
python3 skills/s-tester/scripts/render_tester_report.py --in findings.json --out report.md
```

Agents **Read** the schema only; do **not** Read `*.md.j2` or paste findings-table scaffolding.

| Exit | Meaning |
|------|---------|
| 0 | `wrote <path>` on stdout |
| 2 | Schema/JSON/I/O — fix lean JSON and re-run; do not Write full markdown |
