"""Unit tests for ci_release_control branch parsing and outputs."""

from __future__ import annotations

import argparse
import json
import tomllib
from fnmatch import fnmatch
from pathlib import Path

import pytest
from packaging.version import InvalidVersion

import ci_release_control as crc
from release_runners import GitError, _sanitize_git_argv


def test_parse_release_branch_accepts_minor_zero():
    assert crc.parse_release_branch("release/0.1") == "0.1.0"


def test_parse_release_branch_rejects_patch_train():
    with pytest.raises(ValueError, match=r"expected release/X\.Y"):
        crc.parse_release_branch("release/0.1.1")


def test_parse_release_branch_rejects_three_part_name():
    with pytest.raises(ValueError, match=r"expected release/X\.Y"):
        crc.parse_release_branch("release/" + "0.1.0")


def test_parse_hotfix_branch_accepts_patch():
    assert crc.parse_hotfix_branch("hotfix/0.1.1") == "0.1.1"


def test_parse_hotfix_branch_rejects_zero_patch():
    with pytest.raises(ValueError, match="patch must be > 0"):
        crc.parse_hotfix_branch("hotfix/0.1.0")


def test_next_minor_version():
    assert crc.next_minor_version("0.1.0") == "0.2.0"
    assert crc.next_minor_version("1.4.2") == "1.5.0"


@pytest.mark.parametrize(
    ("ref", "expected"),
    [
        (None, ""),
        ("", ""),
        ("   ", ""),
        ("refs/heads/release/0.1", "release/0.1"),
        ("  refs/heads/feat/x  ", "feat/x"),
        ("release/0.1", "release/0.1"),
    ],
)
def test_branch_from_ref(ref, expected):
    assert crc.branch_from_ref(ref) == expected


_BRANCH_ENV = ("GITHUB_HEAD_REF", "GITHUB_REF_NAME", "GITHUB_REF")


@pytest.fixture
def clean_branch_env(monkeypatch):
    for name in _BRANCH_ENV:
        monkeypatch.delenv(name, raising=False)
    return monkeypatch


def _ns(branch=None) -> argparse.Namespace:
    return argparse.Namespace(branch=branch)


def test_resolve_branch_flag_wins_over_env(clean_branch_env):
    clean_branch_env.setenv("GITHUB_HEAD_REF", "from-env")

    assert crc.resolve_branch(_ns("  release/0.1 ")) == "release/0.1"


@pytest.mark.parametrize(
    ("env", "expected"),
    [
        (
            {
                "GITHUB_HEAD_REF": "head",
                "GITHUB_REF_NAME": "name",
                "GITHUB_REF": "refs/heads/ref",
            },
            "head",
        ),
        (
            {"GITHUB_REF_NAME": "name", "GITHUB_REF": "refs/heads/ref"},
            "name",
        ),
        ({"GITHUB_REF": "refs/heads/release/0.2"}, "release/0.2"),
    ],
)
def test_resolve_branch_env_precedence(clean_branch_env, env, expected):
    for key, value in env.items():
        clean_branch_env.setenv(key, value)

    assert crc.resolve_branch(_ns()) == expected


def test_resolve_branch_skips_empty_env_values(clean_branch_env):
    clean_branch_env.setenv("GITHUB_HEAD_REF", "")
    clean_branch_env.setenv("GITHUB_REF_NAME", "name")

    assert crc.resolve_branch(_ns()) == "name"


def test_resolve_branch_requires_flag_or_env(clean_branch_env):
    args = _ns()
    with pytest.raises(ValueError, match="branch required"):
        crc.resolve_branch(args)


def test_parse_release_branch_rejects_non_release_name():
    with pytest.raises(ValueError, match="not a release branch"):
        crc.parse_release_branch("feat/x")


def test_parse_hotfix_branch_rejects_non_hotfix_name():
    with pytest.raises(ValueError, match="not a hotfix branch"):
        crc.parse_hotfix_branch("release/0.1")


def test_next_minor_version_rejects_single_segment():
    with pytest.raises(ValueError, match="cannot compute next minor"):
        crc.next_minor_version("1")


