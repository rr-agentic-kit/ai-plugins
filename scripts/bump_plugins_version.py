#!/usr/bin/env python3
"""Normalize all plugin/pyproject versions to PEP 440 max, then lockstep bump."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from packaging.version import InvalidVersion, Version

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import install_claude_local as icl  # noqa: E402
from validate_plugin_versions import (  # noqa: E402
    REPO_ROOT,
    _read_pyproject_version,
    collect_versions,
    manifest_paths,
)

KINDS = ("major", "minor", "patch", "rc", "stable")
_PRE_LABEL = {"a": "alpha", "b": "beta", "c": "rc", "rc": "rc"}
_PYPROJECT_VERSION = re.compile(
    r'(^\[project\][^\n]*\n(?:(?!^\[)[^\n]*\n)*?)version\s*=\s*"[^"]*"',
    re.MULTILINE,
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Lift every plugin manifest and pyproject.toml to the PEP 440 max "
            "version, then increment. rc starts or ticks a local prerelease "
            "for plugin managers, then syncs Claude Code local plugins; other "
            "kinds use uv --bump --frozen. Always ends with uv lock so "
            "uv.lock records the new project version."
        ),
    )
    parser.add_argument(
        "kind",
        choices=KINDS,
        help=(
            "Increment kind. rc starts or ticks a local prerelease "
            "(0.0.4 → 0.0.4-rc-1, 0.0.2-beta-4 → 0.0.2-beta-5) so plugin "
            "managers refresh, then runs install_claude_local. "
            "stable graduates a prerelease (0.0.2-beta-4 → 0.0.2)."
        ),
    )
    return parser.parse_args(argv)


def pep440_max(versions: dict[str, str]) -> Version:
    parsed: list[Version] = []
    for label, raw in versions.items():
        try:
            parsed.append(Version(raw))
        except InvalidVersion as exc:
            raise SystemExit(f"invalid PEP 440 version in {label}: {raw}") from exc
    return max(parsed)


def increment_local(version: Version) -> str:
    """Start or tick a prerelease so Claude/Cursor cache a new version string."""
    if version.pre is None:
        return f"{version.base_version}-rc-1"
    letter, num = version.pre
    if not isinstance(num, int):
        raise SystemExit(f"cannot increment prerelease {version.pre}")
    name = _PRE_LABEL.get(str(letter), str(letter))
    return f"{version.base_version}-{name}-{num + 1}"


def sync_claude_local(repo_root: Path) -> int:
    print("sync: Claude local plugins")
    return icl.main(repo_root)


def write_pyproject_version(path: Path, version: str) -> None:
    text = path.read_text(encoding="utf-8")
    updated, n = _PYPROJECT_VERSION.subn(
        lambda m: f'{m.group(1)}version = "{version}"', text, count=1
    )
    if n != 1:
        raise SystemExit(f"could not replace version in {path}")
    path.write_text(updated, encoding="utf-8")


def write_manifest_version(path: Path, version: str) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"manifest is not an object: {path}")
    data["version"] = version
    # Same rendering as codex_plugins / antigravity_plugins `_render`, so a
    # version bump leaves generated manifests byte-identical to `--check`.
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


_UV_ARG_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


def run_uv(args: list[str], *, cwd: Path) -> None:
    for arg in args:
        if not _UV_ARG_RE.fullmatch(arg):
            raise SystemExit(f"invalid uv argument: {arg!r}")
    cmd = ["uv", *args]
    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd,
            check=False,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as exc:
        raise SystemExit("uv not found on PATH") from exc
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout).strip()
        raise SystemExit(f"uv {' '.join(args)} failed: {err}")


def _rel(repo_root: Path, path: Path) -> str:
    return path.relative_to(repo_root).as_posix()


def _report_normalize(
    behind: list[tuple[str, str]], target: str, *, canonicalized: bool = False
) -> None:
    if behind:
        print(f"normalize: lifted {len(behind)} source(s) to {target}")
        for label, raw in behind:
            print(f"  {label}: {raw} -> {target}")
    elif canonicalized:
        print(f"normalize: canonicalized to {target}")
    else:
        print(f"normalize: already at {target}")


def _bump_rc(
    repo_root: Path,
    versions: dict[str, str],
    max_v: Version,
    behind: list[tuple[str, str]],
) -> tuple[str, str]:
    old = next(raw for raw in versions.values() if Version(raw) == max_v)
    new = increment_local(max_v)
    write_pyproject_version(repo_root / "pyproject.toml", new)
    _report_normalize(behind, new if behind else old)
    return old, new


def _bump_release(
    kind: str,
    repo_root: Path,
    versions: dict[str, str],
    max_v: Version,
    behind: list[tuple[str, str]],
) -> tuple[str, str]:
    old = str(max_v)
    restyled = any(raw != old for raw in versions.values())
    run_uv(["version", old, "--frozen"], cwd=repo_root)
    for manifest in manifest_paths(repo_root):
        write_manifest_version(manifest, old)
    _report_normalize(behind, old, canonicalized=restyled)
    run_uv(["version", "--bump", kind, "--frozen"], cwd=repo_root)
    return old, _read_pyproject_version(repo_root / "pyproject.toml")


def run_bump(kind: str, repo_root: Path) -> str:
    versions = collect_versions(repo_root)
    max_v = pep440_max(versions)
    behind = [(label, raw) for label, raw in versions.items() if Version(raw) < max_v]

    if kind == "rc":
        old, new = _bump_rc(repo_root, versions, max_v, behind)
    else:
        old, new = _bump_release(kind, repo_root, versions, max_v, behind)

    written = ["pyproject.toml"]
    for manifest in manifest_paths(repo_root):
        write_manifest_version(manifest, new)
        written.append(_rel(repo_root, manifest))

    run_uv(["lock"], cwd=repo_root)
    written.append("uv.lock")

    print(f"{old} => {new}")
    print("wrote:")
    for rel in written:
        print(f"  {rel}")
    return new


def set_lockstep_version(version: str, repo_root: Path) -> str:
    """Write an exact version to pyproject, all manifests, and uv.lock."""
    write_pyproject_version(repo_root / "pyproject.toml", version)
    written = ["pyproject.toml"]
    for manifest in manifest_paths(repo_root):
        write_manifest_version(manifest, version)
        written.append(_rel(repo_root, manifest))
    run_uv(["lock"], cwd=repo_root)
    written.append("uv.lock")
    print(f"=> {version}")
    print("wrote:")
    for rel in written:
        print(f"  {rel}")
    return version


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        run_bump(args.kind, REPO_ROOT)
    except (json.JSONDecodeError, ValueError) as exc:
        print(f"bump_plugins_version: {exc}", file=sys.stderr)
        return 1
    if args.kind == "rc":
        return sync_claude_local(REPO_ROOT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
