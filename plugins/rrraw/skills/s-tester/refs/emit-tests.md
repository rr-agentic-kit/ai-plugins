# emit-tests

**Owner:** Tests that a product event is sent as specified.

**Load when:** The diff adds or changes a product event, or the task named in the brief or the step plan has **Emits** that are not `n/a`. From [executors/assess.md](executors/assess.md) and [executors/write.md](executors/write.md). Not with the base heuristics.

**Does not:** Define events (`refs/planning/measurement.md`) or how they are sent (`skills/s-coder/refs/instrumentation.md`). Test operational logs and metrics.

## What a test asserts

Do what causes the product fact, then read what the test sink of the seam received.

| Assert | So that this is noticed |
|--------|-------------------------|
| The name | A typo, or a renamed event |
| Each property, with its value and its type | A missing or empty property, `"true"` instead of `true` |
| No property beyond the listed ones | Personal data that nobody planned to send |
| How often: once per fact | Double counting |
| Nothing, when the fact did not happen: refused, invalid, cancelled | A count that is too high |
| Nothing new on a retry, a second delivery or a re-render, where the code can get one | The same |

Once for the seam, not per event: with a sink that throws, the action still succeeds.

- **Expected values** come from `metrics.yaml`, or from the task when that file is not there. Without both, from the request. Write them out in the test. Importing the constant that the code uses proves nothing.
- **Comparing the whole list of properties** is the contract here. It is no `over_assertion`.
- **Level:** the lowest one where the product fact is real. For an event sent after a write to the database that is mostly the integration test that exists already: add the assertion there.
- **Do not mock the provider's SDK.** Replace the sink. A repo without a seam that calls a provider directly: use the double it has, else stop the request at the network edge and read its body. Nothing is sent to a real provider.
- **Event `none`:** the test shows that the data source holds what the formula needs after the fact.

## Example

pytest, for `checkout_completed` of `refs/planning/measurement.md` § Example. `sent` is a fixture that puts a list behind `track`:

```python
def test_accepted_payment_is_counted_once(sent, guest_order):
    on_payment_accepted(guest_order)
    on_payment_accepted(guest_order)  # the provider delivers twice

    assert sent == [
        (
            "checkout_completed",
            {"is_guest": True, "platform": "web", "buyer_id": guest_order.buyer_id},
        )
    ]


def test_refused_payment_is_not_counted(sent, guest_order):
    on_payment_refused(guest_order)

    assert sent == []
```

## In an assessment

| Found | Signal |
|-------|--------|
| An event in scope that no test asserts | `missing_coverage`; `high` when the task lists it |
| Only "was called", or only the name | `weak_assertion` |
| Nothing for the case in which it must not be sent | `missing_coverage` |
| Expected name taken from the code under test | `weak_assertion` |

Which events a review of one step looks at: `skills/s-review/refs/emits-check.md` § Which events.
