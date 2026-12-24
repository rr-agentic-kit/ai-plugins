"""Integration: validate_cursor_plugins against the real repo tree."""

from __future__ import annotations

import validate_cursor_plugins as m
from conftest import REPO_ROOT


def test_validate_cursor_plugins_repo_passes() -> None:
    errors = m.validate(REPO_ROOT)
    assert errors == [], "\n".join(errors)
