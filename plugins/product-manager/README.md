# Product Manager (product-manager)

**Version:** 0.3.0-rc-5
**License:** Unlicense (see repo root `LICENSE`)

Discover and Plan for product managers. It goes from a raw bet to a frozen business case, and from there to a ranked PRD and a product slice brief that engineering can pick up. It never touches code, stack or architecture.

## Why

A product manager is responsible for whether something is worth building (value) and whether it works for the business (viability). How it gets built and what it costs belong to engineering. This plugin keeps to that boundary. If a technical question comes up, the skill writes it down for engineering in `docs/pm/eng-handoff.md` and moves on without answering it. RICE Effort comes from engineering, so a slice can't freeze until every selected item has a sourced estimate.

The full spec is in [INTENT.md](INTENT.md). [EXTRACTION.md](EXTRACTION.md) explains how this plugin was cut out of `rrraw` and what was removed.

## Skills

| Skill | Path | Role | Boundary |
|-------|------|------|----------|
| **pm-discovery** | [`skills/pm-discovery/`](skills/pm-discovery/README.md) | ES → MRD → BRD cascade and `business-case.yaml` freeze. Brownfield via `--from-product` or `--import` | No PRD, RICE or stories. Feasibility goes to the engineering handoff |
| **pm-planner** | [`skills/pm-planner/`](skills/pm-planner/README.md) | PRD+, product constitution, feature briefs (UX-shape), WWAS AC, RICE with engineering-sourced Effort, product slice brief | Entry gate is a frozen BRD plus the handoff. No architecture, tech decisions or tasks |

## Pipeline

```mermaid
flowchart LR
  D[pm-discovery<br/>ES→MRD→BRD] -->|freeze<br/>business-case.yaml| P[pm-planner<br/>PRD+ / constitution / features]
  P -->|effort request| E[engineering]
  E -->|"Effort eng:who/date"| P
  P -->|freeze<br/>slice-brief.md + .yaml| E
```

Docs live under `docs/pm/` in the host repo. The summary file is `docs/pm/pm-status.yaml`, and each phase has its own folder at `docs/pm/{track}/discovery/` and `docs/pm/{track}/plan/`. There are no slash commands: invoke a skill with flags or plain language.

## Quick start

```
pm-discovery --setup
pm-discovery --discover
```

The first command creates `docs/pm/` and the status files. The second runs Discover through the BRD freeze.

```
pm-planner --prd
```

Once the business case is frozen, this composes the PRD+ and asks engineering to size the features you select.

```
pm-planner --freeze-slice
```

This writes the product slice brief. It refuses to freeze while any selected item lacks an engineering-sourced Effort (`EFFORT_UNSOURCED`).

### Brownfield

- `pm-discovery --from-product` builds draft Discover docs from product evidence: docs, help center, UI copy, release notes and support themes. It does not read source code.
- `pm-discovery --import <path>` takes discovery and plan docs that an engineer produced with `rrraw` (`docs/rr/...`), leaves out everything technical (`tech.md`, architecture, deltas, execute-slice, tasks), and lands them in `docs/pm/` as drafts for you to confirm. The source is never modified.

## Components

| Kind | Path | Role |
|------|------|------|
| Skills | `skills/pm-discovery/`, `skills/pm-planner/` | Public flag-driven APIs |
| Planning agents | `agents/planning/` | Compose, challenge and research Task agents (market research only) |
| Shared refs | `refs/planning/` | Version rules, challenge layers, output formats, item schema |
| Validator | `scripts/validate_planning.sh` → `scripts/pm_validate/` | Setup, item and status checks, slice-brief and Effort gate |
| Session state | `scripts/session_state.sh` → `scripts/pm_session_state.py` | Resume and decision log without loading the whole file |
| ID mint | `scripts/pm_mint_ids.py` | Stable cascade item IDs for the compose agent |

The validator needs Python 3.14+ and PyYAML. The launcher finds a suitable interpreter, or falls back to `uv run` with `scripts/pm_validate/pyproject.toml`.

## Install

Cascade prose goes through `humanizer:humanizer`, so install the `humanizer` plugin as well. Claude Code installs it automatically as a declared dependency. Cursor has no dependency field, so Cursor users install it by hand.

### Claude Code

1. `/plugin marketplace add <repo-root-url-or-path>`
2. `/plugin install product-manager@ai-plugins`

### Cursor

Add the **ai-plugins** marketplace (pointing at the repository root), then install **product-manager** and **humanizer**.

### Local plugin dir (Claude Code)

```bash
claude --plugin-dir ./plugins/product-manager
```

### Using it next to rrraw

The two plugins can be installed together without clashing. `product-manager` writes only to `docs/pm/` and `rrraw` writes only to `docs/rr/`. Engineers keep using `rrraw`. The PM imports their discovery with `pm-discovery --import docs/rr` and hands back a slice brief.

## Manifests

- Cursor: `.cursor-plugin/plugin.json`
- Claude Code: `.claude-plugin/plugin.json`

Lexicon: [GLOSSARY.md](GLOSSARY.md), [ACRONYMS.md](ACRONYMS.md).
