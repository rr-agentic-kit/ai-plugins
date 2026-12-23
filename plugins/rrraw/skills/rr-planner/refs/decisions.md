# decisions

**Owner:** How this skill finds, asks and records design decisions; the triage of design notes.

**Load when:** Before any question that settles a decision, in every stage; `--decisions`.

**Does not:** Define classes, horizons, deciders, the ask rule or the entry format: `refs/planning/decision-horizons.md`.

## Whose decisions

This skill settles entries with `owner_skill: rr-planner`. Older projects also have `s-prepare` there: treat it the same. **s-prepare** settles what is left when a task needs it. An entry of `rr-requirements` or `rr-discovery` is a product decision: name it and route it; do not answer it here.

## Procedure

`--decisions` runs all steps. Another stage that meets a choice starts at step 3.

1. **notes** — Triage § Design notes. Done: every note is read.
2. **due** — Take the track's `open` and `assumed` entries, and apply the ask rule again to the `assumed` ones, reading *current horizon* as the `horizon` of the payload. List what is `open` and due at or before it: id, question, due, decider, what it blocks. Then name, without asking: due `evidence` entries with the metric and the owner who reads it, entries that are due later, and those of other skills. Nothing due → say so and go to step 6. Done: the user sees what is due and why now.
3. **ask** — Rounds of at most three, first what blocks the most work. Each as in `refs/planning/decision-horizons.md` § Pick from options. Done: each has an answer, or nobody can give one.
4. **record** — Write `chosen` and `status`; set `decider` when someone else settled it (that ref, § Status). Put the settled design where implementers look, and handle tasks that were written on another default: `skills/s-prepare/refs/tech-decisions.md` § Settle a topic. Done: `sh scripts/validate_planning.sh docs/rr/{track}/requirements` shows no `DECISIONS_*` error.
5. **refresh** — In `solution-brief.md` and `brief.md`, when they exist, update the decision lists and every row that rests on the entry. Done: they match the backlog.
6. **close** — List what was settled, what stays `open` with its decider, and the assumed defaults. Done: listed.

## Nobody can answer

Leave the entry `open`, go on with the work that does not depend on it, and name it at close. For a decider who is not in the conversation, add the brief that person needs: the question, the options with what each implies, the recommendation, what is blocked, and the date it is needed by. The user may decide instead; then they are the `decider`.

## Design notes

`docs/rr/inbox/tech.md` holds design ideas that came up before there was a plan. For each note without a mark:

| The note is | Do |
|-------------|----|
| A choice that somebody has to make | Add a backlog entry with `owner_skill: rr-planner`, or find the one that already asks it. Append `→ dec-NNN` to the note |
| Already answered by the constitution, an ADR, a delta or the code | Append `→` and the file |
| A product requirement | Leave it, and name it for `rr-requirements --intake` |
| An idea without a choice | Leave it |

Do not delete or reword a note.
