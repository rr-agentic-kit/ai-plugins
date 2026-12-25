# slice-brief

**Owner:** `docs/rr/slices/{slice_id}/brief.md`, the overview that every task of a slice reads first.

**Load when:** **prepare**, **check**.

**Does not:** Hold a decision, a requirement or a design that is not written elsewhere. It sums up and cites; the cited file wins.

## When it is written

1. **Before s-prepare:** all sections, with § Task map as `n/a: not prepared yet`. Done: the budget holds.
2. **After s-prepare returns,** also when it stopped on open decisions: § Task map from `task-summary.md`, § Decisions from the backlog. Done: both match their source.

**Still fits** when `docs` and `requirement_ids` equal those of `slice.yaml`: then refresh only § Goal, § Scope, § Decisions, § KPIs and § Task map, plus § Flow when `ux-flow.md` changed since and § Architecture when the solution brief, a delta or an ADR did. Otherwise write it again.

A task that was minted alone ([mint.md](mint.md)), or cut by calling **s-prepare** by hand, can exist without a `brief.md` or with an older one. `task-summary.md` is the source for tasks.

## Format

For agents: skip humanize. Headings and their order are fixed; an empty one gets `n/a: <reason>`.

```markdown
---
owner: rr-planner
slice_id: slice-001
track: "0.1"
docs: "0.1.7"                       # copied from slice.yaml
requirement_ids: [PRD-3.1, PRD-3.2]  # copied from slice.yaml
---

# Brief: slice-001

## Goal

Buyers can pay without an account, because one in three leaves at the sign-up form.
**Done when:** a guest order reaches the warehouse. **Horizon:** H1.

## Scope

- **In:** guest checkout, order confirmation
- **Out:** guest order history, saved cards

## Flow

1. `cart` → "Check out" → `checkout`
2. `checkout`: address, payment, total → "Place order" → `order-confirmed`; payment refused → stays, input kept

Details: `docs/rr/slices/slice-001/ux-flow.md`

## Architecture

web `CheckoutPage` → orders API → order service → payment adapter → provider

- New: payment adapter (`src/payments/`). Changed: order service accepts an order without an account (deltas/PRD-3.md)
- Follow: errors as in `src/api/errors.ts` (solution brief)

## Task map

| id | title | depends_on | kind | horizon |
|----|-------|------------|------|---------|
| 1 | Tokens, kit and shell for checkout | [] | foundation | H0 |
| 2 | Guest pays for one item, happy path | [1] | ui | H0 |

## Decisions

- dec-018 decided: hosted fields of the payment provider
- dec-021 assumed: one page, not a wizard

## KPIs

- kpi-guest-completion: checkouts completed / checkouts started, >= 62% within 4 weeks, stop below 45%. Events: `checkout_started`, `checkout_completed`
```

| Section | Source |
|---------|--------|
| Goal, Scope | `why`, `success_signal`, `capabilities`, `non_goals`, `pins.horizon` of `slice.yaml` |
| Flow | `ux-flow.md`, one line per step. No UI → what triggers the work, what happens, what comes out |
| Architecture | Constitution, ADRs, deltas, solution brief, code. At most 15 lines: what is new, what changes, which seams it crosses. A part nobody decided yet is named with its `dec-NNN` |
| Task map | `task-summary.md` |
| Decisions | Entries the slice depends on, with status and value |
| KPIs | `refs/planning/measurement.md` § Names and the chain. An event that no task of this slice sends says where it comes from: the code or an earlier task, or the `PRD-n.n` outside this slice that will bring it |

## Budget

Every task pays for this file. Target: 4000 tokens or less. Measure with `sh scripts/context_budget.sh --file docs/rr/slices/{slice_id}/brief.md` and read `tokens` in its JSON; exit 0 does not mean that the target is met. Over it → replace text by a citation, longest section first. From 5000 on (`tier` is not `ok`) the check reports `brief_over_budget` ([check.md](check.md)).

## Done when

- The seven sections are there, in order, filled or `n/a: <reason>`
- Every claim about design, decisions or KPIs names its source or its id
- Within budget
