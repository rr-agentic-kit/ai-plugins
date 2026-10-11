"""Unit tests for release.py maintainer CLI."""

from __future__ import annotations

import pytest

import release as rel
from release_branches import WORKFLOW, GitError

MASTER_WORKFLOW = "origin/master:.github/workflows/release-control.yml"


def test_resolve_branch_arg_defaults_to_lowest():
    branch = rel.resolve_branch_arg("release", None, ["release/0.2.0", "release/0.1.0"])
    assert branch == "release/0.1.0"


def test_resolve_branch_arg_hotfix_required():
    with pytest.raises(SystemExit):
        rel.resolve_branch_arg("hotfix", None, ["release/0.1.0"])


def test_workflow_ref_for_uses_default_branch_when_workflow_present(fake_git):
    fake_git.workflows.add("origin/master:.github/workflows/release-control.yml")
    from release_branches import workflow_ref_for

    ref = workflow_ref_for(
        fake_git,
        ["release/0.1.0"],
        repo_root=fake_git.repo_root,
        ref_override=None,
        target="release/0.1.0",
        default_branch_name="master",
    )
    assert ref == "master"


def test_dispatch_assembles_workflow_args(fake_gh, fake_git, capsys):
    fake_git.workflows.add(MASTER_WORKFLOW)
    rel.dispatch(
        fake_gh,
        fake_git,
        repo_root=fake_git.repo_root,
        branches=["release/0.1.0"],
        action="open",
        branch="release/0.1.0",
        ref_override=None,
        default_branch_name="master",
    )
    assert [args for args, _ in fake_gh.calls] == [
        (
            "workflow",
            "run",
            WORKFLOW,
            "--ref",
            "master",
            "-f",
            "action=open",
            "-f",
            "branch=release/0.1.0",
        )
    ]
    assert capsys.readouterr().out.splitlines() == [
        "status=dispatched",
        "action=open",
        "branch=release/0.1.0",
        "ref=master",
        "hint=run: just release watch",
    ]


def test_dispatch_with_version_and_no_branch(fake_gh, fake_git, capsys):
    fake_git.workflows.add(MASTER_WORKFLOW)
    rel.dispatch(
        fake_gh,
        fake_git,
        repo_root=fake_git.repo_root,
        branches=["release/0.1.0"],
        action="next-minor",
        version="0.3.0",
        ref_override=None,
        default_branch_name="master",
    )
    assert [args for args, _ in fake_gh.calls] == [
        (
            "workflow",
            "run",
            WORKFLOW,
            "--ref",
            "master",
            "-f",
            "action=next-minor",
            "-f",
            "version=0.3.0",
        )
    ]
    argv = fake_gh.calls[0][0]
    assert not any(a.startswith("branch=") for a in argv)
    assert capsys.readouterr().out.splitlines() == [
        "status=dispatched",
        "action=next-minor",
        "version=0.3.0",
        "ref=master",
        "hint=run: just release watch",
    ]


def test_dispatch_ref_override_skips_workflow_probe(fake_gh, fake_git):
    rel.dispatch(
        fake_gh,
        fake_git,
        repo_root=fake_git.repo_root,
        branches=[],
        action="rc",
        branch="release/0.1.0",
        ref_override="feat/x",
        default_branch_name="master",
    )
    argv = fake_gh.calls[0][0]
    assert argv[argv.index("--ref") + 1] == "feat/x"
    assert fake_git.calls == []


@pytest.mark.parametrize("branch", ["release/0.1.0", "release/12.34.0"])
def test_resolve_branch_arg_explicit_release_returned(branch):
    assert rel.resolve_branch_arg("release", branch, ["release/0.9.0"]) == branch


@pytest.mark.parametrize("branch", ["hotfix/0.1.1", "hotfix/2.0.10"])
def test_resolve_branch_arg_explicit_hotfix_returned(branch):
    assert rel.resolve_branch_arg("hotfix", branch, []) == branch


