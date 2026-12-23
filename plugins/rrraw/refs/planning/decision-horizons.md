# decision-horizons

**Owner:** Which decisions to ask about, when, and who decides; the backlog `docs/rr/decisions.yaml`.

**Load when:** About to ask the user a question that settles a decision; about to pick a value or a design nobody specified; adding or settling a backlog entry; starting work that a backlog entry may block.

**Not for:** clarifying unclear input (the skill's `goal-anchor.md`), risk acceptance and freeze gates ([challenge-layers.md](challenge-layers.md)), or why a decision holds ([decision-ledger.md](decision-ledger.md)).

## Procedure

1. Read `docs/rr/decisions.yaml` if it exists. **Done when:** you know whether the decision is already there.
   - `decided`: use `chosen`; do not ask again without new evidence.
   - `open` or `assumed`: keep the entry and go to step 3; the current horizon may have moved.
2. Set class, `due`, decider and approval from the tables below. **Done when:** every field of the entry has a value.
3. Apply the ask rule. When it holds, set the entry to `open`, and ask if you are its `owner_skill` or your current work depends on the answer. **Done when:** the decision is asked, left `open` for its owner, or its default is recorded.
4. Write the entry and run `sh scripts/validate_planning.sh <area dir>`. **Done when:** no `DECISIONS_*` error.
5. At close, list the `assumed` entries of this run under "assumed defaults (change anytime)". **Done when:** the user can see each default and its id.

## Classes

| `class` | What it is | Examples |
|---------|------------|----------|
| `structural` | Shapes how the code is organized | Stack, library vs build, data boundaries, auth model, token/component architecture |
| `parametric` | A value behind a seam: changing it touches one place | Token values, timeouts, retries, names, copy |
| `evidence` | Needs real use to answer | Anything settled by dogfood or canary metrics |

Class unclear → ask what changes in the code if the answer flips. One value: `parametric`. Module boundaries or data shape: `structural`.

## Horizons

The track's posture selects the set. Order is left to right. `due` is the horizon that cannot be reached without the decision.

| Posture | Horizon | It is reached when |
|---------|---------|--------------------|
| `greenfield` | `H0` skeleton | The thinnest end-to-end path runs |
| | `H1` dogfood | The team uses it for its own work |
| | `H2` MVP | The first outside users get value from it |
| | `H3` go-live | It is open to every intended user |
| `brownfield` | `B0` characterize | Tests or metrics pin today's behavior |
| | `B1` dark | The new code is deployed and no user depends on it |
| | `B2` canary | A small share of real use runs on it |
| | `B3` GA | All use runs on it |
| | `B4` cleanup | The old path and its flags are gone |

**Current horizon:** the first horizon of the set that the track has not reached yet. No code for the track: `H0` or `B0`.

**Posture:** record it once per track under `postures`, with the track's first entry. Take it from the first source that exists:

1. The user-confirmed `project_posture.existence` in `session-state.json`: `greenfield` → `greenfield`, `existing` → `brownfield`.
2. The posture token that **s-prepare** detects for a slice (`skills/s-prepare/refs/sequencing.md`):

| s-prepare token | Record |
|-----------------|--------|
| `greenfield`, `brownfield` | The same |
| `docs_ahead` | `brownfield` when a running system already exists, else `greenfield` |
| `conflict` | Nothing. Resolve the conflict first |

A slice token that differs from the recorded posture does not change it: a new surface in an existing product is still on a `brownfield` track. Change a track's posture only when the user confirms it, and then give all its entries a new `due`, and the KPIs and events of its `metrics.yaml` too ([measurement.md](measurement.md)).

## Decider and approval

More than one row can fit. Take the first that does, in the order `evidence`, a role, `user`, `agent`. A role fits only when someone other than the user holds it in this project.

| `decider` | Decides | `approval` |
|-----------|---------|------------|
| `agent` | Anything parametric or reversible | `notify`: act, then list it |
| `user` | Product-facing, or structural and irreversible | `confirm`: pick from options |
| a role: `tech-lead`, `sre`, `owning-team`, `designer` | What that role is accountable for | `confirm`: write a short brief (question, options, recommendation, date needed) and block only the tasks that depend on it |
| `evidence` | A metric threshold with a named owner | `confirm`: the owner, once the metric is in |

`evidence` has no field for the threshold or the owner: name both in `question`, or in the rationale that `rationale_ref` points to.

## Ask rule

Ask only when **all three** hold:

1. `class` is `structural`.
2. `due` is at or before the current horizon.
3. A wrong default is expensive to reverse.

Otherwise propose a default, record it as `assumed`, and list it under "assumed defaults (change anytime)". The decider has the final word at any time; the ask rule only says whether to interrupt now.

**Codename rule:** product names and public naming are `parametric`. Work proceeds under a codename; never block on a name.

## Pick from options

Give 2–3 options, the recommended one first, and say what each one implies (cost, what it rules out, how hard it is to reverse).

**Delivery channels:** follow the skill's effective `question_mode` when it has one ([challenge-layers.md](challenge-layers.md)). Otherwise prefer `AskQuestion`, and when the tool is missing, ask the same options as a numbered list in chat. When nobody can answer (an autonomous run), do not stall: leave the entry `open`, continue with the work that does not depend on it, and name it at close.

## File

Path: `{PROJECT_ROOT}/docs/rr/decisions.yaml`. One per project, shared by all tracks and never copied when a track opens. Always YAML. Created with its first entry. Schema: [schemas/decisions.schema.json](schemas/decisions.schema.json).

Skill-owned: skills write it, Task agents (compose, research, challenge) never do. Any skill may add an entry. `owner_skill` is the skill that has to settle it, which may not be the one that added it.

| Field | Rule |
|-------|------|
| `id` | `dec-NNN` (the session log uses `d-NNN`), next free number across all tracks, never reused |
| `question` | One decision, as a question |
| `class`, `due`, `decider`, `approval` | Tables above |
| `default` | The recommended answer; work runs on it while the entry is `assumed`. String, number or boolean |
| `chosen` | The outcome. `null` while `open` or `assumed` |
| `reversible` | `false` when undoing it later means a rewrite, a data migration or a broken public contract |
| `status` | See below |
| `track` | Quoted, e.g. `"0.1"`; must have a posture |
| `owner_skill` | See above |
| `rationale_ref` | Optional; leave the key out when there is none. `{area}#r-NNN` resolves to `docs/rr/{track}/{area}/_state/decision-ledger.yaml` of the entry's `track` |

All fields except `rationale_ref` are required, and no others are allowed.

### Example

```yaml
version: 1
postures:
  "0.1": greenfield
  "0.2": brownfield
decisions:
  - id: dec-001
    question: "Can someone without an invite create an account?"
    class: structural
    due: H0
    decider: user
    approval: confirm
    default: "no, invite only"
    chosen: "no, invite only"
    reversible: false
    status: decided
    track: "0.1"
    owner_skill: rr-requirements
    rationale_ref: requirements#r-014
  - id: dec-002
    question: "What is the product called?"
    class: parametric
    due: H3
    decider: user
    approval: confirm
    default: "bluebird"
    chosen: null
    reversible: true
    status: assumed
    track: "0.1"
    owner_skill: rr-discovery
  - id: dec-003
    question: "Which regions may store customer data?"
    class: structural
    due: B1
    decider: sre
    approval: confirm
    default: "eu-west-1 only"
    chosen: null
    reversible: false
    status: open
    track: "0.2"
    owner_skill: rr-planner
  - id: dec-004
    question: "Raise sync retries from 3 to 5? Yes if canary sync failures stay above 1% for a week. Owner: payments lead."
    class: evidence
    due: B2
    decider: evidence
    approval: confirm
    default: 3
    chosen: null
    reversible: true
    status: assumed
    track: "0.2"
    owner_skill: rr-planner
```

### Status

| `status` | Meaning | Next |
|----------|---------|------|
| `open` | Not settled. Tasks that depend on it wait | `assumed`, `decided`, `superseded` |
| `assumed` | Work proceeds on `default` | `open` when the ask rule starts to hold, `decided`, `superseded` |
| `decided` | The decider settled it; `chosen` holds the outcome, also when it equals `default` | `superseded` |
| `superseded` | Replaced or no longer relevant | Final |

The user's answer sets the status:

- Picks an option, or accepts the default, also "for now": `decided`, with that value in `chosen`.
- Someone other than the listed decider settled it: put them in `decider`.
- Postpones: `assumed`, with `due` moved to the later horizon the user agrees to. Do not ask again before it.

To change a `decided` entry, set it to `superseded` and add a new entry with a new id. Never delete an entry.

## Boundary with the ledger and the session log

| File | Holds |
|------|-------|
| `docs/rr/decisions.yaml` (this ref) | What to decide, when, who decides, and the outcome |
| `{area}/_state/decision-ledger.yaml` ([decision-ledger.md](decision-ledger.md)) | Why: evidence, rationale graph, `flips_when` |
| `{area}/_state/session-state.json` `decisions[]` (`goal-anchor.md` of the skill) | What the user said in this session, as a log |

Point from an entry to its reasons with `rationale_ref`; do not write reasons into the backlog. When the user settles a backlog entry, log the answer in `decisions[]` as usual, name the `dec-NNN` id in its `text`, and update the entry. For a `decided` entry the backlog wins over the log. When the log already answers an `open` or `assumed` entry, settle the entry from it and do not ask.

## Validator surface

`validate_planning.sh` checks the whole file on every run for an area under `docs/rr/{track}/`. No file, no issue. All codes are errors.

| Code | Meaning |
|------|---------|
| `DECISIONS_PARSE` | Not valid YAML |
| `DECISIONS_SCHEMA` | Breaks the schema: missing, unknown or badly typed field, value outside its list. Reported alone; the codes below run once the format is right |
| `DECISIONS_DUPLICATE_ID` | Two entries share an `id` |
| `DECISIONS_POSTURE` | The entry's `track` is not in `postures` |
| `DECISIONS_DUE` | `due` is not a horizon of the track's posture |
| `DECISIONS_CHOSEN` | `decided` without a `chosen`, or `open` / `assumed` with one |
| `DECISIONS_RATIONALE` | `rationale_ref` does not resolve |

Whether the class, default, decider or approval is well chosen is judgment, never a script FAIL.
