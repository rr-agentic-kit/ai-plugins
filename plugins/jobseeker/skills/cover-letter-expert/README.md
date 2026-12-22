# cover-letter-expert

Generate, evaluate, and improve **tailored cover letters** for senior+ SWE / AI / ML roles from resume + job materials — with channel routing (full / short / skip), evidence-only drafting, and static + judgment quality loops.

## Why

Cover letters still matter when a human reads the packet, but most agent drafts are generic, too long, or invented. Resume coach owns master components and full-application orchestration; this skill is a **parallel specialist** for shaping one letter from resume + role inputs with checkable claims and repeatable critique.

**Done when:** The user has a channel-appropriate draft, an evaluation report, or an improved letter that passes static checks and meets judgment floors — or an explicit skip / draft-only outcome with reasons.

## What

- **Inputs:** Resume + JD or role description via **path, paste, or URL** (fetch linked postings when needed). Optional saved postings (`opportunities/`), tailored resumes (`opportunities/{opp}/resume.md`), `voice_sample`, `extra_facts`, and company notes accelerate drafting when present.
- **Length / channels:** full / short / skip bands live in the skill's Delivery channels ref (see Notes).
- **Channels:** FULL letter, SHORT note, or SKIP when the posting channel does not warrant a letter.
- **Actions:** `generate` (draft or skip), `evaluate` (static + 0–2 judgment report), `improve` (evaluate → rewrite, ≤2 cycles).

## When

### Use when

- Writing or refining a **cover letter or short note** for a specific role
- **Roasting** or scoring a draft against posting + resume evidence
- **Iterating** length, specificity, de-AI phrasing, or structure without running full resume-coach workflows

### Avoid when (use resume-expert instead)

- Building **master cover letter components** (`workflows/master-cover.md`)
- **Full application** orchestration (tailor resume + cover + coach gates)
- **Resume-only** tailoring, T10 mapping, or T14 roast
- Entry-level or non-tech audiences

### Collision note

Both skills may run in one application packet. This skill does **not** replace coach Gate 6 or delete coach cover workflows.

## Philosophy

- **Evidence-only claims** — no invented employers, metrics, or skills.
- **Channel-first** — FULL / SHORT / SKIP before drafting prose.
- **Humanizer for prose** — facts and structure here; readable prose via humanizer plugin.
- **Script before PASS** — mechanical checks from `evaluate_static.py`, not agent guesswork.
- **Coach boundary** — one letter specialist; full application stays on `resume-expert`.

## UX

### Invoke

Auto-invoke on cover-letter verbs (generate, evaluate, improve, critique, short note) — same ambient pattern as `resume-expert`.

### Intake

Action and required fields are resolved at intake from the user message.

### Clarify

AskQuestion preferred for channel fork and gap questions; text-mode lists the same options (no stall).

### Output

Evaluate: lean JSON rendered by script. Generate/improve: channel decision first, then artifact or skip rationale.

### Close

After deliver: offer evaluate if only generate ran; hand off full-application packaging to coach when needed.

### Optional write

`confirm-before-write` when saving to `opportunities/{opp}/cover-letter.md` under the shared `base_dir`; otherwise return letter in chat.

## Dependencies

| Plugin | Role |
|--------|------|
| **humanizer** | Required for generate/improve prose (`skills/humanizer/SKILL.md`) |

## Constraints

Integrity, audience, and static invoke: see Notes (not duplicated here).

## Notes

Path map: routing + subtask loads `SKILL.md`; length bands `refs/questioning.md` Delivery channels; integrity, static invoke, `--jd`, report contract `refs/gates.md`; exit codes `scripts/README.md`; procedures `refs/actions/*.md`.