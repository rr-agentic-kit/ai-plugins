"""The command under § Number of show.md prints the number of the next show file."""

import re
import subprocess
from pathlib import Path

import pytest

_REF = (
    Path(__file__).resolve().parents[3] / "plugins/rrraw/skills/rr-builder/refs/show.md"
)
_SLICE = "docs/rr/slices/slice-001"


def _command() -> str:
    section = _REF.read_text(encoding="utf-8").split("## Number")[1]
    block = re.search(r"```bash\n(.*?)```", section, re.S)
    assert block is not None
    return block[1].replace("{slice_id}", "slice-001")


def _git(root: Path, *args: str) -> str:
    who = ("-c", "user.name=t", "-c", "user.email=t@example.com")
    result = subprocess.run(
        ["git", *who, *args], cwd=root, check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def _next_number(root: Path) -> str:
    result = subprocess.run(
        ["sh", "-c", _command()], cwd=root, check=True, capture_output=True, text=True
    )
    return result.stdout


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q", "-b", "main")
    return tmp_path


def _write(root: Path, name: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x\n", encoding="utf-8")


def _commit_elsewhere(root: Path, name: str, ref: str) -> None:
    """Commit one file on another branch, and leave that branch."""
    _write(root, name)
    _git(root, "add", "--", name)
    commit = _git(root, "commit-tree", "-m", "x", _git(root, "write-tree"))
    _git(root, "update-ref", ref, commit)
    _git(root, "rm", "-q", "--force", "--", name)


def test_first_number_is_one(repo: Path):
    assert _next_number(repo) == "1\n"


def test_highest_file_counts_as_a_number(repo: Path):
    for number in (2, 9, 10):
        _write(repo, f"{_SLICE}/show-{number}.md")
    assert _next_number(repo) == "11\n"


@pytest.mark.parametrize("ref", ["refs/heads/other", "refs/remotes/origin/other"])
def test_file_that_is_only_on_another_branch(repo: Path, ref: str):
    _write(repo, f"{_SLICE}/show-1.md")
    _commit_elsewhere(repo, f"{_SLICE}/show-3.md", ref)
    assert _next_number(repo) == "4\n"


def test_other_files_and_slices_do_not_count(repo: Path):
    for name in ("brief.md", "show-draft.md", "show-7.png", "show-8.md.bak"):
        _write(repo, f"{_SLICE}/{name}")
    _write(repo, "docs/rr/slices/slice-0010/show-5.md")
    _commit_elsewhere(repo, "docs/rr/slices/slice-002/show-6.md", "refs/heads/other")
    assert _next_number(repo) == "1\n"


def test_outside_a_git_repository(tmp_path: Path):
    _write(tmp_path, f"{_SLICE}/show-2.md")
    assert _next_number(tmp_path) == "3\n"
