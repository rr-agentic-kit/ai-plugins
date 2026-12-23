# measurement

**Owner:** How a business metric reaches a feature, a KPI and an event; the PRD **Measurement** section; the file `docs/rr/{track}/requirements/metrics.yaml`.

**Load when:** Writing or repairing Measurement (`--prd`, `--change`, `--intake`, `--measure`); settling `pins.metrics` at slice freeze; planning, building or reading out events of a slice; adding a rollout gate.

**Not for:** choosing the metrics themselves (`rr-discovery`), the analytics provider or the code that emits events (How and Do phases), or horizons and decision classes ([decision-horizons.md](decision-horizons.md)).

## Procedure

1. Read the metrics in `business-case.yaml`, the features in the PRD, `metrics.yaml` if it exists, and the track's posture in `docs/rr/decisions.yaml`. Posture not recorded → record it first ([decision-horizons.md](decision-horizons.md) § Horizons). No `business-case.yaml` yet (solid-subset work before Discover freezes) → take the names from the executive-summary draft, do steps 2–5, and leave steps 6 and 7 until the file exists. **Done when:** you know the metric names, the features and the horizon set.
2. For each feature, name the metrics it moves and drop the decorative links (§ PRD Measurement section). A feature still at `idea` can wait: its reason is `idea; measured when it is specified`. **Done when:** every feature has at least one link or a one-line reason.
3. Propose the KPI of each link, and on a brownfield track the guardrails with the decision to widen (§ Guardrails). A KPI the feature already has keeps its id. **Done when:** every KPI has a value for every field.
4. Take the choices to the user under the skill's existing question rules: ask only where the ask rule holds, as a pick from options. List every other value under the assumed defaults with its KPI id. The table row is the record of such a value; it needs no backlog entry. **Done when:** the user has seen every KPI.
5. Write the PRD section. **Done when:** every feature has a row or a reason.
6. Write `metrics.yaml` to match it, then add the events. **Done when:** every count in a formula has an event that feeds the KPI. A KPI read from data the product already has needs no event; its formula names the source.
7. Run `sh scripts/validate_planning.sh docs/rr/{track}/requirements`. **Done when:** no `METRICS_*` or `DECISIONS_*` error.

**Which features:** `--prd` and `--measure` cover every feature. `--change` and `--intake` cover the features they add or change; when others have neither a row nor a reason, name `--measure` at close. A missing row blocks only the freeze of a slice that selects its feature.

## Names and the chain

A **metric name** is the exact text of `north_star`, of one `input_metrics` entry, or of `omtm` in `business-case.yaml`. A null `omtm` is no metric. Names are compared after trimming outer whitespace, nothing else. `metric_ref` in `metrics.yaml` and `pins.metrics` in `slice.yaml` both hold metric names.

A **KPI** is one way to compute one metric for one feature and segment. It has exactly one `metric_ref`; a metric can have many KPIs. Events and tasks point to the KPI `id`, never to the metric name.

A slice reaches its events in this order:

```
slice.yaml pins.parents        feature ids
  → PRD Measurement rows       KPI ids of those features
  → metrics.yaml kpis[]        formula, target, kill threshold
  → metrics.yaml events[]      events whose feeds_kpi lists the id
  → task Emits                 what the task has to emit
```

`pins.metrics` is the list of distinct `metric_ref`s of those KPIs that have a `target`: the metrics the slice moves. Do not go from a slice to KPIs through `pins.metrics` alone: two features can move the same metric.

The list is fixed at freeze: a KPI added or dropped later does not change it. A **rename** in Discover does: put the new name in the PRD rows, in each `metric_ref`, and in `pins.metrics` of every slice of the track. Only the name changes, so a frozen slice stays frozen. When Discover swapped the metric for a different one, propose new KPIs, leave the frozen slices as they are, and name them at close.

