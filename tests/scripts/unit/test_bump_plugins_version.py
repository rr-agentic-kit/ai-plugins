"""Unit tests for bump_plugins_version (mocked uv)."""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass
from pathlib import Path

import pytest
from packaging.version import Version

import antigravity_plugins as ap
import bump_plugins_version as bump
import codex_plugins as cp
import validate_plugin_versions as vp


def _install_fake_uv(
    monkeypatch: pytest.MonkeyPatch, new_version: str
) -> list[list[str]]:
    calls: list[list[str]] = []

    def fake_run_uv(args: list[str], *, cwd: Path) -> None:
        calls.append(list(args))
        if args[0] != "version":
            return
        version = new_version if "--bump" in args else args[1]
        (cwd / "pyproject.toml").write_text(
            f'[project]\nname = "test"\nversion = "{version}"\n',
            encoding="utf-8",
        )

    monkeypatch.setattr(bump, "run_uv", fake_run_uv)
    return calls


def _manifest_versions(root: Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): json.loads(path.read_text(encoding="utf-8"))[
            "version"
        ]
        for path in vp.manifest_paths(root)
    }


def _assert_manifests_at(root: Path, expected: str) -> None:
    versions = _manifest_versions(root)
    assert versions, "no manifests found"
    for rel, version in versions.items():
        assert version == expected, f"{rel}: expected {expected}, got {version}"


@dataclass
class BumpRun:
    root: Path
    code: int
    calls: list[list[str]]
    syncs: list[Path]
    out: str


def _run_main(
    root: Path,
    kind: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    *,
    uv_result: str | None = None,
) -> BumpRun:
    """Run ``bump.main([kind])`` with uv mocked; rc stubs the Claude sync."""
    monkeypatch.setattr(bump, "REPO_ROOT", root)
    if uv_result is None:
        calls: list[list[str]] = []
        monkeypatch.setattr(
            bump, "run_uv", lambda args, *, cwd: calls.append(list(args))
        )
    else:
        calls = _install_fake_uv(monkeypatch, uv_result)
    syncs: list[Path] = []
    monkeypatch.setattr(bump, "sync_claude_local", lambda repo: syncs.append(repo) or 0)
    code = bump.main([kind])
    return BumpRun(root, code, calls, syncs, capsys.readouterr().out)


def test_rejects_unknown_kind():
    with pytest.raises(SystemExit) as exc:
        bump.main(["not-a-kind"])
    assert exc.value.code == 2


def test_accepts_stable_kind():
    assert bump.parse_args(["stable"]).kind == "stable"


def test_write_manifest_preserves_key_order(tmp_path: Path):
    path = tmp_path / "plugin.json"
    path.write_text(
        '{"name": "foo", "version": "1.0.0", "license": "MIT"}\n',
        encoding="utf-8",
    )
    bump.write_manifest_version(path, "2.0.0")
    data = json.loads(path.read_text(encoding="utf-8"))
    assert list(data) == ["name", "version", "license"]
    assert data["version"] == "2.0.0"


def test_increment_local_keeps_plugin_manager_spelling():
    assert bump.increment_local(Version("0.0.4")) == "0.0.4-rc-1"
    assert bump.increment_local(Version("0.0.2-beta-4")) == "0.0.2-beta-5"
    assert bump.increment_local(Version("0.0.2b4")) == "0.0.2-beta-5"
    assert bump.increment_local(Version("0.0.4-rc-1")) == "0.0.4-rc-2"


@pytest.fixture
def rc_beta_aligned(mini_repo, monkeypatch, capsys) -> BumpRun:
    root = mini_repo(
        pyproject_version="0.0.2-beta-4",
        plugins={"foo": "0.0.2-beta-4"},
    )
    return _run_main(root, "rc", monkeypatch, capsys)


@pytest.fixture
def rc_beta_lagging(mini_repo, monkeypatch, capsys) -> BumpRun:
    root = mini_repo(pyproject_version="0.0.2-beta-4", plugins={"foo": "0.0.1"})
    return _run_main(root, "rc", monkeypatch, capsys)


@pytest.fixture
def rc_from_stable(mini_repo, monkeypatch, capsys) -> BumpRun:
    root = mini_repo(pyproject_version="0.0.4", plugins={"foo": "0.0.4"})
    return _run_main(root, "rc", monkeypatch, capsys)


