"""The command under § Id allocation of task-template.md prints the next free id."""

import re
import subprocess
from pathlib import Path

import pytest

_TEMPLATE = (
    Path(__file__).resolve().parents[3]
    / "plugins/rrraw/skills/s-prepare/refs/task-template.md"
)
_TASKS = "docs/rr/tasks"


def _command() -> str:
    section = _TEMPLATE.read_text(encoding="utf-8").split("## Id allocation")[1]
    block = re.search(r"```bash\n(.*?)```", section, re.S)
    assert block is not None
    return block[1]


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


def _next_id(root: Path) -> str:
    result = subprocess.run(
        ["sh", "-c", _command()], cwd=root, check=True, capture_output=True, text=True
    )
    return result.stdout


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q", "-b", "main")
    return tmp_path


def _write(root: Path, name: str, text: str = "x\n") -> None:
    path = root / _TASKS / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _ref(root: Path, name: str) -> None:
    """Point a ref at an empty commit."""
    commit = subprocess.run(
        [
            *("git", "-c", "user.name=t", "-c", "user.email=t@example.com"),
            *("commit-tree", "-m", "x", "4b825dc642cb6eb9a060e54bf8d69288fbee4904"),
        ],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    _git(root, "update-ref", name, commit)


def test_first_id_is_one(repo: Path):
    assert _next_id(repo) == "1\n"


@pytest.mark.parametrize("value", ["9", '"0009"', "9  # next free id"])
def test_registry(repo: Path, value: str):
    _write(repo, "registry.yaml", f"next_id: {value}\n")
    _write(repo, "slice-001/0003.md")
    assert _next_id(repo) == "9\n"


def test_files_count_and_sidecars_do_not(repo: Path):
    _write(repo, "registry.yaml", "next_id: 2\n")
    _write(repo, "slice-001/0008.md")
    _write(repo, "slice-002/0010.md")
    _write(repo, "slice-002/0040-1.plan.md")
    _write(repo, "slice-002/0041.task-validate.md")
    assert _next_id(repo) == "11\n"


@pytest.mark.parametrize(
    ("ref", "expected"),
    [
        ("refs/heads/feat/0012-guest-pays", "13\n"),
        ("refs/heads/feat/0012-2-second-step", "13\n"),
        ("refs/remotes/origin/feat/0019-refund", "20\n"),
        ("refs/heads/chore/0099-cleanup", "7\n"),
        ("refs/heads/feat/refund-2", "7\n"),
    ],
)
def test_task_branches_that_are_not_merged(repo: Path, ref: str, expected: str):
    _write(repo, "registry.yaml", "next_id: 7\n")
    _ref(repo, ref)
    assert _next_id(repo) == expected
