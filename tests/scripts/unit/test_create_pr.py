"""Unit tests for create_pr.py."""

from __future__ import annotations

import json

import pytest

import create_pr as cpr

RELEASE = "release/0.1.0"
PR_LIST_KEY = ("pr", "list", "--head", "feat/x", "--json", "url,number")


@pytest.fixture
def wired(fake_gh, fake_git, monkeypatch):
    """Wire create_pr to fakes with one open release branch and head feat/x."""
    fake_gh.branches = [RELEASE]
    fake_git.current_branch = "feat/x"
    monkeypatch.setattr(cpr, "require_gh", lambda *_a, **_k: None)
    monkeypatch.setattr(cpr, "GhRunner", lambda repo=None: fake_gh)
    monkeypatch.setattr(cpr, "GitRunner", lambda: fake_git)
    monkeypatch.setattr(cpr, "list_release_branches", lambda *_a, **_k: [RELEASE])
    return fake_gh, fake_git


def _gh_calls(fake_gh, verb):
    return [key for key, _repo in fake_gh.calls if key[:2] == ("pr", verb)]


def _git_calls(fake_git, prefix):
    return [key for key, _cwd in fake_git.calls if key[: len(prefix)] == prefix]


# --- _body_args --------------------------------------------------------------


def test_missing_title_dies(capsys):
    with pytest.raises(SystemExit) as exc:
        cpr.main(["--description", "d"])
    assert exc.value.code == 1
    assert "create_pr: --title is required" in capsys.readouterr().err


def test_neither_description_nor_body_file_dies(capsys):
    with pytest.raises(SystemExit) as exc:
        cpr.main(["--title", "t"])
    assert exc.value.code == 1
    assert "--description or --body-file is required" in capsys.readouterr().err


def test_body_file_not_found_dies(tmp_path, capsys):
    missing = tmp_path / "nope.md"
    with pytest.raises(SystemExit) as exc:
        cpr.main(["--title", "t", "--body-file", str(missing)])
    assert exc.value.code == 1
    err = capsys.readouterr().err
    assert "body file not found" in err
    assert str(missing) in err


def test_body_file_overrides_description(tmp_path):
    body = tmp_path / "body.md"
    body.write_text("from file", encoding="utf-8")
    ns = cpr.parse_args(
        ["--title", "t", "--description", "inline", "--body-file", str(body)]
    )
    assert cpr._body_args(ns) == ["--body-file", str(body)]


def test_description_used_when_no_body_file():
    ns = cpr.parse_args(["--title", "t", "--description", "inline"])
    assert cpr._body_args(ns) == ["--body", "inline"]


def test_body_alias_equals_description():
    via_alias = cpr._body_args(cpr.parse_args(["--title", "t", "--body", "same"]))
    via_desc = cpr._body_args(cpr.parse_args(["--title", "t", "--description", "same"]))
    assert via_alias == via_desc == ["--body", "same"]


def test_description_wins_over_body_alias():
    ns = cpr.parse_args(["--title", "t", "--description", "desc", "--body", "alias"])
    assert cpr._body_args(ns) == ["--body", "desc"]


# --- _resolve_head / _ensure_remote_head / help -------------------------------


@pytest.mark.parametrize(
    "branch",
    ["master", "main", "HEAD", "release/0.1.0", "hotfix/0.1.1"],
)
def test_reserved_head_rejected(wired, capsys, branch):
    _fake_gh, fake_git = wired
    fake_git.current_branch = branch

    with pytest.raises(SystemExit) as exc:
        cpr.main(["--title", "t", "--description", "d"])

    assert exc.value.code == 1
    assert f"refusing PR head: {branch}" in capsys.readouterr().err


def test_explicit_head_skips_rev_parse(wired):
    fake_gh, fake_git = wired
    fake_git.current_branch = "master"  # would be rejected if consulted
    fake_git.remote_branches.add("feat/explicit")

    cpr.main(["--title", "t", "--description", "d", "--head", "feat/explicit"])

    assert _git_calls(fake_git, ("rev-parse",)) == []
    (create,) = _gh_calls(fake_gh, "create")
    assert create[create.index("--head") + 1] == "feat/explicit"


def test_current_branch_resolved_via_rev_parse(wired):
    _fake_gh, fake_git = wired
    fake_git.remote_branches.add("feat/x")

    cpr.main(["--title", "t", "--description", "d"])

    assert _git_calls(fake_git, ("rev-parse", "--abbrev-ref", "HEAD"))


def test_explicit_reserved_head_rejected(wired, capsys):
    _fake_gh, fake_git = wired
    with pytest.raises(SystemExit):
        cpr.main(["--title", "t", "--description", "d", "--head", "HEAD"])
    assert "refusing PR head: HEAD" in capsys.readouterr().err
    assert _git_calls(fake_git, ("rev-parse",)) == []


def test_missing_remote_head_is_pushed(wired):
    _fake_gh, fake_git = wired
    assert "feat/x" not in fake_git.remote_branches

    cpr.main(["--title", "t", "--description", "d"])

    assert _git_calls(fake_git, ("ls-remote", "--exit-code")) == [
        ("ls-remote", "--exit-code", "--heads", "origin", "--", "feat/x")
    ]
    assert _git_calls(fake_git, ("push", "-u")) == [
        ("push", "-u", "origin", "--", "HEAD:refs/heads/feat/x")
    ]


