# altitude-router

**Owner:** Which layer a candidate question belongs to, and where it goes. **rr-requirements** asks only questions of the requirements layer.

**Load when:** `interview` phase, before every round; nature reflection; `tech-challenge`; any time you are about to ask the user something in this skill.

**Does not:** Define classes, horizons, deciders, the ask rule or the entry format (`refs/planning/decision-horizons.md`). Does not cover questions that only clear up unclear input ([goal-anchor.md](goal-anchor.md)).

## Procedure

1. List the candidate questions before asking any: gaps in the PRD facts, nature expectations, mapping prompts, challenge findings. **Done when:** each candidate is one decision, phrased as a question.
2. Tag each with its owning layer (table below) and its decision class. **Done when:** every candidate has both tags.
3. Route it.
   - `requirements` layer: apply the ask rule. It holds → the next interview round ([plan-interview.md](plan-interview.md)). It does not → record the default as `assumed`.
   - `business` layer: park it and route to `rr-discovery`.
   - Any other layer: write the backlog entry and do not ask it here. The ask rule holds → `open`, for its owner to ask. It does not → `assumed`, with a default.

   **Done when:** nothing below or above the requirements layer is left in the round.
4. The user raises a How question themselves → record their answer or preference in the entry (`decided` when they settle it) and return to requirements. **Done when:** the answer is in the backlog, not in the PRD text.

## Layers

| Layer | Test | Where it goes | `owner_skill` | Usual decider |
|-------|------|---------------|---------------|---------------|
| **business** | The answer changes whether, or for whom, the bet is worth it: market, segment, pricing, viability, BRD rules | Park and route to `rr-discovery` ([note-sessions.md](note-sessions.md)). Backlog only when it is a decision that can wait for a horizon | `rr-discovery` | `user` |
| **requirements** | A user or the business would notice the difference: what it does, for whom, how well, what it refuses, what is out of scope | Interview round, or an assumed default | `rr-requirements` | `user` |
| **solution** | Users see the same outcome; the shape of the system or the UI differs: stack, integration, data model, mechanism, UX-shape | Backlog, for the How phase | `rr-planner` | `user` or a role when structural and hard to reverse, else `agent` |
| **build** | Stays inside one module and shows in no contract: index, helper, file layout, test setup | Backlog, `parametric`, for the How phase | `rr-planner` | `agent` |
| **live config** | A value someone can change on a running system: limit, timeout, retry count, flag percentage | Backlog, `parametric` with a default. `evidence` when only real use can answer it | `rr-planner` | `agent`, or `evidence` |

Two layers fit → split the question. "How can people sign in, and where are sessions stored?" is a requirement plus a solution question.

States a user meets (empty, denied, expired, failed) are requirements. How the screen shows them is solution.

A number is live config even when users notice it: "invites expire" is the requirement, "after 7 days" the default. Only a number that the business case, a contract or a regulator fixes is a requirement.

**rr-planner** is the How-phase skill. It settles its entries when they are due (`--decisions`); **s-prepare** settles what is still open when a task needs it.

## Examples

| Candidate question | Layer | Class | Result |
|--------------------|-------|-------|--------|
| "Can someone without an invite create an account?" | requirements | `structural` | Asked, when due now |
| "Which columns of the orders table need an index?" | build | `parametric` | Backlog, never asked |
| "Wizard or one long form for onboarding?" | solution | `structural` | Backlog |
| "Postgres or a document store?" | solution | `structural` | Backlog, `open` when due now, decider `user` or `tech-lead` |
| "How many login attempts before we lock the account?" | live config | `parametric` | Backlog, default 5. "Accounts lock after repeated failures" stays in the PRD |
| "Is the mid-market segment still the right one?" | business | — | `rr-discovery` |

The database index question comes up in a PRD session. The session records this and moves on:

```yaml
  - id: dec-012
    question: "Which columns of the orders table need an index?"
    class: parametric
    due: H2
    decider: agent
    approval: notify
    default: "foreign keys and the columns the order list filters on"
    chosen: null
    reversible: true
    status: assumed
    track: "0.1"
    owner_skill: rr-planner
```

## Done-when

- Every question asked in this session has the layer `requirements`, or was a clarification
- Every other candidate is a backlog entry with a `due`, or was routed to `rr-discovery`
- `sh scripts/validate_planning.sh <area dir>` shows no `DECISIONS_*` error
