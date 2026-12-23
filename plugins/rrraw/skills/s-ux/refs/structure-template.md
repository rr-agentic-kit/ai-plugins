# structure-template

**Owner:** Content of `journeys.md`, `structure.md` and `ux-flow.md`; the state matrix; the Experience AC.

**Load when:** `--journeys` (§ journeys.md only); `--plan`; `--evaluate` for the state matrix and the Experience AC.

**Does not:** Decide interaction patterns ([interaction-patterns.md](interaction-patterns.md)), name tokens ([token-architecture.md](token-architecture.md)) or judge a built UI ([dogfood-bar.md](dogfood-bar.md)).

## Rules for all three files

- Frontmatter: `owner: s-ux`, `track`, and `prd_rev` = the `doc_rev` of the PRD it was written from. A different `prd_rev` later means: check whether it still fits. An unfrozen PRD has `"?"`, which proves nothing: compare the cited items with the PRD.
- Name journeys, screens and components with short kebab-case names, unique in their file and stable, so other files can link to the heading. They are not item ids. Cite PRD items by id; never mint a `PRD-*` id here.
- Cite, do not copy: requirements stay in the PRD, decisions in `docs/rr/decisions.yaml` and the deltas.
- Write what the scope needs. An empty section gets `n/a` and the reason.

## Where a UX-shape decision lives

| What | Where |
|------|-------|
| The choice: pattern, flow or states of a feature | The `dec-NNN` entry. Once `decided`, also the UX-shape section of `docs/rr/{track}/solution/deltas/<feature-id>.md`, written per `skills/rr-requirements/refs/doc-standards/feature-delta.md` |
| What all the choices add up to for the track | `structure.md`, citing them |
| How one slice applies them | `ux-flow.md`, citing them |

A choice that runs on an assumed default has only its `dec-NNN`, no delta. When the files disagree, the decision wins: fix the file. A new backlog entry for UX-shape has `owner_skill: rr-planner`.

## journeys.md

Requirements altitude: what people want to get done. No screens, components, layout or stack.

```markdown
---
owner: s-ux
track: "0.1"
prd_rev: 2
---

# Journeys

**Primary tasks:** 1. pay-as-guest  2. track-order

**Not user-facing:** PRD-5 (nightly export)

## pay-as-guest

- **Who:** first-time buyer on a phone
- **Goal:** pay for the cart without creating an account
- **Trigger:** has items in the cart and decides to buy
- **Features:** PRD-3 (PRD-3.1, PRD-3.2)
- **Steps:**
  1. Says where the order should go
  2. Chooses how to pay
  3. Checks the total and confirms
- **Success:** knows the order is placed and when it arrives
- **Can fail when:** the payment is refused; an item sells out; the connection drops while confirming
```

- A **primary task** is one the product is pointless without. Rank them; usually one to three.
- Steps are intents ("chooses how to pay"), not actions on a UI ("clicks Pay").

**Done when:**

- Every feature in scope is in at least one journey or under **Not user-facing**, and every journey cites a feature
- Every journey has a success the person can perceive and at least one way to fail
- Reading it, you cannot tell what the UI looks like

## structure.md

One per track, shared by its slices: an update keeps what other slices use. Sections in this order:

1. **Decisions applied**: each `dec-NNN` or delta this file rests on, one line each.
2. **Navigation**: the top-level areas, what each holds, how a person moves between them, where they land first, and which screens a URL can open directly.
3. **Screens**: the inventory. Name what a region is for, not how it is styled.

   | Screen | Purpose | Primary action | Journeys | Regions |
   |--------|---------|----------------|----------|---------|
   | `checkout` | Pay for the cart | Place order | pay-as-guest | header, steps, summary, action bar |

4. **Components**, in three levels. A component uses only its own level or a lower one.

   | Level | What it is | Example |
   |-------|------------|---------|
   | primitive | One control or element, no product knowledge | button, field, badge |
   | composite | Primitives that work as one unit | form row, dialog, data table |
   | pattern | A composite solution for a recurring task | sign-in form, filterable list |

   Mark each as `reuse` (path or kit name) or `new`. On an update, a `new` component that the code has by now becomes `reuse` with its path. Prefer a component kit over a new primitive.

