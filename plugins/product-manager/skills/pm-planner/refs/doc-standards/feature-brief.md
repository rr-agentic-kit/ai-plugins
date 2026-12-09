# feature-brief

**Audience: dual** — `refs/planning/doc-standards/dual-audience.md`  
**Owner:** Per-feature product/UX brief vs standing constitution — product/UX Decision and UX-shape. Uses `skills/pm-planner/refs/decision-lite.md`.

**Path:** `docs/pm/{track}/plan/features/<feature-id>.md`  
**Load when:** Scoring a feature in `interview-score`; Effort request ([effort-request.md](../effort-request.md)); slice freeze pins; research/challenge when load-bearing.

**Does not:** Restate `constitution.md`. Does not shrink the PRD requirement table. Does not require hi-fi wireframes or visual design specs. Does not decide how the feature is built — tech questions park in `docs/pm/eng-handoff.md` (Engineering handoff (out of PM scope)). Ids are `DEC-n` only.

## Required sections

| Section | Content |
|---------|---------|
| **Human brief** | Context + Decision in plain language up front — why this feature, what was chosen, feedback needed; no new IDs |
| **Feature** | Feature id + title (e.g. `PRD-3`) |
| **Context** | Why this feature brief exists now; user problem and value |
| **Decision** | Product/UX choice for this feature (scope, behavior, who it serves) |
| **UX-shape** | Interaction pattern, surfaces/flow, **user-visible states** (empty, loading, error, denied, success) — or explicit out-of-slice. No user-facing surface: `n/a` + reason |
| **Consequences** | Follow-ons for users, support, other features |
| **Rejections** | Alternatives rejected (`skills/pm-planner/refs/decision-lite.md`) |
| **Refs** | Pointers to constitution INDEX + requirement leaves — no copy |

Human brief restates Context+Decision for reviewers. Persist only after `compose-prose` → `humanizer:humanizer`.

## Rules

1. Reference standing constitution — **never restate** it.
2. Once accepted → supersede-only (new rev or superseding file section).
3. Product AC stays on PRD (WWAS); feature brief owns product/UX Decision + UX-shape.
4. Selecting a slice pins the feature brief path in the slice brief without deleting deferred requirements.
5. The feature brief is the input to the Effort request ([effort-request.md](../effort-request.md)) — Effort itself comes from engineering, never from this file.

## Done-when

- [ ] Human brief is reviewable without the rest of the brief
- Context / Decision / Consequences present
- UX-shape present for UI-facing; `n/a` + reason otherwise
- Constitution cited, not copied
- Supersede path respected after accept
- `DEC-n` ids only
