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


def _git(root: Path, *args: str) -> str:
    who = ("-c", "user.name=t", "-c", "user.email=t@example.com")
    result = subprocess.run(
        ["git", *who, *args],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
        input="",
    )
    return result.stdout.strip()


def _next_id(root: Path, tasks: str = _TASKS) -> str:
    first, rest = _command().split("\n", 1)
    assert first == f"tasks={_TASKS}"
    result = subprocess.run(
        ["sh", "-c", f"tasks={tasks}\n{rest}"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q", "-b", "main")
    return tmp_path


def _write(root: Path, name: str, text: str = "x\n", tasks: str = _TASKS) -> None:
    path = root / tasks / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _ref(root: Path, name: str) -> None:
    """Point a ref at an empty commit."""
    tree = _git(root, "hash-object", "-t", "tree", "--stdin")
    _git(root, "update-ref", name, _git(root, "commit-tree", "-m", "x", tree))


def _commit_elsewhere(
    root: Path, name: str, ref: str = "refs/heads/plan-of-the-slice"
) -> None:
    """Commit one file on a branch without a task id, and leave that branch."""
    _write(root, name)
    _git(root, "add", "--force", "--", _TASKS)
    tree = _git(root, "write-tree")
    commit = _git(root, "commit-tree", "-m", "x", tree)
    _git(root, "update-ref", ref, commit)
    _git(root, "rm", "-r", "-q", "--force", "--", _TASKS)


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


@pytest.mark.parametrize("ref", ["refs/heads/plan", "refs/remotes/origin/plan"])
def test_task_file_that_is_only_on_another_branch(repo: Path, ref: str):
    _commit_elsewhere(repo, "slice-001/0010.md", ref)
    assert not (repo / _TASKS).exists()
    assert _next_id(repo) == "11\n"


def test_sidecar_that_is_only_on_another_branch(repo: Path):
    _commit_elsewhere(repo, "slice-001/0006-1.plan.md")
    assert _next_id(repo) == "1\n"


def test_folder_without_planning_files(repo: Path):
    tasks = ".ai/tasks"
    _commit_elsewhere(repo, "slice-001/0020.md")
    _write(repo, "registry.yaml", "next_id: 9\n")
    _write(repo, "registry.yaml", "next_id: 3\n", tasks)
    assert _next_id(repo, tasks) == "3\n"
    _write(repo, "refund/0004.md", tasks=tasks)
    assert _next_id(repo, tasks) == "5\n"


def test_outside_a_git_repository(tmp_path: Path):
    _write(tmp_path, "slice-001/0002.md")
    assert _next_id(tmp_path) == "3\n"
