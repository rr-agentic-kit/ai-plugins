"""Tests for open_doc.py — opener choice, fallback and CLI guards."""

from __future__ import annotations

import subprocess
from pathlib import Path

import open_doc as o
import pytest

_EDITOR = {"VSCODE_PID": "1", "__CFBundleIdentifier": "com.example.editor"}


@pytest.mark.parametrize(
    ("platform", "env", "expected"),
    [
        (
            "darwin",
            _EDITOR,
            [
                ["open", "-b", "com.example.editor"],
                ["code", "--reuse-window"],
                ["open"],
            ],
        ),
        ("darwin", {"__CFBundleIdentifier": "com.apple.Terminal"}, [["open"]]),
        ("linux", {"DISPLAY": ":0"}, [["xdg-open"]]),
        ("linux", {"WAYLAND_DISPLAY": "wayland-0"}, [["xdg-open"]]),
        ("linux", {}, []),
        ("darwin", {"SSH_CONNECTION": "x"}, []),
        ("darwin", {"CI": "true"}, []),
        (
            "linux",
            {"VSCODE_IPC_HOOK_CLI": "x", "SSH_CONNECTION": "x"},
            [["code", "--reuse-window"]],
        ),
    ],
)
def test_open_commands(
    platform: str, env: dict[str, str], expected: list[list[str]]
) -> None:
    assert o.open_commands(platform, env) == expected


def _script(directory: Path, name: str, body: str) -> None:
    path = directory / name
    path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    path.chmod(0o755)


def test_open_document_falls_through_to_the_next_command(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    log = tmp_path / "log"
    _script(tmp_path, "fails", "exit 1")
    _script(tmp_path, "works", f'printf "%s|" "$@" > "{log}"')
    monkeypatch.setenv("PATH", str(tmp_path), prepend=":")
    doc = tmp_path / "a plan.md"
    assert o.open_document(doc, [["absent-cmd"], ["fails"], ["works", "-r"]])
    assert log.read_text(encoding="utf-8") == f"-r|{doc}|"
    assert not o.open_document(doc, [["absent-cmd"], ["fails"]])


def test_open_document_survives_a_hanging_opener(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def hang(*_args: object, **_kwargs: object) -> None:
        raise subprocess.TimeoutExpired("sh", 1)

    monkeypatch.setattr(o.subprocess, "run", hang)
    assert not o.open_document(tmp_path / "plan.md", [["sh"]])


@pytest.mark.parametrize(
    ("commands", "status"), [([["true"]], "opened"), ([], "not-opened")]
)
def test_main_prints_status_and_absolute_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    commands: list[list[str]],
    status: str,
) -> None:
    doc = tmp_path / "plan.md"
    doc.write_text("# Plan\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(o, "open_commands", lambda *_: commands)
    monkeypatch.setattr("sys.argv", ["open_doc.py", "plan.md"])
    assert o.main() == 0
    assert capsys.readouterr().out == f"{status} {doc.resolve()}\n"


@pytest.mark.parametrize("path", ["absent.md", "../outside.md", "."])
def test_main_rejects_missing_or_outside_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    path: str,
) -> None:
    (tmp_path / "outside.md").write_text("x", encoding="utf-8")
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    monkeypatch.setattr("sys.argv", ["open_doc.py", path])
    assert o.main() == 2
    assert "open_doc error" in capsys.readouterr().err


def _run_main_without_opener(name: str, monkeypatch: pytest.MonkeyPatch) -> int:
    monkeypatch.setattr(o, "open_commands", lambda *_: [])
    monkeypatch.setattr("sys.argv", ["open_doc.py", name])
    return o.main()


@pytest.mark.parametrize(
    "name", ["a.md", "a.markdown", "a.txt", "a.html", "a.htm", "README.MD"]
)
def test_main_accepts_documents(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    (tmp_path / name).write_text("x", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert _run_main_without_opener(name, monkeypatch) == 0


@pytest.mark.parametrize(
    "name", ["run.command", "app.desktop", "run.sh", "plan.md.command", "plan", ".md"]
)
def test_main_rejects_files_that_are_not_documents(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    name: str,
) -> None:
    (tmp_path / name).write_text("x", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert _run_main_without_opener(name, monkeypatch) == 2
    assert "is not a document" in capsys.readouterr().err


def test_main_checks_the_type_of_the_symlink_target(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    (tmp_path / "run.command").write_text("x", encoding="utf-8")
    (tmp_path / "plan.md").symlink_to("run.command")
    monkeypatch.chdir(tmp_path)
    assert _run_main_without_opener("plan.md", monkeypatch) == 2
    assert "is not a document" in capsys.readouterr().err
