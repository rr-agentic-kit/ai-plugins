# workbench

**Owner:** How stories are written in code.

**Load when:** The change adds or changes a component and the repo has a workbench, or the task has **Stories** that are not `n/a`.

**Does not:** Choose a workbench, or say which stories have to exist and how they are named (`skills/s-ux/refs/workbench.md` § Stories). Test interactions in a story (`skills/s-tester/refs/story-tests.md`).

## Procedure

1. **list** — Take the stories from the task's **Stories**. Without a task: one per component × state that the change adds or changes, by the rules of `skills/s-ux/refs/workbench.md` § Stories. Done: a list of names.
2. **place** — Put the file where the repo has its stories. It has none yet → next to the component. Done: one story file per component.
3. **write** — § Rules. Done: every name of the list exists.
4. **run** — Build or start the workbench with the script of the repo and open the stories you wrote, with their accessibility check. No browser here → run the build and the check from the shell if the repo has a command for it. Done: each story rendered and was checked, or you say which was not, and why.

**No workbench in the repo:** do not install one on the side. It is a task of its own (`skills/rr-planner/refs/foundation.md` § Parts). Build the component, and say at the end which stories are missing. Only a task that says to set it up does so.

## Rules

- **A state comes in through inputs:** props, slots, a provider or a store with fixed content. A state that can only be reached by clicking, waiting or breaking the network shows a missing input: add it to the component. Not for what the browser owns, such as hover and focus: set those in the story, by its interaction or the tool's own means, and add no prop for them.
- **Fake data at the edge,** where the component gets it: the request, the provider, the clock. Do not mock the component's own modules.
- **Same picture every time:** fixed dates, ids and texts, no random values, no live network. An animation that never ends is stopped in the story.
- **No logic in stories.** Two stories that share data share a constant, not a helper with branches.
- **Production code does not import from a story file,** and stories do not reach the shipped bundle.
- **Accessibility:** a violation has to fail the run. What a green run proves, and with which setting it proves nothing: `skills/s-ux/refs/workbench.md` § Use in `--evaluate`. A rule that is switched off for one story has the reason next to it.
- **A component that changed** has its stories changed in the same commit. A state that is gone takes its story with it.

## Example

Storybook, React. A repo that writes its stories in another format keeps that one. The names in the sidebar are `Pattern/PaymentForm/Filled` and `Pattern/PaymentForm/Error`:

```tsx
import type { Meta, StoryObj } from '@storybook/react-vite'
import { PaymentForm } from './PaymentForm'

const meta = {
  title: 'Pattern/PaymentForm',
  component: PaymentForm,
  args: { amount: '42.00 EUR', onPay: () => {} },
  parameters: { a11y: { test: 'error' } }, // better once for all, in the preview file
} satisfies Meta<typeof PaymentForm>
export default meta

type Story = StoryObj<typeof meta>

export const Filled: Story = { args: { cardNumber: '4242 4242 4242 4242' } }

// `Error` would hide the global of that name, so the story gets its name here.
export const ErrorState: Story = {
  name: 'Error',
  args: { ...Filled.args, error: 'refused' },
}
```

Elsewhere the same idea has another form: one exported component per state in Ladle, a `<Variant title="Error">` in Histoire, a named `#Preview` in SwiftUI, a function with `@Preview(name = "Error")` in Compose.

## Visual regression

Comparing screenshots between versions is not set up here. The choice of tool is `parametric` and due at `H2`, on a brownfield track at `B2` (`refs/planning/decision-horizons.md`).

## Done when

- Every story of the list exists, renders and passed its accessibility check, or is named as not checked
- No story needs a network or the time of day to show its state, and none but hover and focus needs an interaction