| Layer | Owns |
|-------|------|
| Discover (`rr-discovery`) | The metric names. Rename a metric there, then repair the references with `rr-requirements --measure` |
| Requirements (`rr-requirements`) | The Measurement section and `metrics.yaml` |
| How phase | Where each event is emitted, and which task does it |
| Do phase | Emitting and asserting the events, and reading the KPIs out |

## PRD Measurement section

Prose section of `prd.md`, no item ids of its own. One row per feature and KPI. This table is the only place that links a feature to its KPIs, so keep the column names and their order:

```markdown
## Measurement

| Feature | Metric | KPI | Formula | Segment | Target / kill threshold | Measurable by |
|---------|--------|-----|---------|---------|-------------------------|---------------|
| PRD-3 | checkout completion rate | kpi-guest-completion | checkouts completed / checkouts started | guests on mobile web | >= 62% within 4 weeks / < 45% | B2 |
| PRD-3 | repeat purchase rate | kpi-repeat-guardrail | buyers with a second order within 30 days / buyers | all buyers | — / more than 2 points below the B0 value | B0 |

No measurement:

- PRD-5: moves the invoice footer; no value would change what we do with it.
```

- **Feature** is the id that `pins.parents` uses. A KPI belongs to one feature, so its id appears in one row.
- **Target / kill threshold** holds the two values in that order, `—` for a null one. **Measurable by** is the KPI's `due`.
- Metric names, ids and formulas are exact values: the humanize pass leaves table cells alone. No `|` inside a cell.

A link is **decorative** when no value of the KPI would change what you do with the feature. Test it: say what you do below the threshold and what you do at the target. The same answer twice → drop the row. A feature with no other link gets a line under "No measurement" with the reason.

**When the PRD and `metrics.yaml` differ,** the PRD wins, because it is what the user approved: repair `metrics.yaml`. Two exceptions: metric names come from `business-case.yaml`, and events exist only in `metrics.yaml`. A KPI without a row is removed, together with events that feed no other KPI.

## File

Path: `{PROJECT_ROOT}/docs/rr/{track}/requirements/metrics.yaml`. One per track, created with its first KPI. Always YAML, skip humanize. Skill-owned: `rr-requirements` writes it, Task agents (compose, research, challenge) never do. Top level: `version: 1`, `kpis`, `events`. Schema: [schemas/metrics.schema.json](schemas/metrics.schema.json).

All fields are required, and no others are allowed.

| KPI field | Rule |
|-----------|------|
| `id` | `kpi-<kebab>`, unique in the file. Stable: a new target or wording keeps it. Do not give a removed id that a task still cites to another KPI |
| `formula` | How to compute it, in words or as an expression over events |
| `metric_ref` | One metric name |
| `segment` | Whom or what it is computed for; `all users` when nothing is cut |
| `target` | The value that means it worked, with its time window. String or number; `null` only on a guardrail (§ Guardrails) |
| `kill_threshold` | The value at which you stop or switch off. String, number, or `null` when only the target matters. A guardrail always has one |
| `due` | See § Due |

| Event field | Rule |
|-------------|------|
| `name` | `object_action` in snake_case, action in the past tense: `checkout_completed`. Unique in the file |
| `trigger` | The product fact that fires it, not a place in the code |
| `properties` | snake_case name → `string`, `number` or `boolean`. `{}` when there are none |
| `pii_class` | The highest class among its properties |
| `feeds_kpi` | At least one KPI id. An event that feeds none is not recorded here |
| `due` | See § Due |

| `pii_class` | Highest property |
|-------------|------------------|
| `none` | Says nothing about a person: a count, a price, a plan name |
| `pseudonymous` | A stable id that needs other data to reach a person: user id, device id |
| `personal` | Identifies a person by itself: name, email, phone, address, full IP |
| `sensitive` | Would harm the person if leaked or is specially protected: health, religion, card number, government id, precise location |

### Example

