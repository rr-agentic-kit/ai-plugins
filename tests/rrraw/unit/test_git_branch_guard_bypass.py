"""Bypass-guard tests for git_branch_guard_script.command (exact-subcommand oracles)."""

from __future__ import annotations

import pytest
from git_branch_guard_script.command import (
    expand_shell_wrapper,
    find_blocked_subcommand,
    git_subcommand,
    segment_blocked_subcommand,
    tokenize_segments,
)


@pytest.mark.parametrize("prefix", ["sudo", "command", "exec", "/usr/bin/sudo"])
def test_wrapper_prefix_is_stripped(prefix: str) -> None:
    assert find_blocked_subcommand(f"{prefix} git commit -m x") == "commit"
    assert segment_blocked_subcommand([prefix, "git", "commit"]) == "commit"


def test_non_wrapper_prefix_is_not_stripped() -> None:
    assert segment_blocked_subcommand(["nohup", "git", "commit"]) is None
    assert find_blocked_subcommand("nohup git commit -m x") is None


@pytest.mark.parametrize("shell", ["bash", "sh", "zsh", "dash", "/bin/bash"])
@pytest.mark.parametrize("flag", ["-c", "-lc", "-cx", "-xc"])
def test_shell_wrapper_expanded(shell: str, flag: str) -> None:
    assert expand_shell_wrapper([shell, flag, "git commit -m x"]) == "git commit -m x"
    assert find_blocked_subcommand(f'{shell} {flag} "git commit -m x"') == "commit"


@pytest.mark.parametrize(
    "argv",
    [
        ["bash", "-c"],
        ["bash"],
        [],
        ["fish", "-c", "git commit"],
        ["bash", "-x", "git commit"],
        ["git", "-c", "git commit"],
    ],
)
def test_shell_wrapper_not_expanded(argv: list[str]) -> None:
    assert expand_shell_wrapper(argv) is None


def test_shell_wrapper_short_argv_does_not_block() -> None:
    assert find_blocked_subcommand("bash -c") is None
    assert find_blocked_subcommand('fish -c "git commit -m x"') is None


def test_shell_wrapper_nested_command_negative() -> None:
    assert find_blocked_subcommand('bash -c "git status"') is None
    assert find_blocked_subcommand('sh -lc "cd x && git merge y"') == "merge"


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        (["git", "--no-pager", "commit"], "commit"),
        (["git", "--git-dir=x", "commit"], "commit"),
        (["git", "--git-dir", "x", "commit"], "commit"),
        (["git", "--work-tree", "w", "reset"], "reset"),
        (["git", "--namespace", "n", "merge"], "merge"),
        (["git", "-c", "k=v", "commit"], "commit"),
        (["git", "-C", "path", "commit"], "commit"),
        (["git", "--", "commit"], "commit"),
        (["/usr/bin/git", "commit"], "commit"),
        (["git", "status"], "status"),
        (["git"], None),
        (["git", "--no-pager"], None),
        (["echo", "commit"], None),
        (["gitx", "commit"], None),
        ([], None),
    ],
)
def test_git_subcommand(argv: list[str], expected: str | None) -> None:
    assert git_subcommand(argv) == expected


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("git --no-pager commit -m x", "commit"),
        ("git --git-dir=x commit -m x", "commit"),
        ("git -c k=v commit -m x", "commit"),
        ("git -C path commit -m x", "commit"),
        ("git -- commit -m x", "commit"),
        ("/usr/bin/git commit -m x", "commit"),
        ("git", None),
        ("git --no-pager", None),
        ("git status", None),
        ("echo commit", None),
        ("/usr/bin/echo git commit", None),
    ],
)
def test_find_blocked_subcommand_git_forms(command: str, expected: str | None) -> None:
    assert find_blocked_subcommand(command) == expected


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("a && b", [["a"], ["b"]]),
        ("a || b", [["a"], ["b"]]),
        ("a ; b", [["a"], ["b"]]),
        ("a | b", [["a"], ["b"]]),
        ("a & b", [["a"], ["b"]]),
        ("a&b", [["a"], ["b"]]),
        ("(a)", [["a"]]),
        ("&& a", [["a"]]),
        ("a &&", [["a"]]),
        ("", []),
        ('echo "a && b"', [["echo", "a && b"]]),
        ("echo hi > out", [["echo", "hi", ">", "out"]]),
        ("echo hi >> out", [["echo", "hi", ">>", "out"]]),
        ("cat < in", [["cat", "<", "in"]]),
        ("git status & git commit", [["git", "status"], ["git", "commit"]]),
    ],
)
def test_tokenize_segments(command: str, expected: list[list[str]]) -> None:
    assert tokenize_segments(command) == expected


def test_tokenize_segments_unbalanced_quote_raises() -> None:
    with pytest.raises(ValueError):
        tokenize_segments('git commit -m "oops')


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("git status && git commit -m x", "commit"),
        ("git status || git reset --hard", "reset"),
        ("git status ; git merge x", "merge"),
        ("git log | git am", "am"),
        ("sleep 1 & git commit -m x", "commit"),
        ("git commit -m x &", "commit"),
        ("git commit -m x > /dev/null", "commit"),
        ("git commit -F - < msg.txt", "commit"),
        ("echo ok > out && git commit -m x", "commit"),
        ("git status > out", None),
        ("git status < in", None),
        # Redirect tokens do not break a segment: argv0 stays `echo`.
        ("echo x > out git commit", None),
        ("git status && git log", None),
    ],
)
def test_find_blocked_subcommand_segmentation(
    command: str, expected: str | None
) -> None:
    assert find_blocked_subcommand(command) == expected


def test_negatives_return_none() -> None:
    assert find_blocked_subcommand("git status") is None
    assert find_blocked_subcommand("echo commit") is None
