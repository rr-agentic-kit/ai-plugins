---
name: cover-letter-expert
description: Draft, evaluate, and improve one cover letter or short note for senior SWE/AI/ML roles from resume + JD. Use when writing, critiquing, or fixing a letter. Not for master cover components, resume tailoring, or full-application packets (use resume-expert).
allowed-tools: Read, Write, Edit, Grep, Glob, Bash(python3 scripts/evaluate_static.py*), Bash(python3 scripts/render_cover_eval.py*), AskQuestion, TodoWrite
---

# Cover letter expert

## Purpose

Shape **one letter** from resume + role inputs: channel decision (full / short / skip), evidence-only drafting, static + judgment evaluation, and bounded improve loops. Parallel to `resume-expert` — does not replace master-cover, tailor-cover, or coach Gate 6.

## When to use

- Drafting a **cover letter or short note** for a specific posting
- **Evaluating** or roasting a letter against JD + resume
- **Improving** an existing letter (de-AI, length, specificity, structure)
- `--setup`: set base directory, name, languages, and default channel in the shared settings file

## When not to use

- Master cover **components** library → `resume-expert` `workflows/master-cover.md`
- **Full application** or resume tailoring / T10 / T14 → `resume-expert`
- Fabricating skills or metrics to match JD

## Integrity contract

Hard stops and integrity gates: **`refs/gates.md`** (G-facts, G-gaps, G-fabrication, G-channel). Do not restate gate tables here.

## Shared refs

> `refs/shared/…` is the **plugin-root** pack shared by all skills here; every other `refs/…` path is this skill's own.

| Ref | Use |
|-----|-----|
| `refs/disambiguation.md` | Action + input-source routing at intake |
| `refs/questioning.md` | Delivery channels; length bands SoT; required fields |
| `refs/evidence.md` | Mapping, draft invariants, improve rewrites |
| `refs/gates.md` | Integrity, static/judgment exit contract |
| `refs/actions/*.md` | Step procedures per action |
| `refs/rubrics/cover-letter.rubric.md` | Judgment 0–2 scores + floors (SoT) |
| `refs/reference/structure.md` | 4-block letter shape |
| `refs/reference/banned-phrases.md` | Static audit phrase list |
| `refs/humanizer.md` | **Required** prose gate — humanizer generate/rewrite |
| `refs/shared/settings-schema.md` | Shared settings fields, base-dir layout, slug rule |
| `refs/shared/settings-write.md` | Every settings write |
| `refs/shared/setup.md` | `--setup` steps (scope: `global`, `cover_letter`) |
| `refs/templates/reports/cover-eval.schema.json` | Lean evaluate/improve report contract |

Per-subtask load sets: **Progressive disclosure** below.

**Dependency:** Install plugin **humanizer** (marketplace). Letter-specific tone/brief: `refs/humanizer.md`; workflows: humanizer `SKILL.md`.

## Action routing

| Action | Ref | Outcome |
|--------|-----|---------|
| **generate** | `refs/actions/generate.md` | Draft or skip recommendation |
| **evaluate** | `refs/actions/evaluate.md` | Report only |
| **improve** | `refs/actions/improve.md` | Rewrite ≤2 cycles |

Detect via `refs/disambiguation.md`. Default to **generate** when user applies to a role with resume + JD and no letter yet.

## Procedure

Compress steps when the user message already satisfies them.

- **Delivery channels:** prefer AskQuestion for FULL / SHORT / SKIP; text-mode uses the same three options per `refs/questioning.md` (no stall).
- **Task agents:** N/A — TodoWrite + action refs only.
- **Ref fallback:** no Progressive disclosure row for a subtask → stop and name the gap; do not invent procedure.
- **Stops:** see **Stop rules** below — they bind every step.

```
1. Intake [`cl-route`]        — disambiguation + questioning; seed action intent per refs/disambiguation.md. Done: action + inputs resolved.
2. Act [`cl-act`]             — TodoWrite ids from matching refs/actions/<action>.md. Done: action steps complete.
3. Gate [`cl-gate`]           — evaluate/improve: static + judgment per gates.md. generate: fact-check + integrity. Done: gates PASS (or user accepts draft-only / STATIC SKIPPED) and verdict stated.
4. Deliver [`cl-deliver`]     — chat and/or confirm-before-write. Done: user has artifact or explicit skip.
```

**`--setup`:** Run `refs/shared/setup.md` with scope `global` + `cover_letter`, then stop.

**`--auto` on improve:** Skip `cl-imp-approve` per `refs/actions/improve.md`.

## Length and channels

Length bands, channel shapes, and coach Gate 6 divergence: **`refs/questioning.md` Delivery channels** (single SoT). Do not restate numbers elsewhere.

## Static audit

Prefer script output for mechanical checks before claiming evaluate PASS or improve done. Invoke lines, exit codes, `--jd` semantics, and the lean-report/render contract: **`refs/gates.md`** (Static gate, Report contract). Do not invent the report scaffold.

## Progressive disclosure

| Subtask | Load |
|---------|------|
| Intake | `refs/disambiguation.md`, `refs/questioning.md` |
| Generate | `refs/actions/generate.md`, `refs/humanizer.md`, `refs/evidence.md`, `refs/reference/structure.md`, `refs/gates.md`, `refs/rubrics/cover-letter.rubric.md` |
| Evaluate | `refs/actions/evaluate.md`, `refs/rubrics/cover-letter.rubric.md`, `refs/gates.md`, `refs/templates/reports/cover-eval.schema.json` |
| Improve | `refs/actions/improve.md`, `refs/actions/evaluate.md`, `refs/humanizer.md`, `refs/evidence.md`, `refs/gates.md`, `refs/rubrics/cover-letter.rubric.md`, `refs/templates/reports/cover-eval.schema.json` |
| Setup | `refs/shared/setup.md`, `refs/shared/settings-schema.md`, `refs/shared/settings-write.md` |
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
- Hand off to **resume-expert** for full-application packaging
- Offer **improve** when evaluate FAILs
