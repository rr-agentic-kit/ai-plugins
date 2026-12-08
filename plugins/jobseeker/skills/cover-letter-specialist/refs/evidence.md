# Evidence policy

Condensed drafting rules — not prompts to paste verbatim.

## Sources (ordered)

1. Resume (or tailored resume)
2. User `extra_facts` (confirmed in intake)
3. Company notes / posting text (product, stack, initiatives)
4. Gap answers from questioning

**Never** invent employers, titles, dates, metrics, skills, or publications.

## Requirement extraction

From JD or role description:

1. List top **5–8** requirements (hard skills, scope, domain).
2. State **business problem** the hire solves (mark inferences).
3. Capture posting **instructions** (length, format, questions to answer).

## Evidence mapping

For each requirement:

| Match | Meaning | Draft use |
|-------|---------|-----------|
| **strong** | Resume quote directly supports | Lead proof paragraph |
| **partial** | Adjacent experience; needs user confirm | Ask gap Q or honest bridge sentence |
| **none** | No support | Gap Q, waive, or one honest acknowledge — never fabricate |

## Draft invariants

- **Prose gate:** first draft via humanizer **generate**; post-edit shapes via humanizer **rewrite** (`humanizer.md`). This skill does not publish agent-only prose as the letter.
- **150–300 words** (full channel); short channel per `questioning.md`.
- **4-block structure** per `reference/structure.md` (encoded in the writing brief).
- **≥1 verifiable detail** per paragraph.
- **Complement** resume — no verbatim bullet replay.
- `reference/banned-phrases.md` still applies to **static** `evaluate_static.py`; humanizer handles AI tells in prose.
- Optional `voice_sample` — include in humanizer brief/register; facts unchanged.

## Critique pass (generate step)

Skeptical HM lens — same dimensions as `rubrics/cover-letter.rubric.md` (0–2). One revision pass before fact-check table.

## Fact-check table (before delivery)

| Claim | Source (resume line / extra_fact) | Status |
|-------|-----------------------------------|--------|
| ... | ... | supported / unsupported / altered |

Remove or fix **unsupported** and **altered** rows before showing the letter.

## Improve rewrite lens

Rank rewrites by:

1. **Specificity** — company/JD tokens, named systems, checkable outcomes
2. **Checkable claims** — metrics and scope defensible in interview
3. **De-AI** — banned phrases, template cadence, hedging
4. **Length** — band compliance for channel
5. **Complement-not-rehash** — dedupe resume bullets

Rewrite tags (letter-local, not CE improve): **`letter-fix`** (same channel/intent) vs **`letter-redesign`** (channel, length, or structure change).