# Task SoT: recipe bodies live here. mise.toml pins tools only, so every tool
# call goes through `mise exec --` (works in hooks and CI without shell activation).
# Hook-passed paths arrive as positional args ("$@"); flags must survive in both
# the path and the default-path branch.

set positional-arguments

LINT_PATHS := "plugins/context-eng-hero/scripts plugins/rrraw/scripts plugins/product-manager/scripts plugins/*/skills/*/scripts scripts tests/context-eng-hero tests/humanizer tests/rrraw tests/product-manager tests/scripts"

ruff *args:
    #!/usr/bin/env bash
    set -euo pipefail
    if scripts/hooks/lint_has_path_args.sh "$@"; then
      exec mise exec -- uv run ruff check "$@"
    fi
    # shellcheck disable=SC2086
    exec mise exec -- uv run ruff check "$@" {{LINT_PATHS}}

black *args:
    #!/usr/bin/env bash
    set -euo pipefail
    if scripts/hooks/lint_has_path_args.sh "$@"; then
      exec scripts/hooks/black_path_args.sh "$@"
    fi
    # shellcheck disable=SC2086
    exec mise exec -- uv run black "$@" {{LINT_PATHS}}

# Hook-scoped unit tests (paths) or full tests/; parallel when full.
test-unit *FILES:
    mise exec -- uv run python scripts/hooks/pytest_scope.py unit "$@"

# Full unit + fail-under; no coverage.xml (pre-push / CI quality).
test *FILES:
    mise exec -- uv run python scripts/hooks/pytest_scope.py full "$@"

# Export coverage.xml for Sonar (CI sonarcloud job only).
test-coverage:
    mise exec -- uv run python scripts/hooks/pytest_scope.py coverage

mypy:
    mise exec -- uv run mypy

bandit *args:
    #!/usr/bin/env bash
    set -euo pipefail
    if scripts/hooks/lint_has_path_args.sh "$@"; then
      exec mise exec -- uv run bandit -q "$@" -c pyproject.toml
    fi
    exec mise exec -- uv run bandit -q "$@" -r plugins/context-eng-hero/scripts plugins/rrraw/scripts plugins/product-manager/scripts -c pyproject.toml

# pip-audit against a frozen uv export.
pip-audit:
    #!/usr/bin/env bash
    set -euo pipefail
    req="$(mktemp)"
    trap 'rm -f "$req"' EXIT
    mise exec -- uv export --frozen --format requirements.txt -o "$req" >/dev/null
    mise exec -- uv run pip-audit -r "$req"

validate-versions:
    mise exec -- uv run python scripts/validate_plugin_versions.py

# Validate YAML/JSON paths (lefthook {staged_files} or {push_files}).
check-yaml *FILES:
    mise exec -- uv run python scripts/hooks/validate_staged_yaml.py "$@"

check-json *FILES:
    mise exec -- uv run python scripts/hooks/validate_staged_json.py "$@"

# Aliases (staged vs push is lefthook {staged_files} / {push_files} — same validator)
check-staged-yaml *FILES:
    just check-yaml {{FILES}}

check-staged-json *FILES:
    just check-json {{FILES}}

# Manifest validation per runtime (offline).
validate-claude:
    #!/usr/bin/env bash
    set -euo pipefail
    mise exec -- claude --version
    mise exec -- claude plugin validate .
    for d in plugins/*/; do
      mise exec -- claude plugin validate "./${d%/}"
    done

validate-cursor:
    mise exec -- cursor-agent --version
    mise exec -- uv run python scripts/validate_cursor_plugins.py

validate-codex:
    mise exec -- codex --version
    mise exec -- uv run python scripts/codex_plugins.py --check

validate-antigravity:
    mise exec -- agy --version
    mise exec -- uv run python scripts/antigravity_plugins.py --check --validate-cli

# Aggregate of the per-runtime validators (hook + CI entry point).
validate-plugins: validate-claude validate-cursor validate-codex validate-antigravity

# Register marketplace -> list -> install plugins -> list (isolated config dirs).
e2e-claude:
    mise exec -- uv run python scripts/e2e_marketplace.py claude

# cursor-agent has no plugin install/list CLI and its marketplace cmds need an API key.
e2e-cursor: validate-cursor

e2e-codex:
    mise exec -- uv run python scripts/e2e_marketplace.py codex

e2e-antigravity:
    mise exec -- uv run python scripts/e2e_marketplace.py antigravity

e2e: e2e-claude e2e-cursor e2e-codex e2e-antigravity

# Match CI tool install + Python deps (locked).
ci-sync:
    mise install --locked
    mise exec -- uv sync --all-groups

# Run after clone or lefthook.yml changes.
hooks-install:
    mise exec -- lefthook install

release *ARGS:
    uv run python scripts/release.py {{ARGS}}

branch-new *ARGS:
    uv run python scripts/branch_new.py {{ARGS}}

create-pr *ARGS:
    uv run python scripts/create_pr.py {{ARGS}}

bump kind:
    uv run python scripts/bump_plugins_version.py {{kind}}

install-claude:
    uv run python scripts/install_claude_local.py

install-antigravity *ARGS:
    mise exec -- uv run python scripts/install_antigravity_local.py {{ARGS}}

ci-release *ARGS:
    uv run python scripts/ci_release_control.py {{ARGS}}

test-scripts *ARGS:
    uv run pytest tests/scripts/ {{ARGS}}
