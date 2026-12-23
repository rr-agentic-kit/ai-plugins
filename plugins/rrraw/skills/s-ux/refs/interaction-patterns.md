# interaction-patterns

**Owner:** Default behavior of forms, focus, loading, confirm vs undo, and feedback.

**Load when:** `--plan`, to choose the project's patterns; `--evaluate`, to judge behavior.

**Does not:** Restate accessibility criteria ([wcag-floor.md](wcag-floor.md)) or touch behavior ([mobile.md](mobile.md)). Prescribes no visual style.

These are defaults. A project may deviate; write the deviation and its reason in `structure.md`.

## Forms

- **Do not gray out submit** while the form is incomplete. An early click shows what is missing; a disabled button explains nothing. While the request runs, block a second submit, and make the request safe to repeat.
- **Validate when it helps:** a field after the person leaves it, the whole form on submit. Do not mark a field wrong while they are still typing it the first time. After an error, clear it as soon as the value is right.
- **Errors sit at the field.** On a failed submit, move focus to the first one. A long form also gets a summary that links to the fields.
- **Accept what people type.** Trim spaces, allow separators in card and phone numbers, then normalize. Do not swallow keystrokes and do not block paste.
- **Help the browser:** the matching input type, input mode and autocomplete purpose. Turn spell checking off for codes, emails and user names.
- **Labels stay visible.** A placeholder shows an example and never replaces the label. The label belongs to the control, so a click on it counts too.
- **Enter submits** a form with single-line fields. In multi-line text Enter makes a new line, and a modifier with Enter submits.
- **Protect work:** warn before leaving with unsaved changes, or save drafts. A failed request never clears the input.

## Focus

| Event | Focus goes to |
|-------|---------------|
| Dialog opens | Inside it: the first useful control, or the title when the text has to be read first. It stays inside until the dialog closes |
| Dialog or menu closes | The control that opened it. When that is gone, the nearest sensible place |
| Item deleted from a list | The next item, else the previous one, else the list heading |
| Navigation inside the app | The heading or main region of the new view |
| Content arrives in the background | Nowhere. Never move focus away from someone who is working |

- Escape closes the top layer only.
- Put focus in a field on load only when the screen has one obvious input and opening it will not raise an on-screen keyboard.

## Loading

- Wait a moment before showing a spinner or skeleton, and once shown keep it long enough to be read. That avoids flicker on fast answers. Both times are `parametric`.
- A skeleton has the shape of the real content, so nothing jumps when it arrives.
- A button that is working keeps its label and adds the progress sign.
- Keep the old content visible while refreshing it, and mark it as updating.
- Seconds: say what is happening. Longer: show progress, let the person leave and tell them when it is done.
- **Optimistic update:** show the result at once when failure is rare and the change is easy to take back. On failure restore the old state and say so. Not for payments or anything that cannot be reversed.

## Confirm or undo

| The action | Do |
|------------|----|
| Can be reversed, by the person or the system | Act at once and offer undo for a while. No dialog |
| Cannot be reversed, or reaches other people or money | Confirm first. Name the object and the effect. The button repeats the verb: "Delete 3 invoices", not "OK" |
| Cannot be reversed and destroys much | Confirm, and make it deliberate: type the name, or a separate step |
| Harmless | Neither |

Dialogs for harmless actions train people to click through the ones that matter.

## Feedback

- Every action has a visible result close to where it happened. Use a toast only for a result whose place is no longer on the screen.
- A message that needs a decision or holds an error does not vanish by itself.
- An error says what happened, what became of the input, and the next step. Offer that step as a control when there is one.
- An empty, failed or refused screen still names something the person can do from there.
- Filters, tabs, pages and open items that someone may share or return to are in the URL. Back restores them and the scroll position.
- Navigation uses links, so opening in a new tab works. Actions use buttons.
- Motion explains a change or is left out. It can be interrupted, and respects the reduced-motion setting.

## Source

Distilled from the Vercel Web Interface Guidelines, https://github.com/vercel-labs/web-interface-guidelines, reworded and limited to the topics above.

## Done when

- `--plan`: `structure.md` names the choice per topic, or says "defaults"
- `--evaluate`: each finding names the topic and the default it breaks, or the project's own choice where there is one