def test_next_minor_version_rejects_invalid_string():
    with pytest.raises(InvalidVersion):
        crc.next_minor_version("not-a-version")


def _manifest_versions(root: Path) -> dict[str, str]:
    found: dict[str, str] = {}
    for manifest in sorted(root.glob("plugins/*/.*-plugin/plugin.json")):
        found[manifest.relative_to(root).as_posix()] = json.loads(
            manifest.read_text(encoding="utf-8")
        )["version"]
    return found


def _pyproject_version(root: Path) -> str:
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    return data["project"]["version"]


def test_open_sets_rc1(mini_repo, monkeypatch, capsys):
    root = mini_repo(
        pyproject_version="0.0.6-rc-9",
        plugins={"foo": "0.0.6-rc-9", "bar": "0.0.6-rc-9"},
    )
    monkeypatch.setattr(crc.bump, "run_uv", lambda *_a, **_k: None)

    assert crc.main(["open", "--branch", "release/0.1", "--repo", str(root)]) == 0

    assert _pyproject_version(root) == "0.1.0-rc-1"
    versions = _manifest_versions(root)
    assert len(versions) == 8
    assert set(versions.values()) == {"0.1.0-rc-1"}
    out = capsys.readouterr().out
    assert "action=open" in out
    assert "branch=release/0.1" in out
    assert "version=0.1.0-rc-1" in out


@pytest.mark.parametrize("version", ["1.0.0", "1.0.0-rc-20"])
def test_open_keeps_version_already_on_train(mini_repo, remote, capsys, version):
    root = mini_repo(pyproject_version=version, plugins={"foo": version})

    assert crc.main(["open", "--branch", "release/1.0", "--repo", str(root)]) == 0

    assert _pyproject_version(root) == version
    assert f"version={version}" in capsys.readouterr().out


def test_open_refreshes_lockfile(mini_repo, monkeypatch):
    root = mini_repo(pyproject_version="0.0.6-rc-9", plugins={"foo": "0.0.6-rc-9"})
    calls: list[tuple[list[str], Path]] = []
    monkeypatch.setattr(
        crc.bump, "run_uv", lambda args, *, cwd: calls.append((list(args), cwd))
    )

    assert crc.main(["open", "--branch", "release/0.1", "--repo", str(root)]) == 0

    assert calls == [(["lock"], root.resolve())]


def test_rc_ticks_prerelease(mini_repo, monkeypatch, capsys):
    root = mini_repo(pyproject_version="0.1.0-rc-1", plugins={"foo": "0.1.0-rc-1"})
    monkeypatch.setattr(crc, "REPO_ROOT", root)
    monkeypatch.setattr(crc.bump, "REPO_ROOT", root)
    monkeypatch.setattr(crc.bump, "run_uv", lambda *a, **k: None)

    assert crc.main(["rc", "--repo", str(root)]) == 0

    assert "version=0.1.0-rc-2" in capsys.readouterr().out


def test_promote_emits_next_branch(mini_repo, monkeypatch, capsys):
    root = mini_repo(pyproject_version="0.1.0-rc-3", plugins={"foo": "0.1.0-rc-3"})
    monkeypatch.setattr(crc, "REPO_ROOT", root)
    monkeypatch.setattr(crc.bump, "REPO_ROOT", root)
    monkeypatch.setattr(
        crc.bump,
        "run_bump",
        lambda kind, repo: "0.1.0" if kind == "stable" else pytest.fail("unexpected"),
    )

    assert crc.main(["promote", "--branch", "release/0.1", "--repo", str(root)]) == 0

    out = capsys.readouterr().out
    assert "version=0.1.0" in out
    assert "next_version=0.2.0" in out
    assert "next_branch=release/0.2" in out


def test_promote_rejects_branch_version_mismatch(mini_repo, monkeypatch):
    root = mini_repo(pyproject_version="0.1.0-rc-1", plugins={"foo": "0.1.0-rc-1"})
    monkeypatch.setattr(crc.bump, "run_bump", lambda *_a, **_k: "0.9.0")

    assert crc.main(["promote", "--branch", "release/0.1", "--repo", str(root)]) == 1


