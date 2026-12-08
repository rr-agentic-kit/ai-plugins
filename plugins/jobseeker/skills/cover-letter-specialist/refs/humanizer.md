# Humanizer (cover-letter usage)

**SoT:** Prose workflows, CLI, progressive load, and claim-check rules live in the **humanizer** plugin — `plugins/humanizer/skills/humanizer/SKILL.md` (marketplace: `skills/humanizer/SKILL.md`). Execute **generate** and **rewrite** only through that skill and its `refs/`; nothing here replaces those steps.

This skill owns **evidence, channel, length, structure brief, and fact-check**. Humanizer owns **readable prose** under meaning lock.

| Cover-letter step | Humanizer route |
|-------------------|-----------------|
| `cl-gen-draft` | **Generate** (no source letter yet) |
| `cl-gen-voice`, `cl-imp-apply` | **Rewrite** (letter text exists) |

If humanizer is not installed → stop (`refs/gates.md` **G-humanizer**); do not ship agent-only prose as the letter.

## What to put in the brief (`cl-gen-brief`)

Humanizer already defines brief + meaning lock (`refs/generate.md`). For cover letters, **add** to the brief (facts still only from resume / `extra_facts` / gap answers / company notes):

1. **Document type** — cover letter or short note; channel FULL \| SHORT.
2. **Length band** — copy from `refs/questioning.md` Delivery channels (SoT) for the chosen FULL \| SHORT channel.
3. **Shape** — four integrated prose blocks per `refs/reference/structure.md` (no headings/bullets in the letter).
4. **Proof map** — which JD requirement each proof point supports (no new claims).
5. **Meaning lock lines** — company, role, metrics, systems, dates the letter must cite (not the whole resume).

Optional **`voice_sample`:** paste or summarize as register context in the brief; do not treat the sample as new facts.

## Tone and style (cover-letter defaults)

Override humanizer **generate** defaults only where the letter context differs from generic docs:

| Knob | Cover-letter default | Notes |
|------|----------------------|--------|
| `--voice` | `active` on generate; `keep` on rewrite | Same as humanizer; HM should read confident SVO, not passive puffery. |
| `--tone` | **`warm`** unless user flags or `voice_sample` imply otherwise | Professional-warm for hiring-manager prose — not README-`plain`, not salesy. |

**Style constraints** (pass in the brief or as explicit constraints):

- **Specific over generic** — product, team, or posting detail beats interchangeable praise.
- **Complement the resume** — no pasted bullet blocks; one CV-invisible truthful angle when possible.
- **Openers** — role + company early; avoid “I am writing to apply” and similar template cadence.
- **Close** — short CTA for a technical conversation, not pleading.
- **De-AI** — humanizer `scan` / lexicon handles tells; this skill’s static list is `refs/reference/banned-phrases.md`.

When register is unclear, use humanizer **`suggest-register`** and `refs/register.md` — do not invent a parallel register guide here.

## Boundaries

- **No new facts in humanizer** — reshaping only. Claims need evidence in `refs/evidence.md`; unsupported rows block deliver.
- **Structure/length/channel change** with new proof → re-run evidence mapping and brief, then humanizer again.
- **After humanizer deliver** — still run this skill’s fact-check table and static script before evaluate PASS or user send.