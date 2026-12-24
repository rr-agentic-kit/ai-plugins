# shape

**Owner:** The **shape** stage: which **s-ux** runs a scope needs, and when their output still fits.

**Load when:** **shape** stage.

**Does not:** Define UX files or their content (**s-ux**), or the foundation parts ([foundation.md](foundation.md)).

## Procedure

1. **scope** — No `solution-brief.md` for the track → run the **assess** stage first. Decide whether the scope has a UI ([foundation.md](foundation.md)). It has none → skip step 2, say so, and go to step 3. Done: UI or not.
2. **structure** — Load `skills/s-ux/SKILL.md` once per run of this table, in this order. Pass the slice, the posture, the horizon and the question rounds of [decisions.md](decisions.md).

   | Run | When |
   |-----|------|
   | `--inventory` | Brownfield, and `inventory.md` is missing or older than the UI code |
   | `--plan --slice <slice_id>` | A frozen slice |
   | `--plan` | No slice |

   Done: `structure.md` covers the scope, and with a slice `ux-flow.md` exists.
3. **foundation** — Give each part a status per [foundation.md](foundation.md) and write § Foundation. Take the tokens, the navigation and the workbench from `structure.md`. Record a choice that nothing settles yet; ask only when the ask rule holds. Done: that ref's § Done when holds.
4. **close** — Pass on what s-ux returned: open choices with their decider, assumed defaults, its note about optional skills. Done: nothing it returned is lost.

## Still fits

| File | It is out of date when |
|------|------------------------|
| `inventory.md` | `git log --oneline <commit>..HEAD -- <UI paths>` prints a line. `<commit>` is in its frontmatter, the UI paths are those it cites. Commit unknown to git → out of date |
| `structure.md` | Its `prd_rev` differs from the PRD, or a user-facing feature in scope has no screen |
| `ux-flow.md` | Its `prd_rev` differs from the PRD, or a requirement of the slice that a person meets on a screen is in no **Checks** of its Experience AC, or a **Checks** cites one that the slice no longer has |

`structure.md` and `ux-flow.md` are also out of date when an entry of `docs/rr/decisions.yaml` that they cite is `superseded`, or has another value than the one they apply.

A `prd_rev` of `"?"` proves nothing: compare the cited items. Both files are there and fit → do not load s-ux for them.
