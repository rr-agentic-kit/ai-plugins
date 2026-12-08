---
name: cover-letter-specialist
description: Generate, evaluate, and improve tailored cover letters for senior+ SWE/AI/ML roles from resume and job materials. Use when drafting a cover letter or short note, critiquing a letter before send, or iteratively fixing length, specificity, and evidence — with channel routing, humanizer prose gate, and integrity gates.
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

1. Facts only from resume, `extra_facts`, company notes, and user answers
2. ≤5 gap questions before draft; no draft until answered or waived
3. Every paragraph ≥1 verifiable detail
4. Refuse fabrication; use honest gap or adjacent experience language

## Shared refs

| Ref | Use |
|-----|-----|
| `refs/disambiguation.md` | Action + input-source routing at intake |
| `refs/questioning.md` | Delivery channels; required fields |
| `refs/evidence.md` | Mapping, draft invariants, improve opportunities |
| `refs/gates.md` | Integrity, static/judgment exit contract |
| `refs/actions/*.md` | Step procedures per action |
| `refs/rubrics/cover-letter.rubric.md` | Judgment 0–2 scores |
| `refs/reference/structure.md` | 4-block letter shape |
| `refs/reference/banned-phrases.md` | Static audit phrase list |
| `refs/humanizer.md` | **Required** prose gate — humanizer generate/rewrite |

**Dependency:** Install plugin **humanizer** (marketplace). Read `humanizer` `SKILL.md` before writing letter prose.

## Action routing

| Action | Ref | Outcome |
|--------|-----|---------|
| **generate** | `refs/actions/generate.md` | Draft or skip recommendation |
| **evaluate** | `refs/actions/evaluate.md` | Report only |
| **improve** | `refs/actions/improve.md` | Rewrite ≤2 cycles |

Detect via `refs/disambiguation.md`. Default to **generate** when user applies to a role with resume + JD and no letter yet.

## Orchestration loop

Compress steps when the user message already satisfies them.

```
1. Intake [`cl-route`]        — disambiguation + questioning. Done: action + inputs resolved.
2. Act [`cl-act`]             — TodoWrite ids from matching refs/actions/<action>.md. Done: action steps complete.
3. Gate [`cl-gate`]           — evaluate/improve: static + judgment per gates.md. generate: fact-check + integrity.
4. Deliver [`cl-deliver`]     — chat and/or confirm-before-write. Done: user has artifact or explicit skip.
```

**`--auto` on improve:** Skip `cl-imp-approve` per `refs/actions/improve.md`.

## Length and channels

- **Full letter:** 150–300 words (this skill's SoT)
- **Short note:** 2–3 sentences; static band 40–100 words
- **Skip:** No letter when channel does not warrant one

Coach tailored cover remains **250–350** until unified later.

## Static audit

From this skill directory:

```bash
python3 scripts/evaluate_static.py --letter <path> [--jd <path>] [--company NAME] [--role TITLE] [--channel full|short]
```

Prefer script output for mechanical checks before claiming evaluate PASS or improve done.

## Progressive disclosure

| Subtask | Load |
|---------|------|
| Intake | `disambiguation.md`, `questioning.md` |
| Generate | `actions/generate.md`, `humanizer.md`, `evidence.md`, `reference/structure.md` |
| Evaluate | `actions/evaluate.md`, `rubrics/cover-letter.rubric.md`, `gates.md` |
| Improve | `actions/improve.md`, `humanizer.md`, `evidence.md` |
| Pre-write file | `gates.md`, `questioning.md` (paths) |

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