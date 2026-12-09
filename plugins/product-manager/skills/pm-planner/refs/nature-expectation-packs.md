# nature-expectation-packs

**Owner:** Plan-only **reflective method** — given capabilities + `domain_context`, mint the natural Plan expectations that class of system usually owes. Method SoT lives here only.

**Load when:** Interview / capability naming ([plan-interview.md](plan-interview.md)); nature reflection after capabilities or `domain_context` signal product class (access, identity, organizations/tenancy, siblings). Challenge probes reflection owed vs landed ([challenge-method.md](challenge-method.md)).

**Does not:** Act as a mandatory Plan checklist or closed catalog. Does not name vendor products. Does not cover how expectations are built or operated — Engineering handoff (out of PM scope), parked in `docs/pm/eng-handoff.md`. Does not live in shared `refs/planning/` this pass. Does not wait for a founder process dump before reflecting.

## Capability

Given capabilities + `domain_context`, **reflect on product nature** and derive Plan expectations that class of product usually owes — requirement / AC / user-visible state / UX-shape / constitution invariant. Same judgment class as “what does the user see when it fails?” once a surface exists: the duty is reflective, not tip-optional. The access/identity family below is a **worked example of the class**, not a fire-table or universal checklist.

## Relevance gate

Recover / verify / SSO / audit history / … are **not** required on every Plan. Each **may** be owed when nature/capability signals make it load-bearing. Reflection decides in/out; silence without judgment fails. Do **not** dump a universal checklist; do **not** force-fit every example family into every PRD.

## Procedure

1. **Name nature surface(s)** in play from capabilities + `domain_context` (and which clearly are not).
2. **Derive** which expectation classes apply **for this project** — and which explicitly do not (non-goal or skip with stated reason when ambiguity).
3. **Elicit** or `[ASSUMPTION]` / explicit defer — Coach asks; Fast still covers derived expectations ([plan-interview.md](plan-interview.md)).

Do **not** wait for a founder process dump. Do **not** “fire matching packs from a table.”

## Example families (illustrative only — not SoT, not mandatory)

### Access / identity

When access surfaces are in play, typical expectations are **user journeys**: recover access, verify identity, sign in with company SSO, join or create an organization, connect a mailbox, and the states users meet (empty, denied, expired, mismatch) — as Plan requirement / AC / UX-shape altitude only. Keep axes separate:

`invite` ≠ `register-tenant` ≠ `session login` ≠ `SSO` ≠ `connect mailbox`

Placement: [domain-routing.md](domain-routing.md) **Example — Access / identity axes**. How each axis is built → Engineering handoff (out of PM scope), parked in `docs/pm/eng-handoff.md`.

## Done-when

- Derived-in-scope expectations covered (elicited, per-axis assumed, or explicit defer)
- Out-of-scope classes named as non-goal or skipped with stated reason when ambiguity
- No silent axis conflation across invite / register-tenant / login / SSO / connect mailbox when those axes are in play
- Silent omission / waiting-for-dump / blind checklist dump all fail
- Method SoT is this file only — interview / domain / challenge link + check
- **Freeze enforcement:** unmet Done-when (no explicit per-axis HOLD) → Fail freeze ([slice-brief.md](slice-brief.md)) — not interview-intent only
