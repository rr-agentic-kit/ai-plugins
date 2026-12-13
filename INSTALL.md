# Install ai-plugins

Install the **ai-plugins** marketplace ([rr-agentic-kit/ai-plugins](https://github.com/rr-agentic-kit/ai-plugins)) into **Claude Code**, **Antigravity (GUI & CLI)**, or **Cursor**. Plugins: `context-eng-hero`, `rrraw`, `jobseeker`, `humanizer`, `product-manager`. `rrraw` and `product-manager` require `humanizer`.

## Install via AI (recommended)

Paste this into Claude Code, Antigravity (App, IDE, or CLI), or Cursor Agent:

```text
Read and follow the instructions in https://raw.githubusercontent.com/rr-agentic-kit/ai-plugins/master/INSTALL-AI.md to install or update ai-plugins (context-eng-hero, rrraw, jobseeker, humanizer, product-manager) into my current AI runtime. Detect whether I'm in Claude Code, Antigravity, or Cursor. Ask me which plugins to apply, label each as "install" or "update", then run only what I select.
```

The agent follows [INSTALL-AI.md](INSTALL-AI.md) (runtime detection, plugin selection with install/update labels, verify, troubleshooting).

## Install from GitHub Releases (offline / pinned version)

Stable and RC builds are published as **`ai-plugins-{version}.zip`** on [GitHub Releases](https://github.com/rr-agentic-kit/ai-plugins/releases). RC versions appear as **prereleases**; promoted versions are stable releases.

1. Download the zip for the version you want and unzip it. You get a single folder `ai-plugins-{version}/` with root marketplace manifests, `plugins/`, and install docs.
2. **Claude Code:** in the Claude marketplace UI or CLI, add a marketplace pointing at that folder (local path), then install `context-eng-hero`, `rrraw`, `jobseeker`, `humanizer`, and `product-manager` from the `ai-plugins` catalog—same plugin names as the GitHub marketplace.
3. **Antigravity (GUI + CLI):** run `agy plugin install ai-plugins-{version}/plugins/<name>` for each plugin you want (or copy `ai-plugins-{version}/plugins/<name>` into `~/.gemini/config/plugins/<name>`). Installed plugins sync automatically across Antigravity App, IDE, and CLI.
4. **Cursor:** copy each `plugins/<name>` directory into `~/.cursor/plugins/local/<name>` (see the Cursor manual steps below), then **Developer: Reload Window**.

## Manual install — Claude Code

1. Add the marketplace:

   ```text
   /plugin marketplace add rr-agentic-kit/ai-plugins
   ```

   Alternatives: full Git URL, or a local path to this repo root for monorepo dev.

2. Install each plugin:

   ```text
   /plugin install context-eng-hero@ai-plugins
   /plugin install rrraw@ai-plugins
   /plugin install jobseeker@ai-plugins
   /plugin install humanizer@ai-plugins
   /plugin install product-manager@ai-plugins
   ```

3. Non-interactive equivalent:

   ```bash
   claude plugin marketplace add rr-agentic-kit/ai-plugins
   claude plugin install context-eng-hero@ai-plugins --scope user --yes
   claude plugin install rrraw@ai-plugins --scope user --yes
   claude plugin install jobseeker@ai-plugins --scope user --yes
   claude plugin install humanizer@ai-plugins --scope user --yes
   claude plugin install product-manager@ai-plugins --scope user --yes
   ```

4. If the install summary asks for it, run `/reload-plugins`.

5. Verify: `claude plugin list` (or `/plugin` TUI).

**Monorepo / local checkout:** from the repo root, `uv run python scripts/install_claude_local.py` adds or repoints the local marketplace and installs/updates each catalog plugin.

## Manual install — Antigravity (GUI + CLI)

Plugins installed under `~/.gemini/config/plugins/` automatically sync across **Antigravity App (GUI)**, **Antigravity IDE**, and **Antigravity CLI (`agy`)**.

### Option 1: Install via `agy` CLI (recommended, syncs to GUI + CLI)

1. Fetch into a **temporary** clone, install each plugin with `agy plugin install`, then remove the temp clone:

   ```bash
   TMP="$(mktemp -d)"
   git clone --depth 1 https://github.com/rr-agentic-kit/ai-plugins.git "$TMP/ai-plugins"
   for name in context-eng-hero rrraw jobseeker humanizer product-manager; do
     agy plugin install "$TMP/ai-plugins/plugins/$name"
   done
   rm -rf "$TMP"
   ```

   *(If `agy` is not installed yet, you can copy each `$TMP/ai-plugins/plugins/$name` directory directly into `~/.gemini/config/plugins/$name` — Antigravity GUI and IDE discover it automatically without a restart.)*

2. Verify:
   - **CLI:** `agy plugin list` (or `/plugin` → **Installed** tab).
   - **GUI (App / IDE):** open **Customizations > Installed** to inspect each plugin's card, starter prompts, skills, and hooks.

### Option 2: Local checkout / shared catalog (`.agents/plugins.json`)

- **Monorepo dev install:** from a checkout of this repo, run `just install-antigravity` (or `uv run python scripts/install_antigravity_local.py`) to stage clean copies (without `.venv`) and install all catalog plugins via `agy plugin install`.
- **Direct workspace discovery:** opening this repository in Antigravity App, IDE, or CLI automatically discovers all catalog plugins via `.agents/plugins.json`.
- **Inherit across all projects:** keep a checkout and reference its `.agents/plugins.json` from `~/.gemini/config/plugins.json` (use an absolute path):

  ```json
  {
    "inherits": [
      {
        "path": "/absolute/path/to/ai-plugins/.agents/plugins.json"
      }
    ]
  }
  ```

  Add `"include_only": ["context-eng-hero", "humanizer"]` to load a subset.

## Manual install — Cursor

### Individual (recommended)

No Teams/Enterprise plan required. Cursor discovers plugins under `~/.cursor/plugins/local/` when **Allow Local Plugin Imports** is not disabled (Enterprise-only default-off setting).

1. Fetch plugins into a **temporary** clone, **copy** each plugin directory into the local plugins folder (do not leave a permanent checkout), then remove the temp clone:

   ```bash
   TMP="$(mktemp -d)"
   git clone --depth 1 https://github.com/rr-agentic-kit/ai-plugins.git "$TMP/ai-plugins"
   mkdir -p ~/.cursor/plugins/local
   for name in context-eng-hero rrraw jobseeker humanizer product-manager; do
     rm -rf ~/.cursor/plugins/local/"$name"
     cp -R "$TMP/ai-plugins/plugins/$name" ~/.cursor/plugins/local/"$name"
   done
   rm -rf "$TMP"
   ```

2. In Cursor: **Developer: Reload Window** (or restart Cursor).

3. Verify: open **Customize** in the sidebar and confirm `context-eng-hero`, `rrraw`, `jobseeker`, `humanizer`, and `product-manager` appear with their skills/commands.

If you already have this repo checked out for development, you may instead symlink `plugins/<name>` into `~/.cursor/plugins/local/<name>` and skip the temp clone—keep the checkout if you do that.

### Team / Enterprise

Dashboard → **Plugins** → **Team Marketplaces** → **Add Marketplace** → paste the repo URL. Requires a Teams/Enterprise plan.

## Updating

| Runtime | Steps |
|---------|--------|
| Claude Code | `/plugin update context-eng-hero@ai-plugins` (repeat per plugin), or re-run the non-interactive install commands / `scripts/install_claude_local.py` for a local marketplace. |
| Antigravity (GUI + CLI) | Re-run the temp-clone + `agy plugin install` block above (or `just install-antigravity` from a checkout). If using `~/.gemini/config/plugins.json` `inherits`, just `git pull` in the checkout. |
| Cursor (local copy) | Re-run the temp-clone + `cp -R` block above, then **Developer: Reload Window**. |
| Cursor (dev symlink) | `git pull` in the checkout, then reload the window. |

## Uninstalling

| Runtime | Steps |
|---------|--------|
| Claude Code | `claude plugin uninstall <name>@ai-plugins` (e.g. `context-eng-hero@ai-plugins`). |
| Antigravity (GUI + CLI) | `agy plugin uninstall <name>` (or uninstall from **Customizations > Installed** in Antigravity App, or remove `~/.gemini/config/plugins/<name>`). |
| Cursor | Remove `~/.cursor/plugins/local/<name>` (or the symlink), then reload the window. |

## Troubleshooting

If something fails, paste the error into your AI chat along with [INSTALL-AI.md](INSTALL-AI.md)—it has a troubleshooting table.

## See also

- [README.md](README.md) — plugin usage and repo overview
- [CONTRIBUTING.md](CONTRIBUTING.md) — monorepo development, tests, CI
