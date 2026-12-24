# input-resolution

**Owner:** Which action, track and slice a run works on, and when it stops before doing anything.

**Load when:** Every run.

**Does not:** Decide whether the scope has a UI ([foundation.md](foundation.md)). Define shared flags (`refs/shared/params.md`, `refs/shared/auto-policy.md`).

## Action

| Signal | `action` |
|--------|----------|
| No flag; "plan this slice", "how do we build this" | `default` |
| `--assess`; "does our stack fit", "is there a library for this" | `assess` |
| `--shape`; "plan the UI and the foundation" | `shape` |
| `--prepare`; "cut the slice into tasks" | `prepare` |
| `--decisions`; "what do we have to decide now" | `decisions` |
| `--intake`; an idea or a wish that should end as a task: "plan X for me" | `intake` |
| `--feature`; "plan the task for PRD-3.1", "one task for X" | `feature` |
| `--adhoc`; the same, urgent or unplanned: "plan a hotfix for X" | `adhoc` |
| `--protect`; "we had an incident, how do we keep it from happening again" | `protect` |
| `--replan`; "here is the feedback from the demo" | `replan` |

Two action flags → stop: `one action flag only`. Request fits two actions → ask once, both as options. It says to build it as well → **rr-builder** with `--feature` or `--adhoc`. It says to write it down and plan nothing → **rr-requirements** `--intake`.

The rest of the text is the `request`: a title, a requirement id, a report. `--intake` without a request, and `--feature` or `--adhoc` with neither a request nor `--task` → ask for it once, else stop.

| Selector | Effect |
|----------|--------|
| `--slice <slice_id>` or the path of a `slice.yaml` | That slice |
| `--task <id>` | An existing task, `12` or `0012`. With `--feature` and `--adhoc`: this one ([mint.md](mint.md), step 3). With `--prepare`: passed to **s-prepare**, which then asks only about this row whether anything is left to do. With another action → stop: `--task goes with --feature, --adhoc or --prepare` |
| `--text-mode` | Questions in chat instead of AskQuestion |

```yaml
defaults:
  auto: false
  commit: false
  push: false
  fix: false
  skip_hooks: false
  dry_run: false
  max_epochs: null
```

**With `--auto`:** the task list that **s-prepare** wants confirmed passes when its own checks pass. A decision that the ask rule wants asked is not taken for the user: it stays `open` ([decisions.md](decisions.md) § Nobody can answer).

## Resolve

1. **Project** — No `docs/rr/` → `project_kind: non_rr`. `intake`, `feature`, `adhoc` and `protect` then skip steps 2–4; every other action stops with `rr-discovery --setup`. Otherwise `rr`: read `docs/rr/status.yaml` for the track. Missing → stop, route `rr-discovery --setup`. An older layout is present → `refs/planning/setup.md` § Migrate an older layout before any write. Done: track known.
2. **Slice** — Take the selector, else find the slice as `skills/s-prepare/refs/input-resolution.md` § Kernel path does. The slice names another track than the current one → use the slice's track and say so. Done: one pin-complete kernel, or none.
3. **PRD** — `docs/rr/{track}/requirements/prd.md` exists. Done: path and `doc_rev` known.
4. **Posture and horizon** — Posture from `pins.posture`, else `postures` in `docs/rr/decisions.yaml`; not recorded → record it per `refs/planning/decision-horizons.md` § Horizons. Horizon: `pins.horizon` with a slice, else the track's current horizon. Done: both have a value.

## Stops

| Situation | `default`, `prepare`, `replan` | `assess`, `shape` | `decisions` |
|-----------|--------------------------------|-------------------|-------------|
| No PRD | Stop → `rr-requirements --prd` | The same | Go on |
| No frozen slice, or not pin-complete | Stop → `rr-requirements --freeze-slice`. Say that `--assess` and `--shape` work without one | Go on for the whole track: scope is every feature with a requirement selected, or all features when none is | Go on with the track |
| No summary with `inputs_sum` here, and the command of `skills/s-prepare/refs/phase-l1.md` § Inputs sum prints a branch | Stop → the same call on the first branch printed: its plan, brief and decisions are not here. The user says that it is abandoned → go on | Go on | Go on |
| No `docs/rr/decisions.yaml` | Go on; the first entry creates it | The same | Go on with the design notes. None either → say that nothing is due and stop |

The other actions, with `docs/rr/`:

| Situation | `intake` | `feature`, `adhoc` | `protect` |
|-----------|----------|--------------------|-----------|
| No PRD | Go on: stage 2 brings it, or names what is missing first | Stop → `rr-requirements --intake` | Go on |
| No frozen slice, or not pin-complete | Go on: stage 4 settles it | Ask which existing slice to use ([mint.md](mint.md), step 2), else stop → `rr-requirements --freeze-slice` | Go on: the guardrails stay a list |
| No `docs/rr/decisions.yaml` | Go on; the first entry creates it | The same | The same |

## Payload

```yaml
action: default | assess | shape | prepare | decisions | intake | feature | adhoc | protect | replan
project_kind: rr | non_rr  # non_rr: track to prd_rev are null
request: null | string
task_id: null | "0012"     # from --task, four digits
track: "0.1"
slice_id: null | string
kernel_path: null | string
features: [PRD-3]          # pins.parents, or the features of the track
posture: greenfield | brownfield
horizon: H1
prd_rev: 2 | "?"
auto: false
delivery: ask | text
```
