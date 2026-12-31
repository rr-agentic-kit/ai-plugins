# RRRaw (rrraw)

**License:** Unlicense (see repo root `LICENSE`)

RRRaw takes a product idea to delivered code in four phases: **Why → What → How → Do**. Each phase is a skill that you call with a flag or in plain words. The skills for testing, review, CI and git also work on their own.

## Why

RRRaw is a meta-dev framework (BMAD/GSD class) with different principles:

- **It proposes, you correct.** The agent works out what it can and asks only what is due now and hard to reverse. Questions asked for ceremony are a failure.
- **Mechanical steps are automated.** Freezes and version pins need no attention, so your judgment goes into product decisions.
- **Less process, better outcomes.** Company bureaucracy is not replaced with AI bureaucracy.
- **The outcome is revenue and cheap change.** Docs and code are instruments. The goal is software that earns more and costs less to maintain and change.

Discovery and requirements share one version model, with a track and separate patch numbers for docs and product. It keeps what ships consistent and cheap to change. Side paths such as humanizing and testing never mint a version. The rules are in [`refs/planning/baselines.md`](refs/planning/baselines.md).

## The four phases

Work moves in **slices**: a slice is a small set of requirements that is built and checked together. **Freezing** a document or slice fixes it, so that the next phase can rely on it. A **track** such as `0.1` is one version line of the product, with its own documents. More terms are in the [glossary](GLOSSARY.md).

| Phase | Question | Skill | Ends with | Writes to |
|-------|----------|-------|-----------|-----------|
| **Why** | Is it worth building? | `rr-discovery` | Frozen `business-case.yaml` | `docs/rr/{track}/business/` |
| **What** | What do we build? | `rr-requirements` | Frozen slice, `slice.yaml` | `docs/rr/{track}/requirements/`, `docs/rr/{track}/solution/` (constitution, settled feature decisions), `docs/rr/slices/{slice_id}/` |
| **How** | How do we build it? | `rr-planner` | Checked tasks | `docs/rr/{track}/solution/`, `docs/rr/slices/{slice_id}/`, `docs/rr/tasks/` |
| **Do** | Build, check and ship it | `rr-builder` | Slice delivered | Your code; reports in `docs/rr/tasks/{slice_id}/` and `docs/rr/slices/{slice_id}/` |

```mermaid
flowchart LR
  M[rr-main<br/>guide] -.->|confirm handoff| D
  D[rr-discovery<br/>Why] -->|business-case.yaml| P[rr-requirements<br/>What]
  P -->|slice.yaml| H[rr-planner<br/>How]
  H -->|tasks| B[rr-builder<br/>Do]
  B -.->|feedback, failed checks| H
```

A question that comes up in the wrong phase waits in `docs/rr/decisions.yaml` with a proposed default, a due point, and who or what decides.

### Where files go

```text
docs/rr/
├── status.yaml          # phase, track and versions at a glance
├── decisions.yaml       # open, assumed and settled decisions
├── config.yaml          # settings of this project
├── agent.plan.md        # generated guard file for agents
├── inbox/               # parked ideas
├── 0.1/                 # one folder per track
│   ├── business/        # executive summary, MRD, BRD, business case
│   ├── requirements/    # PRD, journeys, metrics
│   └── solution/        # constitution, ADRs, feature deltas, solution brief, UI structure
├── slices/{slice_id}/   # slice.yaml, brief, UX flow, show files, slice reports
└── tasks/{slice_id}/    # task summary, tasks, run ledger, task reports
```

Directories are named after what they hold, whichever skill writes it. Machine state of `business/`, `requirements/` and `solution/` is in their `_state/` folder. Every file is described in [`refs/planning/output-formats.md`](refs/planning/output-formats.md).

## Skills

