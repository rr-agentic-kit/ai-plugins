"""code-review-graph CLI adapter and install helpers for change_context."""

from __future__ import annotations

import re
import shlex
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

from change_context_core import (
    CRG_NAME,
    CRG_SPEC,
    EXIT_LOCKED,
    SCAN_LIMIT,
    ChangeContextError,
    Runner,
    _parse_json,
    _tail,
)

_VERSION = re.compile(r"(\d+)\.(\d+)(?:\.(\d+))?")


def _parse_version(text: str) -> tuple[int, int] | None:
    match = _VERSION.search(text)
    return (int(match.group(1)), int(match.group(2))) if match else None


def install_command() -> list[str] | None:
    if shutil.which("uv"):
        return ["uv", "tool", "install", CRG_SPEC]
    if shutil.which("pipx"):
        return ["pipx", "install", CRG_SPEC]
    return None


class CrgCli:
    """Adapter over the code-review-graph CLI. Swap this class to change engines."""

    def __init__(self, runner: Runner, repo: Path, binary: str) -> None:
        self.runner = runner
        self.repo = repo
        self.binary = binary

    def _run(self, *args: str) -> subprocess.CompletedProcess[str]:
        return self.runner([self.binary, *args, "--repo", str(self.repo)], self.repo)

    def version(self) -> str:
        res = self.runner([self.binary, "--version"], self.repo)
        return res.stdout.strip()

    def refresh(self) -> None:
        res = self._run("update", "-q", "--wait")
        if res.returncode == EXIT_LOCKED:
            raise ChangeContextError("graph_busy", "another graph write holds the lock")
        if res.returncode != 0:
            raise ChangeContextError(
                "graph_build_failed", f"graph update failed: {_tail(res.stderr)}"
            )

    def _json(self, *args: str) -> Any:
        res = self._run(*args)
        if res.returncode != 0:
            raise ChangeContextError(
                "graph_query_failed", f"{args[0]} failed: {_tail(res.stderr)}"
            )
        try:
            return _parse_json(res.stdout)
        except ValueError:
            raise ChangeContextError(
                "graph_query_failed", f"{args[0]} gave no JSON: {_tail(res.stdout)}"
            ) from None

    def status(self) -> dict[str, Any]:
        data: dict[str, Any] = self._json("status", "--json")
        return data

    def detect_changes(self, base: str) -> dict[str, Any]:
        data: dict[str, Any] = self._json("detect-changes", "--base", base)
        return data

    def impact(
        self, *, base: str | None, files: list[str], max_files: int
    ) -> dict[str, Any]:
        args = ["impact", "--detail-level", "compact", "--max-files", str(max_files)]
        args += ["--base", base] if base else ["--files", *files]
        data: dict[str, Any] = self._json(*args)
        return data

    def query(self, pattern: str, target: str) -> dict[str, Any]:
        data: dict[str, Any] = self._json("query", pattern, target)
        return data

    def dead_code(self, kind: str | None) -> list[dict[str, Any]]:
        args = ["dead-code", "--json", "--limit", "0"]
        data: list[dict[str, Any]] = self._json(
            *args, *(["--kind", kind] if kind else [])
        )
        return data

    def large_functions(
        self, min_lines: int, kind: str | None, path: str | None
    ) -> dict[str, Any]:
        args = ["large-functions", "--min-lines", str(min_lines)]
        args += ["--limit", str(SCAN_LIMIT), *(["--kind", kind] if kind else [])]
        data: dict[str, Any] = self._json(*args, *(["--path", path] if path else []))
        return data

    def rename_preview(self, old: str, new: str, kind: str | None) -> dict[str, Any]:
        args = ["refactor", "rename", "--old-name", old, "--new-name", new]
        data: dict[str, Any] = self._json(*args, *(["--kind", kind] if kind else []))
        return data

    def architecture(self, detail: str) -> dict[str, Any]:
        data: dict[str, Any] = self._json("architecture", "--detail-level", detail)
        return data


def _install_crg_binary(
    runner: Runner,
    repo: Path,
    *,
    find_binary_fn: Callable[[], str | None],
) -> str:
    cmd = install_command()
    if cmd is None:
        raise ChangeContextError("install_failed", "neither uv nor pipx is on PATH")
    res = runner(cmd, repo)
    if res.returncode != 0:
        raise ChangeContextError(
            "install_failed", f"{shlex.join(cmd)} failed: {_tail(res.stderr)}"
        )
    binary = find_binary_fn()
    if binary is None:
        raise ChangeContextError(
            "install_failed", f"installed but {CRG_NAME} is not on PATH"
        )
    return binary
