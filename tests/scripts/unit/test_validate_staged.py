import importlib.util
import sys
from pathlib import Path

import pytest


def _load(name: str):
    root = Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(root / "scripts/hooks"))
    spec = importlib.util.spec_from_file_location(
        name, root / f"scripts/hooks/{name}.py"
    )
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    ("name", "good", "bad"),
    [
        ("validate_staged_json", '{"a": 1}', "{not json"),
        ("validate_staged_yaml", "a: 1\n", "a: [unclosed\n"),
    ],
)
def test_validator_exit_codes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    name: str,
    good: str,
    bad: str,
) -> None:
    m = _load(name)
    monkeypatch.chdir(tmp_path)
    ok = tmp_path / "ok"
    ok.write_text(good, encoding="utf-8")
    broken = tmp_path / "broken"
    broken.write_text(bad, encoding="utf-8")
    assert m.main(["prog"]) == 0
    assert m.main(["prog", "ok"]) == 0
    assert m.main(["prog", "ok", "broken"]) == 1
    assert "broken" in capsys.readouterr().out
    assert m.main(["prog", "missing"]) == 1


def test_validator_rejects_path_outside_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    m = _load("validate_staged_json")
    inner = tmp_path / "inner"
    inner.mkdir()
    (tmp_path / "outside.json").write_text("{}", encoding="utf-8")
    monkeypatch.chdir(inner)
    assert m.main(["prog", "../outside.json"]) == 1
    assert "outside the working directory" in capsys.readouterr().out
