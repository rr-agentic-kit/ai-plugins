# domain-routing

**Owner:** Proactive placement tables when a domain topic emerges during Plan or challenge.  
**Load when:** A blind-spot category names a specific domain topic (GDPR, i18n, distribution, security, …) — judgment trigger, no keyword list.  
**Fires:** Once per distinct domain topic per project; user reviews/approves once, skill applies silently thereafter. A genuinely new sub-topic in the same domain re-triggers.

**Not:** a domain registry to match against. No new sidecar file — outcome lives in normal item placement/tags plus an optional `type: domain_routing` raw-history entry.

Cross-reference: [blind-spots.md](blind-spots.md); Discover ES triggers stay in Discover standards.

## Table template

Present **one row per constituent decision**. Columns = surfaces **actually in play** for this topic.

```markdown
| Decision | executive-summary | brd | prd / feature brief | Engineering handoff (out of PM scope) |
|----------|-------------------|-----|---------------------|---------------------------------------|
| …        | …                 | …   | …                   | …                                     |
```

After user approval, place items and tags per the table. Do not persist the table as a separate artifact.

**Plan rule:** Product AC and WWAS live on PRD. Product-wide invariants → `constitution.md`. Feature product/UX decisions → `features/<feature-id>.md`. The last column is never decided by PM — it lists questions/constraints parked in `docs/pm/eng-handoff.md`. Never route Plan AC there.

## Example 1 — GDPR / privacy

| Decision | executive-summary | brd | prd / feature brief | Engineering handoff (out of PM scope) |
|----------|-------------------|-----|---------------------|---------------------------------------|
| **Regime** | Constraint (`regulatory` tag) + `domain_context.regulatory_regime` | Business objective if compliance is measured | — | — |
| **Consent outcome** | Constraint: consent outcome (see/delete/change) | Lawful basis, categories, retention, DPA | WWAS AC + UX-shape for consent journey | How consent is captured and evidenced |
| **Security outcome** | Constraint (`quality` tag): protected in transit/at rest | Policies, contractual obligations | Product-facing security properties | How protection is achieved |
| **Anonymous vs login** | Mode policy constraint | Approver rules if legal mandates identity | Mode matrix + AC | How identity is implemented |

**Skill rule:** ES names **whether** compliance is a success gate. BRD owns negotiable rules. Challenge flags GDPR **how-to** at ES as `scope_misfiling` → PRD outcome + `docs/pm/eng-handoff.md` question — never Plan AC there.

## Example 2 — Legal-risk tiers (T6-1)

| Tier | Meaning | Typical placement |
|------|---------|-------------------|
| `green` | Regime N/A | No ES constraint beyond `domain_context` |
| `yellow` | Compliant position exists; residual risk | ES constraint; BRD risk acceptance |
| `gray` | Compliance status ambiguous | ES constraint + assumption; may need `research_deferred` |
| `red` | Hard procedural gate | ES constraint; BRD dependency with timeline |

**Buyer-perception risk** is a separate MRD finding under `stakeholder_gaps`/`economic`.

## Example 3 — Distribution ladder

| Decision | executive-summary | brd | prd / feature brief | Engineering handoff (out of PM scope) |
|----------|-------------------|-----|---------------------|---------------------------------------|
| **Strategy** (when success-critical) | Functional deliverable or constraint: market-compatible channels | Approver rules for channel commitments | — | — |
| **Path family** | ≥1 lawful path family viable | Vendor relationship rules | Channel pick + product AC | Channel integration questions |
| **Tactics** | — (reject at ES) | — | Beta vs alpha vs private link; which user surfaces ship first; **slice/phase order** (never sprint order) | Delivery feasibility questions |

**Promotion test:** channel detail defaults to Plan. Promotes to ES **only** when it is itself a hard external constraint.

## Example 4 — Access / identity axes

Keep axes **separate** as distinct user journeys. Do not merge invite / register-tenant / session login / SSO / connect mailbox into one “access” Decision. Nature reflection + anti-merge: [nature-expectation-packs.md](nature-expectation-packs.md).

| Decision | executive-summary | brd | prd / feature brief | Engineering handoff (out of PM scope) |
|----------|-------------------|-----|---------------------|---------------------------------------|
| **Invite** | Constraint if invite-only beachhead | Approver rules for who may invite | Invite AC + WWAS; expired / already-used states | Invite feasibility questions |
| **Register-tenant** | Constraint if org self-serve is success-critical | Tenant onboarding rules | Register-tenant AC (≠ invite) | Org setup feasibility questions |
| **Session login** | Mode policy if anonymous vs login matters | Auth obligation if contractual | Login / stay-signed-in AC | Session handling questions |
| **SSO** | Constraint when company sign-in is a hard buyer gate | Enterprise sign-in commitment rules | SSO journey AC (≠ local login); mismatch state | SSO integration questions |
| **Connect mailbox** | Constraint when inbox connect is the product bet | Data-access / consent rules | Mailbox connect + disconnect AC (≠ user login) | Mailbox access questions |

**Skill rule:** Product AC and WWAS on PRD per axis; UX-shape per axis in the feature brief — not one conflated Decision. Challenge flags access-journey conflation ([challenge-method.md](challenge-method.md)).

## After approval

1. Mint or refile items per the approved table.
2. Apply `_tag_:` on ES constraints where helpful.
3. Park how-to questions in `docs/pm/eng-handoff.md` — **not** Plan AC there.
4. Log optional `type: domain_routing` entry in `raw-history/{UTC}.yaml`.
