# executive-summary

**Audience: dual** — `refs/planning/doc-standards/dual-audience.md`  
**Cascade level:** 1 (foundation)  
**Inherits from:** user input, conversation context  
**Narrows to:** strategic vision, problem framing, and session posture for MRD  
**Priority method:** MoSCoW on **Functional deliverables only** — `refs/planning/doc-standards/item-schema.md`  
**Blind-spots (stage-exit):** Scan only the executive-summary row in `skills/pm-discovery/refs/blind-spots.md` (`in_scope` + `inherit_check`). Do not copy the taxonomy here.

## Purpose

Anchor all downstream docs to a clear vision, problem statement, and rationale. L1 is a proceed/hold/pivot/kill decision memo — not a product-shape doc (that is Plan/PRD).

## Required sections

| Section | Content | Items |
|---------|---------|-------|
| **Human brief** | Decision/ask, what changed, top risks/holds, feedback needed — reviewable without the item graph | Prose (unnumbered); no new IDs |
| **Posture** | Existence × commitment for this session (`greenfield`/`existing` × `unsigned`/`signed_v1`) plus `domain_context` | Prose (unnumbered) |
| **Vision** | One-paragraph aspirational end state (what success looks like) | Prose (unnumbered) |
| **Problem** | Specific pain; who feels it; **severity × frequency**; cost of inaction | Prose (unnumbered) |
| **What must be true** | Smallest set of premises; claim-class + evidence bar per premise | Prose (unnumbered) |
| **Viability verdict** | Panel verdict `proceed` … `kill` with dissent named; binding | Prose (unnumbered) |
| **Why now** | Timing drivers — market shift, regulation, tech enabler, competitive pressure | Ranked leaves (no MoSCoW) |
| **Success metrics** | **North Star** + ≤3 input metrics; optional **OMTM** this quarter — metric teeth required | Ranked leaves (no MoSCoW) |
| **Cost position** | Relative cost: low-cost vs unique-value (or named hybrid); rough economics or `hold` | Prose (unnumbered) |
| **Defensibility** | Can't / Won't — why competitors can't or won't copy — or explicit `hold` | Prose (unnumbered) |
| **Functional deliverables** | Product-success capabilities the initiative must deliver — Must-only in practice | Ranked leaves; MoSCoW (Must in practice) |
| **Constraints** | Hard boundaries — budget, timeline, regulatory, quality, technical; NFR outcomes as tagged constraints | Ranked leaves (no MoSCoW); optional `_tag_:` |
| **Non-goals** | Explicit exclusions / trade-offs to prevent scope creep | Ranked leaves (no MoSCoW) |
| **Kill criteria** *(optional but Gate 7 asks)* | What evidence by when flips verdict to kill | Prose or ranked leaves |
| **Horizons** *(optional)* | Thematic future buckets (≤5); not an exhaustive feature list | Ranked leaves (no MoSCoW); may point at `later.md` |

Prefix `ES`. Mint `ES-n` only for ranked sections. Human brief, posture, vision, problem, what-must-be-true, viability verdict, cost position, and defensibility stay prose. Ranked leaves carry `Rationale`. Write Human brief last from locked facts (or outline then refresh) — no invented claims. Persist only after `compose-prose` → `humanizer:humanizer`. Posture classification: `skills/pm-discovery/refs/project-posture.md`. Premise test and verdict: `skills/pm-discovery/refs/expert-panel.md`. Strategy lenses: `skills/pm-discovery/refs/strategy-lenses.md`.

### Section scope (agent-facing)

| Section | In scope | Does not belong |
|---------|----------|-----------------|
| **Why now** | Timing drivers, window-of-opportunity, competitive/regulatory pressure | Feature lists, implementation choices, channel tactics |
| **Success metrics** | One North Star + ≤3 inputs (+ optional OMTM); measurable outcomes | Feature SLAs; decorative metrics; many peer "north stars" |
| **Cost position** | Relative cost strategy named; payback/CAC-LTV sketch or `hold` | Fake precision economics; architecture TCO |
| **Defensibility** | Can't/Won't reasons or `hold` | Feature laundry lists; marketing slogans without mechanism |
| **Functional deliverables** | Named product capabilities required for success (e.g. anonymous browse, multi-language support) | Policy mechanisms (→ Constraints); channel tactics (→ PRD); how-to-build detail (→ `docs/pm/eng-handoff.md`) |
| **Constraints** | Hard limits stated as outcomes (`Must comply with GDPR`, `≤$50k budget`, `customer data stays in the EU`) with optional `_tag_:` (`capacity`, `regulatory`, `quality`, `technical`, …) | Feature descriptions; lawful-path channel picks; consent UI flows |
| **Non-goals** | Explicit exclusions for this initiative | Deferred work (→ `later.md` or Horizons) |
| **Horizons** | Thematic future direction (≤5 items); may reference `later.md` | Exhaustive backlog; RICE-ranked features (→ PRD) |

## Metric teeth (T1r-6, T1r-7)

An empty or decorative metric is **worse than none**. Flag to complete, or move to `later.md`/notes if the user agrees.

A **proxy** is allowed only when:
1. A **deadline** to define/instrument the real measure is stated, **or**
2. The proxy is **anchored** to a currently measurable metric it is expected to move.