| Skill | Path | Role | Boundary |
|-------|------|------|----------|
| **rr-main** | [`skills/rr-main/`](skills/rr-main/README.md) | Guide: explains the plugin, shows where the project stands, suggests the next step | Changes nothing. Hands off to another skill only after you confirm |
| **rr-discovery** | [`skills/rr-discovery/`](skills/rr-discovery/README.md) | Executive summary, MRD and BRD, up to a frozen `business-case.yaml` | No PRD, RICE, stories or architecture |
| **rr-requirements** | [`skills/rr-requirements/`](skills/rr-requirements/README.md) | What to build: PRD, sized features with KPIs, and a frozen slice from the business case | Needs a frozen BRD and handoff. Does not pick stack or design; those questions wait in `docs/rr/decisions.yaml` |
| **rr-planner** | [`skills/rr-planner/`](skills/rr-planner/README.md) | How to build it: stack and library fit, UI structure, foundation, ordered tasks. Also plans one task from an idea, a request or an incident | Needs a frozen slice for the full plan. Changes no requirements and writes no code |
| **rr-builder** | [`skills/rr-builder/`](skills/rr-builder/README.md) | Builds a planned slice or a single task, or hands off to one specialist | Does not plan: it stops when a slice has no current tasks and names `rr-planner`. Forge work alone → `s-ci`; local git alone → `s-git` |

The specialists are the `s-*` skills. For example, [`s-ux`](skills/s-ux/README.md) plans and checks UI structure, and [`s-prepare`](skills/s-prepare/README.md) cuts a slice into tasks for `rr-planner`. The full list is in [`skills/rr-main/refs/skill-catalog.md`](skills/rr-main/refs/skill-catalog.md). Abbreviations are explained in [ACRONYMS.md](ACRONYMS.md).

There are no slash commands besides the skills. Call a skill with a flag or in plain language; each skill README has the details.

**Shared flags** (`--auto`, `--commit`, `--max-epochs`, …): meanings in [`refs/shared/params.md`](refs/shared/params.md); autonomy in [`refs/shared/auto-policy.md`](refs/shared/auto-policy.md); commits via [`skills/s-git/refs/commit.md`](skills/s-git/refs/commit.md).

## Quick start

```
rr-main
```
Explains the plugin, shows the project status and suggests what to run. It asks before it hands off.

```
rr-discovery --setup
rr-discovery --discover
```
Creates `docs/rr/`, then runs discovery up to the BRD freeze. Setup adds nothing to your CI.

```
rr-requirements --prd
rr-requirements --freeze-slice
```
Writes the PRD once the business case is frozen, then freezes the first slice.

```
rr-planner
```
Plans how the frozen slice gets built, down to ordered tasks.

```
rr-builder
```
Builds the planned tasks, by default one step per run (`auto` × `step`).

## Components

| Kind | Path | Role |
|------|------|------|
| Skills | `skills/rr-main/`, `skills/rr-discovery/`, `skills/rr-requirements/`, `skills/rr-planner/`, `skills/rr-builder/`, `skills/s-*` | The phases and the specialists |
| Agents | `agents/planning/`, `agents/refactor/`, `agents/test-endless/` | Task agents: compose, research and challenge; refactor scan; the endless test loop |
| Test executors | `skills/s-tester/refs/executors/` | Assess, gaps, write, fix, flaky, … (`generalPurpose` Tasks) |
| Validate | `scripts/validate_planning*` | Planning artifact shape / ledger checks, and the delivery plan of a slice (plugin-runtime; not host CI) |
| Shared refs | `refs/planning/` | Ledger, baselines, contracts (flow skills only for versioning) |
| Model classes | `refs/agent-model-classes.md` | Task `model` by orchestrator / expert / executor / tool |

Discovery and requirements docs and PR/MR summaries go through the separate `humanizer` plugin (`humanizer:humanizer`). Claude Code installs it as a declared dependency. The other manifests declare none, so install `humanizer` by hand there.

