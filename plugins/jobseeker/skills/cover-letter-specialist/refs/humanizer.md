# Humanizer (prose gate)

**Cross-plugin dependency.** Final cover letter prose is written and reshaped through the **humanizer** plugin (`skills/humanizer/SKILL.md`), not freeform agent drafting. Install **humanizer** from the same ai-plugins marketplace when missing.

This skill owns **facts, evidence mapping, channel, length, and structure brief**. Humanizer owns **readable prose** under meaning lock.

## When to load humanizer

| Step | Humanizer path |
|------|----------------|
| `cl-gen-draft` | **Generate** — `refs/generate.md` |
| `cl-gen-voice`, `cl-imp-apply` | **Rewrite** — `refs/rewrite.md` |

**Always** `Read` humanizer `SKILL.md` before the first generate or rewrite in the session.

## Writing brief (`cl-gen-brief` → generate)

Build a brief humanizer's generate workflow consumes. Include:

1. **Document type:** cover letter or short note; channel FULL | SHORT.
2. **Length:** 150–300 words (full) or 40–100 words / 2–3 sentences (short).
3. **Structure:** four blocks from `reference/structure.md` (integrated prose, no headings/bullets).
4. **Meaning lock:** bullet list of immutable facts (company, role, metrics, systems, dates) — only from resume, `extra_facts`, gap answers, company notes.
5. **Proof mapping:** which requirement each proof point satisfies (no new facts).
6. **Tone:** non-dramatic; `--voice active`, `--tone plain` unless user set flags or `voice_sample` implies otherwise.
7. **Constraints:** complement resume; no hedging openers; include company + role names.

Pass `voice_sample` as register context in the brief when provided; do not paste the whole resume — only locked lines the letter must cite.

## Generate invoke (`cl-gen-draft`)

1. Complete `cl-gen-brief`.
2. `Read` humanizer `SKILL.md` + `refs/generate.md` + `refs/readability.md`.
3. Run humanizer **generate** steps: meaning lock → draft → optional `scan` (≤1 CLI call) → reshape → claim check.
4. CLI from humanizer skill directory:

```bash
python3 <humanizer-skill-dir>/scripts/cli.py scan
```

(stdin = draft text, or write temp file under application folder.)

5. Output is letter prose only — then continue to `cl-gen-critique`.

If humanizer is unavailable, **stop** and ask user to install the humanizer plugin; do not ship raw agent prose as the final draft.

## Rewrite invoke (`cl-gen-voice`, `cl-imp-apply`)

After HM critique edits or improve apply list:

1. `Read` humanizer `refs/rewrite.md` (and `refs/lexicon.md` when scan reports judgment hits).
2. Run **rewrite** workflow on the current letter text (meaning lock = preserve all factual claims).
3. Shell budget: `scan` + optional `apply-safe` per humanizer rules.
4. `--voice keep` on rewrite unless user requested register change.

Structural or length fixes that require new facts → back to evidence mapping, not humanizer alone.

## Claim-check handoff

Humanizer claim check and this skill's **fact-check table** (`evidence.md`) are both required before deliver. Reconcile: humanizer must not add claims; cover-letter specialist verifies each claim against resume.