Success metrics touching **mode-gated** features must state the measurable population explicitly (e.g. "80% of logged-in users complete onboarding within 7 days" — not "80% of users" when the feature requires login).

## Consent derivation (T7-4)

Consent scope is **derived, not a fixed list**. Any Functional-deliverable Must implying personal-data collection for behavior or analysis **auto-pairs** a `regulatory`-tagged consent constraint, emitted proactively — not user-prompted per item. The constraint states the **outcome** ("consent required for taste profile + feedback; see/delete/change"); how it is captured is parked for engineering in `docs/pm/eng-handoff.md` (Engineering handoff (out of PM scope)).

## Domain-routing triggers

When GDPR, i18n, distribution, security, or enrichment-law topics surface during ES discovery, load `skills/pm-discovery/refs/domain-routing.md` and emit a placement table **once per distinct domain topic** — user reviews once, skill applies routing silently thereafter. Examples:

- **GDPR/privacy** — regime + consent outcome at ES (Constraints); business rules at BRD; product backlog at PRD; how-to-comply parked in `docs/pm/eng-handoff.md`
- **i18n** — "multi-language support" is a Functional deliverable Must; locale matrix and copy workflow are PRD
- **Distribution** — strategy ("market-compatible channels") at ES when success-critical; beta/alpha/private-link tactics at PRD only (`skills/pm-discovery/refs/domain-routing.md` § distribution)

## Extraction method (discovery)

1. If `session_state.project_posture` is missing or unconfirmed, run the posture gate first (`skills/pm-discovery/refs/project-posture.md`) — scan, confirm (including `domain_context`), persist the Posture **section**. Do not start vision while posture is unset.
2. **When `action` is `from-product` / `import`:** seed vision/problem/constraints from `from_product_evidence` or the imported stem; leave weak sections thin or `hold`; ask only contradictions; set frontmatter + status `maturity: code-extraction` (`skills/pm-discovery/refs/from-product.md`). Skip steps that invent market from product names or deck slogans.
3. Start with user's free-form description; extract vision and problem separately.
4. If user leads with solution → redirect: "What problem does [solution] solve?"
5. Run the **premise test** (`skills/pm-discovery/refs/expert-panel.md`): sit founder/CEO, seed investor, domain practitioner; write What-must-be-true; classify claims; evidence loop; write Viability verdict. Binding. Both are prose sections, not `ES-*` ids. From-product / import: run lightly or hold premises that lack evidence — do not invent.
6. Probe for "why now" if not stated.
7. Separate **outcomes** (Success metrics) from **capabilities** (Functional deliverables) from **limits** (Constraints). Misfiled features (e.g. "must be in English" as a constraint) → refile to Functional deliverables.
8. Push back on unmeasurable success metrics → apply metric-teeth rule; offer proxy with deadline or anchor.
9. Record constraints (with `_tag_:` when helpful) and non-goals as first-class items. Under `existing`, shipped behavior lands in Constraints / non-goals, not as PRD features.
10. Mint `ES-n` ids for ranked sections only; default `spec: idea`; promote to `draft` while specifying. Do not auto-promote to `ready`. Mint ledger rationales for ranked leaves before compose.
11. Write or refresh **Human brief** from locked facts last — claim-check; no invented claims (`refs/planning/doc-standards/dual-audience.md`).
12. Feature-level detail volunteered during this level → `skills/pm-discovery/refs/note-sessions.md`, not an ES fact. Holds: business-level only (why, what, who decides, gates, Musts). Delivery-level holds → parked in `docs/pm/{track}/plan/prd.notes.yaml` (`skills/pm-discovery/refs/note-sessions.md`); the doc carries one pointer line. Holds owned by another team → named-dependency hold (team + what they must decide), not an owner question.
13. Mode existence (e.g. anonymous browse) can be its own Functional-deliverable Must when success-critical — separate from the privacy/consent constraint (T7-1).
14. Persist cascade `.md` only after skill `compose-prose` → `humanizer:humanizer` (compose agent does not humanize).

## Traceability

- Immediate `parent:` is `—` for roots; nested children point at `ES-n`.
- Downstream items point at a ranked `ES-*` id (usually a metric or functional deliverable). `goal_ref` cites a ranked `ES-*` only.
- Full chain is a parent walk — do not repeat it on every item.

## Done-when checklist

Per-doc bars only. Gate 1, the script, shared success-criteria, Gate 2 / Gate 7, and Gate 6 `in_scope` own the rest.

- [ ] Human brief is reviewable without the item graph (decision/ask + feedback needed; no invented claims)
- [ ] Posture matches confirmed `session_state.project_posture` including `domain_context`
- [ ] Vision is outcome-focused (fail: a feature list)
- [ ] What-must-be-true names premises with claim class and evidence bar (fail: a bare slogan)
- [ ] Success metrics name North Star + ≤3 inputs with teeth (fail: decorative / feature SLAs)
- [ ] Cost position and defensibility present or explicit `hold`
- [ ] Functional deliverables are Must-only capabilities (fail: policy mechanisms or channel tactics)
- [ ] At least one constraint **and** one non-goal stated
- [ ] Personal-data Musts have paired consent constraints
- [ ] Problem states severity × frequency and cost of inaction (fail: "nice idea")
- [ ] Holds are business-level only; delivery holds parked with one pointer line (fail: threshold / TTL / retention lists in the doc)
