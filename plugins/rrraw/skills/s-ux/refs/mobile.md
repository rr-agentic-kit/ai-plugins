# mobile

**Owner:** What small screens, touch and unreliable networks change.

**Load when:** `--plan` or `--evaluate`, and the scope includes touch devices or small screens. For a web product that is the default, unless the PRD excludes them.

**Does not:** Cover zoom, reflow, or the minimum target size for conformance ([wcag-floor.md](wcag-floor.md)).

## Touch

- Aim for targets of about 44 by 44 CSS px, larger than the conformance minimum. A small icon may keep its size when the area that reacts is bigger.
- The whole visible control reacts, including the label of a checkbox and the full row of a list that looks tappable.
- Keep space between neighbors, and most of all beside a destructive action.
- Nothing depends on hover. What a tooltip says must be reachable by tap, or be on the screen.

## Reach

- Put the primary action and frequent navigation where a thumb gets to with one hand: the lower part of the screen. Rare and destructive actions can sit farther away.
- A fixed bottom bar respects the safe area of the device and never covers content, the focused field or a message.
- When the on-screen keyboard is open, the active field and the way to submit stay visible.

## Gestures

- Every gesture has a visible control that does the same: swipe to delete and a delete button, pinch and zoom buttons, drag to sort and move up / move down.
- Do not take over gestures of the system or the browser, such as the edge swipe for back.
- A gesture that changes data offers undo.

## Breakpoints

- Set a breakpoint where the content breaks: lines get too long, columns too tight, a toolbar wraps. Do not start from a list of devices.
- Start from the narrow layout and add. Let grids and wrapping do the work between breakpoints.
- Let a component adapt to its container, so that it works in a side panel and on a full page.
- Test just below and just above each breakpoint, not only on two devices.

## Reflow

| On a wide screen | On a narrow one | Watch out |
|------------------|-----------------|-----------|
| Side navigation | Bottom bar for up to five main areas; a menu for the rest | The current place stays visible |
| List beside detail | List, then detail as its own view | Back returns to the same place in the list |
| Table to look things up | One block per row with the two or three fields that matter | The rest is one tap away, not gone |
| Table to compare | Table that scrolls inside its own area, first column fixed | Say that there is more to the side |
| Form in columns | One column | Order of fields still makes sense |
| Dialog with a lot in it | Full-screen view | One clear way to close, input kept |
| Toolbar | The main action, the rest in a menu | Same names as on the wide screen |

Hiding something on small screens is a product decision, not a layout fix. Check it against the journeys.

## Offline and slow networks

- Decide per primary task: works offline, can be read offline, or needs a connection. Write it into the offline column of the state matrix.
- Do not lose typed input when a request fails or the app goes to the background.
- Retry reads by themselves with growing pauses. Retry a write only when repeating it is safe.
- Changes that wait to be sent are visible as waiting. On a conflict, show both versions; do not overwrite silently.

## Perceived performance

- Show the structure of the screen first, then fill it. Reserve space for images and late content.
- React to a tap at once, even when the result takes longer.
- Load what the first view needs and postpone the rest.
- Measure on a mid-range phone and a throttled network. A developer laptop proves nothing.

## Before a release

- [ ] Primary task done on a real phone, with one hand
- [ ] Both orientations, and the largest text size of the system
- [ ] On-screen keyboard open on every form
- [ ] Network throttled, and cut in the middle of a save
- [ ] App or tab put in the background halfway through the task, then resumed
- [ ] Each gesture also done through its control

For dogfood, the narrow breakpoint in [dogfood-bar.md](dogfood-bar.md) is enough; this list is for the release.

## Done when

- `--plan`: each screen in scope has its narrow form, and each primary task its offline answer
- `--evaluate`: findings name the device or viewport where they occur
