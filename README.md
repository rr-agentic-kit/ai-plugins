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
│   ├── rrraw/                        # validate_planning / rr-test unit tests
│   ├── product-manager/              # pm_validate / session-state / id-mint tests
│   └── scripts/                      # monorepo script unit/integration tests
├── plugins/
│   ├── context-eng-hero/             # Context engineering (dual runtime)
│   ├── rrraw/                        # Test excellence + planning (dual runtime)
│   ├── jobseeker/                    # Resume / cover-letter coaching (dual runtime)
│   ├── product-manager/              # PM-only Discover + Plan (dual runtime)
│   └── humanizer/                    # Human-read prose, no AI tells (dual runtime)
└── LICENSE                             # Unlicense
```

Root catalogs list plugins under `plugins/<name>/`. Each plugin ships its own `.cursor-plugin/plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, and `.antigravity-plugin/plugin.json` (plus bundled `assets/logo.svg` and root `hooks.json` where applicable); shared `skills/`, `agents/`, `scripts/`, etc. live inside the plugin directory.

## Install

End-user and agent install steps live in **[INSTALL.md](INSTALL.md)** (human) and **[INSTALL-AI.md](INSTALL-AI.md)** (agent runbook). Summary:
- **Claude Code:** `/plugin marketplace add rr-agentic-kit/ai-plugins` then `/plugin install <name>@ai-plugins` (monorepo shortcut: `uv run python scripts/install_claude_local.py`).
- **Antigravity (GUI + CLI):** `agy plugin install ./plugins/<name>` from a checkout/release zip, inherit `.agents/plugins.json` in `~/.gemini/config/plugins.json`, or run `just install-antigravity` from a checkout (installs to `~/.gemini/config/plugins/` and syncs across Antigravity App, IDE, and CLI).
- **Cursor:** copy plugins into `~/.cursor/plugins/local/` (see [INSTALL.md](INSTALL.md)).

## Usage (quick)

| Runtime | Command |
|---------|---------|
| Cursor | `/context-engineer` (after installing **context-eng-hero**) |
| Claude Code | `/context-eng-hero:context-engineer` |
| Antigravity (GUI & CLI) | `/recipe-context-engineer` (or click starter prompt chips under **Customizations > Installed**) |

See each plugin’s `README.md` under `plugins/` for component details.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, lefthook, quality gates, tests, CI, SonarCloud, and plugin validation.

When you fork, edit `owner` / `author` placeholders in marketplace and plugin manifests. Add a `repository` URL to plugin manifests once the remote is known.
