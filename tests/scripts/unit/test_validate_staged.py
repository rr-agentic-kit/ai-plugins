import importlib.util
from pathlib import Path

import pytest


def _load(name: str):
    root = Path(__file__).resolve().parents[3]
    spec = importlib.util.spec_from_file_location(
        name, root / f"scripts/hooks/{name}.py"
    )
    assert spec and spec.loader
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
    tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str, good: str, bad: str
) -> None:
    m = _load(name)
    ok = tmp_path / "ok"
    ok.write_text(good, encoding="utf-8")
    broken = tmp_path / "broken"
    broken.write_text(bad, encoding="utf-8")
    assert m.main(["prog"]) == 0
    assert m.main(["prog", str(ok)]) == 0
    assert m.main(["prog", str(ok), str(broken)]) == 1
    assert str(broken) in capsys.readouterr().out
    assert m.main(["prog", str(tmp_path / "missing")]) == 1
