"""Agent-config parse from plugin refs (no planning dir)."""

from __future__ import annotations

import re
from typing import Any

import pytest
import validate_planning_script as vp
import yaml


@pytest.fixture(scope="module")
def fence_injection() -> dict[str, Any]:
    """Injection mapping parsed independently from the agent-config fence."""
    config = vp.AGENT_CONFIG_PATH.read_text(encoding="utf-8")
    match = re.search(r"```yaml\n(injection:.*?)\n```", config, re.DOTALL)
    assert match is not None
    return yaml.safe_load(match.group(1))["injection"]


def test_parse_agent_config_version_matches_fence(
    fence_injection: dict[str, Any],
) -> None:
    version, _, _ = vp.parse_agent_config()
    assert isinstance(version, int)
    assert version >= 1
    assert version == fence_injection["version"]


def test_parse_agent_config_load_line_matches_fence(
    fence_injection: dict[str, Any],
) -> None:
    _, load_line, _ = vp.parse_agent_config()
    assert load_line == fence_injection["load_line"].strip()
    assert "docs/rr/agent.plan.md" in load_line


def test_parse_agent_config_body_is_nonempty_template() -> None:
    _, _, body = vp.parse_agent_config()
    assert body.strip()
    assert "<!-- agent-plan-template -->" not in body


def test_parse_agent_config_body_names_status_files_and_skill() -> None:
    _, _, body = vp.parse_agent_config()
    assert "Read `status.yaml` in this directory" in body
    assert "`{track}/business/_state/status.yaml`" in body
    assert "`{track}/requirements/_state/status.yaml`" in body
    assert "rrr-status.yaml" not in body
    assert "rr-requirements" in body


def test_parse_agent_config_fence_declares_injection_keys(
    fence_injection: dict[str, Any],
) -> None:
    assert {"version", "load_line"} <= set(fence_injection)
