"""Unit tests for s-coder node_types_probe."""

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
    / "s-coder"
    / "scripts"
)
sys.path.insert(0, str(SCRIPTS))

import node_types_probe as ntp  # noqa: E402


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_ready_when_dep_types_and_include(tmp_path: Path) -> None:
    _write(
        tmp_path / "package.json",
        json.dumps({"devDependencies": {"@types/node": "22.0.0"}}),
    )
    _write(
        tmp_path / "tsconfig.json",
        '{\n  "compilerOptions": { "types": ["node"] },\n  "include": ["src/**/*.ts"]\n}\n',
    )
    src = tmp_path / "src" / "main.ts"
    _write(src, "console.log(process.pid);\n")
    result = ntp.probe(tmp_path, src)
    assert result["verdict"] == "ready"
    assert result["has_types_node_dep"] is True
    assert result["types_includes_node"] is True
    assert result["file_in_include"] is True


def test_missing_dep(tmp_path: Path) -> None:
    _write(tmp_path / "package.json", json.dumps({"devDependencies": {}}))
    _write(
        tmp_path / "tsconfig.json",
        '{ "compilerOptions": { "types": ["node"] }, "include": ["src/**/*.ts"] }',
    )
    result = ntp.probe(tmp_path)
    assert result["verdict"] == "missing_dep"


def test_missing_types(tmp_path: Path) -> None:
    _write(
        tmp_path / "package.json",
        json.dumps({"devDependencies": {"@types/node": "22.0.0"}}),
    )
    _write(tmp_path / "tsconfig.json", '{ "compilerOptions": { "strict": true } }')
    result = ntp.probe(tmp_path)
    assert result["verdict"] == "missing_types"


def test_file_outside_include(tmp_path: Path) -> None:
    _write(
        tmp_path / "package.json",
        json.dumps({"devDependencies": {"@types/node": "22.0.0"}}),
    )
    _write(
        tmp_path / "tsconfig.json",
        '{ "compilerOptions": { "types": ["node"] }, "include": ["src/**/*.ts"] }',
    )
    outside = tmp_path / "drizzle.config.ts"
    _write(outside, "export default {};\n")
    result = ntp.probe(tmp_path, outside)
    assert result["verdict"] == "file_outside_include"


def _project(root: Path, tsconfig: str, **dev_deps: str) -> None:
    deps = {"@types/node": "22.0.0", **dev_deps}
    _write(root / "package.json", json.dumps({"devDependencies": deps}))
    _write(root / "tsconfig.json", tsconfig)


@pytest.mark.parametrize(
    ("include", "file", "covered"),
    [
        ('["src"]', "src/deep/a.ts", True),
        ('["./src/"]', "src/a.ts", True),
        ('["."]', "vite.config.ts", True),
        ('["src/**/*", "tests/**/*"]', "tests/a.ts", True),
        ('["**/*.ts"]', "a.ts", True),
        ('["src/*.ts"]', "src/deep/a.ts", False),
        ('["src"]', "src-old/a.ts", False),
        ('["src/a?.ts"]', "src/a1.ts", True),
        ('["${configDir}/src"]', "src/a.ts", True),
        ("[]", "src/a.ts", False),
    ],
)
def test_include_patterns(
    tmp_path: Path, include: str, file: str, covered: bool
) -> None:
    _project(
        tmp_path,
        f'{{ "compilerOptions": {{ "types": ["node"] }}, "include": {include} }}',
    )
    result = ntp.probe(tmp_path, tmp_path / file)
    assert result["file_in_include"] is covered
    assert result["verdict"] == ("ready" if covered else "file_outside_include")


def test_comments_and_trailing_commas_are_ignored(tmp_path: Path) -> None:
    _project(
        tmp_path,
        """{
          // "types": ["jest"],
          "compilerOptions": { /* Node only */ "types": ["node",], },
          "include": ["src/**/*", "tests/**/*"], // "scripts"
        }""",
    )
    assert ntp.probe(tmp_path, tmp_path / "tests/a.ts")["verdict"] == "ready"
    outside = ntp.probe(tmp_path, tmp_path / "scripts/a.ts")
    assert outside["verdict"] == "file_outside_include"


