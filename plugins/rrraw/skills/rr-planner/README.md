# rr-planner

The **How** phase: turns a frozen slice into a plan that a builder can follow task by task.

## Why

A frozen slice says what to build. If building starts right there, the first person or agent to open an editor also picks the library, the screen flow and the order of work, usually without telling anyone.

This skill settles those questions first and writes the answers down. It has done its job when `rr-builder` can start the first task and finds every decision it needs on record.

## What

It checks the stack, compares libraries, plans the UI structure with `s-ux`, and cuts the work into ordered tasks with `s-prepare`. For the first slice with a UI it also plans the foundation: design tokens with neutral values, a component kit, an app shell, a component workbench and one function for analytics events. A product that is already live also gets a feature flag with a kill switch.

It does not change requirements, choose colors or fonts, or write application code.

### Verification

The last stage checks the finished plan before anyone builds from it. A script does the mechanical part: every requirement has a task, no two tasks wait for each other, the brief is short enough, and no task rests on a decision that should already be settled. The skill then reads the plan for what a script cannot judge, such as whether each foundation part really exists in the code.

Problems are repaired in at most two rounds. What is left after that is listed for you. Tasks written before this format existed are only partly checked, and you are told which ones.

You can run the script yourself, from the project root:

```bash
sh <plugin>/scripts/validate_planning.sh --delivery-plan slice-001
```

It changes nothing. It prints JSON and exits with 0 only when everything was checked and nothing is wrong. [check.md](refs/check.md) explains each code.

## Actions

| Action | Outcome | Pick when |
|--------|---------|-----------|
| *(no flag)* | The whole plan: assess, shape, prepare, check | A slice is frozen and you want to build it |
| `--assess` | `solution-brief.md`: stack fit, what to build or buy, patterns to follow | You want to know early whether the stack fits. No frozen slice needed |
| `--shape` | UI structure and the state of each foundation part | You want to see the UI plan before tasks exist. No frozen slice needed |
| `--prepare` | `brief.md` and the tasks of the slice | A decision was settled, or the slice was frozen again with other requirements |
| `--decisions` | Settled entries in the decision backlog | You want to see what has to be decided now |

## When

### Use when

- `rr-requirements` has frozen a slice
- You are choosing between a library and your own code
- A frozen slice changed and its tasks no longer match

### Avoid when

- You want to add or change requirements: `rr-requirements`
- You want to build, or need only a single task: `rr-builder`
- You want a usability check of an existing UI: `s-ux`

## Philosophy

- **Ask late, and only what matters.** You are asked about a choice when it is due now and expensive to reverse. Everything else gets a default that you can change.
- **Something usable early.** UI work is cut by the steps a person takes, from screen to data. The first task after the foundation is a thin path through the whole system.
- **What exists wins.** A live product keeps its component kit, tokens and tools.
- **One place per fact.** The two briefs sum up and cite. When they differ from a decision or a requirement, the decision or requirement is right.
- **A choice of yours stays yours.** If nobody can answer, the decision stays open. The tasks that do not need it are still written, but building starts only when it is settled.

## UX

### Invoke

`/rr-planner`, with at most one action flag, or a plain request.

### Clarify

Questions come as two or three options with a recommendation, at most three questions at a time. If someone else has to decide, you get a short text to send to that person.

### Output

Markdown files under `docs/rr/`: one solution brief per track, one brief per slice, and the numbered tasks. A second run updates only what changed.

### Close

You get the files, the assumed defaults and one next step. That is `rr-builder` when the checks pass, or the open decisions with the tasks they block.

## Constraints

- Manual only (`disable-model-invocation: true`)
- The default flow and `--prepare` need a frozen slice; `--assess` and `--shape` need a PRD
- At most one action per run, and at most two repair rounds in the check
- Never edits the PRD, `slice.yaml`, the constitution or source code, and never changes a version
- The library scan needs web access. Without it, the candidates are marked `unverified`

## Notes

- Runtime: [SKILL.md](SKILL.md) and [refs/](refs/)
- File layout: `refs/planning/output-formats.md`
- When to ask, and the decision backlog: `refs/planning/decision-horizons.md`
- `rr-builder --prepare` can cut a slice into tasks without this skill. It then works without the two briefs
