# Action: evaluate

Diagnosis only — static checks + judgment rubric. No edits unless user later requests improve.

## Ref index

| Ref | When |
|-----|------|
| `disambiguation.md` | `cl-eval-intake` |
| `questioning.md` | `cl-eval-intake` |
| `gates.md` | `cl-eval-static`, `cl-eval-report` |
| `rubrics/cover-letter.rubric.md` | `cl-eval-judgment` |
| `evidence.md` | `cl-eval-judgment` (fact spot-check) |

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
- **Done when:** Script run (or STATIC SKIPPED with reason); checks pasted or summarized by id.

**Invoke (from skill root):**

```bash
python3 scripts/evaluate_static.py --letter <path-or-> [--jd <path>] [--company NAME] [--role TITLE] [--channel full|short]
```

### `cl-eval-judgment`

- **Outcome:** Each rubric dimension scored 0–2 with one-line evidence.
- **Done when:** All seven dimensions scored; weakest sentence + interview probe + AI tells noted.

### `cl-eval-report`

- **Outcome:** Report per `gates.md` template.
- **Done when:** Verdict stated (PASS only if static PASS and judgment floors met); offer improve if FAIL.