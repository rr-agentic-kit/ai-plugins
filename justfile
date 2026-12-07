# Hook/CI façade: recipes delegate to mise tasks (mise owns command bodies).
# Legacy python_lint_paths kept for release/branch helpers that still call uv directly.

python_lint_paths := "plugins/context-eng-hero/scripts plugins/rrraw/scripts plugins/*/skills/*/scripts scripts tests/context-eng-hero tests/rrraw tests/scripts"

ruff *args:
    mise run ruff -- {{args}}

black *args:
    mise run black -- {{args}}

test-unit *FILES:
    mise run test:unit -- {{FILES}}

test *FILES:
    mise run test -- {{FILES}}

test-coverage:
    mise run test:coverage

mypy:
    mise run mypy

bandit *args:
    mise run bandit -- {{args}}

pip-audit:
    mise run audit:pip

validate-versions:
    mise run validate:versions

check-yaml *FILES:
    mise run check:yaml -- {{FILES}}

check-json *FILES:
    mise run check:json -- {{FILES}}

# Aliases (staged vs push is lefthook {staged_files} / {push_files} — same validator)
check-staged-yaml *FILES:
    just check-yaml {{FILES}}

check-staged-json *FILES:
    just check-json {{FILES}}

validate-plugins:
    mise run validate:plugins

hooks-install:
    mise run hooks:install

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

ci-release *ARGS:
    uv run python scripts/ci_release_control.py {{ARGS}}

test-scripts *ARGS:
    uv run pytest tests/scripts/ {{ARGS}}