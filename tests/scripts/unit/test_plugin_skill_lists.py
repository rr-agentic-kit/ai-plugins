"""The explicit skill lists of the shipped manifests match the skills on disk."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

PLUGINS = Path(__file__).resolve().parents[3] / "plugins"
MANIFESTS = sorted(
    path
    for runtime in ("claude", "cursor")
    for path in PLUGINS.glob(f"*/.{runtime}-plugin/plugin.json")
    if isinstance(json.loads(path.read_text(encoding="utf-8")).get("skills"), list)
)


@pytest.mark.parametrize(
    "manifest", MANIFESTS, ids=lambda path: path.relative_to(PLUGINS).as_posix()
)
def test_manifest_lists_every_skill_on_disk(manifest: Path) -> None:
    plugin = manifest.parents[1]
    listed = json.loads(manifest.read_text(encoding="utf-8"))["skills"]
    on_disk = [path.parent for path in plugin.glob("skills/*/SKILL.md")]
    assert sorted(plugin / entry for entry in listed) == sorted(on_disk)
