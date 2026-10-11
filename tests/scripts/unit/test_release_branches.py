"""Unit tests for release branch helpers."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

import release_branches as rb

SCRIPTS_DIR = Path(__file__).resolve().parents[3] / "scripts"
WORKFLOW_PATH = ".github/workflows/release-control.yml"


def test_sorted_release_branches_orders_by_semver():
    branches = ["release/0.2.0", "release/0.10.0", "release/0.1.0", "hotfix/0.1.1"]
    assert rb.sorted_release_branches(branches) == [
        "release/0.1.0",
        "release/0.2.0",
        "release/0.10.0",
    ]


def test_lowest_open_release():
    assert rb.lowest_open_release(["release/0.2.0", "release/0.1.0"]) == "release/0.1.0"


def test_lowest_open_release_empty_raises():
    with pytest.raises(SystemExit):
        rb.lowest_open_release([])


def test_pick_release_branch_explicit():
    picked = rb.pick_release_branch(
        ["release/0.1.0", "release/0.2.0"],
        "release/0.2.0",
        is_tty=False,
    )
    assert picked == "release/0.2.0"


def test_pick_release_branch_sole():
    assert (
        rb.pick_release_branch(["release/0.3.0"], None, is_tty=False) == "release/0.3.0"
    )


def test_pick_release_branch_multi_non_tty_fails():
    with pytest.raises(SystemExit):
        rb.pick_release_branch(
            ["release/0.1.0", "release/0.2.0"],
            None,
            is_tty=False,
        )


def test_pick_release_branch_interactive_choice():
    picked = rb.pick_release_branch(
        ["release/0.1.0", "release/0.2.0"],
        None,
        input_fn=lambda _prompt: "2",
        is_tty=True,
    )
    assert picked == "release/0.2.0"


def test_validate_release_branch_name_rejects_hotfix():
    with pytest.raises(SystemExit):
        rb.validate_release_branch_name("hotfix/0.1.1")


def test_is_reserved_branch_name():
    assert rb.is_reserved_branch_name("release/0.1.0")
    assert rb.is_reserved_branch_name("master")
    assert not rb.is_reserved_branch_name("feat/foo")


def test_workflow_ref_for_prefers_ref_override(fake_git):
    ref = rb.workflow_ref_for(
        fake_git,
        ["release/0.1.0"],
        repo_root=fake_git.repo_root,
        ref_override="custom",
        target="release/0.1.0",
        default_branch_name="master",
    )
    assert ref == "custom"


def test_sanitize_git_argv_allows_known_call_shapes():
    assert rb._sanitize_git_argv(["rev-parse", "--abbrev-ref", "HEAD"]) == [
        "rev-parse",
        "--abbrev-ref",
        "HEAD",
    ]
    assert rb._sanitize_git_argv(
        ["ls-remote", "--exit-code", "--heads", "origin", "--", "feat/x"]
    ) == ["ls-remote", "--exit-code", "--heads", "origin", "--", "feat/x"]
    assert rb._sanitize_git_argv(
        ["cat-file", "-e", "origin/master:.github/workflows/release-control.yml"]
    ) == ["cat-file", "-e", "origin/master:.github/workflows/release-control.yml"]


def test_sanitize_git_argv_rejects_option_injection():
    with pytest.raises(rb.GitError, match="disallowed git flag"):
        rb._sanitize_git_argv(["fetch", "--upload-pack=evil", "origin"])
    with pytest.raises(rb.GitError, match="disallowed git subcommand"):
        rb._sanitize_git_argv(["config", "--get", "user.name"])
    with pytest.raises(rb.GitError, match="unsafe git argument"):
        rb._sanitize_git_argv(["fetch", "origin", "feat/x;rm"])


# --- Step 1: validators, parsers, predicates -------------------------------


def test_die_writes_prefixed_message_and_exits_1(capsys):
    with pytest.raises(SystemExit) as exc:
        rb.die("boom")
    assert exc.value.code == 1
    assert capsys.readouterr().err == "release_branches: boom\n"


def test_die_custom_prog_and_code(capsys):
    with pytest.raises(SystemExit) as exc:
        rb.die("bad", prog="release", code=7)
    assert exc.value.code == 7
    assert capsys.readouterr().err == "release: bad\n"


def test_emit_prints_each_line(capsys):
    rb.emit("a=1", "b=2")
    assert capsys.readouterr().out == "a=1\nb=2\n"


def test_validate_release_branch_name_accepts_valid():
    rb.validate_release_branch_name("release/0.1.0")


@pytest.mark.parametrize(
    ("branch", "message"),
    [
        ("release/0.1.1", "release branch must be N.N.0"),
        ("release/abc", "release branch must be N.N.0"),
        ("feat/x", "expected release/X.Y.0"),
    ],
)
def test_validate_release_branch_name_rejects(branch, message, capsys):
    with pytest.raises(SystemExit):
        rb.validate_release_branch_name(branch, prog="p")
    assert capsys.readouterr().err == f"p: {message}, got: {branch}\n"


def test_validate_hotfix_branch_name_accepts_valid():
    rb.validate_hotfix_branch_name("hotfix/0.1.1")
    rb.validate_hotfix_branch_name("hotfix/1.2.10")


@pytest.mark.parametrize(
    ("branch", "message"),
    [
        ("release/0.1.1", "expected hotfix/X.Y.Z"),
        ("hotfix/0.1.0", "hotfix patch must be > 0"),
        ("hotfix/abc", "hotfix patch must be > 0"),
    ],
)
def test_validate_hotfix_branch_name_rejects(branch, message, capsys):
    with pytest.raises(SystemExit):
        rb.validate_hotfix_branch_name(branch)
    assert capsys.readouterr().err == f"release_branches: {message}, got: {branch}\n"


def test_parse_release_version_happy():
    assert rb.parse_release_version("release/0.1.0") == "0.1.0"


@pytest.mark.parametrize(
    ("branch", "message"),
    [
        ("hotfix/0.1.1", "expected release/X.Y.0, got: hotfix/0.1.1"),
        ("release/0.1.1", "release branch must be N.N.0, got: release/0.1.1"),
    ],
)
def test_parse_release_version_error_mappings(branch, message, capsys):
    with pytest.raises(SystemExit):
        rb.parse_release_version(branch)
    assert capsys.readouterr().err == f"release_branches: {message}\n"


def test_parse_release_version_unmapped_error_passthrough(monkeypatch, capsys):
    def boom(_branch):
        raise ValueError("something else")

    monkeypatch.setattr(rb, "parse_release_branch", boom)
    with pytest.raises(SystemExit):
        rb.parse_release_version("release/0.1.0")
    assert capsys.readouterr().err == "release_branches: something else\n"


def test_parse_hotfix_version_happy():
    assert rb.parse_hotfix_version("hotfix/0.1.1") == "0.1.1"


@pytest.mark.parametrize(
    ("branch", "message"),
    [
        ("release/0.1.0", "expected hotfix/X.Y.Z, got: release/0.1.0"),
        ("hotfix/0.1.0", "hotfix patch must be > 0, got: hotfix/0.1.0"),
    ],
)
def test_parse_hotfix_version_error_mappings(branch, message, capsys):
    with pytest.raises(SystemExit):
        rb.parse_hotfix_version(branch)
    assert capsys.readouterr().err == f"release_branches: {message}\n"


def test_parse_hotfix_version_unmapped_error_passthrough(monkeypatch, capsys):
    def boom(_branch):
        raise ValueError("other failure")

    monkeypatch.setattr(rb, "parse_hotfix_branch", boom)
    with pytest.raises(SystemExit):
        rb.parse_hotfix_version("hotfix/0.1.1")
    assert capsys.readouterr().err == "release_branches: other failure\n"


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("main", True),
        ("master", True),
        ("release/", True),
        ("release/0.1.0", True),
        ("hotfix/", True),
        ("hotfix/0.1.1", True),
        ("feat/x", False),
        ("mainline", False),
    ],
)
def test_is_reserved_branch_name_table(name, expected):
    assert rb.is_reserved_branch_name(name) is expected


@pytest.mark.parametrize(
    ("head", "expected"),
    [
        ("HEAD", True),
        ("main", True),
        ("master", True),
        ("release/0.1.0", True),
        ("hotfix/0.1.1", True),
        ("feat/x", False),
        ("head", False),
    ],
)
def test_is_reserved_pr_head_table(head, expected):
    assert rb.is_reserved_pr_head(head) is expected


# --- Step 2: interactive pick and git argv sanitizer ------------------------


def test_pick_release_branch_empty_without_base_exits(capsys):
    with pytest.raises(SystemExit):
        rb.pick_release_branch([], None, is_tty=False, prog="p")
    assert "p: no open release/N.N.0 branches on remote" in capsys.readouterr().err


def test_pick_release_branch_explicit_invalid_exits():
    with pytest.raises(SystemExit):
        rb.pick_release_branch(["release/0.1.0"], "hotfix/0.1.1")


def test_pick_release_branch_non_tty_lists_open_branches(capsys):
    with pytest.raises(SystemExit):
        rb.pick_release_branch(
            ["release/0.2.0", "release/0.1.0"], None, is_tty=False, prog="p"
        )
    err = capsys.readouterr().err
    assert "pass --base" in err
    assert "open: release/0.1.0 release/0.2.0" in err


def test_pick_release_branch_interactive_retries_invalid_answers(capsys):
    answers = iter(["abc", "0", "3", "", "1"])
    prompts: list[str] = []

    def input_fn(prompt: str) -> str:
        prompts.append(prompt)
        return next(answers)

    picked = rb.pick_release_branch(
        ["release/0.2.0", "release/0.1.0"], None, input_fn=input_fn, is_tty=True
    )
    assert picked == "release/0.1.0"
    err = capsys.readouterr().err
    assert err.count("Invalid choice.") == 4
    assert "1) release/0.1.0" in err
    assert "2) release/0.2.0" in err
    assert set(prompts) == {"Choice [1-2]: "}


def test_pick_release_branch_uses_stdin_isatty_when_unspecified(monkeypatch):
    monkeypatch.setattr(rb.sys.stdin, "isatty", lambda: False, raising=False)
    with pytest.raises(SystemExit):
        rb.pick_release_branch(["release/0.1.0", "release/0.2.0"], None)


def test_sanitize_git_argv_empty_raises():
    with pytest.raises(rb.GitError, match="empty git argv"):
        rb._sanitize_git_argv([])


@pytest.mark.parametrize(
    "arg",
    ["", "a b", "a\x00b", "a\rb", "a\nb"],
)
def test_sanitize_git_argv_control_char_guard_on_values(arg):
    with pytest.raises(rb.GitError, match="unsafe git argument"):
        rb._sanitize_git_argv(["fetch", "origin", arg])


@pytest.mark.parametrize("flag", ["-f\n", "-f\r", "-f\x00", "-f x"])
def test_sanitize_git_argv_control_char_guard_precedes_flag_check(flag):
    # A flag-shaped token with control chars must hit the guard, not the allowlist.
    with pytest.raises(rb.GitError, match="unsafe git argument"):
        rb._sanitize_git_argv(["branch", flag])


def test_sanitize_git_argv_rejects_non_allowlisted_value_chars():
    with pytest.raises(rb.GitError, match="unsafe git argument"):
        rb._sanitize_git_argv(["fetch", "origin", "feat/x;rm"])


CALL_SHAPES = [
    ["rev-parse", "--abbrev-ref", "HEAD"],
    ["fetch", "origin", "release/0.1.0"],
    ["show-ref", "--verify", "--quiet", "refs/heads/feat/x"],
    ["ls-remote", "--exit-code", "--heads", "origin", "feat/x"],
    ["ls-remote", "--exit-code", "--heads", "origin", "--", "feat/x"],
    ["ls-remote", "--heads", "origin", "release/*"],
    ["checkout", "--no-track", "-b", "feat/x", "origin/release/0.1.0"],
    ["push", "-u", "origin", "feat/x"],
    ["push", "-u", "origin", "--", "HEAD:refs/heads/feat/x"],
    ["branch", "release/0.2.0", "origin/master"],
    ["branch", "-f", "release/0.2.0", "origin/master"],
    ["cat-file", "-e", f"origin/master:{WORKFLOW_PATH}"],
]


@pytest.mark.parametrize("argv", CALL_SHAPES, ids=lambda a: " ".join(a))
def test_sanitize_git_argv_accepts_in_repo_call_shapes(argv):
    assert rb._sanitize_git_argv(argv) == argv


def _literal_git_run_shapes() -> list[list[str]]:
    """Collect list-literal first args of ``git.run([...])`` across scripts/."""
    shapes: list[list[str]] = []
    for path in sorted(SCRIPTS_DIR.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "run"
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "git"
                and node.args
                and isinstance(node.args[0], ast.List)
            ):
                continue
            shape: list[str] = []
            for elt in node.args[0].elts:
                if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                    shape.append(elt.value)
                elif isinstance(elt, ast.JoinedStr):
                    shape.append(
                        "".join(
                            part.value if isinstance(part, ast.Constant) else "x"
                            for part in elt.values
                        )
                    )
                else:
                    shape.append("x")
            shapes.append(shape)
    return shapes


def test_sanitizer_allowlist_accepts_every_call_site_in_scripts():
    shapes = _literal_git_run_shapes()
    assert len(shapes) >= 10, "AST scan found too few git.run call sites"
    for shape in shapes:
        assert rb._sanitize_git_argv(shape) == shape, shape


# --- Step 3: gh/git-backed discovery and workflow resolution ----------------


def _raise_gh(*_args, **_kwargs):
    raise rb.GhError("simulated gh failure")


def _raise_git(*_args, **_kwargs):
    raise rb.GitError("simulated git failure")


def test_list_release_branches_gh_success_preserves_order(fake_gh, fake_git):
    fake_gh.branches = ["release/0.2.0", "release/0.1.0"]
    fake_git.remote_branches = {"release/0.9.0"}
    result = rb.list_release_branches(fake_gh, fake_git, fake_git.repo_root)
    assert result == ["release/0.2.0", "release/0.1.0"]
    assert fake_git.calls == []


def test_list_release_branches_falls_back_to_ls_remote_when_gh_empty(fake_gh, fake_git):
    fake_git.remote_branches = {
        "release/0.1.0",
        "release/0.2.0",
        "release/0.1.1",
        "release/foo",
    }
    result = rb.list_release_branches(fake_gh, fake_git, fake_git.repo_root)
    assert sorted(result) == ["release/0.1.0", "release/0.2.0"]
    assert fake_git.calls[0][0] == ("ls-remote", "--heads", "origin", "release/*")


def test_list_release_branches_ls_remote_skips_blank_lines(fake_gh, fake_git):
    fake_git.run = lambda args, *, cwd: "\n  \nabc refs/heads/release/0.3.0\n"
    result = rb.list_release_branches(fake_gh, fake_git, fake_git.repo_root)
    assert result == ["release/0.3.0"]


def test_list_release_branches_swallows_gh_error(fake_gh, fake_git):
    fake_gh.run = _raise_gh
    fake_git.remote_branches = {"release/0.4.0"}
    result = rb.list_release_branches(fake_gh, fake_git, fake_git.repo_root)
    assert result == ["release/0.4.0"]


def test_list_release_branches_git_error_returns_empty(fake_gh, fake_git):
    fake_git.run = _raise_git
    assert rb.list_release_branches(fake_gh, fake_git, fake_git.repo_root) == []


def test_default_branch_gh_success(fake_gh):
    fake_gh.default_branch = "  develop \n"
    assert rb.default_branch(fake_gh) == "develop"


def test_default_branch_blank_falls_back_to_master(fake_gh):
    fake_gh.default_branch = "   "
    assert rb.default_branch(fake_gh) == "master"


def test_default_branch_gh_error_falls_back_to_master(fake_gh):
    fake_gh.run = _raise_gh
    assert rb.default_branch(fake_gh) == "master"


def test_fetch_optional_issues_fetch(fake_git):
    rb.fetch_optional(fake_git, fake_git.repo_root, "release/0.1.0")
    assert fake_git.calls == [
        (("fetch", "origin", "release/0.1.0"), fake_git.repo_root)
    ]


def test_fetch_optional_swallows_git_error(fake_git):
    fake_git.run = _raise_git
    rb.fetch_optional(fake_git, fake_git.repo_root, "release/0.1.0")


def test_has_workflow_at_true_when_present(fake_git):
    fake_git.workflows.add(f"origin/master:{WORKFLOW_PATH}")
    assert rb.has_workflow_at(fake_git, fake_git.repo_root, "origin/master") is True
    assert fake_git.calls[-1][0] == ("cat-file", "-e", f"origin/master:{WORKFLOW_PATH}")


def test_has_workflow_at_false_on_git_error(fake_git):
    assert rb.has_workflow_at(fake_git, fake_git.repo_root, "origin/master") is False


def test_has_workflow_at_custom_workflow_name(fake_git):
    fake_git.workflows.add("origin/x:.github/workflows/other.yml")
    assert rb.has_workflow_at(fake_git, fake_git.repo_root, "origin/x", "other.yml")


def _resolve(fake_git, branches, *, target, override=None):
    return rb.workflow_ref_for(
        fake_git,
        branches,
        repo_root=fake_git.repo_root,
        ref_override=override,
        target=target,
        default_branch_name="master",
    )


def test_workflow_ref_for_prefers_default_branch(fake_git):
    fake_git.workflows.add(f"origin/master:{WORKFLOW_PATH}")
    fake_git.workflows.add(f"origin/release/0.1.0:{WORKFLOW_PATH}")
    assert _resolve(fake_git, ["release/0.1.0"], target="release/0.1.0") == "master"


def test_workflow_ref_for_falls_back_to_target(fake_git):
    fake_git.workflows.add(f"origin/release/0.2.0:{WORKFLOW_PATH}")
    ref = _resolve(fake_git, ["release/0.1.0", "release/0.2.0"], target="release/0.2.0")
    assert ref == "release/0.2.0"
    fetched = [c[0] for c in fake_git.calls if c[0][0] == "fetch"]
    assert fetched == [
        ("fetch", "origin", "master"),
        ("fetch", "origin", "release/0.2.0"),
    ]


def test_workflow_ref_for_falls_back_to_lowest_open_release(fake_git):
    fake_git.workflows.add(f"origin/release/0.1.0:{WORKFLOW_PATH}")
    ref = _resolve(fake_git, ["release/0.2.0", "release/0.1.0"], target="release/0.2.0")
    assert ref == "release/0.1.0"


def test_workflow_ref_for_no_target_uses_lowest_open_release(fake_git):
    fake_git.workflows.add(f"origin/release/0.1.0:{WORKFLOW_PATH}")
    assert _resolve(fake_git, ["release/0.1.0"], target=None) == "release/0.1.0"


def test_workflow_ref_for_none_found_dies(fake_git, capsys):
    with pytest.raises(SystemExit):
        _resolve(fake_git, ["release/0.1.0"], target="release/0.1.0")
    err = capsys.readouterr().err
    assert "release-control.yml; pass --ref" in err
    assert err.startswith("release: ")


def test_workflow_ref_for_no_branches_and_no_workflow_dies(fake_git, capsys):
    with pytest.raises(SystemExit):
        _resolve(fake_git, [], target=None)
    assert "no open release/N.N.0 branches" in capsys.readouterr().err
