# constitution (product standing law)

**Audience: dual** — `refs/planning/doc-standards/dual-audience.md`  
**Owner:** Standing always-load **product** Plan law — human brief + invariant INDEX (Bind/Prevent/Rule one-liners) + Deferred/Inherited. Covers product principles, global UX baseline, and product non-goals.

**Path:** `docs/pm/{track}/plan/constitution.md`  
**Load when:** Always for Plan body / interview-score / research / challenge supporting context.

**Does not:** Hold full decision-lite bodies when sharded under `constitution/invariants/`. Does not own feature-level product/UX decisions (→ `features/<feature-id>.md`). Does not record technology, system design, or engineering policy — those are Engineering handoff (out of PM scope), parked in `docs/pm/eng-handoff.md`.

## Spine test (INDEX)

Record only product decisions that **every feature must honor** — a product principle, a **global interaction / UX baseline** every UI feature follows, or a product-wide non-goal — as **one-liners** in the INDEX.

| Marker | Meaning |
|--------|---------|
| **Binds** | Shared product obligation every feature must honor (product principle or UX baseline) |
| **Prevents** | Forbidden product divergence |
| **Rule** | Named product policy (tone of voice, interaction pattern, accessibility baseline, data-stays-in-region promise, …) |

Also: **Deferred**, **Inherited** (from Discover constraints / business-case).

Global UX baseline enters the INDEX **only** via Bind/Prevent/Rule. Feature-local UX-shape lives in `features/<feature-id>.md`.

## Required sections

| Section | Content |
|---------|---------|
| **Human brief** | Which non-negotiables matter now; feedback needed — plain language, no new IDs |
| **Invariant INDEX** | Bind/Prevent/Rule one-liners (+ Deferred / Inherited). Optional pointers to `constitution/invariants/*.md` decision-lite bodies |
| **Product principles** | Short binding product rules that do not change per feature (may overlap INDEX; keep terse) |
| **Global UX baseline** | Interaction patterns, states, and accessibility expectations every UI feature honors — patterns, not visual specs |
| **Product non-goals** | What the product deliberately will not do across features |

| Do | Do not |
|----|--------|
| Keep INDEX scannable (always-load) | Dump full decision bodies into the always-load file |
| Cite Discover constraints when inherited | Re-open market/viability |
| Point to on-demand shards / feature briefs | Become a second PRD or a component catalog |

Write Human brief last from locked rules — no invented claims. Persist only after `compose-prose` → `humanizer:humanizer`.

## Rev / draft

Frontmatter may carry `doc_rev: "?"` while draft. Slice freeze may pin `constitution_rev`. **Draft ≠ missing:** a draft constitution is still standing law.

## Done-when

- [ ] Human brief reviewable without decoding the full INDEX
- INDEX uses Bind/Prevent/Rule one-liners
- No UX component catalog or technology content posing as standing law
- Feature work references this file instead of copying it