```yaml
version: 1
kpis:
  - id: kpi-guest-completion
    formula: "checkouts completed / checkouts started"
    metric_ref: "checkout completion rate"
    segment: "guests on mobile web"
    target: ">= 62% within 4 weeks"
    kill_threshold: "< 45%"
    due: B2
  - id: kpi-repeat-guardrail
    formula: "buyers with a second order within 30 days / buyers"
    metric_ref: "repeat purchase rate"
    segment: "all buyers"
    target: null
    kill_threshold: "more than 2 points below the B0 value"
    due: B0
events:
  - name: checkout_started
    trigger: "A buyer opens the checkout with at least one item"
    properties:
      is_guest: boolean
      platform: string
    pii_class: none
    feeds_kpi: [kpi-guest-completion]
    due: B2
  - name: checkout_completed
    trigger: "The payment for an order is accepted"
    properties:
      is_guest: boolean
      platform: string
      buyer_id: string
    pii_class: pseudonymous
    feeds_kpi: [kpi-guest-completion, kpi-repeat-guardrail]
    due: B0
```

## Due

`due` is the horizon that cannot be reached until the KPI can be measured, or the event is emitted. It comes from the posture's set in [decision-horizons.md](decision-horizons.md) § Horizons. An event is due no later than the earliest KPI it feeds.

When the track's posture changes, give every KPI and event a new `due`.

## Guardrails (brownfield)

A **guardrail** is a business metric the change must not make worse, often one the feature is not meant to move. It is a KPI with `target: null` and a `kill_threshold`. It has its own row, on the feature whose rollout it gates.

The metric has to be one that `business-case.yaml` names. For a harm that has no name there, such as refunds or support tickets, use the named metric it would show up in. If there is none, leave it to the How phase as an alert, like error rate and latency, or add it in `rr-discovery` when the business steers by it. No guardrail → say why in one line under "No measurement", also when the feature has a KPI row, and name the harm that is left to the How phase: `PRD-3: no guardrail; refunds could rise, and no named metric shows it`.

`due` is `B2` at the latest. It is `B0` when today's value is not measured yet: without it there is nothing to compare with. Until it is measured, write the threshold relative to it, as in the example, and never an invented number. Then replace it with the real value (`--measure`).

Guardrails gate the rollout at canary (`B2`):

| Reading | Do |
|---------|----|
| Past the `kill_threshold` | Switch the change off |
| Within it for the whole agreed window | Widen to `B3` |

Whether to widen is an entry in `docs/rr/decisions.yaml`, added together with the guardrail: `class: evidence`, `due: B3`, `decider: evidence`, `approval: confirm`, `default: "stay at canary"`, `chosen: null`, `reversible: true`, `status: assumed`, `owner_skill: rr-planner`. One entry per feature. Its `question` names the KPI ids, the thresholds, the window and the owner ([decision-horizons.md](decision-horizons.md) § Decider and approval). `assumed` lets work go on without widening by default; the owner's reading of the KPIs makes it `decided`.

## Validator surface

`validate_planning.sh` checks the file when it validates `docs/rr/{track}/requirements`. No file, no issue. All codes are errors.

| Code | Meaning |
|------|---------|
| `METRICS_PARSE` | Not valid YAML |
| `METRICS_SCHEMA` | Breaks the schema: missing, unknown or badly typed field, value outside its list, event without a KPI. Reported alone; the codes below run once the format is right |
| `METRICS_DUPLICATE_ID` | Two KPIs share an `id`, or two events a `name` |
| `METRICS_REF` | `metric_ref` is not a metric name of `business-case.yaml`. One issue for the file when the business case is missing or unreadable |
| `METRICS_FEEDS` | `feeds_kpi` names an id that is not in `kpis` |
| `METRICS_THRESHOLD` | `target` and `kill_threshold` are both `null` |
| `METRICS_POSTURE` | The track is not in `postures` of `decisions.yaml` |
| `METRICS_DUE` | `due` is not a horizon of the track's posture, or an event is due later than a KPI it feeds |

A broken `decisions.yaml` is reported by its own `DECISIONS_*` codes, and the two posture checks wait for it. The script does not read the PRD table. Whether a link is decorative, a threshold sensible or a `pii_class` right is judgment, never a script FAIL.
