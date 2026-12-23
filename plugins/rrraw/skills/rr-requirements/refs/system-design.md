# system-design

**Owner:** The system view the What phase needs: scope boundaries and the risks that change cost. It feeds the Effort size and the backlog.

**Load when:** Sizing a feature, or a requirement touches another system, stored data or an access axis.

**Does not:** Choose stack, mechanism, data model or UX-shape: How phase (hand-off below). Does not ask the user about them ([altitude-router.md](altitude-router.md)).

## Mapping prompts

Answer these yourself from the PRD facts, the constitution and the code. Only what is left of the requirements layer goes to the user.

1. **Boundary:** which systems, teams or external parties does this capability touch, and what is explicitly outside?
2. **Data:** what goes in, what comes out, what must be kept or deleted, and is any of it regulated?
3. **Access:** which axes are in play (invite / register-tenant / session login / IdP / mailbox OAuth)? Keep them separate ([domain-routing.md](domain-routing.md)).
4. **Cost risk:** what could make this one size bigger: a migration, a first integration, many user-visible states, a new permission model, an unknown vendor limit?
5. **Standing law:** which constitution line already binds or forbids something here, and what must never happen that no line covers yet?

## Where an answer goes

| Answer | Goes to |
|--------|---------|
| Users or the business notice it | Requirement, AC or non-goal in the PRD |
| It changes the size | One of the feature's **Effort assumptions** |
| Must hold in every feature, whatever the design | Constitution line (`Binds` / `Prevents`) |
| Someone has to decide it later | Backlog entry with a `due` |
| Already decided (constitution, ADR, business case, existing system) | Cite it. Feature-local → [feature-delta.md](doc-standards/feature-delta.md) |

## Effort

`S` / `M` / `L` / `XL` plus the assumptions the size rests on. Values, provenance and the reading of old point scores: `refs/planning/doc-standards/item-schema.md` § Effort provenance.

State an undecided choice as an assumption and keep going: “M, assuming the existing payment adapter covers refunds.” When the answer would change the size, add the choice to the backlog too.

## Scoped load

Constitution index + that feature’s delta when one exists + a cited tech ADR. Do not dump the whole architecture corpus. Hard budget exceed → [context-budget.md](context-budget.md).

## Hand-off to the How phase

| Left open here | Settled by |
|----------------|------------|
| Stack fit, build or buy, existing patterns in the repo, foundation the slice needs | `rr-planner --assess` |
| Foundation slice, design tokens, component kit, app shell, UX-shape | `rr-planner --shape` |

While the installed plugin has no `rr-planner`, `rr-builder --prepare` settles what the slice needs.

## Anti-patterns

- Holding back a size until a design exists
- A size that counts only the coding of the happy path: integration, data and user-visible states cost too
- **Merged access model** — one requirement that collapses several access axes
- An assumption nobody could prove wrong (“assuming it is simple”)
- Technology names in PRD text ([req-smell.md](req-smell.md))
- Sprint / capacity language

## Done-when

- Boundary, data and access axes are stated for each capability under discussion
- Each scored feature has a size and 1–4 assumptions
- Each open solution choice that could change scope or size is in the backlog
