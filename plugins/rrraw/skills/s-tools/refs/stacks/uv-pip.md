# Stack: uv / pip (Python)

**Markers:** `uv.lock`, `pyproject.toml`, CI `setup-uv`.

## mise tools

```toml
[tools]
uv = "0.9"  # pin minor; lock resolves exact
```

## Tasks (template)

Python deps stay in `uv.lock`; **`[tasks]` bodies use `mise exec -- uv run`** so the pinned `uv` binary is always used. Hooks: `just …` → `mise run <task>`.

```toml
[tasks."test:unit"]
# Hook: pytest_scope.py unit {staged_files} — test-only → those files; product/config → tests/ -n auto
run = "mise exec -- uv run python scripts/hooks/pytest_scope.py unit"

[tasks.test]
run = "mise exec -- uv run pytest tests/ -q -n auto --cov --cov-fail-under=80"

[tasks."test:coverage"]
run = "mise exec -- uv run pytest tests/ -q -n auto --cov --cov-report=xml"

[tasks."ci:sync"]
run = "mise install --locked && mise exec -- uv sync --all-groups"
```

`ci:sync` is compound and takes no caller args by design. Hook-scoped pytest args go through `pytest_scope.py`, not the task string.

Add `pytest-xdist` to dev deps. Coverage include/omit lives in `pyproject.toml` `[tool.coverage.run]` — use bare `pytest --cov` (no path args).

## Hook tier placement

| Tier | Command |
|------|---------|
| pre-commit | `just test-unit` |
| pre-push | `just test` |
| Sonar CI job | `just test-coverage` |

## Quiet flags

- pytest: `-q` locally; CI may use `-v` on quality job only
- `mise exec -- uv run -q` when invoking tools

## Anti-patterns

- `pip install` / bare `python -m pytest` in lefthook YAML
- `uv run` in hook YAML instead of `just` → `mise run`
- `--cov-report=xml` on `test` or pre-push
- Missing `-n auto` when suite is large enough to matter