import importlib.util
import sys
from pathlib import Path


def _mod():
    root = Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(root / "scripts/hooks"))
    path = root / "scripts/hooks/pytest_scope.py"
    spec = importlib.util.spec_from_file_location("pytest_scope", path)
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_is_test_file() -> None:
    m = _mod()
    assert m.is_test_file("tests/foo/test_bar.py")
    assert not m.is_test_file("plugins/x/scripts/a.py")


def test_is_productive_python() -> None:
    m = _mod()
    assert m.is_productive_python("scripts/release.py")
    assert m.is_productive_python("plugins/rrraw/scripts/x.py")
    assert m.is_productive_python("plugins/x/skills/s/scripts/y.py")
    assert not m.is_productive_python("tests/x.py")


def test_unit_test_only_paths() -> None:
    m = _mod()
    argv = m.resolve_unit_argv(["tests/scripts/unit/test_foo.py"])
    assert argv[0].startswith("tests/")
    assert "-n" not in argv


def test_unit_productive_paths_full_tree() -> None:
    m = _mod()
    argv = m.resolve_unit_argv(["plugins/rrraw/scripts/foo.py"])
    assert argv == ["tests/", "-q", "-n", "auto"]


def test_unit_config_touch_full_tree() -> None:
    m = _mod()
    argv = m.resolve_unit_argv(["pyproject.toml"])
    assert argv == ["tests/", "-q", "-n", "auto"]


def test_full_always_entire_suite() -> None:
    m = _mod()
    argv = m.resolve_full_argv(["tests/scripts/unit/test_foo.py"])
    assert argv[0] == "tests/"
    assert "--cov-fail-under=80" in argv


def test_main_rejects_option_like_and_escaping_paths(monkeypatch, capsys) -> None:
    m = _mod()
    for bad in ("--rootdir=/", "../outside_test.py"):
        monkeypatch.setattr(m.sys, "argv", ["pytest_scope.py", "unit", bad])
        assert m.main() == m.EXIT_USAGE
    assert capsys.readouterr().err
