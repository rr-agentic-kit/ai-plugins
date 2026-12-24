"""The git commands in the rr-builder refs that decide what is kept or checked again."""

import re
import subprocess
from pathlib import Path

import pytest

_REFS = Path(__file__).resolve().parents[3] / "plugins/rrraw/skills/rr-builder/refs"
_SLICE = "docs/rr/slices/slice-001"
_LEDGER = "docs/rr/tasks/slice-001/ledger.md"
# No hook and no signing key of the machine takes part.
_CONFIG = (
    *("-c", "user.name=t", "-c", "user.email=t@example.com"),
    *("-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"),
)
_FENCED = r"```bash\n(.*?)```"


def _command(ref: str, marker: str, pattern: str, *values: tuple[str, str]) -> str:
    """The first command after ``marker`` that ``pattern`` finds, filled in."""
    text = (_REFS / ref).read_text(encoding="utf-8").split(marker, 1)[1]
    found = re.search(pattern, text, re.S)
    assert found is not None
    command = found[1]
    for placeholder, value in values:
        assert placeholder in command
        command = command.replace(placeholder, value)
    return command


def _run(root: Path, command: str) -> list[str]:
    result = subprocess.run(
        ["sh", "-c", command], cwd=root, check=True, capture_output=True, text=True
    )
    return result.stdout.splitlines()


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *_CONFIG, *args], cwd=root, check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def _write(root: Path, *names: str, text: str = "x\n") -> None:
    for name in names:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def _commit(root: Path, *names: str, text: str = "x\n") -> str:
    """Commit the files with their names as the message."""
    _write(root, *names, text=text)
    _git(root, "add", "--force", "--", *names)
    _git(root, "commit", "-q", "-m", " ".join(names))
    return _git(root, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q", "-b", "main")
    _commit(tmp_path, "src/app.py", "docs/guide.md", _LEDGER, f"{_SLICE}/show-1.md")
    _commit(tmp_path, f"{_SLICE}/ux-flow.md")
    return tmp_path


# --- run-ledger.md § Travelling


def test_travelling_lists_what_the_parent_wrote_on_the_old_branch(repo: Path):
    # show-1.md lies in the working tree: a glob that the shell expands finds only it.
    parent_files = [
        f"{_SLICE}/show-2.md",
        f"{_SLICE}/ux-validate.md",
        f"{_SLICE}/validate.md",
        _LEDGER,
    ]
    _git(repo, "switch", "-q", "-c", "old")
    _commit(repo, *parent_files, text="old\n")
    _commit(repo, "src/app.py", f"{_SLICE}/brief.md", text="old\n")
    _commit(repo, "docs/rr/slices/slice-002/show-1.md")
    _git(repo, "switch", "-q", "-c", "new", "main")
    command = _command(
        "run-ledger.md",
        "## Travelling",
        _FENCED,
        ("{slice_id}", "slice-001"),
        ("{old branch}", "old"),
    )
    assert _run(repo, command) == parent_files


# --- run-ledger.md § Finish


def test_finish_lists_docs_commits_that_are_not_pushed(repo: Path):
    _git(repo, "update-ref", "refs/remotes/origin/main", "main")
    _git(repo, "switch", "-q", "-c", "squash-merged-before")
    _commit(repo, f"{_SLICE}/merged.md")
    _git(repo, "switch", "-q", "main")
    _git(repo, "switch", "-q", "-c", "pushed")
    _commit(repo, f"{_SLICE}/pushed.md")
    _git(repo, "update-ref", "refs/remotes/origin/pushed", "pushed")
    _git(repo, "switch", "-q", "-c", "local", "main")
    _commit(repo, "src/local.py")
    left = _commit(repo, f"{_SLICE}/left.md")
    _git(repo, "switch", "-q", "main")
    command = _command(
        "run-ledger.md",
        "## Finish",
        r"`(git log [^`]*)`",
        ("{branches}", "pushed local"),
    )
    (line,) = _run(repo, command)
    assert left.startswith(line.split()[0])


# --- ux-validate.md § Scope, Same source


def _changed_since(root: Path, commit: str) -> list[str]:
    command = _command(
        "ux-validate.md",
        "**Same source:**",
        _FENCED,
        ("{commit}", commit),
        ("{slice_id}", "slice-001"),
    )
    return _run(root, command)


def test_report_holds_while_only_run_files_changed(repo: Path):
    checked = _git(repo, "rev-parse", "HEAD")
    _commit(repo, f"{_SLICE}/ux-validate.md", ".ai/tasks/ledger.md")
    _write(repo, _LEDGER, text="open\n")
    _write(repo, f"{_SLICE}/show-2.md", ".ai/ux/pay.png")
    assert _changed_since(repo, checked) == []


@pytest.mark.parametrize(
    "name", ["src/app.py", "docs/guide.md", f"{_SLICE}/ux-flow.md"]
)
@pytest.mark.parametrize("committed", [True, False])
def test_report_does_not_hold_after_a_change(repo: Path, name: str, committed: bool):
    checked = _git(repo, "rev-parse", "HEAD")
    change = _commit if committed else _write
    change(repo, name, text="changed\n")
    assert _changed_since(repo, checked) == [name]


def test_report_does_not_hold_after_a_new_file_that_git_does_not_track(repo: Path):
    checked = _git(repo, "rev-parse", "HEAD")
    _write(repo, "src/new.py")
    assert _changed_since(repo, checked) == ["src/new.py"]
