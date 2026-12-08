# cover-letter-specialist

Generate, evaluate, and improve **tailored cover letters** for senior+ SWE / AI / ML roles from resume + job materials — with channel routing (full / short / skip), evidence-only drafting, and static + judgment quality loops.

## Why

Cover letters still matter when a human reads the packet, but most agent drafts are generic, too long, or invented. Resume coach owns master components and full-application orchestration; this skill is a **parallel specialist** for shaping one letter from resume + role inputs with checkable claims and repeatable critique.

**Done when:** The user has a channel-appropriate draft, an evaluation report, or an improved letter that passes static checks and meets judgment floors — or an explicit skip / draft-only outcome with reasons.

## What

- **Inputs:** Resume + JD or role description via **path, paste, or URL** (fetch linked postings when needed). Optional `~/career/` archives, `voice_sample`, `extra_facts`, and company notes accelerate drafting when present.
- **Length SoT (this skill):** **150–300 words** for full letters; short notes use the short band in `refs/questioning.md`. Coach Gate 6 remains 250–350 until a later unification.
- **Channels:** FULL letter, SHORT note (2–3 sentences), or SKIP when the posting channel does not warrant a letter.
- **Actions:** `generate`, `evaluate`, `improve` — see `SKILL.md` and `refs/actions/*.md` for procedure.

## Actions

| Action | Outcome | Pick when |
|--------|---------|-----------|
| **generate** | Draft letter, short note, or skip recommendation | New application; no letter yet or starting from resume + JD only |
| **evaluate** | Static PASS/FAIL + 0–2 judgment scores + probes | Critique an existing letter before send |
| **improve** | Evaluate → ranked rewrites → rewrite → re-evaluate | Letter exists; user wants targeted fixes under integrity contract |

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

## Philosophy

- **Evidence-only claims** — no invented employers, metrics, or skills.
- **Channel-first** — FULL / SHORT / SKIP before drafting prose.
- **Humanizer for prose** — facts and structure here; readable prose via humanizer plugin.
- **Script before PASS** — mechanical checks from `evaluate_static.py`, not agent guesswork.
- **Coach boundary** — one letter specialist; full application stays on `recipe-resume-coach`.

## UX

### Invoke

Auto-invoke on cover-letter verbs (generate, evaluate, improve, critique, short note) — same ambient pattern as `recipe-resume-coach`.

### Intake

Route mode via `refs/disambiguation.md`; required fields per `refs/questioning.md`.

### Clarify

AskQuestion preferred for channel fork and gap questions; text-mode lists the same options as `refs/questioning.md` (no stall).

### Output

Evaluate: Verdict / Static / Judgment / weakest sentence / probes per `refs/gates.md`. Generate/improve: channel decision first, then artifact or skip rationale.

### Close

After deliver: offer evaluate if only generate ran; hand off full-application packaging to coach when needed.

### Optional write

`confirm-before-write` when saving under `~/career/applications/...`; otherwise return letter in chat.

## Dependencies

| Plugin | Role |
|--------|------|
| **humanizer** | Required for generate/improve prose (`skills/humanizer/SKILL.md`) |

## Constraints

Integrity, audience, and static invoke: **`SKILL.md`** and **`refs/gates.md`** (not duplicated here).

## Notes

Static script and `--jd` semantics: `SKILL.md` § Static audit; `scripts/README.md` for exit codes.