"""Hermetic subprocess tests for auto_learn.sh and auto_learn_hook.sh."""

from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest
from auto_learn_script.accumulate import accumulate
from auto_learn_script.constants import EXTREME_THRASH, THRASH_MIN

REPO = Path(__file__).resolve().parents[3]
PLUGIN = REPO / "plugins" / "context-eng-hero"
HOOK_SRC = PLUGIN / "hooks" / "auto_learn_hook.sh"
LAUNCHER_SRC = PLUGIN / "scripts" / "auto_learn.sh"

pytestmark = pytest.mark.skipif(
    not (HOOK_SRC.is_file() and LAUNCHER_SRC.is_file()),
    reason="auto-learn shell scripts missing",
)

TIMEOUT = 60


# --- helpers ---------------------------------------------------------------


def _install(src: Path, dest: Path, *, mode: int = 0o755) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    dest.chmod(mode)
    return dest


def _coreutils_bin(tmp: Path) -> Path:
    """PATH dir holding only the coreutils the launcher needs (no pythons, no uv)."""
    bindir = tmp / "bin"
    bindir.mkdir(exist_ok=True)
    for tool in ("dirname", "basename"):
        real = shutil.which(tool)
        assert real, f"{tool} missing on host"
        link = bindir / tool
        if not link.exists():
            link.symlink_to(real)
    return bindir


