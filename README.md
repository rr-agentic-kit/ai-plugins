# ai-plugins

Multi-plugin marketplace for **Cursor**, **Claude Code**, **Codex**, and **Google Antigravity (GUI & CLI)**: context engineering and related agent tooling. Layout follows [Cursor multi-plugin repositories](https://cursor.com/docs/reference/plugins#multi-plugin-repositories), [Claude Code marketplaces](https://docs.anthropic.com/en/docs/claude-code/plugin-marketplaces), and [Antigravity plugins](https://antigravity.google/docs/build-plugins).

[![Claude Code Plugin](https://img.shields.io/badge/Claude%20Code-Plugin-blueviolet)](https://claude.ai/code)
[![Unlicense](https://img.shields.io/badge/License-Unlicense-blue.svg)](https://unlicense.org/)
[![Zero Config](https://img.shields.io/badge/setup-zero--config-brightgreen)]()
[![made-with-Markdown](https://img.shields.io/badge/Made%20with-Markdown-1f425f.svg)](http://commonmark.org)
[![Token Efficient](https://img.shields.io/badge/tokens-minimal--overhead-blue)]()
[![SonarQube Cloud](https://sonarcloud.io/images/project_badges/sonarcloud-highlight.svg)](https://sonarcloud.io/summary/new_code?id=rr-agentic-kit_ai-plugins)

## Repository layout

```text
ai-plugins/
├── .cursor-plugin/marketplace.json   # Cursor catalog (repo root)
├── .claude-plugin/marketplace.json   # Claude Code catalog (repo root)
├── .agents/plugins/marketplace.json  # Codex catalog (generated)
├── .agents/plugins.json              # Antigravity discovery catalog (GUI + CLI, generated)
├── pyproject.toml                    # Dev tooling (Python 3.14+, pytest, ruff, mypy)
├── sonar-project.properties          # SonarCloud (CI; set org/key + SONAR_TOKEN)
├── tests/
│   ├── context-eng-hero/             # audit_static fixtures, unit, integration
│   ├── humanizer/                    # humanizer helper CLI unit tests
│   ├── rrraw/                        # planning scripts and rules in the refs
│   ├── product-manager/              # pm_validate / session-state / id-mint tests
│   └── scripts/                      # monorepo script unit/integration tests
├── plugins/
│   ├── context-eng-hero/             # Context engineering (dual runtime)
│   ├── rrraw/                        # From idea to delivered code in four phases
│   ├── jobseeker/                    # Resume / cover-letter coaching (dual runtime)
│   ├── product-manager/              # PM-only Discover + Plan (dual runtime)
│   └── humanizer/                    # Human-read prose, no AI tells (dual runtime)
└── LICENSE                             # Unlicense
```

Root catalogs list plugins under `plugins/<name>/`. Each plugin ships its own `.cursor-plugin/plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, and `.antigravity-plugin/plugin.json` (plus bundled `assets/logo.svg` and root `hooks.json` where applicable); shared `skills/`, `agents/`, `scripts/`, etc. live inside the plugin directory.

## Install

End-user and agent install steps live in **[INSTALL.md](INSTALL.md)** (human) and **[INSTALL-AI.md](INSTALL-AI.md)** (agent runbook). Summary:
- **Claude Code:** `/plugin marketplace add rr-agentic-kit/ai-plugins` then `/plugin install <name>@ai-plugins` (monorepo shortcut: `uv run python scripts/install_claude_local.py`).
- **Antigravity (GUI + CLI):** `just install-antigravity` from a checkout for zero-copy live sync (`~/.gemini/config/plugins.json` `inherits` + symlinks into `~/.gemini/config/plugins/`), or `agy plugin install ./plugins/<name>` for standalone copies; syncs across Antigravity App, IDE, and CLI.
- **Cursor:** copy plugins into `~/.cursor/plugins/local/` (see [INSTALL.md](INSTALL.md)).

## Usage (quick)

| Runtime | Command |
|---------|---------|
| Cursor | `/context-engineer` (after installing **context-eng-hero**) |
| Claude Code | `/context-eng-hero:context-engineer` |
| Antigravity (GUI & CLI) | `/recipe-context-engineer` (or click starter prompt chips under **Customizations > Installed**) |

See each plugin’s `README.md` under `plugins/` for component details.

### rrraw: from idea to delivered code

`rrraw` has one skill per phase. Each starts from what the one before it froze or checked:

1. **Why:** `rr-discovery` ends with a frozen business case.
2. **What:** `rr-requirements` writes the PRD and freezes a slice of it.
3. **How:** `rr-planner` settles the design and cuts the slice into tasks.
4. **Do:** `rr-builder` builds, checks and ships them.

Their documents go to `docs/rr/` in your project: one folder per track with `business/`, `requirements/` and `solution/`, and beside the tracks `slices/` and `tasks/`. The [rrraw README](plugins/rrraw/README.md) has the details, the differences between runtimes, and [how to upgrade from 0.3](plugins/rrraw/README.md#upgrading-from-03).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, lefthook, quality gates, tests, CI, SonarCloud, and plugin validation.

When you fork, edit `owner` / `author` placeholders in marketplace and plugin manifests. Add a `repository` URL to plugin manifests once the remote is known.
