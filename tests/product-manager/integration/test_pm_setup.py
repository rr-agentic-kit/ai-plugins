"""--setup bootstrap/repair: template path, greenfield, stub-version, idempotence."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pm_validate as vp
import pytest

STUB_ES = """\
---
version: 1
traces_from: none
---

# Exec summary

## ES-1: Competitive window
_parent_: — | _kind_: leaf | _spec_: ready | _moscow_: Must

Why now.
"""


def parse_setup_out(out: str) -> dict[str, tuple[str, str]]:
    result: dict[str, tuple[str, str]] = {}
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        if parts[0] == "note":
            continue
        result[parts[0]] = (parts[1], parts[2])
    return result


def invoke_setup(
    tmp_path: Path, capsys: object, *, docs: Path | None = None
) -> tuple[int, dict[str, tuple[str, str]]]:
    argv = ["--setup", "--repo-root", str(tmp_path)]
    if docs is not None:
        argv.extend(["--docs-root", str(docs)])
    code = vp.main(argv)
    captured = capsys.readouterr()  # type: ignore[attr-defined]
    return code, parse_setup_out(captured.out)


GREENFIELD_ROWS = [
    ("docs root", "created"),
    ("pm directory", "created"),
    ("discovery directory", "created"),
    ("plan directory", "created"),
    ("root SoT load line", "fixed"),
    ("agent.plan.md", "created"),
    (vp.RRR_STATUS_NAME, "created"),
    ("discovery status.yaml", "created"),
    ("plan status.yaml", "created"),
    ("cascade format", "ok"),
    ("cascade versioning", "ok"),
]


@dataclass
class Setup:
    root: Path
    code: int
    rows: dict[str, tuple[str, str]]

    @property
    def rr(self) -> Path:
        return self.root / "docs" / "pm"


@pytest.fixture
def greenfield(tmp_path: Path, capsys: object) -> Setup:
    (tmp_path / "CLAUDE.md").write_text("# Project\n", encoding="utf-8")
    code, rows = invoke_setup(tmp_path, capsys)
    return Setup(tmp_path, code, rows)


def test_setup_greenfield_smoke(greenfield: Setup) -> None:
    assert greenfield.code == 0
    assert (greenfield.root / "docs").is_dir()
    assert (greenfield.rr / vp.RRR_STATUS_NAME).is_file()


def test_setup_greenfield_reports_exactly_the_setup_sections(
    greenfield: Setup,
) -> None:
    assert set(greenfield.rows) == set(vp.SETUP_SECTIONS)
    assert "pr validate workflow" not in greenfield.rows


@pytest.mark.parametrize(("section", "expected"), GREENFIELD_ROWS)
def test_setup_greenfield_section_status(
    greenfield: Setup, section: str, expected: str
) -> None:
    assert greenfield.rows[section][0] == expected


@pytest.mark.parametrize(
    "relative",
    ["docs", "docs/pm", "docs/pm/0.1/discovery", "docs/pm/0.1/plan"],
)
def test_setup_greenfield_creates_directory(greenfield: Setup, relative: str) -> None:
    assert (greenfield.root / relative).is_dir()


@pytest.mark.parametrize(
    "relative",
    [
        f"docs/pm/{vp.RRR_STATUS_NAME}",
        "docs/pm/agent.plan.md",
        "docs/pm/0.1/discovery/status.yaml",
        "docs/pm/0.1/plan/status.yaml",
    ],
)
def test_setup_greenfield_creates_file(greenfield: Setup, relative: str) -> None:
    assert (greenfield.root / relative).is_file()


def test_setup_greenfield_creates_no_cascade_docs(greenfield: Setup) -> None:
    discovery = greenfield.rr / "0.1" / "discovery"
    plan = greenfield.rr / "0.1" / "plan"
    present = [
        path.name
        for phase, stems in ((discovery, vp.DISCOVERY_STEMS), (plan, vp.PLAN_STEMS))
        for stem in stems
        for path in [phase / f"{stem}.md"]
        if path.exists()
    ]
    assert present == []


@pytest.mark.parametrize(
    "relative",
    [
        ".github/workflows/rrr-validate-planning.yml",
        "docs/pm/future.md",
        "AGENTS.md",
    ],
)
def test_setup_greenfield_does_not_create(greenfield: Setup, relative: str) -> None:
    assert not (greenfield.root / relative).exists()


def test_setup_greenfield_appends_load_line_to_existing_sot(greenfield: Setup) -> None:
    _, load_line, _ = vp.parse_agent_config()
    sot = (greenfield.root / "CLAUDE.md").read_text(encoding="utf-8")
    assert "docs/pm/agent.plan.md" in load_line
    assert load_line in sot


def test_setup_greenfield_agent_plan_matches_template(greenfield: Setup) -> None:
    _, _, body = vp.parse_agent_config()
    written = (greenfield.rr / "agent.plan.md").read_text(encoding="utf-8")
    assert written == (body if body.endswith("\n") else body + "\n")


def test_setup_greenfield_rrr_status_payload(greenfield: Setup) -> None:
    summary, issues = vp.load_status(greenfield.rr / vp.RRR_STATUS_NAME)
    assert not issues
    assert summary is not None
    assert (summary["phase"], str(summary["track"])) == ("discovery", "0.1")
    assert summary["discovery_complete"] is False
    assert "summary" in summary
    assert "levels" not in summary


@pytest.mark.parametrize(
    ("phase", "stems"),
    [("discovery", vp.DISCOVERY_STEMS), ("plan", vp.PLAN_STEMS)],
)
def test_setup_greenfield_phase_status_levels_unfrozen(
    greenfield: Setup, phase: str, stems: tuple[str, ...]
) -> None:
    status, _ = vp.load_status(greenfield.rr / "0.1" / phase / "status.yaml")
    assert status is not None
    assert set(status["levels"]) == set(stems)
    assert {row["rev"] for row in status["levels"].values()} == {"?"}


@pytest.mark.parametrize("phase", ["discovery", "plan"])
def test_setup_greenfield_phase_status_mint_hash_valid(
    greenfield: Setup, phase: str
) -> None:
    status, _ = vp.load_status(greenfield.rr / "0.1" / phase / "status.yaml")
    assert status is not None
    assert status["mint_hash"] == vp.compute_mint_hash(status)


def test_setup_does_not_create_missing_sot(tmp_path: Path, capsys: object) -> None:
    (tmp_path / "CLAUDE.md").write_text("# Project\n", encoding="utf-8")
    invoke_setup(tmp_path, capsys)
    assert not (tmp_path / "AGENTS.md").exists()
    assert not (tmp_path / "GEMINI.md").exists()


@pytest.fixture
def stub_migration(tmp_path: Path, capsys: object) -> Setup:
    discovery = tmp_path / "docs" / "discovery"
    discovery.mkdir(parents=True)
    (discovery / "executive-summary.md").write_text(STUB_ES, encoding="utf-8")
    (tmp_path / "CLAUDE.md").write_text("# Project\n", encoding="utf-8")
    code, rows = invoke_setup(tmp_path, capsys)
    return Setup(tmp_path, code, rows)


def _migrated_frontmatter(setup: Setup) -> dict[str, object]:
    doc = setup.rr / "0.1" / "discovery" / "executive-summary.md"
    return vp.parse_frontmatter(doc.read_text(encoding="utf-8"))


def test_setup_stub_migration_mints_unfrozen_level(stub_migration: Setup) -> None:
    status, _ = vp.load_status(stub_migration.rr / "0.1" / "discovery" / "status.yaml")
    assert status is not None
    assert status["levels"]["executive-summary"]["rev"] == "?"


def test_setup_idempotent_second_run(tmp_path: Path, capsys: object) -> None:
    (tmp_path / "CLAUDE.md").write_text("# Project\n", encoding="utf-8")
    first, _ = invoke_setup(tmp_path, capsys)
    assert first == 0
    second, rows = invoke_setup(tmp_path, capsys)
    assert second == 0
    assert {name: status for name, (status, _) in rows.items()} == {
        section: "ok" for section in vp.SETUP_SECTIONS
    }


def test_setup_from0_when_only_statuses(tmp_path: Path, capsys: object) -> None:
    (tmp_path / "CLAUDE.md").write_text("# Project\n", encoding="utf-8")
    invoke_setup(tmp_path, capsys)
    rr = tmp_path / "docs" / "pm"
    assert (rr / vp.RRR_STATUS_NAME).is_file()
    assert (rr / "agent.plan.md").is_file()
    assert not vp.has_cascade_docs(rr / "0.1" / "discovery")
    assert not vp.has_cascade_docs(rr / "0.1" / "plan")


def test_setup_fills_challenge_on_legacy_status(tmp_path: Path, capsys: object) -> None:
    discovery = tmp_path / "docs" / "discovery"
    discovery.mkdir(parents=True)
    status = vp.default_unfrozen_status(
        vp.parse_agent_config()[0], stems=vp.DISCOVERY_STEMS
    )
    recorded = status["mint_hash"]
    del status["challenge"]
    del status["next_challenge"]
    vp.write_status_yaml(discovery / "status.yaml", status)
    (tmp_path / "CLAUDE.md").write_text("# Project\n", encoding="utf-8")
    code, _ = invoke_setup(tmp_path, capsys)
    assert code == 0
    migrated = tmp_path / "docs" / "pm" / "0.1" / "discovery"
    reloaded, _ = vp.load_status(migrated / "status.yaml")
    assert reloaded is not None
    assert reloaded["challenge"] == {}
    assert reloaded["next_challenge"] == {}
    assert reloaded["mint_hash"] == recorded
