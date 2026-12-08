# cover-letter-specialist

Generate, evaluate, and improve **tailored cover letters** for senior+ SWE / AI / ML roles from resume + job materials — with channel routing (full / short / skip), evidence-only drafting, and static + judgment quality loops.

## Why

Cover letters still matter when a human reads the packet, but most agent drafts are generic, too long, or invented. Resume coach owns master components and full-application orchestration; this skill is a **parallel specialist** for shaping one letter from resume + role inputs with checkable claims and repeatable critique.

**Done when:** The user has a channel-appropriate draft, an evaluation report, or an improved letter that passes static checks and meets judgment floors — or an explicit skip / draft-only outcome with reasons.

## What

- **Inputs:** Resume + JD or role description via **path, paste, or URL** (fetch linked postings when needed). Optional `~/career/` archives, `voice_sample`, `extra_facts`, and company notes accelerate drafting when present.
- **Length SoT (this skill):** **150–300 words** for full letters; short notes use the short band in `refs/questioning.md`. Coach Gate 6 remains 250–350 until a later unification.
- **Channels:** FULL letter, SHORT note (2–3 sentences), or SKIP when the posting channel does not warrant a letter.
- **Actions:** `generate`, `evaluate`, `improve` (see below).
- **Prose:** Letter text via **humanizer** plugin (`refs/humanizer.md`) — generate for first draft, rewrite after critique/improve.
- **Verification:** `scripts/evaluate_static.py` for mechanical checks; agent judgment per `refs/rubrics/cover-letter.rubric.md`.

## Actions

| Action | Outcome | Pick when |
|--------|---------|-----------|
| **generate** | Draft letter, short note, or skip recommendation | New application; no letter yet or starting from resume + JD only |
| **evaluate** | Static PASS/FAIL + 0–2 judgment scores + probes | Critique an existing letter before send |
| **improve** | Evaluate → ranked opportunities → rewrite → re-evaluate | Letter exists; user wants targeted fixes under integrity contract |

Procedure and step ids live in `SKILL.md` and `refs/actions/*.md`.

## When

### Use when

- Writing or refining a **cover letter or short note** for a specific role
- **Roasting** or scoring a draft against posting + resume evidence
- **Iterating** length, specificity, de-AI phrasing, or structure without running full resume-coach workflows

### Avoid when (use recipe-resume-coach instead)

- Building **master cover letter components** (`workflows/master-cover.md`)
- **Full application** orchestration (tailor resume + cover + coach gates)
- **Resume-only** tailoring, T10 mapping, or T14 roast
- Entry-level or non-tech audiences

### Collision note

Both skills may run in one application packet. This skill does **not** replace coach Gate 6 or delete coach cover workflows.

## UX

### Invoke

Auto-invoke on cover-letter verbs (generate, evaluate, improve, critique, short note) — same ambient pattern as `recipe-resume-coach`.

### Intake

Route mode via `refs/disambiguation.md`. Gather inputs via `refs/questioning.md` (AskQuestion preferred; text-mode equivalent options).

### Output

- **Generate:** Channel decision stated first; gap questions before draft; fact-check table before delivery.
- **Evaluate:** Verdict / Static findings / Judgment scores / Weakest sentence / Interview probes.
- **Improve:** Compliance + opportunity summary; user approves apply list unless `--auto`; max 2 rewrite cycles then draft-only stop.

### Optional write

`confirm-before-write` when saving under `~/career/applications/...`; otherwise return letter in chat.

## Dependencies

| Plugin | Role |
|--------|------|
| **humanizer** | Required for generate/improve prose (`skills/humanizer/SKILL.md`) |

## Constraints

### Integrity contract

1. **Facts only** from resume, `extra_facts`, company notes, and user answers — never invent employers, metrics, or skills.
2. **Gap discipline:** ≤5 gap questions before draft; do not draft until answered or user waives.
3. **Every paragraph** must contain ≥1 verifiable detail tied to evidence.
4. **Fabrication requests** → refuse; offer honest gap language or adjacent experience.

### Audience

Senior+ Software Engineer, AI Engineer, ML Engineer — plugin-wide defaults. No hardcoded persona or geography; optional voice sample for tone matching.

### Static script

From skill directory:

```bash
python3 scripts/evaluate_static.py --letter <path> [--jd <path>] [--company NAME] [--role TITLE] [--channel full|short]
```

Stdout JSON: `{ "checks": [...], "verdict": "PASS"|"FAIL" }`. Exit **0** PASS, **1** FAIL, **2** usage error.