def test_rc_increments_local_prerelease_exit_code(rc_beta_aligned):
    assert rc_beta_aligned.code == 0


def test_rc_increments_local_prerelease_version(rc_beta_aligned):
    root = rc_beta_aligned.root
    assert vp._read_pyproject_version(root / "pyproject.toml") == "0.0.2-beta-5"
    _assert_manifests_at(root, "0.0.2-beta-5")


def test_rc_increments_local_prerelease_stdout(rc_beta_aligned):
    assert "0.0.2-beta-4 => 0.0.2-beta-5" in rc_beta_aligned.out
    assert "  uv.lock" in rc_beta_aligned.out


def test_rc_keeps_plugin_manager_spelling_in_stdout(rc_beta_aligned):
    assert "0.0.2rc1" not in rc_beta_aligned.out
    assert "0.0.2b5" not in rc_beta_aligned.out


def test_rc_only_locks_via_uv(rc_beta_aligned):
    assert rc_beta_aligned.calls == [["lock"]]


def test_rc_lifts_lagging_then_increments_version(rc_beta_lagging):
    assert rc_beta_lagging.code == 0
    _assert_manifests_at(rc_beta_lagging.root, "0.0.2-beta-5")


def test_rc_lifts_lagging_then_increments_stdout(rc_beta_lagging):
    assert (
        "plugins/foo/.cursor-plugin/plugin.json: 0.0.1 -> 0.0.2-beta-5"
        in rc_beta_lagging.out
    )
    assert "0.0.2-beta-4 => 0.0.2-beta-5" in rc_beta_lagging.out


def test_rc_starts_prerelease_from_stable_version(rc_from_stable):
    root = rc_from_stable.root
    assert rc_from_stable.code == 0
    assert vp._read_pyproject_version(root / "pyproject.toml") == "0.0.4-rc-1"
    _assert_manifests_at(root, "0.0.4-rc-1")


def test_rc_starts_prerelease_from_stable_syncs_claude(rc_from_stable):
    assert rc_from_stable.syncs == [rc_from_stable.root]
    assert "0.0.4 => 0.0.4-rc-1" in rc_from_stable.out


def test_rc_propagates_sync_failure(mini_repo, monkeypatch):
    root = mini_repo(pyproject_version="0.0.4", plugins={"foo": "0.0.4"})
    monkeypatch.setattr(bump, "REPO_ROOT", root)
    monkeypatch.setattr(bump, "run_uv", lambda *a, **k: None)
    monkeypatch.setattr(bump, "sync_claude_local", lambda _root: 1)

    assert bump.main(["rc"]) == 1
    assert vp._read_pyproject_version(root / "pyproject.toml") == "0.0.4-rc-1"


def test_patch_does_not_sync_claude(mini_repo, monkeypatch):
    root = mini_repo(pyproject_version="1.0.0", plugins={"foo": "1.0.0"})
    monkeypatch.setattr(bump, "REPO_ROOT", root)
    _install_fake_uv(monkeypatch, "1.0.1")
    monkeypatch.setattr(
        bump, "sync_claude_local", lambda *_a, **_k: pytest.fail("sync must not run")
    )

    assert bump.main(["patch"]) == 0


@pytest.fixture
def lagging_patch(mini_repo, monkeypatch, capsys) -> BumpRun:
    root = mini_repo(pyproject_version="0.0.2", plugins={"foo": "0.0.1"})
    return _run_main(root, "patch", monkeypatch, capsys, uv_result="0.0.3")


@pytest.fixture
def aligned_minor(mini_repo, monkeypatch, capsys) -> BumpRun:
    root = mini_repo(
        pyproject_version="1.0.0",
        plugins={"bar": "1.0.0", "foo": "1.0.0"},
    )
    return _run_main(root, "minor", monkeypatch, capsys, uv_result="1.1.0")


@pytest.fixture
def restyled_patch(mini_repo, monkeypatch, capsys) -> BumpRun:
    root = mini_repo(
        pyproject_version="0.0.2-beta-4",
        plugins={"foo": "0.0.2b4"},
    )
    return _run_main(root, "patch", monkeypatch, capsys, uv_result="0.0.3")