def test_hotfix_sets_patch_version(mini_repo, monkeypatch, capsys):
    root = mini_repo(
        pyproject_version="0.1.0", plugins={"foo": "0.1.0", "bar": "0.1.0"}
    )
    monkeypatch.setattr(crc.bump, "run_uv", lambda *_a, **_k: None)

    assert crc.main(["hotfix", "--branch", "hotfix/0.1.1", "--repo", str(root)]) == 0

    assert _pyproject_version(root) == "0.1.1"
    versions = _manifest_versions(root)
    assert len(versions) == 8
    assert set(versions.values()) == {"0.1.1"}
    out = capsys.readouterr().out
    assert "action=hotfix" in out
    assert "branch=hotfix/0.1.1" in out
    assert "version=0.1.1" in out


def test_next_minor_reads_pyproject(mini_repo, monkeypatch, capsys):
    root = mini_repo(pyproject_version="0.3.0", plugins={"foo": "0.3.0"})
    assert crc.main(["next-minor", "--repo", str(root)]) == 0
    out = capsys.readouterr().out
    assert "next_version=0.4.0" in out
    assert "next_branch=release/0.4" in out


def test_next_minor_explicit_version_bypasses_pyproject(tmp_path, capsys):
    root = tmp_path / "empty-repo"
    root.mkdir()
    assert not (root / "pyproject.toml").exists()

    assert crc.main(["next-minor", "--version", " 0.3.0 ", "--repo", str(root)]) == 0

    out = capsys.readouterr().out
    assert "version=0.3.0\n" in out
    assert "next_version=0.4.0" in out
    assert "next_branch=release/0.4" in out


def test_main_open_rejects_non_release_branch(mini_repo, capsys):
    root = mini_repo()

    assert crc.main(["open", "--branch", "feat/x", "--repo", str(root)]) == 1

    assert "not a release branch" in capsys.readouterr().err


def test_main_missing_branch_reports_error(mini_repo, clean_branch_env, capsys):
    root = mini_repo()

    assert crc.main(["open", "--repo", str(root)]) == 1

    assert "branch required" in capsys.readouterr().err


def _patch_rc(monkeypatch, exc: BaseException) -> None:
    def _raise(_repo_root, _git):
        raise exc

    monkeypatch.setattr(crc, "run_rc", _raise)


def test_main_maps_integer_system_exit_to_return_code(mini_repo, monkeypatch):
    root = mini_repo()
    _patch_rc(monkeypatch, SystemExit(3))

    assert crc.main(["rc", "--repo", str(root)]) == 3


def test_main_maps_string_system_exit_to_one(mini_repo, monkeypatch):
    root = mini_repo()
    _patch_rc(monkeypatch, SystemExit("uv not found"))

    assert crc.main(["rc", "--repo", str(root)]) == 1


def test_main_reports_string_system_exit_message(mini_repo, monkeypatch, capsys):
    root = mini_repo()
    _patch_rc(monkeypatch, SystemExit("uv not found"))

    crc.main(["rc", "--repo", str(root)])

    assert "uv not found" in capsys.readouterr().err


@pytest.mark.parametrize("code", [0, None])
def test_main_reraises_clean_system_exit(mini_repo, monkeypatch, code):
    root = mini_repo()
    _patch_rc(monkeypatch, SystemExit(code))

    with pytest.raises(SystemExit) as excinfo:
        crc.main(["rc", "--repo", str(root)])

    assert excinfo.value.code == code


class _RemoteGit:
    """GitRunner stand-in serving ``ls-remote origin <pattern>`` from fixed refs."""

    def __init__(self, *refs: str) -> None:
        self.refs = refs

    def run(self, args, *, cwd):
        assert args[:2] == ["ls-remote", "origin"]
        argv = _sanitize_git_argv(args)
        return "\n".join(
            f"deadbeef\t{ref}" for ref in self.refs if fnmatch(ref, argv[2])
        )


