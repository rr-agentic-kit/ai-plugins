# workbench

**Owner:** Which component workbench fits a stack, which stories have to exist, and how `--evaluate` uses them.

**Load when:** `--plan`; `--evaluate` and `--inventory` when the project has a workbench.

**Does not:** Install or configure it, or write stories. That is implementation work.

A workbench shows each component alone, in every state, without the app around it. That is the cheapest way to see states the app rarely reaches.

## Choose

A workbench in the repo wins; do not add a second one. Otherwise propose one that supports the framework version in use, and check that it is still maintained:

| Workbench | Frameworks | Accessibility checks | Fits when |
|-----------|------------|----------------------|-----------|
| Storybook | React, Vue, Svelte, Angular, web components and more | Addon `@storybook/addon-a11y` (axe) | Default. Broadest support; interaction tests and docs in one place |
| Ladle | React with Vite | Built in (axe), turned on in its config | React only, and start-up time matters more than addons |
| Histoire | Vue, Svelte, React, with Vite | Plugin `@histoire/plugin-a11y` (axe), a 1.0 beta in 2026: check that it supports the installed version, else run axe against the story pages | Vue or Svelte with Vite, and a lighter tool is wanted |

Mobile native or another stack: use its own preview tool. None at all → a plain page in the app, not shipped to users, that renders the same matrix.

The stories can move to another tool with little work, so the choice is reversible: take the default and list it.

## Stories

- One story per **component × state** that applies. States come from the state matrix in `structure.md`; controls add hover, focus, disabled, invalid and busy.
- Name them `<Level>/<Component>/<State>`, for example `Pattern/PaymentForm/Error`, so that a missing state is visible in the list.
- Use fixed data: no network, clock or random values. Add one story with very long text and one with many items.
- Primitives from an unchanged component kit need no stories. Wrapped or restyled ones do.
- A component is done when its stories are.

## Use in `--evaluate`

1. Compare the stories with the state matrix. A missing one is a state nobody has seen: evaluate it in the app, or report check 2 as a miss.
2. Run the accessibility checks on every story in scope and put violations into the report under their SC number.
3. Walk interactive stories with the keyboard.

In Storybook, `parameters.a11y.test` decides what a violation does in a test run: `'error'` fails it, `'todo'` only warns in the Storybook UI, `'off'` skips it. A green run with `'todo'` or `'off'` is no proof.

## Done when

- `--plan`: `structure.md` names the workbench and the stories each new component needs
- `--evaluate`: each component in scope has its missing stories listed and its accessibility run recorded, or `not run`