def test_bump_issues_normalize_bump_lock_uv_calls(lagging_patch):
    assert lagging_patch.calls == [
        ["version", "0.0.2", "--frozen"],
        ["version", "--bump", "patch", "--frozen"],
        ["lock"],
    ]


def test_lagging_plugin_lifted_to_max_then_bumped_exit_code(lagging_patch):
    assert lagging_patch.code == 0


def test_lagging_plugin_lifted_to_max_then_bumped_version(lagging_patch):
    root = lagging_patch.root
    assert vp._read_pyproject_version(root / "pyproject.toml") == "0.0.3"
    _assert_manifests_at(root, "0.0.3")


def test_lagging_plugin_lift_stdout_lists_each_manifest(lagging_patch):
    assert "normalize: lifted 4 source(s) to 0.0.2" in lagging_patch.out
    for flavor in (
        ".cursor-plugin",
        ".claude-plugin",
        ".codex-plugin",
        ".antigravity-plugin",
    ):
        line = f"plugins/foo/{flavor}/plugin.json: 0.0.1 -> 0.0.2"
        assert line in lagging_patch.out, f"missing lift line: {line}"


def test_lagging_plugin_bump_stdout_reports_transition(lagging_patch):
    assert "0.0.2 => 0.0.3" in lagging_patch.out


def test_aligned_success_exit_code_and_pyproject(aligned_minor):
    assert aligned_minor.code == 0
    pyproject = aligned_minor.root / "pyproject.toml"
    assert vp._read_pyproject_version(pyproject) == "1.1.0"


def test_aligned_success_writes_all_manifests(aligned_minor):
    assert _manifest_versions(aligned_minor.root) == {
        "plugins/bar/.cursor-plugin/plugin.json": "1.1.0",
        "plugins/bar/.claude-plugin/plugin.json": "1.1.0",
        "plugins/bar/.codex-plugin/plugin.json": "1.1.0",
        "plugins/bar/.antigravity-plugin/plugin.json": "1.1.0",
        "plugins/foo/.cursor-plugin/plugin.json": "1.1.0",
        "plugins/foo/.claude-plugin/plugin.json": "1.1.0",
        "plugins/foo/.codex-plugin/plugin.json": "1.1.0",
        "plugins/foo/.antigravity-plugin/plugin.json": "1.1.0",
    }


def test_aligned_success_stdout_reports_normalize_and_transition(aligned_minor):
    assert "normalize: already at 1.0.0" in aligned_minor.out
    assert "1.0.0 => 1.1.0" in aligned_minor.out


def test_aligned_success_stdout_lists_written_files(aligned_minor):
    expected = [
        "pyproject.toml",
        "uv.lock",
        *_manifest_versions(aligned_minor.root),
    ]
    for rel in expected:
        assert f"  {rel}" in aligned_minor.out, f"not reported as written: {rel}"


def test_invalid_pep440_fails_before_uv(mini_repo, monkeypatch):
    root = mini_repo(pyproject_version="not-a-version", plugins={"foo": "1.0.0"})
    monkeypatch.setattr(bump, "run_uv", lambda *a, **k: pytest.fail("uv must not run"))
    with pytest.raises(SystemExit, match="invalid PEP 440 version"):
        bump.run_bump("patch", root)


def test_canonicalizes_pep440_spelling_normalizes_with_original_spelling(
    restyled_patch,
):
    assert restyled_patch.code == 0
    assert restyled_patch.calls[0] == ["version", "0.0.2b4", "--frozen"]


def test_canonicalizes_pep440_spelling_stdout(restyled_patch):
    assert "normalize: canonicalized to 0.0.2b4" in restyled_patch.out
    assert "  uv.lock" in restyled_patch.out


def test_canonicalizes_pep440_spelling_ends_with_lock(restyled_patch):
    assert restyled_patch.calls[-1] == ["lock"]


def _emulate_uv_bump(current: str, kind: str) -> str:
    major, minor, micro = (*Version(current).release, 0, 0)[:3]
    return {
        "stable": f"{major}.{minor}.{micro}",
        "major": f"{major + 1}.0.0",
        "minor": f"{major}.{minor + 1}.0",
        "patch": f"{major}.{minor}.{micro + 1}",
    }[kind]


