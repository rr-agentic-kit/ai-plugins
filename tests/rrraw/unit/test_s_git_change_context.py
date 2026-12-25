"""Unit tests for s-git change_context (targets, engine gate, views)."""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "plugins" / "rrraw" / "skills" / "s-git" / "scripts"
FIXTURES = ROOT / "tests" / "rrraw" / "fixtures" / "change_context"
sys.path.insert(0, str(SCRIPTS))

import change_context  # noqa: E402
import change_context_core  # noqa: E402
import change_context_views  # noqa: E402

REPO = "/repo"
BIN = "/bin/crg"


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def done(stdout: str = "", rc: int = 0, stderr: str = "") -> Any:
    return subprocess.CompletedProcess([], rc, stdout, stderr)


BASE_OK = json.dumps(
    {
        "command": "resolve-base",
        "ok": True,
        "result": {
            "base_branch": "main",
            "base_ref": "origin/main",
            "merge_base": "abc123",
            "source": "detected",
        },
        "error": None,
    }
)


class FakeRunner:
    """Route commands by substring of the joined argv; first match wins."""

    def __init__(self, routes: list[tuple[str, Any]], repo: str = REPO) -> None:
        self.routes = [("git rev-parse --show-toplevel", done(repo + "\n")), *routes]
        self.calls: list[list[str]] = []

    def __call__(self, cmd: Sequence[str], cwd: Path) -> Any:
        self.calls.append(list(cmd))
        joined = " ".join(cmd)
        for needle, response in self.routes:
            if needle in joined:
                return response(cmd) if callable(response) else response
        raise AssertionError(f"unexpected command: {joined}")

    def ran(self, needle: str) -> bool:
        return any(needle in " ".join(c) for c in self.calls)


def engine_routes() -> list[tuple[str, Any]]:
    """Healthy engine: version + update."""
    return [
        (f"{BIN} --version", done("code-review-graph 2.4.0\n")),
        (f"{BIN} update", done()),
    ]


