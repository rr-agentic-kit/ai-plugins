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
- **Done when:** Script run (or STATIC SKIPPED with reason); keep the JSON envelope for lean report (do not retype check tables by hand).

**Invoke (from skill root):**

```bash
python3 scripts/evaluate_static.py --letter <path-or-> [--jd <path>] [--company NAME] [--role TITLE] [--channel full|short]
```

`--jd` path is optional and recorded only; static checks do not parse JD content yet.

### `cl-eval-judgment`

- **Outcome:** Each rubric dimension scored 0–2 with one-line evidence.
- **Done when:** All seven dimensions scored as objects `{id, score, evidence}`; weakest sentence + interview probe(s) noted for the lean payload.

### `cl-eval-report`

- **Outcome:** Markdown report rendered from lean JSON — **do not invent** Verdict/Static/Judgment scaffold prose.
- **Done when:** Lean payload matches `refs/templates/reports/cover-eval.schema.json` (static summary from script JSON + judgment array); render succeeds; Verdict stated (PASS only if static PASS and judgment floors met); offer improve if FAIL.

**Render (from skill root):**

```bash
python3 scripts/render_cover_eval.py --in <lean.json> --out <report.md>
```

Exit **2** → fix lean JSON from stderr `path: message` lines and re-run. Do **not** Write full report markdown by hand.
