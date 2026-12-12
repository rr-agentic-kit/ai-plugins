# decision-lite

**Owner:** Lightweight decision record shape for **product decisions** (`DEC-n`) in standing constitution shards and feature briefs. Accepted decisions are append-only / supersede-only.

**Load when:** Writing or revising `constitution.md` / `constitution/invariants/` or `features/<feature-id>.md`.

**Does not:** Replace the decision-ledger `r-*` graph. Does not invent a second audit trail. Does not mandate a full effort matrix / SWOT on every leaf. Does not record technology or build decisions — those are Engineering handoff (out of PM scope), parked in `docs/pm/eng-handoff.md`.

## Record shape (minimum)

| Field | Required | Notes |
|-------|----------|-------|
| **Context** | yes | Why a decision is needed now |
| **Decision** | yes | The product/UX choice in one or two sentences |
| **Consequences** | yes | What follows (good and bad) for users, support, other features |
| **Rejections** | yes when alternatives existed | Options considered and why rejected — stop re-proposal loops |
| **UX-shape** | UI-facing features before freeze; else `n/a` + reason | Interaction pattern / flow / user-visible states — not pixels |

Feature briefs: [doc-standards/feature-brief.md](doc-standards/feature-brief.md). Standing law: [doc-standards/constitution.md](doc-standards/constitution.md).

## Supersede rules

| Event | Rule |
|-------|------|
| Accepted decision | Do **not** silently edit the accepted text |
| Change of mind | New id / new feature-brief revision that **supersedes** the prior; mark old as superseded |
| Rejection | Record in Rejections so agents do not re-propose |
| Draft | Editable until accepted; once accepted → supersede path |

## Id convention

| Altitude | Id |
|----------|-----|
| Feature brief | File = `features/<feature-id>.md`; internal **`DEC-n`** or date/`rev: n` supersede pointers |
| Constitution invariant shard | Pointer from INDEX; optional `DEC-n` in shard body |

## Done-when

- Context / Decision / Consequences present
- Rejections recorded when alternatives were debated
- UX-shape present where feature-brief rules require it
- No silent edit of an accepted decision
- `DEC-n` ids only
