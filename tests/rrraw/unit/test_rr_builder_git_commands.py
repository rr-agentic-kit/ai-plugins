"""The git commands in the rr-builder refs that decide what is kept or checked again."""

import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

_PLUGIN_ROOT = Path(__file__).resolve().parents[3] / "plugins/rrraw"
_REFS = _PLUGIN_ROOT / "skills/rr-builder/refs"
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
    # It is newer on the new branch, which has to be seen as well.
    parent_files = [
        f"{_SLICE}/show-1.md",
        f"{_SLICE}/show-2.md",
        f"{_SLICE}/ux-validate.md",
        f"{_SLICE}/validate.md",
        _LEDGER,
    ]
    _git(repo, "switch", "-q", "-c", "old")
    _commit(repo, *parent_files[1:], text="old\n")
    _commit(repo, "src/app.py", f"{_SLICE}/brief.md", text="old\n")
    _commit(repo, "docs/rr/slices/slice-002/show-1.md")
    _git(repo, "switch", "-q", "-c", "new", "main")
    _commit(repo, f"{_SLICE}/show-1.md", text="new\n")
    command = _command(
        "run-ledger.md",
        "## Travelling",
        _FENCED,
        ("{slice_id}", "slice-001"),
        ("{old branch}", "old"),
    )
    assert _run(repo, command) == parent_files


# --- slice-pipeline.md § Cursor algorithm


def _closed(root: Path, left_out: list[str] | None = None) -> dict:
    left_out_flags = (
        "".join(f" --left-out {shlex.quote(item)}" for item in left_out)
        if left_out
        else ""
    )
    command = _command(
        "slice-pipeline.md",
        "**Closed on another branch**",
        _FENCED,
        ("python3 ", f"{shlex.quote(sys.executable)} "),
        ("<PLUGIN_ROOT>", shlex.quote(str(_PLUGIN_ROOT))),
        ("{slice_id}", "slice-001"),
        ("{default}", "main"),
        (' [--left-out "{ref}:{start}" ...]', left_out_flags),
    )
    return json.loads("\n".join(_run(root, command)))


def test_no_task_is_closed_elsewhere(repo: Path):
    assert _closed(repo)["matches"] == []


def test_closed_tasks_are_listed_with_their_branch(repo: Path):
    tasks = "docs/rr/tasks/slice-001"
    passed = "not checked: Stories (no workbench)\ntask-validate: PASS\n"
    _git(repo, "switch", "-q", "-c", "feat/0004-refund")
    _commit(repo, f"{tasks}/0004.task-validate.md", text=passed)
    _commit(repo, f"{tasks}/0005.task-validate.md", text="task-validate: FAIL\n")
    _commit(repo, f"{tasks}/0006.task-validate.md", text="not task-validate: PASS\n")
    _commit(repo, f"{tasks}/0006.md", text=passed)
    _commit(repo, "docs/rr/tasks/slice-002/0009.task-validate.md", text=passed)
    _git(repo, "update-ref", "refs/remotes/origin/feat/0004-refund", "HEAD")
    _git(repo, "switch", "-q", "main")
    assert [f"{m['ref']}:{m['path']}" for m in _closed(repo)["matches"]] == [
        f"refs/heads/feat/0004-refund:{tasks}/0004.task-validate.md",
        f"refs/remotes/origin/feat/0004-refund:{tasks}/0004.task-validate.md",
    ]


def test_only_what_is_built_on_the_left_out_work_goes_with_it(repo: Path):
    tasks = "docs/rr/tasks/slice-001"
    passed = "task-validate: PASS\n"
    _git(repo, "update-ref", "refs/remotes/origin/main", "main")
    _git(repo, "switch", "-q", "-c", "left-out")
    start = _commit(repo, "docs/rr/plan.md")
    _commit(repo, "src/rejected.py")
    _git(repo, "switch", "-q", "-c", "stacked")
    _commit(repo, "src/stacked.py", f"{tasks}/0002.task-validate.md", text=passed)
    _git(repo, "switch", "-q", "left-out")
    _commit(repo, "src/more.py")
    _git(repo, "switch", "-q", "-c", "left-out-2", start)
    _commit(repo, "src/again.py", f"{tasks}/0003.task-validate.md", text=passed)

    data = _closed(repo, left_out=[f"refs/heads/left-out:{start}"])
    by_ref = {m["ref"]: m["derived_from_left_out"] for m in data["matches"]}
    assert by_ref["refs/heads/stacked"] == ["refs/heads/left-out"]
    assert by_ref["refs/heads/left-out-2"] == []


# --- ship.md § Procedure, Resolve base


def _counts(root: Path, head: str, base: str) -> bool:
    candidates = json.dumps([{"head": head, "base": base, "skipped": False}])
    command = _command(
        "ship.md",
        "**Resolve base**",
        _FENCED,
        ("python3 ", f"{shlex.quote(sys.executable)} "),
        ("<PLUGIN_ROOT>", shlex.quote(str(_PLUGIN_ROOT))),
        ("{default}", "main"),
        ("<json>", candidates),
    )
    data = json.loads("\n".join(_run(root, command)))
    return head in data["matching_heads"]


def test_pr_below_counts_also_when_somebody_pushed_to_it(repo: Path):
    def push(branch: str) -> None:
        _git(repo, "update-ref", f"refs/remotes/origin/{branch}", branch)

    push("main")
    _git(repo, "switch", "-q", "-c", "below")
    _commit(repo, "src/below.py")
    _git(repo, "switch", "-q", "-c", "no-pr")
    _commit(repo, "src/no_pr.py")
    _git(repo, "switch", "-q", "below")
    _commit(repo, "src/suggestion.py")
    push("below")
    _git(repo, "switch", "-q", "-c", "sibling", "main")
    _commit(repo, "src/sibling.py")
    push("sibling")
    _git(repo, "switch", "-q", "-c", "ship", "no-pr")
    _commit(repo, "src/ship.py")
    assert _counts(repo, "below", "main")
    assert not _counts(repo, "sibling", "main")

    # The base goes on, and both branches merge it.
    _git(repo, "switch", "-q", "main")
    _commit(repo, "src/other.py")
    push("main")
    for branch in ("below", "ship"):
        _git(repo, "switch", "-q", branch)
        _git(repo, "merge", "-q", "--no-edit", "main")
    push("below")
    assert _counts(repo, "below", "main")
    assert not _counts(repo, "sibling", "main")

    # Another stack merged the base too; its commits are no work of that stack.
    _git(repo, "switch", "-q", "-c", "on-sibling", "sibling")
    _git(repo, "merge", "-q", "--no-edit", "main")
    push("on-sibling")
    _git(repo, "switch", "-q", "ship")
    assert not _counts(repo, "on-sibling", "sibling")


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
    _commit(repo, ".gitignore", text="dist/\n")
    checked = _git(repo, "rev-parse", "HEAD")
    _write(repo, "dist/app.js")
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