5. **State matrix**: § State matrix below.
6. **Interaction patterns**: the project's choice per topic of [interaction-patterns.md](interaction-patterns.md), and deviations with the reason.
7. **Copy and i18n**: § Copy and i18n below.
8. **Responsive strategy**: for each screen, what changes when space runs out: which region moves, collapses or disappears, and what must stay reachable. Name breakpoints by what breaks, not by device. Details: [mobile.md](mobile.md).
9. **Tokens and workbench**: semantic and component tokens the scope adds, names only ([token-architecture.md](token-architecture.md)); the workbench and the stories of each new component ([workbench.md](workbench.md)); external skills that help the build ([external-skills.md](external-skills.md)).
10. **Open and assumed**: assumed defaults with their `dec-NNN`; `open` entries with the screens that wait for them.

**Done when:**

- Every step of every journey in scope has a screen, and every screen serves a journey or is marked supporting (settings, legal)
- Every screen has exactly one primary action, or `none` with the reason
- Every screen has a state matrix row
- Every new component has its stories named
- No token value, color or font appears

### State matrix

One row per screen, and one per composite or pattern that loads or saves data. A cell says what the person sees and what they can do next; `n/a` needs a reason.

| State | It is this state when | The cell must answer |
|-------|-----------------------|----------------------|
| empty | There is nothing yet, or nothing matches | Why it is empty and how to add the first item, or how to widen the search |
| loading | The answer has not arrived | What is stable meanwhile and what can still be used |
| error | The request failed | What happened, whether their input is safe, how to retry |
| partial | Some data is missing, stale or failed | Which part is usable and which is not |
| permission | They may not see or do this | What they lack and who can grant it |
| offline | The connection is gone | What still works and what happens to unsent changes |

These states come on top of the normal, filled one. Try that one also with one item, very many items and very long text.

### Copy and i18n

- List **copy slots**: a key, where it appears and what it has to say (`checkout.pay.error.refused`: the payment was refused, nothing was charged, try another method). Final wording is `parametric`.
- Text comes from keys, not from literals in components. No sentence is built by joining fragments.
- Layouts survive text that is a third longer. Dates, numbers, currency and plurals go through the locale, not through string code.
- Name the languages of the track, and whether any reads right to left. One language is a valid answer; the keys stay.

## ux-flow.md

One per slice. It applies the structure to one slice.

```markdown
---
owner: s-ux
track: "0.1"
slice_id: slice-001
prd_rev: 2
---

# UX flow: slice-001

**Journeys:** pay-as-guest
**Decisions:** dec-021, deltas/PRD-3.md

## Flow

1. `cart` → "Check out" → `checkout`
2. `checkout`: address, payment, total → "Place order" → `order-confirmed`
   - payment refused → stays on `checkout`, input kept, focus on the payment section

## States in this slice

| Screen | empty | loading | error | partial | permission | offline |

## Components

`payment-form` (new, pattern), `field` (reuse)

## Experience AC

### eac-pay-as-guest
```

The states table narrows the rows of `structure.md` to this slice. Add only what is specific to the slice.

### Experience AC

A walkthrough script that someone who does not know the code can follow and judge. It checks the experience; product pass/fail stays in the AC of the PRD, which it cites.

```markdown
### eac-pay-as-guest

- **Checks:** PRD-3.1, PRD-3.2
- **Start:** signed out, one item in the cart, small screen
- **Do:** pay as a guest, without being told how
- **Expect:**
  - finds the way to pay without help
  - a wrong card number is reported at the field, before submitting the whole form again
  - after paying, sees that the order is placed and when it arrives
- **Also:** once with the keyboard only; once with the payment refused; once on a wide screen
```

**Done when:**

- Every journey step of the slice is in the flow, including each failure from `journeys.md`
- Every screen, state and component it names exists in `structure.md`
- Each journey of the slice has an Experience AC with a start, observable expectations, a keyboard run and a failure run
- Nothing contradicts a cited decision
