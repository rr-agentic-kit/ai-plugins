# project-posture

**Owner (Plan):** PRD-shape, optional interview-mode preference, and legend consumption from a **frozen** Discover posture. Discover owns existence × commitment confirm and `domain_context` mint (`skills/pm-discovery/refs/project-posture.md`).

**Load when:** Plan entry after business-case gate, before minting PRD / standing structure. Resume skips if `prd_shape` already set and uncontradicted.

## Do not re-run Discover posture

If `project_posture.user_confirmed` is missing → **stop** and route to `pm-discovery` (or brownfield AskQuestion). Plan does not invent existence/commitment.

## PRD-shape reflection

Before first PRD compose:

| Field | Values | Done when |
|-------|--------|-----------|
| `prd_shape` | `story_led` \| `feature_led` \| `hybrid` | User-confirmed once |
| `scope_mode` | `discovery` \| `closed` | User-confirmed once |
| `interview_mode` | `coach` \| `fast` | Optional; offer once per Plan session ([plan-interview.md](plan-interview.md)) |

Persist on `session_state.project_posture`. Compose/standing layer read these for structure ([prd.md](doc-standards/prd.md), [constitution.md](doc-standards/constitution.md), [feature-brief.md](doc-standards/feature-brief.md)).

## Legend consumption

| Source | Plan use |
|--------|----------|
| BRD MoSCoW (frozen) | Inheritance only — do not re-cut BRD Must |
| PRD RICE/RIC + P1–P3 | Scoring / requirement priority — never MoSCoW on PRD |
| Selection `_status_` | Build-now marker — never a second scope doc |

## Cascade impact (Plan)

| Do | Do not |
|----|--------|
| Run PRD-shape before minting structure | Skip entry gate because posture exists |
| Keep standing law in a standalone product `constitution.md` | Mix technology content into the constitution |
| Cite frozen BRD MoSCoW when inheriting | Apply MoSCoW cut-pass on PRD |
| Park market/viability reopen to Discover | Re-litigate signed BRD Must in Plan |
| Offer Coach/Fast once | Invent sprint / release-plan ceremony this pass |

## Failure modes this blocks

- Composing PRD without confirmed Discover posture / handoff
- Running a PRD MoSCoW cut-pass instead of RICE + P-tags on requirements
- PM-estimated Effort instead of an engineering-sourced value ([effort-request.md](effort-request.md))
- Re-opening signed BRD Must as Plan inventiveness
