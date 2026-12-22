# mrd (Market Requirements Document)

**Audience: dual** — `refs/planning/doc-standards/dual-audience.md`  
**Cascade level:** 2  
**Inherits from:** executive-summary (vision, problem, constraints)  
**Narrows to:** market context relevant to the stated vision  
**Priority method:** Kano on needs — `refs/planning/doc-standards/item-schema.md`  
**Blind-spots (stage-exit):** Scan only the mrd row in `skills/pm-discovery/refs/blind-spots.md` (`in_scope` + `inherit_check`). Do not copy the taxonomy here.

## Purpose

Ground the initiative in market reality — segments, competitors, trends — without becoming a full market research report.

## Required sections

| Section | Content | Items |
|---------|---------|-------|
| **Human brief** | Decision/ask, what changed, top risks/holds, feedback needed — reviewable without the item graph | Prose (unnumbered); no new IDs |
| **Market overview** | Segment definition aligned to executive-summary problem | Prose (unnumbered) |
| **TAM / SAM / SOM** | Evidence-backed sizing. External: **both** top-down **and** bottom-up approaches, or explicit `hold` on the missing method — fabricated reconciliation banned. Internal: affected-teams × hours × loaded cost — **no TAM**. Mandatory incumbent **and** do-nothing comparison; switching trigger or `hold` | Prose (unnumbered); numbers cite ledger `evidence` ids |
| **Target segments** | Primary and secondary segments with sizing estimates or proxies | Prose (unnumbered); `**Primary:**` / `**Secondary:**` in the section |
| **Competitive landscape** | Key players, positioning, differentiation gaps; incumbent named | Prose (unnumbered) |
| **Market trends** | 2–4 trends that support "why now" | Prose (unnumbered) |
| **Customer needs** | Unmet needs mapped to an executive-summary metric | Ranked leaves: `basic` / `performance` / `delighter` |
| **Market risks** | External threats — regulation, commoditization, disruption | Prose (unnumbered); impact × likelihood in the section |

Prefix `MRD`. Mint `MRD-n` for customer needs only. Kano is the native model for this layer — do not flatten needs into MoSCoW. Sizing is a required evidence-backed section, not a research-phase deferral (`market_type: internal` skips TAM). Ranked leaves carry `Rationale`. Write Human brief last from locked facts (or outline then refresh) — no invented claims. Persist only after `compose-prose` → `humanizer:humanizer`. Binding Gate 7 at this level (`skills/pm-discovery/refs/expert-panel.md`).

## Extraction method (discovery)

1. Inherit vision/problem; ask "who buys vs who uses?"
2. **When `action` is `from-product` / `import`:** seed segments/competitors/needs only from `from_product_evidence` (or the imported stem) + parent ES; leave sizing/ICP thin or `hold` — never invent TAM from product names or decks; set `maturity: code-extraction`; ask contradictions only (`skills/pm-discovery/refs/from-product.md`).
3. For competitors: accept user-stated list; probe for indirect alternatives. **Name an incumbent** (or the internal status quo) and a do-nothing option.
4. Size the market **in this level**, evidence-backed. External: top-down **and** bottom-up (or `hold` on the missing method); reconcile only with evidence. Internal: teams × hours × loaded cost; skip TAM. Fabricated sizing → freeze fail / claim check (`skills/pm-discovery/refs/business-case-handoff.md`, `skills/pm-discovery/refs/compose-prose.md`).
5. Map each customer need to a ranked `ES-*` parent (usually a metric).
6. Classify needs as Kano `basic` / `performance` / `delighter` — do not use Must/Should/Could. Mint rationales for ranked needs.
7. Write or refresh **Human brief** from locked facts last — claim-check; no invented claims (`refs/planning/doc-standards/dual-audience.md`).
8. Flag residual gaps beyond the claim-class budget → `research_deferred[]` with a named evidence bar, or Gate 7 `hold`. Holds: business-level only (why, what, who decides, gates, Musts). Delivery-level holds → parked in `docs/pm/{track}/plan/prd.notes.yaml` (`skills/pm-discovery/refs/note-sessions.md`); the doc carries one pointer line. Holds owned by another team → named-dependency hold (team + what they must decide), not an owner question.
9. Persist cascade `.md` only after skill `compose-prose` → `humanizer:humanizer`.

## Traceability

- Cross-doc `parent:` is a ranked `ES-*` id (usually a metric). Same-doc nest: `MRD-n` → `MRD-n.m`.
- Each need walks to an ES metric. Segments stay in the Target segments section — they are not parents.
- Full chain is a parent walk — do not repeat it on every item.

## Done-when checklist

Per-doc bars only. Gate 1, the script, shared success-criteria, Gate 7, and Gate 6 `in_scope` own the rest.

- [ ] Human brief is reviewable without the item graph (decision/ask + feedback needed; no invented claims)
- [ ] Primary target segment defined with boundaries (fail: "SMBs" with no cutoff)
- [ ] External sizing: top-down **and** bottom-up present, or `hold` on the missing method (fail: single fabricated number)
- [ ] Internal: teams×hours×cost with evidence or `hold`
- [ ] At least 2 competitors or alternatives named; incumbent + do-nothing; switching trigger or `hold`
- [ ] Market trends linked to executive-summary "why now" (fail: a trend list with no timing link)
- [ ] Holds are business-level only; delivery holds parked with one pointer line (fail: threshold / TTL / retention lists in the doc)