@pytest.fixture
def engine_bin(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    binary = tmp_path / "crg"
    binary.write_text("", encoding="utf-8")
    monkeypatch.setenv(change_context.CRG_BIN_ENV, str(binary))
    monkeypatch.setattr(change_context, "find_binary", lambda: BIN)


def run_view(
    runner: FakeRunner, argv: list[str], capsys: pytest.CaptureFixture[str]
) -> tuple[int, dict[str, Any]]:
    rc = change_context.main(argv, runner=runner)
    return rc, json.loads(capsys.readouterr().out)


# --- targets ----------------------------------------------------------------


def test_files_mr_uses_rr_ci_base_and_skips_engine(
    capsys: pytest.CaptureFixture[str],
) -> None:
    runner = FakeRunner(
        [
            ("rr-ci resolve-base", done(BASE_OK)),
            (
                "git diff --name-status -M abc123..HEAD",
                done("M\ta.py\nD\told.py\nR100\tx.py\ty.py\nbogus\n"),
            ),
        ]
    )
    rc, out = run_view(runner, ["files"], capsys)
    assert rc == 0
    assert out["ok"]
    assert out["command"] == "change-context files"
    assert out["result"]["files"] == ["a.py", "y.py"]
    target = out["result"]["target"]
    assert target == {
        "kind": "mr",
        "base_ref": "origin/main",
        "merge_base": "abc123",
        "source": "detected",
        "file_count": 2,
        "deleted": ["old.py", "x.py"],
    }
    assert not runner.ran("code-review-graph")
    assert not runner.ran(BIN)


def test_files_mr_passes_base_and_narrows_paths(
    capsys: pytest.CaptureFixture[str],
) -> None:
    runner = FakeRunner(
        [
            ("rr-ci resolve-base --base dev", done(BASE_OK)),
            ("git diff", done("M\tsrc/a.py\nM\tsrc2/b.py\nM\tdocs/c.md\n")),
        ]
    )
    rc, out = run_view(
        runner, ["files", "--base", "dev", "--paths", "src/", "docs"], capsys
    )
    assert rc == 0
    assert out["result"]["files"] == ["src/a.py", "docs/c.md"]


@pytest.mark.parametrize(
    ("stdout", "message"),
    [
        ("not json", "gave no JSON"),
        (
            json.dumps({"ok": False, "error": {"message": "no base found"}}),
            "no base found",
        ),
        (json.dumps({"ok": True, "result": {}}), "base resolution failed"),
    ],
)
def test_files_mr_base_failure(
    stdout: str, message: str, capsys: pytest.CaptureFixture[str]
) -> None:
    runner = FakeRunner([("rr-ci resolve-base", done(stdout, rc=1))])
    rc, out = run_view(runner, ["files"], capsys)
    assert rc == 1
    assert out["error"]["code"] == "bad_target"
    assert message in out["error"]["message"]


def test_staged_and_worktree_targets(capsys: pytest.CaptureFixture[str]) -> None:
    runner = FakeRunner(
        [
            ("git diff --cached", done("A\tnew.py\n")),
            ("git diff --name-status -M HEAD", done("M\ta.py\n")),
            ("git ls-files --others", done("a.py\nuntracked.py\n\n")),
        ]
    )
    _, staged = run_view(runner, ["files", "--target", "staged"], capsys)
    assert staged["result"]["files"] == ["new.py"]
    _, work = run_view(runner, ["files", "--target", "worktree"], capsys)
    assert work["result"]["files"] == ["a.py", "untracked.py"]


def test_git_failure_is_bad_target(capsys: pytest.CaptureFixture[str]) -> None:
    runner = FakeRunner([("git diff --cached", done(rc=128, stderr="fatal: boom"))])
    rc, out = run_view(runner, ["files", "--target", "staged"], capsys)
    assert rc == 1
    assert out["error"]["code"] == "bad_target"
    assert "fatal: boom" in out["error"]["message"]


def test_range_three_dot_and_end_not_head(capsys: pytest.CaptureFixture[str]) -> None:
    runner = FakeRunner(
        [
            ("git merge-base main feat", done("mb1\n")),
            ("git diff --name-status -M mb1..feat", done("M\ta.py\n")),
            ("git rev-parse HEAD", done("head1\n")),
            ("git rev-parse feat", done("other\n")),
        ]
    )
    rc, out = run_view(
        runner, ["files", "--target", "range", "--range", "main...feat"], capsys
    )
    assert rc == 0
    assert out["result"]["target"]["merge_base"] == "mb1"
    assert out["result"]["notes"] == [
        "range_end_not_head: graph reflects HEAD, not range end"
    ]


def test_range_two_dot_defaults_end_to_head(capsys: pytest.CaptureFixture[str]) -> None:
    runner = FakeRunner(
        [
            ("git diff --name-status -M base..HEAD", done("M\ta.py\n")),
            ("git rev-parse HEAD", done("h\n")),
        ]
    )
    rc, out = run_view(
        runner, ["files", "--target", "range", "--range", "base.."], capsys
    )
    assert rc == 0
    assert out["result"]["notes"] == []


@pytest.mark.parametrize("argv", [["--target", "range"], ["--range", "nodots"]])
def test_range_requires_spec(
    argv: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    rc, out = run_view(FakeRunner([]), ["files", "--target", "range", *argv], capsys)
    assert rc == 1
    assert out["error"]["code"] == "bad_target"


def test_paths_target(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "src").mkdir()
    runner = FakeRunner(
        [("git ls-files -- src", done("src/a.py\nsrc/b.py\n"))], repo=str(tmp_path)
    )
    rc, out = run_view(runner, ["files", "--target", "paths", "--paths", "src"], capsys)
    assert rc == 0
    assert out["result"]["files"] == ["src/a.py", "src/b.py"]

    rc, out = run_view(runner, ["files", "--target", "paths"], capsys)
    assert out["error"]["code"] == "bad_target"
    rc, out = run_view(
        runner, ["files", "--target", "paths", "--paths", "missing"], capsys
    )
    assert "paths not found" in out["error"]["message"]


def test_all_target_and_not_a_repo(capsys: pytest.CaptureFixture[str]) -> None:
    runner = FakeRunner([])
    _, out = run_view(runner, ["files", "--target", "all"], capsys)
    assert out["result"]["files"] == []
    bad = FakeRunner([])
    bad.routes[0] = ("git rev-parse --show-toplevel", done(rc=128))
    rc, out = run_view(bad, ["files"], capsys)
    assert rc == 1
    assert "not a git work tree" in out["error"]["message"]


# --- engine gate ------------------------------------------------------------


def test_crg_missing_reports_install_command(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(change_context, "find_binary", lambda: None)
    monkeypatch.setattr(
        change_context.shutil, "which", lambda name: "/u/uv" if name == "uv" else None
    )
    runner = FakeRunner([])
    rc, out = run_view(runner, ["ensure"], capsys)
    assert rc == 1
    assert out["error"]["code"] == "crg_missing"
    assert out["error"]["install_command"] == (
        "uv tool install 'code-review-graph>=2.4,<3'"
    )
    assert not runner.ran("tool install")


def test_install_runs_only_with_flag(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    found: list[str | None] = [None, BIN]
    monkeypatch.setattr(change_context, "find_binary", lambda: found.pop(0))
    monkeypatch.setattr(
        change_context.shutil, "which", lambda n: "/u/pipx" if n == "pipx" else None
    )
    status = done(fixture("status.json"))
    runner = FakeRunner(
        [("pipx install", done()), *engine_routes(), (f"{BIN} status", status)]
    )
    rc, out = run_view(runner, ["ensure", "--install"], capsys)
    assert rc == 0
    assert out["result"]["installed_now"] is True
    assert out["result"]["version"] == "2.4.0"
    assert out["result"]["graph"]["fresh"] is True
    assert runner.ran("pipx install code-review-graph>=2.4,<3")


@pytest.mark.parametrize(
    ("which", "routes", "found", "message"),
    [
        (None, [], [None], "neither uv nor pipx"),
        ("/u/uv", [("uv tool install", done(rc=1, stderr="no net"))], [None], "no net"),
        ("/u/uv", [("uv tool install", done())], [None, None], "not on PATH"),
    ],
)
def test_install_failures(
    which: str | None,
    routes: list[tuple[str, Any]],
    found: list[str | None],
    message: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(change_context, "find_binary", lambda: found.pop(0))
    monkeypatch.setattr(
        change_context.shutil, "which", lambda n: which if n == "uv" else None
    )
    rc, out = run_view(FakeRunner(routes), ["ensure", "--install"], capsys)
    assert rc == 1
    assert out["error"]["code"] == "install_failed"
    assert message in out["error"]["message"]


@pytest.mark.parametrize("version", ["code-review-graph 2.3.9", "3.0.0", "garbage"])
def test_unsupported_version(
    version: str, engine_bin: None, capsys: pytest.CaptureFixture[str]
) -> None:
    runner = FakeRunner([(f"{BIN} --version", done(version))])
    rc, out = run_view(runner, ["ensure"], capsys)
    assert rc == 1
    assert out["error"]["code"] == "unsupported_version"
    assert "--force" in out["error"]["install_command"]


@pytest.mark.parametrize(
    ("rc_update", "code"), [(75, "graph_busy"), (1, "graph_build_failed")]
)
def test_update_failures(
    rc_update: int, code: str, engine_bin: None, capsys: pytest.CaptureFixture[str]
) -> None:
    runner = FakeRunner(
        [
            (f"{BIN} --version", done("code-review-graph 2.4.1")),
            (f"{BIN} update", done(rc=rc_update, stderr="x")),
        ]
    )
    rc, out = run_view(runner, ["overview"], capsys)
    assert rc == 1
    assert out["error"]["code"] == code


@pytest.mark.parametrize(
    "response", [done(rc=1, stderr="boom"), done("plain text, no json")]
)
def test_graph_query_failed(
    response: Any, engine_bin: None, capsys: pytest.CaptureFixture[str]
) -> None:
    runner = FakeRunner([*engine_routes(), (f"{BIN} status", response)])
    rc, out = run_view(runner, ["ensure"], capsys)
    assert rc == 1
    assert out["error"]["code"] == "graph_query_failed"


def test_find_binary_order(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    missing = tmp_path / "nope"
    monkeypatch.setenv(change_context.CRG_BIN_ENV, str(missing))
    assert change_context.find_binary() is None
    present = tmp_path / "crg"
    present.write_text("", encoding="utf-8")
    monkeypatch.setenv(change_context.CRG_BIN_ENV, str(present))
    assert change_context.find_binary() == str(present)

    monkeypatch.delenv(change_context.CRG_BIN_ENV)
    monkeypatch.setattr(change_context.shutil, "which", lambda n: "/x/crg")
    assert change_context.find_binary() == "/x/crg"

    monkeypatch.setattr(change_context.shutil, "which", lambda n: None)
    monkeypatch.setattr(change_context.Path, "home", lambda: tmp_path)
    assert change_context.find_binary() is None
    local = tmp_path / ".local" / "bin"
    local.mkdir(parents=True)
    (local / "code-review-graph").write_text("", encoding="utf-8")
    assert change_context.find_binary() == str(local / "code-review-graph")


# --- views --------------------------------------------------------------------


def mr_routes(diff: str) -> list[tuple[str, Any]]:
    return [("rr-ci resolve-base", done(BASE_OK)), ("git diff", done(diff))]


CHANGED = (
    "M\tplugins/rrraw/skills/s-refactor/scripts/tool_seed.py\n"
    "M\tplugins/rrraw/skills/s-review/scripts/chunk_scope.py\n"
)


def test_review_view(engine_bin: None, capsys: pytest.CaptureFixture[str]) -> None:
    impact = json.loads(fixture("impact.json"))
    impact["impacted_files"].append("/repo/src/caller.py")
    runner = FakeRunner(
        [
            *mr_routes(CHANGED),
            *engine_routes(),
            (
                f"{BIN} detect-changes --base abc123",
                done(fixture("detect_changes.json")),
            ),
            (f"{BIN} impact", done(json.dumps(impact))),
        ]
    )
    rc, out = run_view(runner, ["review"], capsys)
    assert rc == 0
    result = out["result"]
    assert result["risk"] == 0.65
    assert result["impacted_files"] == ["src/caller.py"]
    assert result["impacted_tests"] == [
        "tests/rrraw/unit/test_s_refactor_helpers.py",
        "tests/rrraw/unit/test_s_review_chunk_scope.py",
    ]
    first = result["changed_symbols"][0]
    assert first["file"] == "plugins/rrraw/skills/s-refactor/scripts/tool_seed.py"
    assert first["qualified_name"].startswith("plugins/rrraw/")
    assert [g["name"] for g in result["test_gaps"]] == ["_rule_tail2", "_count_under"]
    assert result["truncated"] is False
    assert runner.ran("impact --detail-level compact --max-files 25 --base abc123")
    assert not any(c[:2] == [BIN, "install"] for c in runner.calls)


def test_review_paths_target_uses_files_and_budget(
    tmp_path: Path, engine_bin: None, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "a.py").write_text("", encoding="utf-8")
    impact = {"impacted_files": [], "truncated": True, "risk": "unknown"}
    runner = FakeRunner(
        [
            ("git ls-files -- a.py", done("a.py\n")),
            *engine_routes(),
            (f"{BIN} impact", done(json.dumps(impact))),
        ],
        repo=str(tmp_path),
    )
    argv = ["review", "--target", "paths", "--paths", "a.py", "--budget", "standard"]
    rc, out = run_view(runner, argv, capsys)
    assert rc == 0
    assert out["result"]["risk"] == "unknown"
    assert out["result"]["truncated"] is True
    assert runner.ran("--max-files 100 --files a.py")
    assert not runner.ran("detect-changes")


def test_review_empty_target(
    engine_bin: None, capsys: pytest.CaptureFixture[str]
) -> None:
    runner = FakeRunner([*mr_routes(""), *engine_routes()])
    rc, out = run_view(runner, ["review"], capsys)
    assert rc == 1
    assert out["error"]["code"] == "empty_target"


def test_callers_by_symbol(
    engine_bin: None, capsys: pytest.CaptureFixture[str]
) -> None:
    runner = FakeRunner(
        [
            *engine_routes(),
            ("query callers_of _count_under", done(fixture("callers.json"))),
            ("query callers_of _rel", done(fixture("callers_ambiguous.json"))),
            ("query callers_of nope", done(fixture("callers_not_found.json"))),
        ]
    )
    argv = ["callers", "--symbol", "_count_under", "_rel", "nope"]
    rc, out = run_view(runner, argv, capsys)
    assert rc == 0
    ok, ambiguous, missing = out["result"]["symbols"]
    assert [c["line"] for c in ok["callers"]] == [123, 202, 150]
    assert ok["callers"][0]["file"] == (
        "plugins/rrraw/skills/s-review/scripts/chunk_scope.py"
    )
    assert ambiguous["status"] == "ambiguous"
    assert "scripts/bump_plugins_version.py::_rel" in ambiguous["candidates"]
    assert missing["status"] == "not_found"
    assert "No node found" in missing["message"]
    assert out["result"]["caller_files"] == [
        "plugins/rrraw/skills/s-review/scripts/chunk_scope.py"
    ]
    assert "outside_files" not in out["result"]


def test_callers_symbol_forms(tmp_path: Path) -> None:
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "m.py").write_text("", encoding="utf-8")
    assert change_context_views._engine_symbol(tmp_path, "pkg/m.py::fn") == (
        "callers_of",
        f"{tmp_path / 'pkg/m.py'}::fn",
    )
    assert change_context_views._engine_symbol(tmp_path, "pkg/m.py") == (
        "importers_of",
        "pkg/m.py",
    )
    assert change_context_views._engine_symbol(tmp_path, "fn") == ("callers_of", "fn")
    assert change_context_views._engine_symbol(tmp_path, "/abs/x.py::fn") == (
        "callers_of",
        "/abs/x.py::fn",
    )


def test_callers_from_target(
    engine_bin: None, capsys: pytest.CaptureFixture[str]
) -> None:
    callers = json.loads(fixture("callers.json"))
    callers["results"][0]["file_path"] = "/repo/other/caller.py"
    callers["results"][0]["is_test"] = True
    runner = FakeRunner(
        [
            *mr_routes(CHANGED),
            *engine_routes(),
            ("detect-changes", done(fixture("detect_changes.json"))),
            ("query callers_of", done(json.dumps(callers))),
        ]
    )
    rc, out = run_view(runner, ["callers"], capsys)
    assert rc == 0
    assert len(out["result"]["symbols"]) == 2
    assert out["result"]["outside_files"] == ["other/caller.py"]
    assert out["result"]["symbols"][0]["callers"][0]["is_test"] is True
    assert out["result"]["target"]["kind"] == "mr"


def test_callers_needs_diff_target(
    tmp_path: Path, engine_bin: None, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "a.py").write_text("", encoding="utf-8")
    runner = FakeRunner(
        [("git ls-files", done("a.py\n")), *engine_routes()], repo=str(tmp_path)
    )
    rc, out = run_view(
        runner, ["callers", "--target", "paths", "--paths", "a.py"], capsys
    )
    assert rc == 1
    assert "needs --symbol" in out["error"]["message"]


def test_tests_view(engine_bin: None, capsys: pytest.CaptureFixture[str]) -> None:
    diff = CHANGED + "M\ttests/test_x.py\n"
    runner = FakeRunner(
        [
            *mr_routes(diff),
            *engine_routes(),
            ("impact", done(fixture("impact.json"))),
            ("detect-changes", done(fixture("detect_changes.json"))),
        ]
    )
    rc, out = run_view(runner, ["tests"], capsys)
    assert rc == 0
    result = out["result"]
    assert result["impacted_tests"] == [
        "tests/rrraw/unit/test_s_refactor_helpers.py",
        "tests/rrraw/unit/test_s_review_chunk_scope.py",
        "tests/test_x.py",
    ]
    assert result["selection_complete"] is True
    assert len(result["untested_changed"]) == 2
    assert runner.ran("--max-files 500")


def test_tests_incomplete_selection(
    tmp_path: Path, engine_bin: None, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "a.py").write_text("", encoding="utf-8")
    impact = {"impacted_files": [], "unmatched_files": [f"{tmp_path}/a.py"]}
    runner = FakeRunner(
        [
            ("git ls-files", done("a.py\n")),
            *engine_routes(),
            ("impact", done(json.dumps(impact))),
        ],
        repo=str(tmp_path),
    )
    argv = ["tests", "--target", "paths", "--paths", "a.py"]
    rc, out = run_view(runner, argv, capsys)
    assert rc == 0
    assert out["result"]["selection_complete"] is False
    assert out["result"]["unmatched_files"] == ["a.py"]


def test_dead_code_filters_to_scope(
    engine_bin: None, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = json.loads(fixture("dead_code.json"))
    rows.append({**rows[0], "relative_path": "elsewhere.py", "name": "other"})
    runner = FakeRunner(
        [
            *mr_routes(CHANGED),
            *engine_routes(),
            ("dead-code --json --limit 0 --kind Function", done(json.dumps(rows))),
        ]
    )
    rc, out = run_view(runner, ["dead-code", "--kind", "Function"], capsys)
    assert rc == 0
    assert [f["name"] for f in out["result"]["findings"]] == ["_rule_tail2"]
    assert out["result"]["findings"][0]["line_start"] == 80

    all_runner = FakeRunner([*engine_routes(), ("dead-code", done(json.dumps(rows)))])
    _, everything = run_view(all_runner, ["dead-code", "--target", "all"], capsys)
    assert everything["result"]["total"] == 2


def test_hotspots_per_dir_and_kinds(
    engine_bin: None, capsys: pytest.CaptureFixture[str]
) -> None:
    data = json.loads(fixture("large_functions.json"))
    data["results"].append({**data["results"][0], "kind": "File"})
    diff = "M\tplugins/rrraw/skills/s-ci/scripts/pull_dependabot.py\n"
    runner = FakeRunner(
        [
            *mr_routes(diff),
            *engine_routes(),
            ("large-functions", done(json.dumps(data))),
        ]
    )
    rc, out = run_view(runner, ["hotspots", "--min-lines", "40"], capsys)
    assert rc == 0
    findings = out["result"]["findings"]
    assert [f["name"] for f in findings] == ["main", "action"]
    assert findings[0]["line_count"] == 217
    assert all(f["kind"] == "Function" for f in findings)
    assert out["result"]["truncated"] is True
    assert runner.ran(
        "large-functions --min-lines 40 --limit 1000 --path "
        "plugins/rrraw/skills/s-ci/scripts"
    )


@pytest.mark.parametrize(
    ("target", "files", "paths", "expected"),
    [
        ("all", [], [], [None]),
        ("all", [], ["src/"], ["src"]),
        ("paths", ["src/a.py"], ["src/"], ["src"]),
        ("mr", ["a.py"], [], [None]),
        ("mr", [f"d{i}/a.py" for i in range(25)], [], [None]),
        ("mr", ["x/a.py", "x/b.py", "y/c.py"], [], ["x", "y"]),
    ],
)
def test_hotspot_filters(
    target: str, files: list[str], paths: list[str], expected: list[str | None]
) -> None:
    t = change_context.Target(target, files)
    assert change_context_views._hotspot_filters(t, paths) == expected


def test_rename_preview(engine_bin: None, capsys: pytest.CaptureFixture[str]) -> None:
    runner = FakeRunner(
        [
            *engine_routes(),
            ("query callers_of _count_under", done(fixture("callers.json"))),
            ("refactor rename --old-name _count_under", done(fixture("rename.json"))),
        ]
    )
    argv = ["rename-preview", "--symbol", "_count_under", "--new-name", "_count_files"]
    rc, out = run_view(runner, argv, capsys)
    assert rc == 0
    result = out["result"]
    assert result["edit_count"] == 4
    assert result["edits"][0] == {
        "file": "plugins/rrraw/skills/s-review/scripts/chunk_scope.py",
        "line": 63,
        "column": 5,
        "site": "definition",
        "confidence": "high",
    }
    assert "refactor_id" not in result


def test_rename_preview_errors(
    engine_bin: None, capsys: pytest.CaptureFixture[str]
) -> None:
    runner = FakeRunner(
        [
            *engine_routes(),
            ("query callers_of _rel", done(fixture("callers_ambiguous.json"))),
            ("query callers_of nope", done(fixture("callers_not_found.json"))),
        ]
    )
    rc, out = run_view(
        runner, ["rename-preview", "--symbol", "_rel", "--new-name", "x"], capsys
    )
    assert rc == 1
    assert out["error"]["code"] == "ambiguous_symbol"
    assert len(out["error"]["candidates"]) == 3
    _, out = run_view(
        runner, ["rename-preview", "--symbol", "nope", "--new-name", "x"], capsys
    )
    assert out["error"]["code"] == "symbol_not_found"
    _, out = run_view(runner, ["rename-preview", "--symbol", "a", "b"], capsys)
    assert out["error"]["code"] == "bad_target"


def test_overview_and_out_file(
    tmp_path: Path, engine_bin: None, capsys: pytest.CaptureFixture[str]
) -> None:
    runner = FakeRunner(
        [
            *engine_routes(),
            ("architecture --detail-level minimal", done(fixture("architecture.json"))),
            ("status --json", done(fixture("status.json"))),
        ]
    )
    out_path = tmp_path / "run" / "overview.json"
    rc, out = run_view(runner, ["overview", "--out", str(out_path)], capsys)
    assert rc == 0
    assert out["result"]["out"] == str(out_path)
    assert out["result"]["counts"]["modules"] == 10
    saved = json.loads(out_path.read_text(encoding="utf-8"))
    assert saved["coupling"][0] == {
        "from": "scripts-check",
        "to": "unit-missing",
        "edges": 836,
    }
    assert saved["files"] == 393
    assert len(saved["warnings"]) == 2


def test_usage_error_exits_2(capsys: pytest.CaptureFixture[str]) -> None:
    runner = FakeRunner([])
    with pytest.raises(SystemExit) as exc:
        change_context.main(["nope"], runner=runner)
    assert exc.value.code == 2


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("tests/unit/test_a.py", True),
        ("pkg/test_a.py", True),
        ("pkg/a_test.go", True),
        ("web/a.spec.tsx", True),
        ("src/FooTest.java", True),
        ("spec/models/user_spec.rb", True),
        ("src/a.py", False),
        ("src/testing_utils.py", False),
        ("src/contest.ts", False),
    ],
)
def test_is_test_path(path: str, expected: bool) -> None:
    assert change_context_core.is_test_path(path) is expected


def test_normalizer_edges(tmp_path: Path) -> None:
    norm = change_context.Normalizer(tmp_path)
    assert norm.path(str(tmp_path)) == "."
    assert norm.path("/elsewhere/a.py") == "/elsewhere/a.py"
    assert norm.path(None) is None
    assert norm.qualified(None) is None
    assert norm.qualified(f"{tmp_path}/a.py::f") == "a.py::f"
    assert change_context_views._symbols(norm, ["plain"], 5) == ["plain"]


def test_run_cmd_executes() -> None:
    res = change_context.run_cmd([sys.executable, "-c", "print('hi')"], ROOT)
    assert res.returncode == 0
    assert res.stdout.strip() == "hi"
