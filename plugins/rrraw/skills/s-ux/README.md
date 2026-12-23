# s-ux

Plans and checks the structure of a UI, so that a team can use its own product before anyone has picked a color.

## Why

A first version often works and still cannot be used: there is no way back, an error clears the form, and nobody drew the empty state. Repairing that after the screens are built means building them twice.

This skill settles the structure early and leaves the look for later. It has done its job when the team can complete the primary tasks of the product without help and without redoing the UI first.

## What

It covers journeys, navigation, screens, states, components, interaction patterns and the way a layout adapts to small screens. For design tokens it defines tiers and names.

It does not choose token values, colors, fonts or imagery. Those are applied in one task before go-live. It also writes no application code and fixes none of its own findings.

### Verification

`--evaluate` walks through the primary tasks, runs automated accessibility checks and compares the UI with a fixed bar for dogfooding. The accessibility target is WCAG 2.2 AA. A small script measures color contrast.

## Actions

| Mode | Outcome | Pick when |
|------|---------|-----------|
| `--journeys` | `journeys.md`: who wants to get what done, and which tasks matter most | The PRD has features. `rr-requirements` runs this for you |
| `--plan` | `structure.md` for the track. With `--slice`, also `ux-flow.md` for that slice | You are about to build screens |
| `--evaluate` | A report with a verdict and findings by severity | There is a UI, or a change to one, and you want to know if people can use it |
| `--inventory` | `inventory.md`: existing components, patterns and drift | The product already has a UI and new work should fit in |

## When

### Use when

- A feature has requirements, but nobody has said which screens and states it needs
- You want to know what blocks dogfooding
- New work has to match an existing design system

### Avoid when

- You want a visual design, a palette or a brand
- You want requirements or acceptance criteria: `rr-requirements`
- You want UI code written or repaired: `s-coder`
- The product has no user interface

## Philosophy

- **Structure first, look later.** Values sit behind tokens, so changing them touches one place.
- **States are part of the screen.** Empty, loading, error, partial, permission and offline are planned with it.
- **Decisions stay in one place.** The backlog and the feature deltas hold them. The UX files apply and cite them.
- **Few questions.** You are asked only about choices that are due now and hard to reverse. Everything else gets a default that you can change.
- **Not run is not passed.** If there is no app or browser to test with, the report names the checks that it had to skip.

## UX

### Invoke

`/s-ux` with one mode, or a plain request. If the mode is unclear, the skill asks.

### Clarify

Questions come as options with a recommendation. When another skill started the run, that skill's question rules apply.

### Output

`--evaluate` returns its report and does not save it. The other modes write one or two Markdown files under `docs/rr/`.

### Close

You get the open choices, the assumed defaults and, for `--evaluate`, the verdict: `blocked`, `incomplete` or `pass`.

## Constraints

- Manual or path-loaded only (`disable-model-invocation: true`)
- One mode per run
- One critical finding is enough for the verdict `blocked`
- No mode edits source code, the PRD or `slice.yaml`
- Three external UI skills are optional: `frontend-design`, `web-design-guidelines` and `ui-ux-pro-max`. The skill mentions the missing ones once per project, remembers your answer in `docs/rr/config.yaml`, and never installs anything

## Notes

- Runtime: [SKILL.md](SKILL.md) and [refs/](refs/)
- File layout: `refs/planning/output-formats.md`
- Contrast script: `python3 skills/s-ux/scripts/contrast.py --pair '#767676' '#ffffff'`
- The interaction defaults are distilled from the [Vercel Web Interface Guidelines](https://github.com/vercel-labs/web-interface-guidelines)
