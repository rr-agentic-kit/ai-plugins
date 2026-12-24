"""Commands of the rr-builder refs that see what another branch or an open file has."""

import re
import subprocess
from pathlib import Path

import pytest

_REFS = Path(__file__).resolve().parents[3] / "plugins/rrraw/skills/rr-builder/refs"
_TASKS = "docs/rr/tasks/slice-001"
_FLOW = "docs/rr/slices/slice-001/ux-flow.md"


def _git(root: Path, *args: str) -> str:
    who = ("-c", "user.name=t", "-c", "user.email=t@example.com")
    quiet = ("-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null")
    result = subprocess.run(
        ["git", *who, *quiet, *args],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def _output(root: Path, ref: str, marker: str, commit: str = "") -> list[str]:
    """Run the first fenced command after ``marker``. git grep without a hit exits 1."""
    text = (_REFS / ref).read_text(encoding="utf-8").split(marker, 1)[1]
    block = re.search(r"```bash\n(.*?)```", text, re.S)
    assert block is not None
    command = block[1].replace("{slice_id}", "slice-001").replace("{commit}", commit)
    result = subprocess.run(
        ["sh", "-c", command], cwd=root, check=False, capture_output=True, text=True
    )
    assert result.stderr == ""
    return result.stdout.splitlines()


def _write(root: Path, name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _commit(root: Path, name: str, text: str = "x\n") -> str:
    _write(root, name, text)
    _git(root, "add", "--", name)
    _git(root, "commit", "-q", "-m", name)
    return _git(root, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q", "-b", "main")
    _commit(tmp_path, f"{_TASKS}/0003.md")
    _commit(tmp_path, _FLOW)
    return tmp_path


def _closed(root: Path) -> list[str]:
    return _output(root, "slice-pipeline.md", "**Closed on another branch**")


def test_nothing_is_closed(repo: Path):
    assert _closed(repo) == []


def test_closed_tasks_are_listed_with_their_branch(repo: Path):
    _git(repo, "switch", "-q", "-c", "feat/0004-refund")
    passed = "not checked: Stories (no workbench)\ntask-validate: PASS\n"
    _commit(repo, f"{_TASKS}/0004.task-validate.md", passed)
    _commit(repo, f"{_TASKS}/0005.task-validate.md", "task-validate: FAIL\n")
    _commit(repo, "docs/rr/tasks/slice-002/0009.task-validate.md", passed)
    _git(repo, "update-ref", "refs/remotes/origin/feat/0004-refund", "HEAD")
    _git(repo, "switch", "-q", "main")
    report = f"{_TASKS}/0004.task-validate.md"
    assert _closed(repo) == [
        f"refs/heads/feat/0004-refund:{report}",
        f"refs/remotes/origin/feat/0004-refund:{report}",
    ]


def _changed_since(root: Path, commit: str) -> list[str]:
    return _output(root, "ux-validate.md", "**Same source:**", commit)


def test_report_does_not_hold_after_a_change_of_the_flow(repo: Path):
    checked = _git(repo, "rev-parse", "HEAD")
    _commit(repo, _FLOW, "a new eac\n")
    assert _changed_since(repo, checked) == [_FLOW]


def test_report_does_not_hold_with_a_new_file_that_is_not_added(repo: Path):
    checked = _git(repo, "rev-parse", "HEAD")
    _write(repo, "docs/rr/slices/slice-001/show-1.md", "x\n")
    _write(repo, ".ai/ux/pay.png", "x\n")
    assert _changed_since(repo, checked) == []
    _write(repo, "src/New.tsx", "x\n")
    assert _changed_since(repo, checked) == ["src/New.tsx"]
