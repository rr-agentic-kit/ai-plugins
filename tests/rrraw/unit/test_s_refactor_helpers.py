"""Unit tests for s-refactor scripts/tool_seed|merge_assess|update_state."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "plugins" / "rrraw" / "skills" / "s-refactor" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import merge_assess  # noqa: E402
import tool_seed  # noqa: E402
import update_state  # noqa: E402


def test_tool_seed_checkstyle(tmp_path: Path) -> None:
    xml = tmp_path / "cs.xml"
    xml.write_text(
        """<?xml version="1.0"?>
<checkstyle version="1">
  <file name="src/Foo.java">
    <error line="10" severity="error" message="magic" source="com.puppycrawl.tools.checkstyle.checks.coding.MagicNumberCheck"/>
  </file>
</checkstyle>
""",
        encoding="utf-8",
    )
    findings = tool_seed.parse_checkstyle(xml, None)
    assert len(findings) == 1
    assert findings[0]["phase"] == 1
    assert findings[0]["type"] == "magic_number"
    assert findings[0]["fingerprint"] == "1:src/Foo.java:10:magic_number"
    assert findings[0]["auto_fixable"] is True


def test_tool_seed_biome(tmp_path: Path) -> None:
    path = tmp_path / "biome.json"
    path.write_text(
        json.dumps(
            {
                "diagnostics": [
                    {
                        "category": "noUnusedImports",
                        "message": "unused",
                        "location": {
                            "path": "src/a.ts",
                            "span": {"start": {"line": 3}},
                        },
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    findings = tool_seed.parse_biome(path, None)
    assert findings[0]["phase"] == 7
    assert findings[0]["type"] == "dead_code"
    assert findings[0]["line"] == 3


def test_merge_assess_epoch_scoped(tmp_path: Path) -> None:
    refactor = tmp_path / ".ai" / "refactor" / "run"
    epochs = refactor / "epochs"
    epochs.mkdir(parents=True)
    (refactor / "scope.json").write_text(
        json.dumps({"expanded_files": ["a.py", "b.py"]}), encoding="utf-8"
    )
    # stale other-epoch partial must be ignored
    (epochs / "epoch-001-assess-partial-old.json").write_text(
        json.dumps(
            [
                {
                    "fingerprint": "1:a.py:1:magic_number",
                    "auto_fixable": True,
                    "disposition": "fix",
                }
            ]
        ),
        encoding="utf-8",
    )
    (epochs / "epoch-002-assess-partial-m1.json").write_text(
        json.dumps(
            [
                {
                    "fingerprint": "1:a.py:1:magic_number",
                    "auto_fixable": True,
                    "disposition": "fix",
                }
            ]
        ),
        encoding="utf-8",
    )
    (epochs / "epoch-002-assess-partial-m2.json").write_text(
        json.dumps(
            [
                {
                    "fingerprint": "2:b.py:2:god_method",
                    "auto_fixable": True,
                    "disposition": "fix",
                },
                {
                    "fingerprint": "1:a.py:1:magic_number",
                    "auto_fixable": True,
                    "disposition": "fix",
                },
            ]
        ),
        encoding="utf-8",
    )
    out = merge_assess.merge(refactor, 2, ["a.py", "b.py"])
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["epoch"] == 2
    assert data["summary"]["remaining_fix"] == 2
    fps = {f["fingerprint"] for f in data["findings"]}
    assert fps == {"1:a.py:1:magic_number", "2:b.py:2:god_method"}


def test_update_state_counters(tmp_path: Path) -> None:
    refactor = tmp_path / "run"
    refactor.mkdir()
    assess = tmp_path / "assess.json"
    assess.write_text(
        json.dumps({"summary": {"remaining_fix": 0}, "findings": []}),
        encoding="utf-8",
    )
    (refactor / "state.json").write_text(
        json.dumps(
            {
                "epoch_cap": 5,
                "current_epoch": 1,
                "consecutive_zero_fix_assessments": 1,
                "last_assess_remaining_fix": 0,
                "status": "in_progress",
                "terminal_reason": None,
            }
        ),
        encoding="utf-8",
    )
    assert (
        update_state.main(
            [
                "--refactor-dir",
                str(refactor),
                "--assess",
                str(assess),
                "--epoch",
                "2",
                "--scope-changed",
                "no",
                "--write",
            ]
        )
        == 0
    )
    state = json.loads((refactor / "state.json").read_text(encoding="utf-8"))
    assert state["consecutive_zero_fix_assessments"] == 2
    assert state["current_epoch"] == 2

    assert (
        update_state.main(
            [
                "--refactor-dir",
                str(refactor),
                "--assess",
                str(assess),
                "--scope-changed",
                "yes",
                "--write",
            ]
        )
        == 0
    )
    state = json.loads((refactor / "state.json").read_text(encoding="utf-8"))
    assert state["consecutive_zero_fix_assessments"] == 0


def test_tool_seed_crg_envelope_and_result(tmp_path: Path) -> None:
    rows = [
        {"name": "_helper", "kind": "Function", "file": "src/a.py", "line_start": 3},
        {"name": "PublicApi", "kind": "Class", "file": "src/b.py", "line_start": 9},
        {"name": "__init__", "kind": "Function", "file": "src/b.py", "line_start": 10},
        {
            "name": "big",
            "kind": "Function",
            "file": "src/c.py",
            "line_start": 1,
            "line_count": 90,
        },
        {
            "name": "Huge",
            "kind": "Class",
            "file": "src/d.py",
            "line_start": 1,
            "line_count": 400,
        },
        {
            "name": "Small",
            "kind": "Class",
            "file": "src/e.py",
            "line_start": 1,
            "line_count": 120,
        },
        "not-a-row",
    ]
    envelope = tmp_path / "env.json"
    envelope.write_text(
        json.dumps({"ok": True, "result": {"findings": rows}}), encoding="utf-8"
    )
    findings = tool_seed.parse_crg(envelope, None)
    by_file = {f["file"]: f for f in findings}
    assert [f["type"] for f in findings] == [
        "dead_code",
        "dead_code",
        "dead_code",
        "god_method",
        "god_class",
    ]
    assert by_file["src/a.py"]["disposition"] == "fix"
    assert by_file["src/a.py"]["auto_fixable"] is True
    assert by_file["src/b.py"]["disposition"] == "escalate_human"
    assert by_file["src/c.py"]["phase"] == 2
    assert by_file["src/d.py"]["fingerprint"] == "3:src/d.py:1:god_class"
    assert "src/e.py" not in by_file

    result_only = tmp_path / "result.json"
    result_only.write_text(json.dumps({"findings": rows[:1]}), encoding="utf-8")
    assert len(tool_seed.parse_crg(result_only, None)) == 1


def test_tool_seed_crg_rejects_bad_payload(tmp_path: Path) -> None:
    bad_env = tmp_path / "bad.json"
    bad_env.write_text(json.dumps({"ok": False, "result": None}), encoding="utf-8")
    shape = tmp_path / "shape.json"
    shape.write_text(json.dumps([1, 2]), encoding="utf-8")
    for path in (bad_env, shape):
        try:
            tool_seed.parse_crg(path, None)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {path.name}")
    assert tool_seed.main(["crg", "--json", str(shape)]) == 1


def test_tool_seed_crg_cli(tmp_path: Path, capsys) -> None:
    path = tmp_path / "seed.json"
    path.write_text(
        json.dumps({"findings": [{"name": "x", "kind": "Function", "file": "a.py"}]}),
        encoding="utf-8",
    )
    assert tool_seed.main(["crg", "--json", str(path)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out[0]["disposition"] == "escalate_human"
    assert out[0]["line"] == 0
