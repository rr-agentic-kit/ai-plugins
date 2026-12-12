# from-product

**Owner:** Brownfield extraction path — research **product evidence** for a live product, compose ES→MRD→BRD stems as extraction drafts (`maturity: code-extraction`). Not interview-driven discover.

**Load when:** `action: from-product` (`--from-product` or NL "extract discovery from our existing product"). Skill-owned research + existing compose — **no** new Task agent.

**Does not:** read source code, config, build manifests, or git history (that is engineering's extraction — bring it in via `--import <path>`, [import-rrraw.md](import-rrraw.md)); invent market/TAM/buyer/ICP; auto-freeze / mint `business-case.yaml`; run a polish interview; compose Plan PRD.

## Intent

| Path | Seed | Outcome maturity |
|------|------|------------------|
| `--discover` (default) | Interview / AskQuestion cascade | `idea` → `draft` as today |
| `--from-product` | Product evidence research + reflection | Compose → extraction draft (**`code-extraction`**); later shape → **`draft`** |
| `--import <path>` | Engineer's existing discovery/plan docs ([import-rrraw.md](import-rrraw.md)) | Land → extraction draft (**`code-extraction`**); later shape → **`draft`** |

`code-extraction` is the validator's fixed value; read it as "extraction draft". Incomplete extraction is expected. Improve quality afterwards with `--challenge` or `--resume` / continue shaping — not a long remaining-questions gauntlet.

## Evidence sources (Discover-scoped)

Thorough pass under Discover scope only. `--input` may name files or a folder of product material; default = product docs under `PROJECT_ROOT` (README, `docs/` user-facing pages) plus anything the user attaches.

| Source | Capture |
|--------|---------|
| README / product overview | What the product claims to do, for whom |
| User docs / help center | User-facing capabilities, workflows, stated limits |
| UI copy / screenshots the user supplies | Surfaces, states, domain language users see |
| Release notes / changelog | What shipped when; direction of travel |
| Support / issue themes (user-supplied export or summary) | Problem signals, pain points, recurring requests |
| Analytics / usage exports the user provides | Who uses what, adoption signals — cite, never extrapolate TAM |
| Sales / onboarding decks | Positioning, buyer language, stated ICP (attribute it; do not adopt as fact) |

**Refuse:** source code, config files, build manifests, infra definitions, git history. Reply: "That is engineering's extraction — import it via `--import <path>`." Do not open those files even when present under `PROJECT_ROOT`.

Reflect before compose:

1. Outcome vs mechanism — any how-it-works detail goes to `docs/pm/eng-handoff.md` as Engineering handoff (out of PM scope); Discover owns problem/market/viability framing.
2. Discover vs Plan — features, RICE, stories → notes / Plan; do not mint PRD here.
3. Best framing of the bet given evidence — weak sections stay thin or `hold`.

Persist findings in `session_state.from_product_evidence` (`refs/planning/output-formats.md`): `sources` (path or "user-supplied: <label>"), `capabilities`, `actors`, `problem_signals`, `constraints` (user-observable only), `domain_language`. Cite that evidence in inheritance / compose facts where helpful.

**Lexicon seed (silent):** After research persist, Load `refs/planning/project-lexicon.md`. Merge `from_product_evidence.domain_language` (and related domain strings) into `{PROJECT_ROOT}/docs/GLOSSARY.md` / `docs/ACRONYMS.md` with the same additive rules — before or with first compose. Never AskQuestion; create files only on first successful merge.

## Weak-OK policy

- Do **not** invent TAM, buyer, ICP, beachhead, or competitive set from product names, feature lists, or deck slogans.
- Leave thin sections thin; prefer explicit `hold` / `vague` over fake precision.
- Items minted this pass: default `spec: idea` (item enum unchanged — maturity is **doc-level** only).
- No usable evidence → stop (deterministic). User abort → checkpoint and stop.

## Contradiction-only clarification

Ask only when something **blocks a coherent stem**:

| Ask | Leave thin / hold |
|-----|-------------------|
| Mutually exclusive readings of the same user-facing behavior | Missing market sizing / ICP polish |
| Facts that contradict across README vs help docs vs release notes vs decks | “Make this great” completeness gaps |
| Blocking `domain_context` / posture fields that cannot be inferred without inventing | Nice-to-have section depth |

Cap stays `preferences.questions_per_cycle`. Merge **only** contradiction items into `checkpoint.pending_clarifications`. Do not expand into a discovery interview.

## Compose + maturity

1. Skip ideation ([ideation.md](ideation.md)). Depth still trims which stems are written ([input-resolution.md](input-resolution.md)).
2. Run posture inventory path ([project-posture.md](project-posture.md)) — seed `existing`; confirm + `domain_context` only for contradictory / missing blocking fields.
3. Compose Discover stems via existing compose `Task` + [compose-prose.md](compose-prose.md).
4. Stamp each composed stem **`maturity: code-extraction`** in cascade frontmatter **and** mirror on `status.yaml` `levels.<stem>.maturity`.
5. Drain contradiction queue (or hold explicitly). **Stop** — keep the extraction draft. Do **not** freeze; do **not** mint `business-case.yaml` while any composed stem is still `code-extraction`.

Challenge remains a separate primary (`--challenge`) — not part of the from-product `chain`.

## Promote to draft

On user continue-shaping / `--resume` that edits content toward normal Discover work (past “accept extraction as-is”):

1. Set stem `maturity: draft` (frontmatter + status mirror).
2. Clear extraction special-casing for that stem.
3. Enter normal Discover gates / freeze path — origin no longer matters.

Accepting the extraction as-is without shaping leaves maturity at `code-extraction` (freeze still blocked).

## Done-when / Stop

**Done when:**

- Discover stems in `cascade_levels` written as extraction drafts (`maturity: code-extraction`)
- `from_product_evidence` persisted with sources cited
- Domain lexicon seeded from `domain_language` when present (silent merge)
- Contradiction queue drained or explicitly held
- Mechanism questions parked in `docs/pm/eng-handoff.md`, not answered
- Session checkpoint written; **no** freeze / handoff

**Stop when:** no usable product evidence; user abort; existing stems present and user refuses overwrite (`ask` route — no silent overwrite).

## Non-goals

- Reading source code, config, manifests, git history (→ `--import`)
- Code review, tickets, implementation advice
- Plan PRD / RICE / stories (`pm-planner`)
- Polish interview to “complete” extraction drafts
- Auto-promotion to `ready` or freeze from extraction alone
