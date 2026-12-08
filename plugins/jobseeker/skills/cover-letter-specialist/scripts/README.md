# cover-letter-specialist scripts

## evaluate_static.py

Mechanical cover letter checks: word count band, banned phrases, prose structure, optional company/role tokens. `--jd` records a path only; JD text is not parsed for keyword checks yet.

### Invoke

From skill root `plugins/jobseeker/skills/cover-letter-specialist/`:

```bash
python3 scripts/evaluate_static.py --letter path/to/letter.txt --company Acme --role "Staff Engineer" --channel full
python3 scripts/evaluate_static.py --letter - --channel short < letter.txt
```

### stdout

JSON object:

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