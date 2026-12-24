# RRRaw (rrraw)

**Version:** 0.0.4-rc-2  
**License:** Unlicense (see repo root `LICENSE`)

Flag-driven **Discover → Plan → (Execute)** freeze chain plus independent **test excellence** — phase agents, no slash commands.

## Why

RRRaw is a meta-dev framework (BMAD/GSD class) with different principles:

- **Proactive deduction over interrogation** — the agent infers and proposes; humans confirm or correct. Ceremony questions are a failure mode.
- **Automation over ceremony** — freeze, pins, and ship locks are mechanical so judgment stays on product decisions, not wiki genealogy.
- **Simpler process + better outcomes** — not replace company bureaucracy with AI bureaucracy.
- **Outcome = revenue and cheap change** — docs and code are instruments. Software that makes more money and is cheaper to maintain/change is the goal; artifacts are not.

Versioning lives on the Discover→Plan→(Execute) spine only: shared track + dual docs/product patches so ships stay consistent and cheap to change — not so the wiki has a hobby genealogy. Side paths (humanize, test) never mint versions. Law: [`refs/planning/baselines.md`](refs/planning/baselines.md).

## Skills

| Skill | Path | Role | Boundary |
|-------|------|------|----------|
| **rr-main** | [`skills/rr-main/`](skills/rr-main/README.md) | Orient / explain / situate / suggest; confirm-before-handoff | No Discover/Plan/Build/CI side effects; not static Spec |
| **rr-discovery** | [`skills/rr-discovery/`](skills/rr-discovery/README.md) | ES→MRD→BRD cascade + `business-case.yaml` freeze | Not PRD, RICE, stories, or architecture authorship |
| **rr-requirements** | [`skills/rr-requirements/`](skills/rr-requirements/README.md) | What to build: PRD, sized features and a frozen slice from the business case | Needs a frozen BRD and handoff. Does not pick stack or design; those questions wait in `docs/rr/decisions.yaml` |
| **rr-builder** | [`skills/rr-builder/`](skills/rr-builder/README.md) | Builds a planned slice or a single task, or hands off to one lane | Does not plan: it stops when a slice has no current tasks and names `rr-planner`. Not cascade planning; forge-only → `s-ci`; local-git-only → `s-git` |

## Pipeline

```mermaid
flowchart LR
  M[rr-main<br/>guide] -.->|confirm handoff| D
  D[rr-discovery<br/>ES→MRD→BRD] -->|freeze handoff<br/>business-case.yaml| P[rr-requirements<br/>PRD+ / slice]
  P -->|slice.yaml| H[rr-planner<br/>plan the build]
  H -->|tasks| B[rr-builder<br/>build→delivered]
```

Versioning (track / docs patch / product patch / pins) is owned by the Discover→Plan→(Execute) spine only. `rr-main` and `humanizer:humanizer` do not load or mint versions.

No slash commands. Invoke skills with flags or clear natural language; details live in each skill README.

**Shared flags** (`--auto`, `--commit`, `--max-epochs`, …): meanings in [`refs/shared/params.md`](refs/shared/params.md); autonomy in [`refs/shared/auto-policy.md`](refs/shared/auto-policy.md); commits via [`skills/s-git/refs/commit.md`](skills/s-git/refs/commit.md).

## Quick start

```
rr-main
```
→ Orient: pitch + role cheat sheets; situate/suggest without side effects; confirm before peer handoff.

```
rr-discovery --setup
rr-discovery --discover
```
→ Bootstrap `docs/` (plugin-runtime `validate_planning` only — no host CI wire) then run Discover through BRD freeze.

```
rr-requirements --prd
```
→ After freeze: compose PRD+ (entry gate must pass).

```
rr-planner
```
→ Plan how the frozen slice gets built, down to ordered tasks.

```
rr-builder
```
→ Build the planned tasks (defaults `auto` × `step`).

Flags, actions, and gates → each skill’s [README](skills/rr-main/README.md).

## Components

| Kind | Path | Role |
|------|------|------|
| Skills | `skills/rr-main/`, `skills/rr-discovery/`, `skills/rr-requirements/`, `skills/rr-builder/`, `skills/s-*` | Public flag-driven APIs (+ ops/lanes) |
| Planning agents | `agents/planning/` | Compose, research, challenge Task agents |
| Test executors | `skills/s-tester/refs/executors/` | Assess, gaps, write, fix, flaky, … (`generalPurpose` Tasks) |
| Validate | `scripts/validate_planning*` | Planning artifact shape / ledger checks, and the delivery plan of a slice (plugin-runtime; not host CI) |
| Shared refs | `refs/planning/` | Ledger, baselines, contracts (flow skills only for versioning) |
| Model classes | `refs/agent-model-classes.md` | Task `model` by judge / author / tool |

Prose gates (cascade docs, PR/MR summaries) require the separate `humanizer` plugin (`humanizer:humanizer`). Claude Code installs it as a declared dependency. Cursor manifests have no dependency field, so Cursor users must install `humanizer` by hand.

Change context (review scope and blast radius, refactor call sites and seeds, impacted-test selection, triage callers, prepare research) comes from [code-review-graph](https://github.com/tirth8205/code-review-graph) `>=2.4,<3` through one script, **s-git** `scripts/change_context.py`. The first skill that needs it asks before running `uv tool install` (or `pipx install`); if you decline or the install fails, that skill stops. It runs locally, sends no telemetry, and keeps its graph in a self-ignoring `.code-review-graph/` at the repo root. It works the same way in Claude Code, Cursor, and Codex because it runs through Bash, not MCP.

## Install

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

## Manifests

- Cursor: `.cursor-plugin/plugin.json`
- Claude Code: `.claude-plugin/plugin.json`

Both use `name: rrraw` matching the directory name under `plugins/`.

Plugin Spec (Why / What / When / Philosophy / UX / Constraints): [INTENT.md](INTENT.md).