@pytest.mark.parametrize(
    ("kind", "branch", "message"),
    [
        ("release", "feature/x", "expected release/X.Y.0"),
        ("release", "release/0.1.1", "release branch must be N.N.0"),
        ("hotfix", "release/0.1.0", "expected hotfix/X.Y.Z"),
        ("hotfix", "hotfix/0.1.0", "hotfix patch must be > 0"),
    ],
)
def test_resolve_branch_arg_rejects_invalid_explicit(kind, branch, message, capsys):
    with pytest.raises(SystemExit):
        rel.resolve_branch_arg(kind, branch, ["release/0.1.0"])
    assert message in capsys.readouterr().err


def _handler_kwargs(fake_git, **extra):
    return {
        "repo_root": fake_git.repo_root,
        "branches": ["release/0.2.0", "release/0.1.0"],
        "ref_override": "master",
        "default_branch_name": "master",
        **extra,
    }


def _flags(argv):
    return {argv[i + 1] for i in range(len(argv)) if argv[i] == "-f"}


@pytest.mark.parametrize(
    ("handler", "action"),
    [
        (rel.cmd_open, "open"),
        (rel.cmd_rc, "rc"),
        (rel.cmd_promote, "promote"),
    ],
)
def test_release_handlers_default_to_lowest_release(handler, action, fake_gh, fake_git):
    handler(fake_gh, fake_git, **_handler_kwargs(fake_git, branch_arg=None))
    assert _flags(fake_gh.calls[0][0]) == {
        f"action={action}",
        "branch=release/0.1.0",
    }


@pytest.mark.parametrize(
    ("handler", "action"),
    [
        (rel.cmd_open, "open"),
        (rel.cmd_rc, "rc"),
        (rel.cmd_promote, "promote"),
    ],
)
def test_release_handlers_use_explicit_branch(handler, action, fake_gh, fake_git):
    handler(fake_gh, fake_git, **_handler_kwargs(fake_git, branch_arg="release/0.2.0"))
    assert _flags(fake_gh.calls[0][0]) == {
        f"action={action}",
        "branch=release/0.2.0",
    }


def test_cmd_hotfix_dispatches_hotfix_branch(fake_gh, fake_git):
    rel.cmd_hotfix(
        fake_gh, fake_git, **_handler_kwargs(fake_git, branch_arg="hotfix/0.1.1")
    )
    assert _flags(fake_gh.calls[0][0]) == {"action=hotfix", "branch=hotfix/0.1.1"}


def test_cmd_hotfix_requires_branch(fake_gh, fake_git):
    with pytest.raises(SystemExit):
        rel.cmd_hotfix(fake_gh, fake_git, **_handler_kwargs(fake_git, branch_arg=None))
    assert fake_gh.calls == []


@pytest.mark.parametrize(
    ("version", "expected"),
    [
        (None, {"action=next-minor"}),
        ("0.3.0", {"action=next-minor", "version=0.3.0"}),
    ],
)
def test_cmd_next_minor_dispatches_optional_version(
    version, expected, fake_gh, fake_git
):
    rel.cmd_next_minor(fake_gh, fake_git, **_handler_kwargs(fake_git, version=version))
    assert _flags(fake_gh.calls[0][0]) == expected


def _branch_probe(version):
    return ("api", f"repos/{{owner}}/{{repo}}/branches/release/{version}", "--silent")


def _seed_absent(fake_gh, version="0.3.0"):
    # FakeGh's branch lookup never matches (tuple-slice compare), so absence
    # is simulated explicitly via a GhError on the probe.
    fake_gh.errors.add(_branch_probe(version))


def _seed(fake_gh, fake_git, **overrides):
    kwargs = {
        "repo_root": fake_git.repo_root,
        "branches": [],
        "version": "0.3.0",
        "ref_override": None,
        "default_branch_name": "master",
        "yes": True,
        "input_fn": lambda _p: pytest.fail("prompt not expected"),
    }
    kwargs.update(overrides)
    rel.cmd_seed(fake_gh, fake_git, **kwargs)


def _git_argv(fake_git):
    return [args for args, _ in fake_git.calls]


def test_cmd_seed_refuses_existing_branch(fake_gh, fake_git, capsys):

    with pytest.raises(SystemExit):
        _seed(fake_gh, fake_git, version="0.1.0", branches=["release/0.1.0"])

    assert "branch already exists on remote: release/0.1.0" in capsys.readouterr().err
    assert fake_git.calls == []
    assert not any(args[:2] == ("workflow", "run") for args, _ in fake_gh.calls)


