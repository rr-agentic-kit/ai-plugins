# Action: generate

Draft a FULL letter, SHORT note, or SKIP recommendation from resume + role materials.

**Compress:** When the user message already supplies resume + JD + channel, merge `cl-gen-extract` + `cl-gen-match` and skip redundant AskQuestion turns (see `SKILL.md` Procedure).

## Ref index

| Ref | When |
|-----|------|
| `refs/disambiguation.md` | `cl-gen-intake` |
| `refs/questioning.md` | `cl-gen-intake`, `cl-gen-channel` |
| `refs/evidence.md` | `cl-gen-extract` through `cl-gen-factcheck` |
| `refs/reference/structure.md` | `cl-gen-brief` |
| `refs/humanizer.md` | `cl-gen-brief`, `cl-gen-draft`, `cl-gen-voice` |
| `refs/rubrics/cover-letter.rubric.md` | `cl-gen-critique` |
| `refs/gates.md` | `cl-gen-factcheck`, `cl-gen-write` |

**Prose:** `refs/humanizer.md` → humanizer plugin `SKILL.md` (generate / rewrite workflows).

## TodoWrite step ids

```
cl-gen-intake
cl-gen-channel
cl-gen-extract
cl-gen-match
cl-gen-brief
cl-gen-draft
cl-gen-critique
cl-gen-voice
cl-gen-factcheck
cl-gen-write
```

## Steps

### `cl-gen-intake`

- **Outcome:** Resume + JD/role + company + role title resolved (path | paste | URL).
- **Done when:** All required fields from `questioning.md` present or user declined optional items explicitly.

### `cl-gen-channel`

- **Outcome:** FULL | SHORT | SKIP chosen with stated rationale.
- **Done when:** Channel recorded; if SKIP, emit recommendation + stop (no draft steps).

### `cl-gen-extract`

- **Outcome:** Top requirements, business problem (inferences marked), posting instructions listed.
- **Done when:** 5–8 requirements or justified shorter list for thin postings.

### `cl-gen-match`

- **Outcome:** Requirement → resume quote → strong/partial/none table; ≤5 gap questions asked.
- **Done when:** Questions sent and answered, or user waives further gaps.

### `cl-gen-brief`

- **Outcome:** Humanizer writing brief with meaning lock per `humanizer.md`.
- **Done when:** Brief lists immutable facts, block outline, length/channel; no invented claims.

### `cl-gen-draft`

- **Outcome:** Letter prose from **humanizer generate** workflow (not raw agent draft).
- **Done when:** humanizer deliver step complete; word count in channel band (approximate before static).

### `cl-gen-critique`

- **Outcome:** One skeptical HM revision using rubric dimensions (notes or direct text edits to draft).
- **Done when:** Revision intent captured in an updated letter text for humanizer rewrite.

### `cl-gen-voice`

- **Outcome:** **Humanizer rewrite** on post-critique letter; preserves meaning lock.
- **Done when:** humanizer rewrite deliver complete; then run `evaluate_static.py` banned-phrase check optional preview.

### `cl-gen-factcheck`

- **Outcome:** Fact-check table complete; integrity gates PASS.
- **Done when:** No unsupported/altered rows remain.

### `cl-gen-write`

- **Outcome:** Letter delivered in chat and/or file on disk.
- **Done when:** User has final text; if file, `confirm-before-write` completed. Optional one-line CSV tracking guidance only.