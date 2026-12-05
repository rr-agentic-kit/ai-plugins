"""Unit tests for branch_new.py."""

from __future__ import annotations

import pytest

import branch_new as bn

MUTATING = {"checkout", "push"}


def _mutating_calls(fake_git) -> list[tuple[str, ...]]:
    return [call[0] for call in fake_git.calls if call[0][0] in MUTATING]


@pytest.fixture
def wire(fake_gh, fake_git, monkeypatch):
    """Patch branch_new collaborators; returns a setup callable (records repos)."""
    seen_repos: list[str | None] = []

    def _gh_factory(repo=None):
        seen_repos.append(repo)
        return fake_gh

    def _setup(branches: list[str], *, interactive_choice: str | None = None):
        monkeypatch.setattr(bn, "require_gh", lambda *_a, **_k: None)
        monkeypatch.setattr(bn, "GhRunner", _gh_factory)
        monkeypatch.setattr(bn, "GitRunner", lambda: fake_git)
        monkeypatch.setattr(bn, "list_release_branches", lambda *_a, **_k: branches)

        real_pick = bn.pick_release_branch

        def _pick(found, explicit=None, *, prog="branch_new", **_kw):
            return real_pick(
                found,
                explicit,
                input_fn=lambda _prompt: interactive_choice or "",
                is_tty=interactive_choice is not None,
                prog=prog,
            )

        monkeypatch.setattr(bn, "pick_release_branch", _pick)

    _setup.seen_repos = seen_repos
    return _setup


def test_reserved_branch_name_rejected(fake_git, monkeypatch):
    monkeypatch.setattr(bn, "GitRunner", lambda: fake_git)
    with pytest.raises(SystemExit) as exc:
        bn.main(["release/0.1.0"])
    assert exc.value.code == 1
    assert _mutating_calls(fake_git) == []


def test_creates_branch_from_lowest_release(wire, fake_git, capsys):
    # Unsorted input; the interactive picker lists sorted ascending, choice 1 = lowest.
    wire(
        ["release/0.3.0", "release/0.1.0", "release/0.2.0"],
        interactive_choice="1",
    )

    assert bn.main(["feat/foo"]) == 0

    assert (("fetch", "origin", "release/0.1.0"), bn.REPO_ROOT) in fake_git.calls
    checkout = next(call for call in fake_git.calls if call[0][0] == "checkout")
    assert checkout[0] == (
        "checkout",
        "--no-track",
        "-b",
        "feat/foo",
        "origin/release/0.1.0",
    )
    push = next(call for call in fake_git.calls if call[0][0] == "push")
    assert push[0] == ("push", "-u", "origin", "feat/foo")

    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        "status=created",
        "branch=feat/foo",
        "base=release/0.1.0",
        "pushed=origin/feat/foo",
    ]


def test_multiple_releases_non_interactive_refuses(wire, fake_git, capsys):
    wire(["release/0.2.0", "release/0.1.0"])

    with pytest.raises(SystemExit) as exc:
        bn.main(["feat/foo"])

    assert exc.value.code == 1
    err = capsys.readouterr().err
    assert "--base" in err
    assert "release/0.1.0 release/0.2.0" in err
    assert _mutating_calls(fake_git) == []


def test_explicit_base_overrides_selection(wire, fake_git, capsys):
    wire(["release/0.1.0", "release/0.2.0"])

    assert bn.main(["feat/foo", "--base", "release/0.2.0"]) == 0

    checkout = next(call for call in fake_git.calls if call[0][0] == "checkout")
    assert checkout[0][-1] == "origin/release/0.2.0"
    assert (("fetch", "origin", "release/0.2.0"), bn.REPO_ROOT) in fake_git.calls
    assert "base=release/0.2.0" in capsys.readouterr().out.splitlines()


def test_invalid_explicit_base_refused(wire, fake_git):
    wire(["release/0.1.0"])

    with pytest.raises(SystemExit) as exc:
        bn.main(["feat/foo", "--base", "feat/not-a-release"])

    assert exc.value.code == 1
    assert _mutating_calls(fake_git) == []


def test_repo_flag_forwarded_to_gh_runner(wire, fake_git):
    wire(["release/0.1.0"])

    assert bn.main(["feat/foo", "--repo", "acme/widgets"]) == 0

    assert wire.seen_repos == ["acme/widgets"]


def test_repo_defaults_to_none(wire):
    wire(["release/0.1.0"])

    assert bn.main(["feat/foo"]) == 0

    assert wire.seen_repos == [None]


def test_no_push_skips_remote(wire, fake_git, capsys):
    wire(["release/0.1.0"])

    assert bn.main(["feat/bar", "--no-push"]) == 0

    assert not any(call[0][0] == "push" for call in fake_git.calls)
    assert any(call[0][0] == "checkout" for call in fake_git.calls)
    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        "status=created",
        "branch=feat/bar",
        "base=release/0.1.0",
        "pushed=false",
    ]


@pytest.mark.parametrize("flag", ["-h", "--help"])
def test_help_prints_usage_and_returns_zero(flag, capsys, fake_git, monkeypatch):
    monkeypatch.setattr(bn, "GitRunner", lambda: fake_git)

    assert bn.main([flag]) == 0

    out = capsys.readouterr().out
    assert out.strip() == bn.usage().strip()
    assert "Usage:" in out
    assert "--no-push" in out
    assert fake_git.calls == []


def test_missing_name_prints_usage_and_returns_two(capsys, fake_git, monkeypatch):
    monkeypatch.setattr(bn, "GitRunner", lambda: fake_git)

    assert bn.main([]) == 2

    assert "Usage:" in capsys.readouterr().out
    assert fake_git.calls == []


def test_name_with_space_refused(wire, fake_git, capsys):
    wire(["release/0.1.0"])

    with pytest.raises(SystemExit) as exc:
        bn.main(["feat/has space"])

    assert exc.value.code == 1
    assert "branch name must not contain spaces" in capsys.readouterr().err
    assert fake_git.calls == []


def test_local_branch_exists_refused(wire, fake_git, capsys):
    wire(["release/0.1.0"])
    fake_git.local_branches.add("feat/foo")

    with pytest.raises(SystemExit) as exc:
        bn.main(["feat/foo"])

    assert exc.value.code == 1
    assert "local branch already exists: feat/foo" in capsys.readouterr().err
    assert _mutating_calls(fake_git) == []


def test_remote_branch_exists_refused(wire, fake_git, capsys):
    wire(["release/0.1.0"])
    fake_git.remote_branches.add("feat/foo")

    with pytest.raises(SystemExit) as exc:
        bn.main(["feat/foo"])

    assert exc.value.code == 1
    assert "remote branch already exists: origin/feat/foo" in capsys.readouterr().err
    assert _mutating_calls(fake_git) == []
