"""--setup on a 0.3 layout: pins, split requirement leaves, ranks, point efforts."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from validate_planning_script import setup as setup_mod
from validate_planning_script import workspace as ws
from validate_planning_script.checks import check_drift
from validate_planning_script.parse import parse_planning_dir

_PIN = {"rev": 2, "digest": "sha256:" + "a" * 64}
_FRONT = '---\ndoc_type: prd\ntrack: "0.1"\ndoc_rev: "?"\n{pins}\ncreated: 2026-09-09T17:23:00Z\n---\n'
_FEATURE = (
    "### PRD-1: Feature\n"
    "_parent_: BRD-1 | _kind_: container | _spec_: draft | _reach_: all "
    "| _impact_: 2 | _confidence_: high | _effort_: 29\n"
)
_LEAF = "#### PRD-1.1: Requirement\n_parent_: PRD-1 | _kind_: leaf | _spec_: draft\n"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _status(path: Path, levels: dict[str, object]) -> None:
    data = ws.default_unfrozen_status(1, stems=tuple(levels))
    data["levels"] = levels
    data["mint_hash"] = ws.compute_mint_hash(data)
    _write(path, yaml.safe_dump(data, sort_keys=False))


def _legacy_project(root: Path) -> Path:
    track = root / "docs" / "rr" / "0.1"
    _status(
        track / "discovery" / "status.yaml",
        {"brd": {"rev": _PIN["rev"], "digest": _PIN["digest"], "pins": {}}},
    )
    _status(
        track / "plan" / "status.yaml",
        {"prd": {"rev": "?", "digest": None, "pins": {"brd": _PIN}}},
    )
    pins = yaml.safe_dump({"pins": {"brd": _PIN}}, sort_keys=False).rstrip()
    _write(track / "plan" / "prd.md", _FRONT.format(pins=pins) + "\n" + _FEATURE)
    _write(track / "plan" / "prd" / "requirements.md", _LEAF)
    return track


def test_setup_keeps_brd_pin_held_in_business_status(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    track = _legacy_project(tmp_path)
    assert setup_mod.run_setup(tmp_path / "docs", tmp_path) == 0, capsys.readouterr()
    prd = (track / "requirements" / "prd.md").read_text(encoding="utf-8")
    assert ws.parse_frontmatter(prd)["pins"] == {"brd": _PIN}


def test_frontmatter_keeps_pin_when_parent_level_is_unreadable() -> None:
    status = {"levels": {"prd": {"rev": "?", "pins": {"brd": _PIN}}}}
    text, _ = ws.ensure_doc_frontmatter("# PRD\n", "prd", status)
    assert ws.parse_frontmatter(text)["pins"] == {"brd": _PIN}


def test_split_requirement_leaves_are_loaded(tmp_path: Path) -> None:
    _write(tmp_path / "prd.md", _FEATURE)
    _write(tmp_path / "prd" / "requirements.md", _LEAF)
    items, issues = parse_planning_dir(tmp_path)
    assert [(i.id, i.source_file) for i in items] == [
        ("PRD-1", "prd.md"),
        ("PRD-1.1", "prd/requirements.md"),
    ]
    assert not [i for i in issues if i.severity == "error"]


def test_rewrite_canonicalises_split_leaves(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()
    _write(tmp_path / "prd.md", _FEATURE)
    split = tmp_path / "prd" / "requirements.md"
    _write(split, _LEAF + "\n> quoted body\n")
    assert setup_mod.setup_cascade_format(tmp_path)[0] == "fixed"
    assert "> quoted" not in split.read_text(encoding="utf-8")


def test_container_ranks_are_compared_with_items_json(tmp_path: Path) -> None:
    _write(tmp_path / "prd.md", _FEATURE)
    items, _ = parse_planning_dir(tmp_path)
    row = items[0].to_record() | {"reach": "all", "impact": 2, "effort": 29}
    assert check_drift(items, [row]) == []
    stale = check_drift(items, [row | {"effort": "21"}])
    assert [i.message for i in stale] == ["effort doc='29' json='21'"]


@pytest.mark.parametrize(
    ("effort", "code"), [("29", "EFFORT_LEGACY"), ("huge", "INVALID_VALUE")]
)
def test_point_effort_only_warns(tmp_path: Path, effort: str, code: str) -> None:
    _write(tmp_path / "prd.md", _FEATURE.replace("29", effort))
    _, issues = parse_planning_dir(tmp_path)
    assert [i.code for i in issues] == [code]