def _install_emulated_uv(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    """Fake uv whose ``--bump <kind>`` result depends on the kind passed."""
    calls: list[list[str]] = []

    def fake_run_uv(args: list[str], *, cwd: Path) -> None:
        calls.append(list(args))
        if args[0] != "version":
            return
        pyproject = cwd / "pyproject.toml"
        if "--bump" in args:
            current = vp._read_pyproject_version(pyproject)
            version = _emulate_uv_bump(current, args[args.index("--bump") + 1])
        else:
            version = args[1]
        pyproject.write_text(
            f'[project]\nname = "test"\nversion = "{version}"\n',
            encoding="utf-8",
        )

    monkeypatch.setattr(bump, "run_uv", fake_run_uv)
    return calls


# kind, starting version, expected graduated/bumped version
_GRADUATE_CASES = [
    pytest.param("stable", "0.1.0-rc-3", "0.1.0", id="stable-graduates-rc"),
    pytest.param("major", "1.4.2", "2.0.0", id="major"),
]


@pytest.fixture
def graduate_run(request, mini_repo, monkeypatch):
    kind, start, _expected = request.param
    root = mini_repo(pyproject_version=start, plugins={"foo": start})
    calls = _install_emulated_uv(monkeypatch)
    return kind, root, calls, bump.run_bump(kind, root)


@pytest.mark.parametrize(
    "graduate_run,expected",
    [(p.values[:3], p.values[2]) for p in _GRADUATE_CASES],
    indirect=["graduate_run"],
    ids=[p.id for p in _GRADUATE_CASES],
)
def test_run_bump_returns_graduated_version(graduate_run, expected):
    _kind, _root, _calls, returned = graduate_run
    assert returned == expected


@pytest.mark.parametrize(
    "graduate_run,expected",
    [(p.values[:3], p.values[2]) for p in _GRADUATE_CASES],
    indirect=["graduate_run"],
    ids=[p.id for p in _GRADUATE_CASES],
)
def test_run_bump_locksteps_pyproject_and_manifests(graduate_run, expected):
    _kind, root, _calls, _returned = graduate_run
    assert vp._read_pyproject_version(root / "pyproject.toml") == expected
    _assert_manifests_at(root, expected)


@pytest.mark.parametrize(
    "graduate_run",
    [p.values[:3] for p in _GRADUATE_CASES],
    indirect=True,
    ids=[p.id for p in _GRADUATE_CASES],
)
def test_run_bump_passes_kind_to_uv_bump(graduate_run):
    kind, _root, calls, _returned = graduate_run
    assert ["version", "--bump", kind, "--frozen"] in calls
    assert calls[-1] == ["lock"]


# --- write helpers and set_lockstep_version ---------------------------------


def test_set_lockstep_version_writes_pyproject_and_every_manifest(
    mini_repo, monkeypatch
):
    root = mini_repo(plugins={"foo": "1.0.0", "bar": "1.0.0"})
    uv_calls: list[list[str]] = []
    monkeypatch.setattr(
        bump, "run_uv", lambda args, *, cwd: uv_calls.append([*args, str(cwd)])
    )
    returned = bump.set_lockstep_version("2.5.0", root)
    assert returned == "2.5.0"
    assert vp._read_pyproject_version(root / "pyproject.toml") == "2.5.0"
    versions = _manifest_versions(root)
    assert len(versions) == 8
    _assert_manifests_at(root, "2.5.0")
    assert uv_calls == [["lock", str(root)]]


def test_set_lockstep_version_prints_wrote_list(mini_repo, monkeypatch, capsys):
    root = mini_repo(plugins={"foo": "1.0.0"})
    monkeypatch.setattr(bump, "run_uv", lambda args, *, cwd: None)
    bump.set_lockstep_version("2.5.0", root)
    lines = capsys.readouterr().out.splitlines()
    expected_files = [
        "pyproject.toml",
        *_manifest_versions(root),
        "uv.lock",
    ]
    assert lines == ["=> 2.5.0", "wrote:", *(f"  {rel}" for rel in expected_files)]


def test_write_pyproject_version_raises_when_no_version_line(tmp_path: Path):
    path = tmp_path / "pyproject.toml"
    original = '[project]\nname = "x"\n'
    path.write_text(original, encoding="utf-8")
    with pytest.raises(SystemExit, match="could not replace version") as exc:
        bump.write_pyproject_version(path, "2.0.0")
    assert str(path) in str(exc.value)
    assert path.read_text(encoding="utf-8") == original


def test_write_pyproject_version_targets_project_table_not_earlier_table(
    tmp_path: Path,
):
    path = tmp_path / "pyproject.toml"
    path.write_text(
        '[tool.x]\nversion = "9.9.9"\n\n[project]\nname = "x"\nversion = "1.0.0"\n',
        encoding="utf-8",
    )
    bump.write_pyproject_version(path, "2.0.0")
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    assert data["project"]["version"] == "2.0.0"
    assert data["tool"]["x"]["version"] == "9.9.9"


def test_write_pyproject_version_replaces_only_first_version_line(tmp_path: Path):
    path = tmp_path / "pyproject.toml"
    path.write_text(
        '[project]\nname = "x"\nversion = "1.0.0"\n\n[tool.y]\nversion = "7.0.0"\n',
        encoding="utf-8",
    )
    bump.write_pyproject_version(path, "2.0.0")
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    assert data["project"]["version"] == "2.0.0"
    assert data["tool"]["y"]["version"] == "7.0.0"


@pytest.mark.parametrize("payload", ["[]", '"text"', "3", "null"])
def test_write_manifest_version_rejects_non_object(tmp_path: Path, payload: str):
    path = tmp_path / "plugin.json"
    path.write_text(payload, encoding="utf-8")
    with pytest.raises(ValueError, match="manifest is not an object") as exc:
        bump.write_manifest_version(path, "2.0.0")
    assert str(path) in str(exc.value)
    assert path.read_text(encoding="utf-8") == payload


def test_write_manifest_version_keeps_non_ascii_literal(tmp_path: Path):
    path = tmp_path / "plugin.json"
    path.write_text(
        json.dumps({"name": "foo", "version": "1.0.0", "description": "a → b, cliché"}),
        encoding="utf-8",
    )
    bump.write_manifest_version(path, "2.0.0")
    text = path.read_text(encoding="utf-8")
    assert "a → b, cliché" in text
    assert "\\u" not in text


def _generated_catalog_repo(root: Path) -> Path:
    """Repo with a catalog plugin whose manifests carry non-ASCII text.

    Source manifests use escaped JSON (as hand-edited files may); Codex and
    Antigravity manifests come from their generators.
    """
    root.joinpath("pyproject.toml").write_text(
        '[project]\nname = "test"\nversion = "0.3.0-rc-13"\n', encoding="utf-8"
    )
    (root / ".claude-plugin").mkdir()
    (root / ".claude-plugin" / "marketplace.json").write_text(
        json.dumps(
            {
                "name": "ai-plugins",
                "plugins": [{"name": "humanizer", "source": "./plugins/humanizer"}],
            }
        ),
        encoding="utf-8",
    )
    source = {
        "name": "humanizer",
        "version": "0.3.0-rc-13",
        "description": "Draft → human prose without AI clichés",
        "license": "MIT",
    }
    for rel in (".claude-plugin", ".cursor-plugin"):
        manifest = root / "plugins" / "humanizer" / rel / "plugin.json"
        manifest.parent.mkdir(parents=True)
        manifest.write_text(json.dumps(source, indent=2) + "\n", encoding="utf-8")
    assert cp.main([], root) == 0
    assert ap.main([], root) == 0
    return root


def test_rc_bump_leaves_generated_manifests_current(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    root = _generated_catalog_repo(tmp_path)
    assert cp.main(["--check"], root) == 0
    assert ap.main(["--check"], root) == 0
    monkeypatch.setattr(bump, "run_uv", lambda args, *, cwd: None)

    assert bump.run_bump("rc", root) == "0.3.0-rc-14"

    assert cp.main(["--check"], root) == 0
    assert ap.main(["--check"], root) == 0
    _assert_manifests_at(root, "0.3.0-rc-14")
    codex = root / "plugins" / "humanizer" / ".codex-plugin" / "plugin.json"
    assert "Draft → human prose" in codex.read_text(encoding="utf-8")


# --- run_uv, sync_claude_local, main error mapping ---------------------------


@dataclass
class _Completed:
    returncode: int = 0
    stdout: str = ""
    stderr: str = ""


def _stub_subprocess(
    monkeypatch: pytest.MonkeyPatch, result: _Completed | Exception
) -> list[tuple[list[str], dict]]:
    """Replace subprocess.run in the bump module; never spawns a process."""
    calls: list[tuple[list[str], dict]] = []

    def fake_run(cmd, **kwargs):
        calls.append((list(cmd), kwargs))
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(bump.subprocess, "run", fake_run)
    return calls


def test_run_uv_success_passes_argv_and_cwd_through(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    calls = _stub_subprocess(monkeypatch, _Completed(returncode=0, stdout="ok"))
    result = bump.run_uv(["version", "--bump", "patch", "--frozen"], cwd=tmp_path)
    assert result is None
    assert len(calls) == 1
    cmd, kwargs = calls[0]
    assert cmd == ["uv", "version", "--bump", "patch", "--frozen"]
    assert kwargs["cwd"] == tmp_path
    assert kwargs["check"] is False
    assert kwargs["capture_output"] is True
    assert kwargs["text"] is True


def test_run_uv_rejects_unsafe_argument(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _stub_subprocess(monkeypatch, _Completed(returncode=0))
    with pytest.raises(SystemExit) as exc:
        bump.run_uv(["version", "--bump", "patch;rm -rf /", "--frozen"], cwd=tmp_path)
    assert "invalid uv argument" in str(exc.value)
    assert calls == []


def test_run_uv_missing_binary_exits_with_message(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    _stub_subprocess(monkeypatch, FileNotFoundError("uv"))
    with pytest.raises(SystemExit) as exc:
        bump.run_uv(["lock"], cwd=tmp_path)
    assert exc.value.code == "uv not found on PATH"


def test_run_uv_nonzero_exit_reports_stderr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    _stub_subprocess(
        monkeypatch, _Completed(returncode=2, stdout="from stdout", stderr="boom\n")
    )
    with pytest.raises(SystemExit) as exc:
        bump.run_uv(["lock"], cwd=tmp_path)
    assert exc.value.code == "uv lock failed: boom"


def test_run_uv_nonzero_exit_falls_back_to_stdout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    _stub_subprocess(
        monkeypatch, _Completed(returncode=1, stdout="only stdout\n", stderr="")
    )
    with pytest.raises(SystemExit) as exc:
        bump.run_uv(["version", "1.0.0", "--frozen"], cwd=tmp_path)
    assert exc.value.code == "uv version 1.0.0 --frozen failed: only stdout"


def test_sync_claude_local_delegates_to_installer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
):
    seen: list[Path] = []

    def fake_main(repo_root: Path) -> int:
        seen.append(repo_root)
        return 7

    monkeypatch.setattr(bump.icl, "main", fake_main)
    assert bump.sync_claude_local(tmp_path) == 7
    assert seen == [tmp_path]
    assert capsys.readouterr().out == "sync: Claude local plugins\n"


@pytest.mark.parametrize(
    "exc",
    [json.JSONDecodeError("bad json", "{", 1), ValueError("manifest is not an object")],
    ids=["json-decode-error", "value-error"],
)
def test_main_maps_corrupt_manifest_to_exit_one(
    exc: Exception, monkeypatch: pytest.MonkeyPatch, capsys
):
    def boom(kind: str, repo_root: Path) -> str:
        raise exc

    monkeypatch.setattr(bump, "run_bump", boom)
    monkeypatch.setattr(
        bump, "sync_claude_local", lambda repo: pytest.fail("must not sync")
    )
    assert bump.main(["rc"]) == 1
    captured = capsys.readouterr()
    assert captured.err == f"bump_plugins_version: {exc}\n"
    assert captured.out == ""


def test_main_corrupt_manifest_end_to_end_exit_one(
    mini_repo, monkeypatch: pytest.MonkeyPatch, capsys
):
    root = mini_repo(plugins={"foo": "1.0.0"})
    manifest = vp.manifest_paths(root)[0]
    manifest.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(bump, "REPO_ROOT", root)
    _stub_subprocess(monkeypatch, AssertionError("no subprocess may run"))
    assert bump.main(["patch"]) == 1
    assert capsys.readouterr().err.startswith("bump_plugins_version: ")