def _shim(
    path: Path,
    *,
    version: str = "3.14",
    import_rc: int = 0,
    found: str | None = None,
    uv_run: bool = False,
) -> Path:
    """Write a fake interpreter (or `uv`) that logs `-m` / `run` invocations to $LOG."""
    if uv_run:
        body = f"""#!/bin/sh
case "$1" in
  python)
    case "$2" in
      find) {'printf "%s\\n" "' + found + '"; exit 0' if found else "exit 1"} ;;
    esac ;;
  run) printf '%s\\n' "uv $*" >> "$LOG"; exit 0 ;;
esac
exit 99
"""
    else:
        body = f"""#!/bin/sh
case "$1" in
  -c)
    case "$2" in
      *version_info*) printf '%s\\n' "{version}"; exit 0 ;;
      *"import auto_learn_script"*) exit {import_rc} ;;
    esac ;;
  -m) printf '%s\\n' "py $0 $*" >> "$LOG"; exit 0 ;;
esac
exit 99
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    path.chmod(0o755)
    return path


def _run(
    argv: list[str],
    *,
    env: dict[str, str],
    stdin: bytes = b"{}",
    cwd: Path,
) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        argv,
        input=stdin,
        capture_output=True,
        check=False,
        timeout=TIMEOUT,
        env=env,
        cwd=str(cwd),
    )


def _launcher_env(tmp: Path, bindir: Path) -> dict[str, str]:
    return {"PATH": str(bindir), "HOME": str(tmp), "LOG": str(tmp / "calls.log")}


def _log(tmp: Path) -> list[str]:
    log = tmp / "calls.log"
    return log.read_text(encoding="utf-8").splitlines() if log.is_file() else []


@pytest.fixture
def launcher(tmp_path: Path) -> Path:
    """Launcher copy with no pyproject.toml ancestor (no .venv / uv project root)."""
    root = tmp_path.resolve()
    return _install(LAUNCHER_SRC, root / "isolated" / "scripts" / "auto_learn.sh")


# --- auto_learn.sh: interpreter discovery ---------------------------------


def test_launcher_no_interpreter_no_hook_exit_127(
    tmp_path: Path, launcher: Path
) -> None:
    bindir = _coreutils_bin(tmp_path)
    proc = _run(
        [str(launcher), "--score"], env=_launcher_env(tmp_path, bindir), cwd=tmp_path
    )
    assert proc.returncode == 127
    assert b"need CPython 3.14+" in proc.stderr
    assert proc.stdout == b""
    assert _log(tmp_path) == []


def test_launcher_no_interpreter_with_hook_is_silent_exit_0(
    tmp_path: Path, launcher: Path
) -> None:
    bindir = _coreutils_bin(tmp_path)
    proc = _run(
        [str(launcher), "--hook", "--runtime", "claude"],
        env=_launcher_env(tmp_path, bindir),
        cwd=tmp_path,
    )
    assert proc.returncode == 0
    assert proc.stdout == b""
    assert proc.stderr == b""


def test_launcher_rejects_interpreter_older_than_3_14(
    tmp_path: Path, launcher: Path
) -> None:
    bindir = _coreutils_bin(tmp_path)
    _shim(bindir / "python3.14", version="3.13")  # lies about its name
    _shim(bindir / "python3", version="3.9")
    proc = _run(
        [str(launcher), "--score"], env=_launcher_env(tmp_path, bindir), cwd=tmp_path
    )
    assert proc.returncode == 127
    assert b"need CPython 3.14+" in proc.stderr
    assert _log(tmp_path) == []  # never exec'd `-m`


def test_launcher_rejects_interpreter_without_package(
    tmp_path: Path, launcher: Path
) -> None:
    bindir = _coreutils_bin(tmp_path)
    _shim(bindir / "python3.14", version="3.14", import_rc=1)
    proc = _run(
        [str(launcher), "--score"], env=_launcher_env(tmp_path, bindir), cwd=tmp_path
    )
    assert proc.returncode == 127
    assert _log(tmp_path) == []


@pytest.mark.parametrize("version", ["3.14", "3.15", "4.0"])
def test_launcher_execs_module_with_forwarded_args(
    tmp_path: Path, launcher: Path, version: str
) -> None:
    bindir = _coreutils_bin(tmp_path)
    shim = _shim(bindir / "python3", version=version)
    proc = _run(
        [str(launcher), "--hook", "--runtime", "cursor"],
        env=_launcher_env(tmp_path, bindir),
        cwd=tmp_path,
    )
    assert proc.returncode == 0
    assert _log(tmp_path) == [
        f"py {shim.resolve()} -m auto_learn_script --hook --runtime cursor"
    ]


def test_launcher_skips_old_python_and_picks_modern_one(
    tmp_path: Path, launcher: Path
) -> None:
    bindir = _coreutils_bin(tmp_path)
    _shim(bindir / "python3", version="3.12")
    good = _shim(bindir / "python3.14", version="3.14")
    proc = _run(
        [str(launcher), "--score"], env=_launcher_env(tmp_path, bindir), cwd=tmp_path
    )
    assert proc.returncode == 0
    (line,) = _log(tmp_path)
    assert line == f"py {good.resolve()} -m auto_learn_script --score"


def test_launcher_finds_versioned_python_by_path_glob(
    tmp_path: Path, launcher: Path
) -> None:
    # python3.16 is only reachable via the `python3.1[4-9]` PATH glob pass.
    bindir = _coreutils_bin(tmp_path)
    shim = _shim(bindir / "python3.17", version="3.17")
    proc = _run(
        [str(launcher), "--score"], env=_launcher_env(tmp_path, bindir), cwd=tmp_path
    )
    assert proc.returncode == 0
    (line,) = _log(tmp_path)
    assert line.endswith("-m auto_learn_script --score")
    assert str(shim.resolve()) in line


def test_launcher_venv_fallback_from_parent_project(tmp_path: Path) -> None:
    root = tmp_path.resolve() / "proj"
    (root / "pyproject.toml").parent.mkdir(parents=True)
    (root / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
    venv_py = _shim(root / ".venv" / "bin" / "python", version="3.14")
    launcher = _install(
        LAUNCHER_SRC, root / "plugins" / "p" / "scripts" / "auto_learn.sh"
    )
    bindir = _coreutils_bin(tmp_path)  # no python on PATH
    proc = _run(
        [str(launcher), "--score"], env=_launcher_env(tmp_path, bindir), cwd=tmp_path
    )
    assert proc.returncode == 0
    assert _log(tmp_path) == [f"py {venv_py} -m auto_learn_script --score"]


def test_launcher_uv_python_find_candidate(tmp_path: Path, launcher: Path) -> None:
    bindir = _coreutils_bin(tmp_path)
    found = _shim(tmp_path / "uvpy" / "python", version="3.14")
    _shim(bindir / "uv", uv_run=True, found=str(found))
    proc = _run(
        [str(launcher), "--score"], env=_launcher_env(tmp_path, bindir), cwd=tmp_path
    )
    assert proc.returncode == 0
    assert _log(tmp_path) == [f"py {found.resolve()} -m auto_learn_script --score"]


def test_launcher_uv_run_fallback_when_no_interpreter(tmp_path: Path) -> None:
    root = tmp_path.resolve() / "proj"
    root.mkdir()
    (root / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
    launcher = _install(
        LAUNCHER_SRC, root / "plugins" / "p" / "scripts" / "auto_learn.sh"
    )
    bindir = _coreutils_bin(tmp_path)
    _shim(bindir / "uv", uv_run=True, found=None)
    proc = _run(
        [str(launcher), "--hook", "--runtime", "claude"],
        env=_launcher_env(tmp_path, bindir),
        cwd=tmp_path,
    )
    assert proc.returncode == 0
    assert _log(tmp_path) == [
        f"uv run --project {root} python -m auto_learn_script --hook --runtime claude"
    ]


def test_launcher_uv_without_project_root_does_not_run_uv(
    tmp_path: Path, launcher: Path
) -> None:
    bindir = _coreutils_bin(tmp_path)
    _shim(bindir / "uv", uv_run=True, found=None)
    proc = _run(
        [str(launcher), "--score"], env=_launcher_env(tmp_path, bindir), cwd=tmp_path
    )
    assert proc.returncode == 127
    assert _log(tmp_path) == []


def test_launcher_exports_scripts_dir_on_pythonpath(
    tmp_path: Path, launcher: Path
) -> None:
    bindir = _coreutils_bin(tmp_path)
    probe = bindir / "python3"
    probe.write_text(
        """#!/bin/sh
