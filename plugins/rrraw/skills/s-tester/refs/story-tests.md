# story-tests

**Owner:** Tests that run on workbench stories: interaction, accessibility, states.

**Load when:** The repo has a workbench and the diff adds or changes a component or a story, or the task named in the brief or the step plan has **Stories** that are not `n/a`. From [executors/assess.md](executors/assess.md) and [executors/write.md](executors/write.md). Not with the base heuristics.

**Does not:** Say which stories have to exist (`skills/s-ux/refs/workbench.md` § Stories) or how to write them (`skills/s-coder/refs/workbench.md`). Set up a workbench or a test runner. Walk a journey: `skills/rr-builder/refs/ux-validate.md`.

## What a story proves

| Test | Proves |
|------|--------|
| The story renders | The state can be shown without an error. Nothing about its content |
| Assertions in the story | What the person sees and can reach in this state |
| Interaction in the story | A click or a key does what it should in this component |
| Accessibility check of the story | The rules of the tool hold in this state. What a green run is worth: `skills/s-ux/refs/workbench.md` § Use in `--evaluate` |

- **A snapshot of the markup proves none of these.** It fails with every change and says nothing about the state. Do not write one, and do not count one as cover.
- Query by role and by name, as the person finds things, not by class or test id.
- Use the keyboard for at least one interaction of each control that is new.
- For an error state, assert the message, its place at the field, and that the input is still there.

## Story or component test?

| Take | When |
|------|------|
| Interaction in a story | The state is worth looking at anyway, and the behavior is one or two steps in this component |
| Component test ([test-types.md](test-types.md) § Component Tests) | Many inputs for one rule, callbacks and their arguments, timers; or the repo does not run stories in CI |
| Integration or E2E | More than one screen, routing, real data |

Not the same behavior in two of them. A repo that has no command to run stories as tests: write a component test, and do not add a runner on the side.

## Example

Storybook 9 or later. The story `Pattern/PaymentForm/Error` gets its assertions:

```tsx
import { expect } from 'storybook/test'

export const ErrorState: Story = {
  name: 'Error',
  args: { ...Filled.args, error: 'refused' },
  play: async ({ canvas, userEvent }) => {
    const card = canvas.getByRole('textbox', { name: 'Card number' })
    await expect(card).toHaveAccessibleDescription('Your card was refused. Try another one.')
    await expect(card).toHaveValue('4242 4242 4242 4242')

    await userEvent.tab()
    await expect(card).toHaveFocus()
  },
}
```

## In an assessment

| Found | Signal |
|-------|--------|
| A story of the task is missing, or no run renders it | `missing_coverage` |
| New interactive behavior that neither a story nor a component test covers | `missing_coverage` |
| Only a snapshot | `weak_assertion` |
| The accessibility check is switched off, or cannot fail the run | `weak_assertion` |

- A story with assertions that a command of the repo runs is a test of its component: no `missing_test` for that component.
- A signal goes on the path of the component, never on that of the story. Only the story changed, so that the component is not in `production_files` → add it there and score it too, or the counts of `reconcile_missing.py` do not add up. The story file itself is `non_testable`, category `fixture` ([coverage-exclusions.md](coverage-exclusions.md)); its component is not.
- The runner could not start here → say `not checked`, with the reason. Never report the stories as passed.
