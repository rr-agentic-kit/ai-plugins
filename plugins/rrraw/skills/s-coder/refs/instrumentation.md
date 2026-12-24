# instrumentation

**Owner:** How product events are sent from code.

**Load when:** The change sends or changes product events, or the task has **Emits** that are not `n/a`.

**Does not:** Define events, properties or `pii_class` (`refs/planning/measurement.md`). Cover logs, metrics and traces for operations ([observability.md](observability.md)). Test them (`skills/s-tester/refs/emit-tests.md`).

## Where the names come from

| There is | Take |
|----------|------|
| `metrics.yaml` (`docs/rr/{track}/requirements/`) | Name, properties and types exactly as written there: all of them, none added. **Emits** of the task says where each one is sent |
| No `metrics.yaml` | The naming and the properties that the repo's events already have. No events yet → `object_action` in snake_case, past tense, and only the properties somebody asked for |

An event or a property is missing or wrong in `metrics.yaml` → do not repair it in the code. Send what is written, and name `rr-requirements --measure` at the end.

A row with the event `none` sends nothing: check that the data source it names exists and is filled.

## One seam

Every product event goes through one function, `track(event, properties)`.

- **The repo has such a function, or calls a provider directly** → use what is there. No second way beside it. Moving direct calls behind a seam is a change of its own.
- **Neither** → write the seam: `track`, and behind it one sink that can be replaced. Only the sink knows the provider.
- **No provider chosen yet** → the sink writes a structured log line. The choice stays open and is not made here.
- **A test sink** keeps the events in a list, so that a test can read what was sent.
- Client and server each have their own `track`, with the same names.

## Rules

- **Send at the product fact,** where it is known to be true: after the payment was accepted and stored, not when the button was clicked. The side that knows the fact sends it, and only that side.
- **Once per fact.** A retry, a re-render, a double click or a message that is delivered twice sends nothing new. Tie the call to the change of state, not to the call that asked for it.
- **After the commit.** Inside a transaction that is still open, a rollback takes the fact back but not the event, and the next try sends it again. A crash between commit and `track` loses the event: that is accepted, unless the task says that every one must count.
- **Never in the way of the person.** An error or a slow provider in `track` does not fail, block or delay the action. A sink that uses the network queues the event and handles its own errors.
- **Personal data:** no property beyond the listed ones, no free text, no whole objects. For `personal` and `sensitive`, the log sink writes the property names without the values.
- **Consent:** where the product asks for it, the seam checks it, so that no caller can forget. The product has none, and the `pii_class` of an event is `pseudonymous` → send as planned, and say so at the end. `personal` or `sensitive` → the log sink only, no provider, until a person confirms it. Do not invent a consent dialog.
- **Not an operational log.** The rules about noise in [observability.md](observability.md) do not apply to the log sink; the ones about secrets and personal data do.

## Example

The event `checkout_completed` of `refs/planning/measurement.md` § Example. The seam, in TypeScript:

```ts
type ProductEvents = {
  checkout_completed: { is_guest: boolean; platform: string; buyer_id: string }
}
type Track = <E extends keyof ProductEvents>(event: E, properties: ProductEvents[E]) => void

// Fits events whose pii_class is none or pseudonymous. For the others log only the property names.
let sink: Track = (event, properties) => logger.info({ event, properties }, 'product_event')
export const setSink = (next: Track) => { sink = next } // provider at start-up, a list in tests

export const track: Track = (event, properties) => {
  try {
    sink(event, properties) // an async sink catches its own rejections: this try does not see them
  } catch (error) {
    logger.warn({ error, event }, 'product event not sent')
  }
}
```

A place that sends it, in Python. `mark_paid` returns `False` when the order was paid before, so a payment message that arrives twice is counted once:

```python
def on_payment_accepted(order: Order) -> None:
    if not orders.mark_paid(order.id):
        return
    track(
        "checkout_completed",
        {
            "is_guest": order.is_guest,
            "platform": order.platform,
            "buyer_id": order.buyer_id,
        },
    )
```

## Done when

- Each event of the task is sent once, in the place under **Where**, with every property and no other
- With a seam: the provider is named in one file or nowhere, and with a sink that throws the action of the person still succeeds
- Without one, in a repo that calls its provider directly: no new way of sending was added
