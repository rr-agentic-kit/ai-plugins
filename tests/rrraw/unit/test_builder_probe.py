"""Unit tests for plugins/rrraw/scripts/builder_probe.py."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

SCRIPT_PATH = (
    Path(__file__).resolve().parents[3]
    / "plugins"
    / "rrraw"
    / "scripts"
    / "builder_probe.py"
)


def _load_module():
    spec = importlib.util.spec_from_file_location("builder_probe", SCRIPT_PATH)
    assert spec is not None
    assert spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["builder_probe"] = mod
    spec.loader.exec_module(mod)
    return mod


bp = _load_module()


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(repo),
        text=True,
        capture_output=True,
        check=True,
    )
    return proc.stdout.strip()


def _init_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test")
    (repo / "README.md").write_text("init\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    _git(repo, "commit", "-m", "init")
    return repo


def test_cursor_picks_first_unblocked_task_and_stage(tmp_path: Path) -> None:
    sdir = tmp_path / "slice-a"
    sdir.mkdir()
    (sdir / "task-summary.md").write_text(
        "---\nbuilder_stage: build\n---\n", encoding="utf-8"
    )
    (sdir / "0001.md").write_text(
        "---\npipeline_granularity: task\ntask_plan_done: true\n---\n", encoding="utf-8"
    )
    (sdir / "0001.task-validate.md").write_text(
        "task-validate: PASS\n", encoding="utf-8"
    )
    (sdir / "0002.md").write_text(
        "---\ndepends_on: [0001]\npipeline_granularity: task\ntask_plan_done: true\nbuild_unit_index: 1\n---\n",
        encoding="utf-8",
    )
    (sdir / "0002.plan.md").write_text(
        "# Plan\n## Build units\n### Unit 1\n### Unit 2\n", encoding="utf-8"
    )

    out = bp.probe_cursor(sdir)
    assert out["active_task"] == "0002"
    assert out["granularity"] == "task"
    assert out["next_stage"] == "build"
    assert out["closed_tasks"] == ["0001"]
    assert out["open_tasks"] == ["0002"]


def test_cursor_detects_step_granularity_and_blocked_dep(tmp_path: Path) -> None:
    sdir = tmp_path / "slice-b"
    sdir.mkdir()
    (sdir / "0001.md").write_text(
        "---\nstep_plan_done: true\nstep_build_done: true\n---\n", encoding="utf-8"
    )
    (sdir / "0001-1.plan.md").write_text("# step 1\n", encoding="utf-8")
    (sdir / "0002.md").write_text("---\ndepends_on: [0001]\n---\n", encoding="utf-8")

    out = bp.probe_cursor(sdir)
    assert out["active_task"] == "0001"
    assert out["granularity"] == "step"
    assert out["next_stage"] == "refactor"

    blocked = bp.probe_cursor(sdir, requested_task="2")
    assert blocked["next_stage"] == "blocked_dependency"
    assert blocked["unmet_dependencies"] == ["0001"]


def test_cursor_all_closed_returns_slice_validate_or_delivered(tmp_path: Path) -> None:
    sdir = tmp_path / "slice-c"
    sdir.mkdir()
    (sdir / "0001.md").write_text("---\nstatus: done\n---\n", encoding="utf-8")
    assert bp.probe_cursor(sdir)["next_stage"] == "slice_validate"

    (sdir / "task-summary.md").write_text(
        "---\nbuilder_stage: delivered\n---\n", encoding="utf-8"
    )
    assert bp.probe_cursor(sdir)["next_stage"] == "delivered"


def test_closed_branches_and_left_out_ancestry(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    base_sha = _git(repo, "rev-parse", "HEAD")

    _git(repo, "checkout", "-b", "feat/0001-bad")
    report_dir = repo / "docs" / "rr" / "tasks" / "s1"
    report_dir.mkdir(parents=True)
    (report_dir / "0001.task-validate.md").write_text(
        "task-validate: PASS\n", encoding="utf-8"
    )
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "bad task 1")

    _git(repo, "checkout", "-b", "feat/0002-stacked")
    (report_dir / "0002.task-validate.md").write_text(
        "task-validate: PASS\n", encoding="utf-8"
    )
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "task 2 on bad")

    res = bp.probe_closed_branches(
        repo,
        slice_id="s1",
        default_branch="main",
        left_out=[("refs/heads/feat/0001-bad", base_sha)],
    )
    by_pair = {
        (m["ref"], m["task_id"]): m["derived_from_left_out"] for m in res["matches"]
    }
    assert by_pair[("refs/heads/feat/0002-stacked", "0002")] == [
        "refs/heads/feat/0001-bad"
    ]
    assert by_pair[("refs/heads/feat/0001-bad", "0001")] == []


def test_stacked_base_resolves_top_of_chain_and_ambiguity(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)

    _git(repo, "checkout", "-b", "feat/0001-a")
    (repo / "a.txt").write_text("a\n", encoding="utf-8")
    _git(repo, "add", "a.txt")
    _git(repo, "commit", "-m", "a")

    _git(repo, "checkout", "-b", "feat/0002-b")
    (repo / "b.txt").write_text("b\n", encoding="utf-8")
    _git(repo, "add", "b.txt")
    _git(repo, "commit", "-m", "b")

    _git(repo, "checkout", "-b", "feat/0003-c")
    (repo / "c.txt").write_text("c\n", encoding="utf-8")
    _git(repo, "add", "c.txt")
    _git(repo, "commit", "-m", "c")

    cands = [
        {"head": "feat/0001-a", "base": "main"},
        {"head": "feat/0002-b", "base": "feat/0001-a"},
    ]
    res = bp.probe_stacked_base(repo, default_branch="main", candidates=cands)
    assert res["resolved_base"] == "feat/0002-b"
    assert res["ambiguous"] is False

    # Independent unrelated branch merged in creates ambiguity.
    _git(repo, "checkout", "main")
    _git(repo, "checkout", "-b", "feat/0099-other")
    (repo / "o.txt").write_text("o\n", encoding="utf-8")
    _git(repo, "add", "o.txt")
    _git(repo, "commit", "-m", "other")
    _git(repo, "checkout", "feat/0003-c")
    _git(repo, "merge", "--no-edit", "feat/0099-other")

    cands_ambig = [*cands, {"head": "feat/0099-other", "base": "main"}]
    res_ambig = bp.probe_stacked_base(
        repo, default_branch="main", candidates=cands_ambig
    )
    assert res_ambig["ambiguous"] is True
    assert set(res_ambig["competing_chains"]) == {"feat/0002-b", "feat/0099-other"}


def test_cli_cursor_json_output(tmp_path: Path, capsys) -> None:
    sdir = tmp_path / "slice-cli"
    sdir.mkdir()
    (sdir / "0001.md").write_text("---\n---\n", encoding="utf-8")
    rc = bp.main(["cursor", "--slice-dir", str(sdir)])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["active_task"] == "0001"
    assert payload["next_stage"] == "plan"


def test_cli_stacked_base_candidates_json_and_traversal_guard(
    tmp_path: Path, capsys
) -> None:
    repo = _init_repo(tmp_path)
    cand_file = repo / "cands.json"
    cand_file.write_text("[]", encoding="utf-8")

    rc_inline = bp.main(
        ["stacked-base", "--repo-root", str(repo), "--candidates-json", "[]"]
    )
    assert rc_inline == 0
    assert json.loads(capsys.readouterr().out)["resolved_base"] == "main"

    rc_file = bp.main(
        ["stacked-base", "--repo-root", str(repo), "--candidates-json", "cands.json"]
    )
    assert rc_file == 0
    assert json.loads(capsys.readouterr().out)["resolved_base"] == "main"

    outside = tmp_path / "outside.json"
    outside.write_text("[]", encoding="utf-8")
    rc_escape = bp.main(
        [
            "stacked-base",
            "--repo-root",
            str(repo),
            "--candidates-json",
            "../outside.json",
        ]
    )
    assert rc_escape == 2
    assert "must stay within repo-root" in capsys.readouterr().err
