# Action: evaluate

Diagnosis only — static checks + judgment rubric. No edits unless user later requests improve.

## Ref index

| Ref | When |
|-----|------|
| `refs/disambiguation.md` | `cl-eval-intake` |
| `refs/questioning.md` | `cl-eval-intake` |
| `refs/gates.md` | `cl-eval-static`, `cl-eval-report` |
| `refs/rubrics/cover-letter.rubric.md` | `cl-eval-judgment` |
| `refs/evidence.md` | `cl-eval-judgment` (fact spot-check) |
| `refs/templates/reports/cover-eval.schema.json` | `cl-eval-report` (lean emit) |

## TodoWrite step ids

```
cl-eval-intake
cl-eval-static
cl-eval-judgment
cl-eval-report
```

## Steps

### `cl-eval-intake`

- **Outcome:** Letter text + optional JD/resume loaded.
- **Done when:** Letter body available; company/role known if token checks desired.

### `cl-eval-static`

- **Outcome:** JSON checks from `scripts/evaluate_static.py`.
- **Done when:** Script run with `--lean` per `refs/gates.md` Static gate (or STATIC SKIPPED with reason); paste its lean `static` object into the report payload — do not hand-derive it or retype check tables.

### `cl-eval-judgment`

- **Outcome:** Each rubric dimension scored 0–2 with one-line evidence.
- **Done when:** All seven dimensions scored as objects `{id, score, evidence}`; weakest sentence + interview probe(s) noted for the lean payload.

### `cl-eval-report`

- **Outcome:** Markdown report rendered from lean JSON — **do not invent** Verdict/Static/Judgment scaffold prose.
- **Done when:** Lean payload matches `refs/templates/reports/cover-eval.schema.json` (script `--lean` static object + judgment array); render succeeds per `refs/gates.md` Report contract; Verdict stated; offer improve if FAIL.
