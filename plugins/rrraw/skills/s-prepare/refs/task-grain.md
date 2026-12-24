# Capability atom (task grain)

**Audience:** L1 decomposition. Between a single config toggle and a full PRD leaf.

## Target

Smallest chunk that delivers **observable product/business value** (or a coherent prep that unlocks value) — typically one capability facet or **1–2 tightly coupled requirements** on the same surface.

## Pass / fail

| Verdict | Example |
|---------|---------|
| **PASS** | “Guest checkout: persist cart → order” (one surface, observable) |
| **PASS** | “Add migration + repository seam for Order” (prep that unlocks value) |
| **FAIL — too small** | Pure rename; unrelated drive-by cleanup; toggle flip with no user/system outcome |
| **FAIL — too large** | Entire parent feature / multi-surface epic → **split before L2** |

## UI work: cut by journey

One task is **one step of a journey, from screen to data**: the screen or region, its states, the logic, the data, the events and the tests. Steps come from `ux-flow.md`.

| Verdict | Example |
|---------|---------|
| **PASS** | “Guest pays: payment form, order call, refused payment, `checkout_completed`” |
| **FAIL — layer** | “All checkout endpoints”, then “all checkout screens” → nothing can be used until the last one lands |
| **FAIL — states later** | One task that collects the error and empty states of several steps → they belong to the task that builds the screen |

**Walking skeleton first.** The first task after the foundation is the thinnest path that runs from the first screen of the primary journey to stored data and back: one case, the happy path, plain but real. Later tasks widen it, one step or one case each; the first one that widens a screen of the skeleton also brings the remaining states of that screen. Work without a UI starts the same way: one input, one real output.

The exception is a part that several steps need and that has to exist first: a foundation part, a migration, a shared adapter.

## Rules

- Map each atom to the pinned requirements it delivers (`requirement_ids`). A task that only prepares names the ids it prepares in `unlocks`.
- If an atom needs more than one PR to review safely, keep one task and let L3 split PRs — do not inflate grain solely for PR size.
- Foundation tasks are allowed when later atoms depend on them ([sequencing.md](sequencing.md) § Foundation first). Every pinned requirement has a task that delivers it; being unlocked is not enough.