case "$1" in
  -c)
    case "$2" in
      *version_info*) printf '%s\\n' "3.14"; exit 0 ;;
      *) exit 0 ;;
    esac ;;
  -m) printf '%s\\n' "$PYTHONPATH" >> "$LOG"; exit 0 ;;
esac
""",
        encoding="utf-8",
    )
    probe.chmod(0o755)
    env = _launcher_env(tmp_path, bindir)
    env["PYTHONPATH"] = "/pre/existing"
    proc = _run([str(launcher), "--score"], env=env, cwd=tmp_path)
    assert proc.returncode == 0
    assert _log(tmp_path) == [f"{launcher.parent}:/pre/existing"]


# --- auto_learn_hook.sh: adapter ------------------------------------------


@pytest.fixture
def hook_tree(tmp_path: Path) -> dict[str, Path]:
    """Plugin copy whose launcher is a recording stub (args + stdin)."""
    root = tmp_path.resolve() / "plugin"
    hook = _install(HOOK_SRC, root / "hooks" / "auto_learn_hook.sh")
    cli = root / "scripts" / "auto_learn.sh"
    _stub_cli(cli, tag="default", log=tmp_path / "calls.log")
    return {"root": root, "hook": hook, "cli": cli}


def _stub_cli(
    cli: Path, *, tag: str, log: Path, rc: int = 0, mode: int = 0o755
) -> None:
    cli.parent.mkdir(parents=True, exist_ok=True)
    cli.write_text(
        f"""#!/bin/sh
