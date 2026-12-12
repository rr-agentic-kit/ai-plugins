# Gates

Integrity + exit contract for **generate** writes and **improve** apply paths.

## Humanizer gate

| Gate | FAIL when | Action |
|------|-----------|--------|
| **G-humanizer** | generate/improve prose step without humanizer workflow | Install humanizer plugin; `Read` `humanizer.md`; do not deliver raw agent draft |

## Integrity gates (hard stops)

| Gate | FAIL when | Action |
|------|-----------|--------|
| **G-facts** | Unsupported claim in draft or fact-check table | Remove or ask user |
| **G-gaps** | Known `none` requirements silently ignored | Ask, waive, or honest sentence |
| **G-fabrication** | User asks to invent experience | Refuse; adjacent/honest language only |
| **G-channel** | Output shape mismatches chosen FULL / SHORT / SKIP | Reroute or redesign |

## Static gate (script)

Before claiming **evaluate PASS** or finishing **improve** cycle:

From the skill root:

```bash
python3 scripts/evaluate_static.py --letter <path-or-> [--jd <path>] [--company NAME] [--role TITLE] [--channel full|short] [--lean]
```

`--jd` optional; path recorded only — no JD keyword parsing in static checks today. `--lean` prints the lean `static` object (`verdict`, `failing_ids`, `summary`) ready to paste into the report payload; omit it for the full checks table.

| Outcome | Meaning |
|---------|---------|
| Exit **0** + verdict PASS | Mechanical checks satisfied |
| Exit **1** + verdict FAIL | Fix listed check ids |
| Exit **2** | Usage error — fix invocation |
| Script missing | Report **STATIC SKIPPED** — do not claim full PASS without user acceptance |

## Judgment gate (agent)

Score each rubric dimension **0–2** per `rubrics/cover-letter.rubric.md`.

**Improve stop:** Static PASS **and** judgment **PASS** per `rubrics/cover-letter.rubric.md` Floors (SoT), or user accepts draft-only.

**Improve cap:** After **2** apply cycles without meeting gates → deliver draft-only + manual review note.

## Pre-write (generate file save)

1. Integrity gates PASS
2. Fact-check table clean
3. User `confirm-before-write` with path

## Coach boundary

This skill does **not** run resume-coach **Gate 1–5** or **Gate 6 (250–350)**. When user needs coach-equivalent ship checklist for a full application packet, point to `resume-expert` after this skill's draft.

## Report contract (evaluate / improve)

Do **not** invent Verdict/Static/Judgment markdown. Emit lean JSON per `refs/templates/reports/cover-eval.schema.json`, then render:

```bash
python3 scripts/render_cover_eval.py --in <lean.json> --out <report.md>
```

| Lean field | Required content |
|------------|------------------|
| `verdict` | `PASS` \| `FAIL` \| `DRAFT-ONLY` (PASS only if static PASS + judgment floors) |
| `static` | Script verdict + summary + failing ids, or SKIPPED reason |
| `judgment` | All seven dimension `{id, score, evidence}` rows |
| `weakest_sentence` | One sentence HM would challenge first |
| `interview_probes` | ≥1 interviewer question from the letter |

Render exit **2** → fix lean JSON; do not hand-write the report body.
