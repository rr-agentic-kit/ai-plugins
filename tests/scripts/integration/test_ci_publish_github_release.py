"""Process-level tests for scripts/ci_publish_github_release.sh.

The script is run under real bash with PATH-stubbed ``git``, ``gh`` and ``uv``.
Each stub appends its argv to a log file; behavior is driven by ``STUB_*`` env vars.
"""

from __future__ import annotations

import shutil
import stat
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest

from conftest import REPO_ROOT

SCRIPT = REPO_ROOT / "scripts" / "ci_publish_github_release.sh"

GIT_STUB = """#!/bin/sh
echo "git $*" >> "$STUB_LOG"
if [ "$1" = "rev-parse" ] && [ "${STUB_TAG_EXISTS:-0}" = "1" ]; then
  exit 0
fi
if [ "$1" = "rev-parse" ]; then
  exit 1
fi
exit 0
"""

GH_STUB = """#!/bin/sh
echo "gh $*" >> "$STUB_LOG"
if [ "$1" = "release" ] && [ "$2" = "view" ]; then
  exit "${STUB_GH_VIEW_RC:-1}"
fi
exit 0
"""

UV_STUB = """#!/bin/sh
echo "uv $*" >> "$STUB_LOG"
version=""
print_prerelease=0
prev=""
for arg in "$@"; do
  if [ "$prev" = "--version" ]; then version="$arg"; fi
  if [ "$arg" = "--print-prerelease" ]; then print_prerelease=1; fi
  prev="$arg"
done
if [ "$print_prerelease" = "1" ]; then
  case "$version" in
    *-rc-*) echo "prerelease=true" ;;
    *) echo "prerelease=false" ;;
  esac
  exit 0
fi
if [ "${STUB_BUILD_ZIP:-1}" = "1" ]; then
  mkdir -p dist
  : > "dist/ai-plugins-$version.zip"
fi
exit 0
"""


def _bash_path() -> str | None:
    return shutil.which("bash")


