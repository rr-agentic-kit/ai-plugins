---
name: cover-letter-specialist
description: Draft, evaluate, and improve cover letters for senior SWE/AI/ML roles from resume + JD. Use when writing, critiquing, or fixing a letter or short note.
allowed-tools: Read, Write, Edit, Grep, Glob, Bash(python3 scripts/evaluate_static.py*), Bash(python3 scripts/render_cover_eval.py*), AskQuestion, TodoWrite
---

# Cover letter specialist

## Purpose

Shape **one letter** from resume + role inputs: channel decision (full / short / skip), evidence-only drafting, static + judgment evaluation, and bounded improve loops. Parallel to `recipe-resume-coach` — does not replace master-cover, tailor-cover, or coach Gate 6.

## When to use

- Drafting a **cover letter or short note** for a specific posting
- **Evaluating** or roasting a letter against JD + resume
- **Improving** an existing letter (de-AI, length, specificity, structure)

## When not to use

- Master cover **components** library → `recipe-resume-coach` `workflows/master-cover.md`
- **Full application** or resume tailoring / T10 / T14 → `recipe-resume-coach`
- Fabricating skills or metrics to match JD

## Integrity contract

Hard stops and integrity gates: **`refs/gates.md`** (G-facts, G-gaps, G-fabrication, G-channel). Do not restate gate tables here.

## Shared refs

| Ref | Use |
|-----|-----|
| `refs/disambiguation.md` | Action + input-source routing at intake |
| `refs/questioning.md` | Delivery channels; length bands SoT; required fields |
| `refs/evidence.md` | Mapping, draft invariants, improve rewrites |
| `refs/gates.md` | Integrity, static/judgment exit contract |
| `refs/actions/*.md` | Step procedures per action |
| `refs/rubrics/cover-letter.rubric.md` | Judgment 0–2 scores |
| `refs/reference/structure.md` | 4-block letter shape |
| `refs/reference/banned-phrases.md` | Static audit phrase list |
| `refs/humanizer.md` | **Required** prose gate — humanizer generate/rewrite |
| `refs/templates/reports/cover-eval.schema.json` | Lean evaluate/improve report contract |

**Dependency:** Install plugin **humanizer** (marketplace). Letter-specific tone/brief: `refs/humanizer.md`; workflows: humanizer `SKILL.md`.

## Action routing

| Action | Ref | Outcome |
|--------|-----|---------|
| **generate** | `refs/actions/generate.md` | Draft or skip recommendation |
| **evaluate** | `refs/actions/evaluate.md` | Report only |
| **improve** | `refs/actions/improve.md` | Rewrite ≤2 cycles |

Detect via `refs/disambiguation.md`. Default to **generate** when user applies to a role with resume + JD and no letter yet.

## Procedure

Compress steps when the user message already satisfies them. **Delivery channels:** Prefer AskQuestion for FULL / SHORT / SKIP; text-mode use the same three options as `refs/questioning.md` (no stall). **Task agents:** N/A — TodoWrite + action refs only. **Ref fallback:** If Shared refs / Progressive disclosure has no row for a subtask, stop and name the gap — do not invent procedure.

```
1. Intake [`cl-route`]        — disambiguation + questioning; seed action intent per refs/disambiguation.md. Done: action + inputs resolved.
2. Act [`cl-act`]             — TodoWrite ids from matching refs/actions/<action>.md. Done: action steps complete.
3. Gate [`cl-gate`]           — evaluate/improve: static + judgment per gates.md. generate: fact-check + integrity.
4. Deliver [`cl-deliver`]     — chat and/or confirm-before-write. Done: user has artifact or explicit skip.
```

**`--auto` on improve:** Skip `cl-imp-approve` per `refs/actions/improve.md`.

## Length and channels

Length bands, channel shapes, and coach Gate 6 divergence: **`refs/questioning.md` Delivery channels** (single SoT). Do not restate numbers elsewhere.

## Static audit

From this skill directory:

```bash
python3 scripts/evaluate_static.py --letter <path> [--jd <path>] [--company NAME] [--role TITLE] [--channel full|short]
python3 scripts/render_cover_eval.py --in <lean.json> --out <report.md>
```

`--jd` — optional path recorded only; script does **not** parse JD keywords for mechanical checks today.

Prefer script output for mechanical checks before claiming evaluate PASS or improve done. Evaluate/improve reports: emit lean JSON per `refs/templates/reports/cover-eval.schema.json`, then render — do not invent the report scaffold. Render exit **2** → fix lean JSON and re-run.

## Progressive disclosure

| Subtask | Load |
|---------|------|
| Intake | `refs/disambiguation.md`, `refs/questioning.md` |
| Generate | `refs/actions/generate.md`, `refs/humanizer.md`, `refs/evidence.md`, `refs/reference/structure.md`, `refs/gates.md`, `refs/rubrics/cover-letter.rubric.md` |
| Evaluate | `refs/actions/evaluate.md`, `refs/rubrics/cover-letter.rubric.md`, `refs/gates.md`, `refs/templates/reports/cover-eval.schema.json` |
| Improve | `refs/actions/improve.md`, `refs/actions/evaluate.md`, `refs/humanizer.md`, `refs/evidence.md`, `refs/gates.md`, `refs/rubrics/cover-letter.rubric.md`, `refs/templates/reports/cover-eval.schema.json` |
| Pre-write file | `refs/gates.md`, `refs/questioning.md` (paths) |

## Stop rules

- **SKIP channel** → no draft; state rationale
- **STATIC FAIL** → fix or run improve; do not claim PASS
- **Judgment dimension 0** → revise or draft-only
- **Fabrication request** → refuse
- **Humanizer missing** on generate/improve → stop; install humanizer (see `refs/humanizer.md`)
- **Resume-coach workflow** explicitly requested → hand off with boundary note

## Close — Next up

After deliver:

- Run **evaluate** before send if only generate ran
- Hand off to **recipe-resume-coach** for full-application packaging
- Offer **improve** when evaluate FAILs