@pytest.fixture
def remote(monkeypatch):
    def _set(*refs: str) -> None:
        monkeypatch.setattr(crc, "GitRunner", lambda: _RemoteGit(*refs))

    monkeypatch.setattr(crc.bump, "run_uv", lambda *_a, **_k: None)
    return _set


@pytest.mark.parametrize(
    ("tags", "expected"),
    [
        (["v1.0.0-rc-9", "v1.0.0-rc-20", "v0.3.0-rc-30"], "1.0.0-rc-21"),
        ([], "1.0.0-rc-1"),
    ],
)
def test_rc_after_promote_continues_published_sequence(
    mini_repo, remote, tags, expected
):
    root = mini_repo(pyproject_version="1.0.0", plugins={"foo": "1.0.0"})
    remote(*(f"refs/tags/{tag}" for tag in tags))

    assert crc.main(["rc", "--repo", str(root)]) == 0

    assert _pyproject_version(root) == expected
    assert set(_manifest_versions(root).values()) == {expected}


def test_promote_is_noop_when_already_stable(mini_repo, monkeypatch, capsys):
    root = mini_repo(pyproject_version="1.0.0", plugins={"foo": "1.0.0"})
    monkeypatch.setattr(crc.bump, "run_bump", lambda *_a: pytest.fail("unexpected"))

    assert crc.main(["promote", "--branch", "release/1.0", "--repo", str(root)]) == 0

    assert "version=1.0.0" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("branch", "version"),
    [("release/1.0", "1.0.0"), ("hotfix/1.0.1", "1.0.1")],
)
def test_check_ship_accepts_final_version(mini_repo, branch, version):
    root = mini_repo(pyproject_version=version, plugins={"foo": version})

    assert crc.main(["check-ship", "--branch", branch, "--repo", str(root)]) == 0


@pytest.mark.parametrize(
    ("branch", "version", "fix"),
    [
        ("release/1.0", "1.0.0-rc-20", "just release promote release/1.0"),
        ("hotfix/1.0.1", "1.0.0", "just release hotfix hotfix/1.0.1"),
    ],
)
def test_check_ship_rejects_unbumped_branch(mini_repo, capsys, branch, version, fix):
    root = mini_repo(pyproject_version=version, plugins={"foo": version})

    assert crc.main(["check-ship", "--branch", branch, "--repo", str(root)]) == 1

    assert fix in capsys.readouterr().err


@pytest.mark.parametrize(
    ("version", "refs", "publish", "next_branch"),
    [
        ("1.0.0-rc-20", [], "false", None),
        ("1.0.0", ["refs/tags/v1.0.0"], "false", None),
        ("1.0.0", ["refs/tags/v1.0.0-rc-20"], "true", "release/1.1"),
        ("1.0.0", ["refs/heads/release/1.0"], "true", "release/1.1"),
        ("1.0.1", ["refs/heads/release/1.1"], "true", None),
        ("1.0.1", ["refs/heads/release/2.0"], "true", None),
    ],
)
def test_plan_publish(mini_repo, remote, capsys, version, refs, publish, next_branch):
    root = mini_repo(pyproject_version=version, plugins={"foo": version})
    remote(*refs)

    assert crc.main(["plan-publish", "--repo", str(root)]) == 0

    lines = capsys.readouterr().out.splitlines()
    assert f"version={version}" in lines
    assert f"publish={publish}" in lines
    assert [x for x in lines if x.startswith("next_branch=")] == (
        [f"next_branch={next_branch}"] if next_branch else []
    )


def test_plan_publish_fails_when_remote_is_unreachable(mini_repo, monkeypatch, capsys):
    root = mini_repo()

    class _Broken:
        def run(self, args, *, cwd):
            raise GitError("could not read from remote")

    monkeypatch.setattr(crc, "GitRunner", _Broken)

    assert crc.main(["plan-publish", "--repo", str(root)]) == 1

    captured = capsys.readouterr()
    assert "could not read from remote" in captured.err
    assert "publish=" not in captured.out
