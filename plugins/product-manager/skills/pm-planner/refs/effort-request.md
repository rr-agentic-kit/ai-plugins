# effort-request

**Owner:** The short brief PM sends engineering to get RICE **Effort** for a feature, and how the answer is recorded. Effort is an engineering-sourced input — PM never estimates it.

**Load when:** A feature is scored on R×I×C and its Effort is pending; engineering answers a request; pre-freeze when a selected item lacks an Effort source (`SLICE_REFUSED: effort_unsourced`).

**Does not:** Size, design, or plan the build. Does not pick technology or write engineering's Done-when. Does not block Plan body work — features rank on R×I×C with “Effort pending (eng)” meanwhile.

## Request format

One request per feature (batch several in one message when convenient). Keep it to what engineering needs to size; link, do not paste.

| Field | Content |
|-------|---------|
| **Feature** | Id + title (`PRD-n`) + link to `features/<feature-id>.md` |
| **User value** | Who it serves and why now — one or two sentences, cites `goal_ref` |
| **UX-shape** | Flows, surfaces, user-visible states (from the feature brief) — or `n/a` + reason |
| **Constraints** | Product-facing properties and constitution rows that bind it (“data stays in the EU”, “works offline”) — never a chosen mechanism |
| **Open questions** | Product unknowns plus any parked items from `docs/pm/eng-handoff.md` that affect size |
| **Ask** | A relative size in engineering's own unit **and** a confidence (`low` / `medium` / `high`); optional note on what drives the size |

## Recording the answer

| Where | What |
|-------|------|
| Item `_effort_:` | The value engineering gave, unchanged |
| `slice-brief.yaml` `effort_sources:` | Item id → `eng:<who>/<YYYY-MM-DD>` (who answered, when) |
| Feature brief **Consequences** | Engineering's size note only when it changes a product decision (e.g. a cheaper UX-shape chosen) |
| `docs/pm/eng-handoff.md` | Engineering's open questions back to PM, or assumptions they sized against |

Low confidence is a valid answer — record it and let RICE Confidence reflect it; do not re-estimate. A new answer supersedes the old one with a new date in the source.

## What PM must NOT do

- Guess, pre-fill, or “sanity-adjust” an Effort number, or infer one from similar features
- Propose technology, architecture, or an implementation approach in the request
- Write engineering's Done-when, tasks, or acceptance tests — product AC stays WWAS on the PRD
- Freeze a slice with any selected item lacking an `eng:` source

## Done-when

- Every scored feature has either an engineering-sourced `_effort_:` with provenance, or an open request and “Effort pending (eng)”
- Requests carry user value + UX-shape + constraints + open questions, and no mechanism
- Selected items at freeze all have `effort_sources` entries