def _bash_version(bash: str | None) -> tuple[int, int]:
    if bash is None:
        return (0, 0)
    out = subprocess.run(
        [bash, "-c", 'echo "${BASH_VERSINFO[0]}.${BASH_VERSINFO[1]}"'],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    try:
        major, minor = out.split(".")
        return (int(major), int(minor))
    except ValueError:
        return (0, 0)


BASH = _bash_path()
BASH_VERSION = _bash_version(BASH)

# mapfile and empty-array expansion under `set -u` need bash >= 4.4.
needs_modern_bash = pytest.mark.skipif(
    BASH_VERSION < (4, 4),
    reason=f"script needs bash >= 4.4 (found {BASH_VERSION})",
)


@dataclass
class Harness:
    stubs: Path
    work: Path
    log: Path

    def run(
        self, *args: str, env_extra: dict[str, str] | None = None
    ) -> subprocess.CompletedProcess[str]:
        assert BASH is not None
        env = {
            "PATH": f"{self.stubs}:/usr/bin:/bin",
            "HOME": str(self.work),
            "STUB_LOG": str(self.log),
        }
        env.update(env_extra or {})
        return subprocess.run(
            [BASH, str(SCRIPT), *args],
            cwd=self.work,
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )

    def calls(self) -> list[str]:
        if not self.log.exists():
            return []
        return self.log.read_text(encoding="utf-8").splitlines()

    def seed_zip(self, name: str) -> None:
        dist = self.work / "dist"
        dist.mkdir(exist_ok=True)
        (dist / name).write_bytes(b"")


@pytest.fixture
def harness(tmp_path: Path) -> Harness:
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    for name, body in (("git", GIT_STUB), ("gh", GH_STUB), ("uv", UV_STUB)):
        path = stubs / name
        path.write_text(body, encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    work = tmp_path / "work"
    work.mkdir()
    return Harness(stubs=stubs, work=work, log=tmp_path / "calls.log")


def _gh_release_create(calls: list[str]) -> list[str]:
    return [c for c in calls if c.startswith("gh release create")]


def test_script_exists():
    assert SCRIPT.is_file()


def test_missing_all_args_fails(harness):
    result = harness.run()
    assert result.returncode != 0
    assert "version required" in result.stderr
    assert harness.calls() == []


def test_missing_release_target_fails(harness):
    result = harness.run("1.2.3", "release/1.2.0")
    assert result.returncode != 0
    assert "gh release --target required" in result.stderr
    assert _gh_release_create(harness.calls()) == []


def test_existing_tag_aborts_before_release(harness):
    result = harness.run(
        "1.2.3", "release/1.2.0", "main", env_extra={"STUB_TAG_EXISTS": "1"}
    )
    assert result.returncode == 1
    assert "tag already exists: v1.2.3" in result.stderr
    calls = harness.calls()
    assert _gh_release_create(calls) == []
    assert not any(c.startswith("git tag") or c.startswith("git push") for c in calls)


def test_existing_github_release_aborts(harness):
    result = harness.run(
        "1.2.3", "release/1.2.0", "main", env_extra={"STUB_GH_VIEW_RC": "0"}
    )
    assert result.returncode == 1
    assert "GitHub release already exists: v1.2.3" in result.stderr
    calls = harness.calls()
    assert "gh release view v1.2.3" in calls
    assert _gh_release_create(calls) == []
    assert not any(c.startswith("git pull") for c in calls)


@needs_modern_bash
def test_zero_zips_aborts(harness):
    result = harness.run(
        "1.2.3", "release/1.2.0", "main", env_extra={"STUB_BUILD_ZIP": "0"}
    )
    assert result.returncode == 1
    assert "expected exactly one" in result.stderr
    assert "found: none" in result.stderr
    calls = harness.calls()
    assert _gh_release_create(calls) == []
    assert not any(c.startswith("git tag") or c.startswith("git push") for c in calls)


@needs_modern_bash
def test_stale_zip_plus_new_zip_aborts(harness):
    harness.seed_zip("ai-plugins-0.0.1.zip")
    result = harness.run("1.2.3", "release/1.2.0", "main")
    assert result.returncode == 1
    assert "expected exactly one" in result.stderr
    assert "ai-plugins-0.0.1.zip" in result.stderr
    assert "ai-plugins-1.2.3.zip" in result.stderr
    assert _gh_release_create(harness.calls()) == []


@needs_modern_bash
def test_stable_release_has_no_prerelease_flag(harness):
    result = harness.run("1.2.3", "release/1.2.0", "main")
    assert result.returncode == 0, result.stderr
    creates = _gh_release_create(harness.calls())
    assert len(creates) == 1
    argv = creates[0].split()
    assert argv[:4] == ["gh", "release", "create", "v1.2.3"]
    assert "dist/ai-plugins-1.2.3.zip" in argv
    assert "--generate-notes" in argv
    assert argv[argv.index("--target") + 1] == "main"
    assert argv[argv.index("--title") + 1] == "1.2.3"
    assert "--prerelease" not in argv


@needs_modern_bash
def test_prerelease_version_passes_prerelease_flag(harness):
    result = harness.run("1.2.0-rc-1", "release/1.2.0", "release/1.2.0")
    assert result.returncode == 0, result.stderr
    creates = _gh_release_create(harness.calls())
    assert len(creates) == 1
    argv = creates[0].split()
    assert "--prerelease" in argv
    assert argv[argv.index("--title") + 1] == "1.2.0-rc-1"
    assert argv[argv.index("--target") + 1] == "release/1.2.0"
    assert "dist/ai-plugins-1.2.0-rc-1.zip" in argv


@needs_modern_bash
def test_happy_path_git_order(harness):
    result = harness.run("1.2.3", "release/1.2.0", "main")
    assert result.returncode == 0, result.stderr
    calls = harness.calls()
    expected = [
        "git pull --ff-only origin release/1.2.0",
        "git tag v1.2.3",
        "git push origin v1.2.3",
    ]
    positions = [calls.index(c) for c in expected]
    assert positions == sorted(positions)
    create_idx = next(
        i for i, c in enumerate(calls) if c.startswith("gh release create")
    )
    assert create_idx > positions[-1]
    build = "uv run python scripts/build_marketplace_zip.py --version 1.2.3"
    assert build in calls
    assert calls.index(build) > positions[0]
    assert calls.index(build + " --print-prerelease") > calls.index(build)
