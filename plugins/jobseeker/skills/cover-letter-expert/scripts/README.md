# cover-letter-expert scripts

## evaluate_static.py

Mechanical cover letter checks: word count band, banned phrases, prose structure, optional company/role tokens. `--jd` semantics: `refs/gates.md` Static gate.

### Invoke

From skill root `plugins/jobseeker/skills/cover-letter-expert/`:

```bash
python3 scripts/evaluate_static.py --letter path/to/letter.txt --company Acme --role "Staff Engineer" --channel full
python3 scripts/evaluate_static.py --letter - --channel short < letter.txt
```

### stdout

`--lean` instead prints only `{"verdict": "PASS|FAIL", "failing_ids": [...], "summary": "..."}` (the lean report `static` object). Default JSON object:

```json
{
  "checks": [
    {"id": "static.word_count", "severity": "major", "status": "PASS", "detail": "..."}
  ],
  "verdict": "PASS"
}
```

### Exit codes

| Code | Meaning |
|------|---------|
| 0 | `verdict` is PASS |
| 1 | `verdict` is FAIL |
| 2 | Usage / missing input file |

Minor-severity FAILs (paragraph count, markdown structure) still fail verdict when present.

## render_cover_eval.py

Formats evaluate/improve reports from lean JSON (`refs/templates/reports/cover-eval.schema.json`). Report contract: `refs/gates.md`.

### Invoke

```bash
python3 scripts/render_cover_eval.py --in lean.json --out report.md
python3 scripts/render_cover_eval.py --in - --out report.md < lean.json
```

### Exit codes

| Code | Meaning |
|------|---------|
| 0 | `wrote <path>` on stdout |
| 2 | Validation / I/O / JSON error — stderr `path: message`; fix lean JSON and re-run |
