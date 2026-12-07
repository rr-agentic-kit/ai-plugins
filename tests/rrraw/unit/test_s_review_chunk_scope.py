"""Unit tests for s-review chunk_scope helper."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

SCRIPTS = (
    Path(__file__).resolve().parents[3]
    / "plugins"
    / "rrraw"
    / "skills"
    / "s-review"
    / "scripts"
)
sys.path.insert(0, str(SCRIPTS))

import chunk_scope  # noqa: E402


def _touch(path: Path, n: int = 1) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    for i in range(n):
        (path.parent / f"f{i}.py").write_text("x = 1\n", encoding="utf-8")


def test_small_tree_single_chunk(tmp_path: Path) -> None:
    src = tmp_path / "src"
    _touch(src / "a.py", n=3)
    payload = chunk_scope.chunk_repo(tmp_path)
    assert len(payload["chunks"]) == 1
    assert payload["chunks"][0]["path_prefixes"]


def test_oversized_splits_children(tmp_path: Path) -> None:
    src = tmp_path / "src"
    # Force over SINGLE_ROOT threshold with multiple child dirs
    for name in ("alpha", "beta", "gamma"):
        d = src / name
        d.mkdir(parents=True)
        for i in range(30):
            (d / f"m{i}.py").write_text("x=1\n", encoding="utf-8")
    payload = chunk_scope.chunk_repo(tmp_path)
    assert len(payload["chunks"]) >= 2
    ids = [c["chunk_id"] for c in payload["chunks"]]
    assert ids == sorted(ids)


def test_cli_stdout_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    src = tmp_path / "src"
    _touch(src / "a.py", n=2)
    rc = chunk_scope.main(["--root", str(tmp_path)])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert "chunks" in out