printf '%s\\n' "{tag} $*" >> "{log}"
cat >> "{log}.stdin"
exit {rc}
""",
        encoding="utf-8",
    )
    cli.chmod(mode)


def _hook_env(tmp: Path, **extra: str) -> dict[str, str]:
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(tmp)}
    env.update(extra)
    return env


def test_hook_runtime_separate_arg_form(tmp_path: Path, hook_tree: dict) -> None:
    proc = _run(
        [str(hook_tree["hook"]), "--runtime", "cursor"],
        env=_hook_env(tmp_path),
        stdin=b'{"x": 1}',
        cwd=tmp_path,
    )
    assert proc.returncode == 0
    assert _log(tmp_path) == ["default --hook --runtime cursor"]
    assert (tmp_path / "calls.log.stdin").read_bytes() == b'{"x": 1}'


@pytest.mark.parametrize("runtime", ["cursor", "claude"])
def test_hook_runtime_equals_form(
    tmp_path: Path, hook_tree: dict, runtime: str
) -> None:
    proc = _run(
        [str(hook_tree["hook"]), f"--runtime={runtime}"],
        env=_hook_env(tmp_path),
        cwd=tmp_path,
    )
    assert proc.returncode == 0
    assert _log(tmp_path) == [f"default --hook --runtime {runtime}"]


def test_hook_ignores_unknown_args(tmp_path: Path, hook_tree: dict) -> None:
    proc = _run(
        [str(hook_tree["hook"]), "--bogus", "--runtime", "claude", "extra"],
        env=_hook_env(tmp_path),
        cwd=tmp_path,
    )
    assert proc.returncode == 0
    assert _log(tmp_path) == ["default --hook --runtime claude"]


@pytest.mark.parametrize("args", [[], ["--runtime", "nope"], ["--runtime="]])
def test_hook_invalid_runtime_exits_0_without_calling_launcher(
    tmp_path: Path, hook_tree: dict, args: list[str]
) -> None:
    proc = _run([str(hook_tree["hook"]), *args], env=_hook_env(tmp_path), cwd=tmp_path)
    assert proc.returncode == 0
    assert proc.stdout == b""
    assert _log(tmp_path) == []


@pytest.mark.xfail(
    strict=True,
    reason=(
        "likely defect: trailing `--runtime` with no value hits `shift 2` under "
        "`set -e` and exits non-zero, breaking the documented fail-open contract"
    ),
)
def test_hook_trailing_runtime_flag_without_value_fails_open(
    tmp_path: Path, hook_tree: dict
) -> None:
    proc = _run(
        [str(hook_tree["hook"]), "--runtime"], env=_hook_env(tmp_path), cwd=tmp_path
    )
    assert proc.returncode == 0


def test_hook_claude_plugin_root_override_wins(tmp_path: Path, hook_tree: dict) -> None:
    other = tmp_path.resolve() / "other-root"
    _stub_cli(
        other / "scripts" / "auto_learn.sh", tag="override", log=tmp_path / "calls.log"
    )
    proc = _run(
        [str(hook_tree["hook"]), "--runtime", "claude"],
        env=_hook_env(tmp_path, CLAUDE_PLUGIN_ROOT=str(other)),
        cwd=tmp_path,
    )
    assert proc.returncode == 0
    assert _log(tmp_path) == ["override --hook --runtime claude"]


def test_hook_claude_plugin_root_without_launcher_falls_back(
    tmp_path: Path, hook_tree: dict
) -> None:
    empty = tmp_path / "empty-root"
    empty.mkdir()
    proc = _run(
        [str(hook_tree["hook"]), "--runtime", "claude"],
        env=_hook_env(tmp_path, CLAUDE_PLUGIN_ROOT=str(empty)),
        cwd=tmp_path,
    )
    assert proc.returncode == 0
    assert _log(tmp_path) == ["default --hook --runtime claude"]


def test_hook_repairs_missing_exec_bit_on_launcher(
    tmp_path: Path, hook_tree: dict
) -> None:
    cli = hook_tree["cli"]
    cli.chmod(0o644)
    assert not os.access(cli, os.X_OK)
    proc = _run(
        [str(hook_tree["hook"]), "--runtime", "cursor"],
        env=_hook_env(tmp_path),
        cwd=tmp_path,
    )
    assert proc.returncode == 0
    assert cli.stat().st_mode & stat.S_IXUSR
    assert _log(tmp_path) == ["default --hook --runtime cursor"]


def test_hook_missing_launcher_exits_0_silently(
    tmp_path: Path, hook_tree: dict
) -> None:
    hook_tree["cli"].unlink()
    proc = _run(
        [str(hook_tree["hook"]), "--runtime", "cursor"],
        env=_hook_env(tmp_path),
        cwd=tmp_path,
    )
    assert proc.returncode == 0
    assert proc.stdout == b""
    assert proc.stderr == b""


def test_hook_launcher_failure_is_swallowed(tmp_path: Path, hook_tree: dict) -> None:
    _stub_cli(hook_tree["cli"], tag="boom", log=tmp_path / "calls.log", rc=3)
    proc = _run(
        [str(hook_tree["hook"]), "--runtime", "claude"],
        env=_hook_env(tmp_path),
        cwd=tmp_path,
    )
    assert proc.returncode == 0
    assert _log(tmp_path) == ["boom --hook --runtime claude"]


# --- positive path: real hook + real launcher + real package --------------


@pytest.fixture
def real_env(tmp_path: Path) -> dict[str, str]:
    """Env whose only interpreter is a python3.14 wrapper around sys.executable."""
    bindir = _coreutils_bin(tmp_path)
    wrapper = bindir / "python3.14"
    wrapper.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n', encoding="utf-8")
    wrapper.chmod(0o755)
    return {"PATH": str(bindir), "HOME": str(tmp_path / "home")}


@pytest.fixture
def real_hook(tmp_path: Path) -> Path:
    """Shipped hook + launcher + package copied into tmp (no monorepo .venv/uv)."""
    root = tmp_path.resolve() / "shipped"
    hook = _install(HOOK_SRC, root / "hooks" / "auto_learn_hook.sh")
    _install(LAUNCHER_SRC, root / "scripts" / "auto_learn.sh")
    shutil.copytree(
        PLUGIN / "scripts" / "auto_learn_script",
        root / "scripts" / "auto_learn_script",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    return hook


def _bound_thrash_session(
    ws: Path, session_id: str, *, explores: int = EXTREME_THRASH
) -> Path:
    skill = ws / "plugins" / "demo" / "skills" / "demo-skill" / "SKILL.md"
    skill.parent.mkdir(parents=True, exist_ok=True)
    skill.write_text("# Demo\n", encoding="utf-8")
    roots = [str(ws)]
    accumulate(
        workspace=ws,
        session_id=session_id,
        data={"tool_name": "Read", "tool_input": {"file_path": str(skill)}},
        roots=roots,
    )
    for i in range(explores):
        accumulate(
            workspace=ws,
            session_id=session_id,
            data={"tool_name": "Grep", "tool_input": {"path": f"src/f{i}.py"}},
            roots=roots,
        )
    return skill


def _stop_payload(ws: Path, session_id: str) -> bytes:
    return json.dumps(
        {"hook_event_name": "Stop", "session_id": session_id, "cwd": str(ws)}
    ).encode()


def test_hook_positive_path_cursor_emits_followup_message(
    tmp_path: Path, real_env: dict[str, str], real_hook: Path
) -> None:
    ws = tmp_path.resolve() / "ws"
    skill = _bound_thrash_session(ws, "cur1")
    proc = _run(
        [str(real_hook), "--runtime", "cursor"],
        env=real_env,
        stdin=_stop_payload(ws, "cur1"),
        cwd=tmp_path,
    )
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert set(out) == {"followup_message"}
    msg = out["followup_message"]
    assert f"bound_skill={skill}" in msg
    assert f"absorb_into={skill}" in msg
    assert "tool_thrash" in msg
    assert "--auto-learn" in msg


def test_hook_positive_path_claude_emits_block_decision(
    tmp_path: Path, real_env: dict[str, str], real_hook: Path
) -> None:
    ws = tmp_path.resolve() / "ws"
    skill = _bound_thrash_session(ws, "cla1")
    proc = _run(
        [str(real_hook), "--runtime=claude"],
        env=real_env,
        stdin=_stop_payload(ws, "cla1"),
        cwd=tmp_path,
    )
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert out["decision"] == "block"
    assert out["reason"] == out["hookSpecificOutput"]["additionalContext"]
    assert out["hookSpecificOutput"]["hookEventName"] == "Stop"
    assert f"bound_skill={skill}" in out["reason"]
    assert "tool_thrash" in out["reason"]


def test_hook_positive_path_inject_is_single_shot(
    tmp_path: Path, real_env: dict[str, str], real_hook: Path
) -> None:
    ws = tmp_path.resolve() / "ws"
    _bound_thrash_session(ws, "once")
    argv = [str(real_hook), "--runtime", "cursor"]
    first = _run(argv, env=real_env, stdin=_stop_payload(ws, "once"), cwd=tmp_path)
    second = _run(argv, env=real_env, stdin=_stop_payload(ws, "once"), cwd=tmp_path)
    assert first.stdout.strip() != b""
    assert second.returncode == 0
    assert second.stdout == b""


def test_hook_stop_without_drift_is_silent(
    tmp_path: Path, real_env: dict[str, str], real_hook: Path
) -> None:
    ws = tmp_path.resolve() / "ws"
    skill = ws / "plugins" / "demo" / "skills" / "demo-skill" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("# Demo\n", encoding="utf-8")
    accumulate(
        workspace=ws,
        session_id="calm",
        data={"tool_name": "Read", "tool_input": {"file_path": str(skill)}},
        roots=[str(ws)],
    )
    proc = _run(
        [str(real_hook), "--runtime", "claude"],
        env=real_env,
        stdin=_stop_payload(ws, "calm"),
        cwd=tmp_path,
    )
    assert proc.returncode == 0
    assert proc.stdout == b""


def test_hook_stop_below_inject_bar_is_silent(
    tmp_path: Path, real_env: dict[str, str], real_hook: Path
) -> None:
    """Single non-extreme class (thrash at THRASH_MIN) must not inject."""
    ws = tmp_path.resolve() / "ws"
    _bound_thrash_session(ws, "low", explores=THRASH_MIN)
    proc = _run(
        [str(real_hook), "--runtime", "cursor"],
        env=real_env,
        stdin=_stop_payload(ws, "low"),
        cwd=tmp_path,
    )
    assert proc.returncode == 0
    assert proc.stdout == b""


def test_hook_end_to_end_tool_events_then_stop(
    tmp_path: Path, real_env: dict[str, str], real_hook: Path
) -> None:
    """Drive accumulation through the shell too, not just the Stop leg."""
    ws = tmp_path.resolve() / "ws"
    skill = ws / "plugins" / "demo" / "skills" / "demo-skill" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("# Demo\n", encoding="utf-8")
    argv = [str(real_hook), "--runtime", "claude"]

    def post(tool: str, tool_input: dict) -> None:
        payload = json.dumps(
            {
                "hook_event_name": "PostToolUse",
                "session_id": "e2e",
                "cwd": str(ws),
                "tool_name": tool,
                "tool_input": tool_input,
            }
        ).encode()
        proc = _run(argv, env=real_env, stdin=payload, cwd=tmp_path)
        assert proc.returncode == 0
        assert proc.stdout == b""

    post("Read", {"file_path": str(skill)})
    for i in range(EXTREME_THRASH):
        post("Grep", {"path": f"src/f{i}.py"})

    proc = _run(argv, env=real_env, stdin=_stop_payload(ws, "e2e"), cwd=tmp_path)
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert out["decision"] == "block"
    assert f"bound_skill={skill}" in out["reason"]
