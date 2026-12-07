# Shared Python lint/format roots (Ruff + Black). Shell-expands globs at run time.
python_lint_paths := "plugins/context-eng-hero/scripts plugins/rrraw/scripts plugins/*/skills/*/scripts scripts tests/context-eng-hero tests/rrraw tests/scripts"

# Lint. Pass-through args: `just ruff`, `just ruff --fix`
ruff *args:
    #!/usr/bin/env bash
    set -euo pipefail
    uv run ruff check {{args}} {{python_lint_paths}}

# Format. Check: `just black --check`. Write: `just black`
black *args:
    #!/usr/bin/env bash
    set -euo pipefail
    uv run black {{args}} {{python_lint_paths}}

release *ARGS:
    uv run python scripts/release.py {{ARGS}}

branch-new *ARGS:
    uv run python scripts/branch_new.py {{ARGS}}

create-pr *ARGS:
    uv run python scripts/create_pr.py {{ARGS}}

validate-versions:
    uv run python scripts/validate_plugin_versions.py

bump kind:
    uv run python scripts/bump_plugins_version.py {{kind}}

install-claude:
    uv run python scripts/install_claude_local.py

ci-release *ARGS:
    uv run python scripts/ci_release_control.py {{ARGS}}

test-scripts *ARGS:
    uv run pytest tests/scripts/ {{ARGS}}

validate-plugins:
    #!/usr/bin/env bash
    set -euo pipefail
    mise exec -- claude --version
    mise exec -- cursor-agent --version
    mise exec -- claude plugin validate .
    for d in plugins/*/; do
      mise exec -- claude plugin validate "./${d%/}"
    done
    uv run python scripts/validate_cursor_plugins.py
