# feature-delta

**Audience: dual** — `refs/planning/doc-standards/dual-audience.md`  
**Owner:** Per-feature product-delta vs standing constitution (OpenSpec-style) — mechanism and UX-shape once decided. Uses `skills/rr-requirements/refs/decision-lite.md`.

**Path:** `docs/rr/{track}/solution/deltas/<feature-id>.md`  
**Load when:** A feature-level decision is settled; slice freeze pins; prepare; research/challenge when load-bearing.

**Who writes it:** **rr-requirements** only when a feature-level decision is already settled (a `decided` entry in `docs/rr/decisions.yaml`, the business case, an existing system). Otherwise there is no delta at freeze, and the How phase writes it when it decides. A scored feature does not need a delta.

**Does not:** Hold open questions. Does not restate `constitution.md` or tech ADR catalogs. Does not shrink the PRD requirement table. Does not require hi-fi wireframes. Does not use `ADR-*` ids (reserved for tech).

## Required sections

| Section | Content |
|---------|---------|
| **Human brief** | Context + Decision in plain language up front — why this delta, what was chosen, feedback needed; no new IDs |
| **Feature** | Feature id + title (e.g. `PRD-3`) |
| **Context** | Why this delta exists now |
| **Decision** | Mechanism/integration choice for this feature |
| **Effort assumptions** | Optional. The feature’s assumptions, when they moved here from the PRD body |
| **UX-shape** | Once decided in the How phase: interaction pattern, surfaces/flow, states. Leave it out until then; `n/a` for pure backend |
| **Consequences** | Follow-ons |
| **Rejections** | Alternatives rejected (`skills/rr-requirements/refs/decision-lite.md`); optional one-line effort hint per option |
| **Integration points** | APIs / events / UI boundaries touched |
| **Data-model delta** | Entities/fields changed vs standing law |
| **Refs** | Pointers to constitution INDEX + cited tech ADRs + requirement leaves — no copy |

Ids: `DEC-n` or feature-scoped revs — **not** `ADR-*`.

Human brief restates Context+Decision for reviewers. Persist only after `compose-prose` → `humanizer:humanizer`.

## Rules

1. Reference standing constitution (+ cited tech ADR) — **never restate** them.
2. Once accepted → supersede-only (new rev or superseding file section).
3. Product AC stays on PRD (WWAS); delta owns mechanism + UX-shape.
4. Selecting a slice pins `delta_paths` in `slice.yaml` without deleting deferred requirements.
5. Name the `dec-NNN` entry a Decision settles.

## Done-when

- [ ] Human brief is reviewable without the rest of the delta
- Context / Decision / Consequences present
- No undecided choice written as a decision
- Constitution/tech cited, not copied
- Supersede path respected after accept
- No `ADR-*` on product deltas