Change context (review scope and blast radius, refactor call sites and seeds, impacted-test selection, triage callers, prepare research) comes from [code-review-graph](https://github.com/tirth8205/code-review-graph) `>=2.4,<3` through one script, **s-git** `scripts/change_context.py`. The first skill that needs it asks before running `uv tool install` (or `pipx install`); if you decline or the install fails, that skill stops. It runs locally, sends no telemetry, and keeps its graph in a self-ignoring `.code-review-graph/` at the repo root. It needs only a shell, no MCP server.

## Upgrading from 0.3

Five things break. Update the plugin, migrate the layout, then go on with your slice.

1. **`rr-planner` is a different skill now.** The skill of that name became `rr-requirements`. Use `rr-requirements` for `--prd`, `--change`, `--freeze-slice`, `--research`, `--challenge`, `--optimize`, `--setup` and `--resume`; the new `rr-planner` does not know these flags. `--intake` exists in both: `rr-requirements --intake` updates the docs only, as before, and `rr-planner --intake` goes on to a planned task.
2. **`docs/rr/` has a new layout.** `discovery/` became `business/`, `plan/` is split into `requirements/` and `solution/`, `execute-slice.yaml` is now `slices/{slice_id}/slice.yaml`, `rrr-status.yaml` is `status.yaml`, and parked ideas are in `inbox/`. Status, session, item and ledger files moved into the `_state/` folder of their directory. New slice reports are `slices/{slice_id}/validate.md`; an old `tasks/{slice_id}/slice-validate.md` stays and still counts. See [Migrate `docs/rr/`](#migrate-docsrr).
3. **Planning flags moved out of `rr-builder`.** `rr-builder --prepare` and `rr-builder --intake` print the new `rr-planner` command and stop. `rr-planner --intake` ends with a planned task, where the old flag went on to code: run `rr-builder --feature --task <id>` after it.
4. **`rr-builder` no longer cuts a slice into tasks.** For a frozen slice without tasks, run `rr-planner` first. Until then `rr-builder` stops and says so.
5. **Slices planned with 0.3 need `rr-planner --prepare` once.** `rr-builder` refuses a plan that does not record what it was cut from. The planner compares the tasks with the slice, keeps work that has started, and records it.

Task files, frozen slices and Effort points from 0.3 stay valid. A slice without the new fields, or a feature with points, gives a warning. The planner lists task files in the old format as not checked.

### Migrate `docs/rr/`

Commit first, then run `rr-discovery --setup` or `rr-requirements --setup`. The skill shows what would move and asks before it moves anything. You can also run the script yourself, from the project root. `<plugin>` is the folder where rrraw is installed; your agent can tell you the path.

```bash
sh <plugin>/scripts/validate_planning.sh --migrate-layout --dry-run --repo-root .
sh <plugin>/scripts/validate_planning.sh --migrate-layout --repo-root .
```

- No file is overwritten or deleted. When two files want the same place, both stay where they are and the output names the reason. Settle it and run the command again.
- `docs/rr/tasks/` is not touched.
- Links in your own docs that point to the old folders are not rewritten. Fix them by hand.
- `--migrate-layout` moves files and corrects the paths inside a moved `session-state.json`, nothing else. `--setup` also refreshes `docs/rr/agent.plan.md`, which in a 0.3 project still sends agents to the old `rr-planner`.

[`refs/planning/setup.md`](refs/planning/setup.md) lists the older layouts it recognizes and every kind of conflict.

## Install

The planning scripts need Python 3.14 or newer with PyYAML and tiktoken, or [`uv`](https://docs.astral.sh/uv/), which can supply all of it.

### Cursor

1. Ensure the **ai-plugins** marketplace is added and points at this repository’s **root** (not only the plugin folder).
2. Install plugin **rrraw** (RRRaw) from that marketplace.

### Claude Code

1. `/plugin marketplace add <repo-root-url-or-path>`
2. `/plugin install rrraw@ai-plugins`

### Local plugin dir (Claude Code)

```bash
claude --plugin-dir ./plugins/rrraw
```

(Run from the **ai-plugins** repo root, or pass an absolute path to `plugins/rrraw`.)

### Codex and Antigravity

- **Codex:** `codex plugin marketplace add <repo-root-path>`, then `codex plugin add rrraw@ai-plugins`
- **Antigravity:** `agy plugin install <repo-root-path>/plugins/rrraw`, and the same for `humanizer`. More ways are in [INSTALL.md](https://github.com/rr-agentic-kit/ai-plugins/blob/master/INSTALL.md) in the marketplace repository

## Runtime differences

The skills are the same in every runtime. These parts are not:

| Part | Claude Code | Cursor | Codex | Antigravity |
|------|-------------|--------|-------|-------------|
| Note when a doc in `requirements/` or `solution/` gets too long | After an edit, and when the prompt names `rr-requirements` or `rr-planner` | The same, but Cursor may ignore the note after an edit | None declared, not tested; the skills still measure | Only when the prompt names one of the two skills |
| `humanizer` installed with the plugin | Yes | By hand | By hand | By hand |
| The agents in `agents/` | Yes | Declared in the manifest | Not declared, not tested | Not declared, not tested |

**Checking a UI in a browser.** `rr-builder`, `s-ux` and `s-review` check a UI by using it, which needs a browser tool in the session. As far as we know, Codex CLI, the Cursor CLI agent, Antigravity CLI and headless Claude Code (`claude -p`) have none of their own. A browser MCP server, a browser extension or the project's own Playwright closes the gap, and the skills look for these first. They never install a browser. Without one:

- the UI rows of a task or slice report say `NOT CHECKED`, and `s-ux --evaluate` ends as `incomplete` unless reading the code already proves a blocking fault
- a review with a UI change ends with `warnings` at best
- tasks go on, but the slice is not delivered until somebody checks the UI or accepts the gap by name

**Optional UI skills.** `s-ux` looks for `frontend-design`, `web-design-guidelines` and `ui-ux-pro-max` in the list of skills that the runtime shows to the agent. Where there is no such list, it reports them as unknown. It works without them and never installs them.

### Open follow-ups

| Gap | Closed when |
|-----|-------------|
| The four-phase flow has not been run from end to end on a real product. The scripts are tested. Some skill flows were walked through on demo projects, others not at all | One slice went from `rr-discovery` to delivered in a real project, and what it showed is fixed |
| No browser walkthrough in the four command-line runtimes above | Each has a documented browser setup with which a UI task passed, or a confirmed statement that it cannot have one |
| Detection of the optional UI skills has not been tried in any runtime | `s-ux` found an installed one, and reported a missing one, in each runtime |
| The note about long docs is missing after an edit in Antigravity, uncertain after an edit in Cursor, and not tested in Codex, which may load the hook file for Claude Code by itself | It was tried in each runtime, and the plugin declares a hook wherever the runtime can show the note |
| Whether Codex and Antigravity find the plugin's agents is not known. Not every skill says what it does when it cannot start one | The agents were started in both, or each skill that needs them says what it does without them |
| No runtime runs the `git_branch_guard` script, which would refuse commits on `main` and `master`. The `s-git` docs say it is active; only the skill itself steers away from these branches | The hook manifests run it, or the docs stop promising it |

## Manifests

| Runtime | File |
|---------|------|
| Claude Code | `.claude-plugin/plugin.json` |
| Cursor | `.cursor-plugin/plugin.json` |
| Codex | `.codex-plugin/plugin.json` (generated) |
| Antigravity | `.antigravity-plugin/plugin.json` (generated) |

All four use `name: rrraw`, the name of the directory under `plugins/`. The version is in the manifests.

Plugin Spec (Why / What / When / Philosophy / UX / Constraints): [INTENT.md](INTENT.md).
