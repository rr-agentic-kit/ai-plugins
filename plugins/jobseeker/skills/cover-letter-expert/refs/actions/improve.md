# Action: improve

Evaluate → ranked rewrites → user-approved apply → re-evaluate (max 2 cycles). Labels **`letter-fix`** / **`letter-redesign`** are letter-local (not context-eng improve absorb).

## Ref index

| Ref | When |
|-----|------|
| `refs/disambiguation.md` | `cl-imp-intake` |
| `refs/questioning.md` | `cl-imp-intake` |
| `refs/actions/evaluate.md` | `cl-imp-eval` (procedure) |
| `refs/evidence.md` | `cl-imp-rewrites`, `cl-imp-apply` |
| `refs/humanizer.md` | `cl-imp-apply` |
| `refs/gates.md` | `cl-imp-eval`, `cl-imp-apply`, `cl-imp-reeval` |
| `refs/rubrics/cover-letter.rubric.md` | via evaluate steps |
| `refs/templates/reports/cover-eval.schema.json` | via evaluate report lean emit |

## TodoWrite step ids

```
cl-imp-intake
cl-imp-eval
cl-imp-rewrites
cl-imp-approve
cl-imp-apply
cl-imp-reeval
```

## Steps

### `cl-imp-intake`

- **Outcome:** Letter + JD + resume paths same as evaluate; `--auto` flag noted if present.
- **Done when:** Inputs resolved.

### `cl-imp-eval`

- **Outcome:** Full evaluate report (static + judgment).
- **Done when:** `cl-eval-report` complete.

### `cl-imp-rewrites`

- **Outcome:** Ranked rewrite list from `evidence.md` improve lens; each row tagged **`letter-fix`** or **`letter-redesign`**.
- **Done when:** At least one rewrite for FAIL items, or explicit "no safe rewrite" with draft-only path.

### `cl-imp-approve`

- **Outcome:** User confirms rewrite list.
- **Done when:** User approves rows, trims list, or `--auto` skips this step.

### `cl-imp-apply`

- **Outcome:** Apply approved rewrites, then **humanizer rewrite** per `humanizer.md` (no new facts).
- **Done when:** humanizer rewrite deliver complete; updated prose in memory or temp file for static re-run.

### `cl-imp-reeval`

- **Outcome:** Re-run evaluate on new letter.
- **Done when:** Static PASS and judgment floors met, **or** cycle count = 2 → draft-only + manual review, **or** user stops.

## Apply policy

1. Fix static FAIL ids first
2. Judgment **0** dimensions before **1**s
3. **`letter-redesign`** only when channel/length/structure must change
4. Never add facts not in resume / `extra_facts` / prior user answers