@pytest.mark.parametrize(
    ("version", "verdict"),
    [("~5.9.2", "ready"), ("^6.0.0", "missing_types")],
)
def test_omitted_types_depend_on_declared_typescript(
    tmp_path: Path, version: str, verdict: str
) -> None:
    _project(tmp_path, "{}", typescript=version)
    assert ntp.probe(tmp_path)["verdict"] == verdict


def test_installed_typescript_wins_over_declared_range(tmp_path: Path) -> None:
    app = tmp_path / "apps" / "web"
    _project(app, "{}", typescript=">=5")
    _write(
        tmp_path / "node_modules/typescript/package.json",
        json.dumps({"version": "6.0.1"}),
    )
    assert ntp.probe(app)["verdict"] == "missing_types"


def test_wildcard_types_include_node(tmp_path: Path) -> None:
    _project(tmp_path, '{ "compilerOptions": { "types": ["*"] } }')
    assert ntp.probe(tmp_path)["verdict"] == "ready"


def test_extends_inherits_types_and_include_relative_to_the_base(
    tmp_path: Path,
) -> None:
    app = tmp_path / "app"
    _project(app, '{ "extends": "../base" }')
    _write(
        tmp_path / "base.json",
        '{ "compilerOptions": { "types": ["node"] }, "include": ["shared"] }',
    )
    assert ntp.probe(app, tmp_path / "shared/a.ts")["verdict"] == "ready"
    assert ntp.probe(app, app / "shared/a.ts")["verdict"] == "file_outside_include"


def test_extends_child_and_later_base_win(tmp_path: Path) -> None:
    _write(tmp_path / "a.json", '{ "compilerOptions": { "types": ["node"] } }')
    _write(tmp_path / "b.json", '{ "compilerOptions": { "types": ["jest"] } }')
    _project(tmp_path, '{ "extends": ["./a.json", "./b.json"] }')
    assert ntp.probe(tmp_path)["verdict"] == "missing_types"
    _project(
        tmp_path,
        '{ "extends": "./b.json", "compilerOptions": { "types": ["node"] } }',
    )
    assert ntp.probe(tmp_path)["verdict"] == "ready"


def test_extends_from_a_package(tmp_path: Path) -> None:
    _project(tmp_path, '{ "extends": "@tsconfig/node22" }')
    _write(
        tmp_path / "node_modules/@tsconfig/node22/tsconfig.json",
        '{ "compilerOptions": { "types": ["node"] } }',
    )
    assert ntp.probe(tmp_path)["verdict"] == "ready"


@pytest.mark.parametrize("extends", ["./absent.json", "@acme/base", "./tsconfig.json"])
def test_unresolved_extends_is_not_guessed(tmp_path: Path, extends: str) -> None:
    _project(tmp_path, json.dumps({"extends": extends}))
    result = ntp.probe(tmp_path)
    assert result["verdict"] == "unresolved_extends"
    assert result["types_includes_node"] is None


def test_unresolved_extends_is_irrelevant_when_the_child_decides(
    tmp_path: Path,
) -> None:
    _project(
        tmp_path,
        '{ "extends": "@acme/base", "include": ["src"],'
        ' "compilerOptions": { "types": ["node"] } }',
    )
    assert ntp.probe(tmp_path, tmp_path / "src/a.ts")["verdict"] == "ready"


def test_invalid_tsconfig(tmp_path: Path) -> None:
    _project(tmp_path, '{ "include": [')
    assert ntp.probe(tmp_path)["verdict"] == "invalid_tsconfig"


def test_cli_envelope(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(
        tmp_path / "package.json",
        json.dumps({"devDependencies": {"@types/node": "22.0.0"}}),
    )
    _write(
        tmp_path / "tsconfig.json",
        '{ "compilerOptions": { "types": ["node"] } }',
    )
    code = ntp.main(["--cwd", str(tmp_path)])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["command"] == "node-types-probe"
    assert payload["result"]["verdict"] == "ready"