def test_cmd_seed_happy_path(fake_gh, fake_git, capsys):
    _seed_absent(fake_gh)
    # Both carry the workflow: the freshly pushed branch must still win.
    fake_git.workflows.add(MASTER_WORKFLOW)
    fake_git.workflows.add("origin/release/0.3.0:.github/workflows/release-control.yml")

    _seed(fake_gh, fake_git)

    assert _git_argv(fake_git)[:3] == [
        ("fetch", "origin", "master"),
        ("branch", "release/0.3.0", "origin/master"),
        ("push", "-u", "origin", "release/0.3.0"),
    ]
    dispatch_calls = [a for a, _ in fake_gh.calls if a[:2] == ("workflow", "run")]
    assert dispatch_calls == [
        (
            "workflow",
            "run",
            WORKFLOW,
            "--ref",
            "release/0.3.0",
            "-f",
            "action=open",
            "-f",
            "branch=release/0.3.0",
        )
    ]
    out = capsys.readouterr().out.splitlines()
    assert out[-2:] == ["seeded=release/0.3.0", "from=master"]


def test_cmd_seed_falls_back_to_branch_force(fake_gh, fake_git, monkeypatch):
    _seed_absent(fake_gh)
    fake_git.workflows.add(MASTER_WORKFLOW)
    real_run = fake_git.run

    def run(args, *, cwd):
        if tuple(args[:2]) == ("branch", "release/0.3.0"):
            real_run(args, cwd=cwd)
            raise GitError("already exists")
        return real_run(args, cwd=cwd)

    monkeypatch.setattr(fake_git, "run", run)

    _seed(fake_gh, fake_git)

    argv = _git_argv(fake_git)
    assert ("branch", "release/0.3.0", "origin/master") in argv
    assert ("branch", "-f", "release/0.3.0", "origin/master") in argv
    assert argv.index(("branch", "-f", "release/0.3.0", "origin/master")) < argv.index(
        ("push", "-u", "origin", "release/0.3.0")
    )


def test_cmd_seed_dispatch_ref_falls_back_when_branch_lacks_workflow(fake_gh, fake_git):
    _seed_absent(fake_gh)
    fake_git.workflows.add(MASTER_WORKFLOW)

    _seed(fake_gh, fake_git)

    argv = next(a for a, _ in fake_gh.calls if a[:2] == ("workflow", "run"))
    assert argv[argv.index("--ref") + 1] == "master"


def test_cmd_seed_ref_override_wins_over_new_branch(fake_gh, fake_git):
    _seed_absent(fake_gh)
    fake_git.workflows.add("origin/release/0.3.0:.github/workflows/release-control.yml")

    _seed(fake_gh, fake_git, ref_override="feat/x")

    argv = next(a for a, _ in fake_gh.calls if a[:2] == ("workflow", "run"))
    assert argv[argv.index("--ref") + 1] == "feat/x"


def test_cmd_seed_prompt_decline_aborts_before_git(fake_gh, fake_git):
    with pytest.raises(SystemExit):
        _seed(fake_gh, fake_git, yes=False, input_fn=lambda _p: "n")
    assert fake_git.calls == []


def test_cmd_seed_rejects_bad_version(fake_gh, fake_git, capsys):
    with pytest.raises(SystemExit):
        _seed(fake_gh, fake_git, version="0.3.1")
    assert "seed version must be N.N.0" in capsys.readouterr().err
    assert fake_git.calls == []


def test_cmd_active_emits_lowest(fake_gh, fake_git, capsys, monkeypatch):
    monkeypatch.setattr(rel, "require_gh", lambda *_a, **_k: None)
    monkeypatch.setattr(
        rel,
        "list_release_branches",
        lambda *_a, **_k: ["release/0.2.0", "release/0.1.0"],
    )
    monkeypatch.setattr(rel, "default_branch", lambda _gh: "master")

    assert rel.main(["active"]) == 0
    assert "branch=release/0.1.0" in capsys.readouterr().out