def test_existing_remote_head_not_pushed(wired):
    _fake_gh, fake_git = wired
    fake_git.remote_branches.add("feat/x")

    cpr.main(["--title", "t", "--description", "d"])

    assert _git_calls(fake_git, ("push",)) == []


@pytest.mark.parametrize("flag", ["-h", "--help"])
def test_help_prints_usage_without_side_effects(wired, capsys, flag):
    fake_gh, fake_git = wired

    assert cpr.main([flag]) is None

    out = capsys.readouterr().out
    assert out.strip() == cpr.usage()
    assert "Usage:" in out
    assert fake_gh.calls == []
    assert fake_git.calls == []


# --- _upsert_pr ---------------------------------------------------------------


def test_creates_pr(wired, capsys):
    fake_gh, fake_git = wired
    fake_git.remote_branches.add("feat/x")

    cpr.main(["--title", "Add thing", "--description", "Body"])

    out = capsys.readouterr().out
    assert "status=created" in out
    assert "url=https://github.com/example/pr/99" in out
    assert f"base={RELEASE}" in out
    assert "head=feat/x" in out
    assert _gh_calls(fake_gh, "edit") == []
    assert _gh_calls(fake_gh, "create") == [
        (
            "pr",
            "create",
            "--title",
            "Add thing",
            "--base",
            RELEASE,
            "--head",
            "feat/x",
            "--body",
            "Body",
        )
    ]


def test_create_forwards_draft_flag(wired):
    fake_gh, fake_git = wired
    fake_git.remote_branches.add("feat/x")

    cpr.main(["--title", "Add thing", "--description", "Body", "--draft"])

    (create,) = _gh_calls(fake_gh, "create")
    assert create[-1] == "--draft"
    assert create.count("--draft") == 1


def test_create_without_draft_omits_flag(wired):
    fake_gh, fake_git = wired
    fake_git.remote_branches.add("feat/x")

    cpr.main(["--title", "Add thing", "--description", "Body"])

    (create,) = _gh_calls(fake_gh, "create")
    assert "--draft" not in create


def test_create_forwards_body_file_and_explicit_base(wired, tmp_path, monkeypatch):
    fake_gh, fake_git = wired
    fake_git.remote_branches.add("feat/x")
    fake_gh.branches = [RELEASE, "release/0.2.0"]
    body = tmp_path / "body.md"
    body.write_text("file body", encoding="utf-8")
    monkeypatch.setattr(
        cpr, "list_release_branches", lambda *_a, **_k: [RELEASE, "release/0.2.0"]
    )

    cpr.main(["--title", "T", "--body-file", str(body), "--base", "release/0.2.0"])

    (create,) = _gh_calls(fake_gh, "create")
    assert create == (
        "pr",
        "create",
        "--title",
        "T",
        "--base",
        "release/0.2.0",
        "--head",
        "feat/x",
        "--body-file",
        str(body),
    )


def test_updates_existing_pr(wired, capsys):
    fake_gh, fake_git = wired
    fake_gh.prs["42"] = {
        "url": "https://github.com/example/pr/42",
        "number": "42",
        "head": "feat/x",
    }
    fake_git.remote_branches.add("feat/x")

    cpr.main(["--title", "Updated", "--description", "New body"])

    out = capsys.readouterr().out
    assert "status=updated" in out
    assert "url=https://github.com/example/pr/42" in out
    assert _gh_calls(fake_gh, "create") == []
    assert _gh_calls(fake_gh, "edit") == [
        (
            "pr",
            "edit",
            "42",
            "--title",
            "Updated",
            "--body",
            "New body",
            "--base",
            RELEASE,
        )
    ]
    assert fake_gh.prs["42"]["title"] == "Updated"


def test_update_ignores_draft_flag(wired):
    fake_gh, fake_git = wired
    fake_gh.prs["42"] = {
        "url": "https://github.com/example/pr/42",
        "number": "42",
        "head": "feat/x",
    }
    fake_git.remote_branches.add("feat/x")

    cpr.main(["--title", "Updated", "--description", "New body", "--draft"])

    (edit,) = _gh_calls(fake_gh, "edit")
    assert "--draft" not in edit
    assert _gh_calls(fake_gh, "create") == []


def test_blank_pr_list_output_creates_pr(wired, capsys):
    fake_gh, fake_git = wired
    fake_git.remote_branches.add("feat/x")
    fake_gh.responses[PR_LIST_KEY] = "   \n"

    cpr.main(["--title", "Add thing", "--description", "Body"])

    assert "status=created" in capsys.readouterr().out
    assert len(_gh_calls(fake_gh, "create")) == 1
    assert _gh_calls(fake_gh, "edit") == []


def test_empty_json_array_creates_pr(wired, capsys):
    fake_gh, fake_git = wired
    fake_git.remote_branches.add("feat/x")
    fake_gh.responses[PR_LIST_KEY] = json.dumps([])

    cpr.main(["--title", "Add thing", "--description", "Body"])

    assert "status=created" in capsys.readouterr().out
    assert _gh_calls(fake_gh, "edit") == []
