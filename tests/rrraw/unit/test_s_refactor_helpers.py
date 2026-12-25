"""Unit tests for s-refactor scripts/tool_seed|merge_assess|update_state."""

from __future__ import annotations

import json
import re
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
    assert findings[0]["rule"] == "MagicNumber"
    assert findings[0]["fingerprint"] == "1:src/Foo.java:10:magic_number"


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
    assert findings[0]["rule"] == "noUnusedImports"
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
                },
                {
                    "fingerprint": "1:a.py:1:magic_number",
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
        "god_method",
        "god_class",
    ]
    assert "src/b.py" not in by_file
    assert by_file["src/a.py"]["rule"] == "dead-code"
    assert by_file["src/c.py"]["rule"] == "CP004"
    assert by_file["src/d.py"]["rule"] == "CP022"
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
        json.dumps({"findings": [{"name": "_x", "kind": "Function", "file": "a.py"}]}),
        encoding="utf-8",
    )
    assert tool_seed.main(["crg", "--json", str(path)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out[0]["type"] == "dead_code"
    assert out[0]["line"] == 0


def test_tool_seed_spotless_names_its_rule(tmp_path: Path) -> None:
    log = tmp_path / "spotless.log"
    log.write_text("Formatting of src/Foo.java failed\n", encoding="utf-8")
    findings = tool_seed.parse_spotless(log, None)
    assert [(f["file"], f["rule"]) for f in findings] == [("src/Foo.java", "spotless")]


def test_update_state_counts_findings_without_summary() -> None:
    assert update_state.remaining_fix({"findings": [{"rule": "CP002"}, "junk"]}) == 1


REFACTOR_SKILL = SCRIPTS.parent
CODER_REFS = REFACTOR_SKILL.parent / "s-coder" / "refs"
COLLECTOR = ROOT / "plugins/rrraw/agents/refactor/refactor-collector.md"
RULE_ID = re.compile(r"(?:CP|AR)\d{3}|CWE-\d+")
RULE_ROW = re.compile(r"^\| \**((?:CP|AR)\d{3}|CWE-\d+)\** \|", re.MULTILINE)
# These rules question behavior or merit, so only a review may apply them.
REVIEW_ONLY = {
    "CP007",
    "CP017",
    "CP023",
    "CP026",
    "CP028",
    "CP029",
    "CP032",
    "CP034",
    "CP035",
    "CWE-20",
    "AR002",
    "AR003",
    "AR004",
}


def _refactor_docs() -> dict[Path, str]:
    docs = [
        REFACTOR_SKILL / "SKILL.md",
        REFACTOR_SKILL / "README.md",
        REFACTOR_SKILL / "scripts" / "README.md",
        *(REFACTOR_SKILL / "refs").rglob("*.md"),
        COLLECTOR,
    ]
    return {path: path.read_text(encoding="utf-8") for path in docs}


def test_refactor_rules_exist_and_have_one_owner_phase() -> None:
    known = {
        rule
        for name in ("compliance-rubric.md", "architecture.md")
        for rule in RULE_ROW.findall((CODER_REFS / name).read_text(encoding="utf-8"))
    }
    bar = (REFACTOR_SKILL / "refs" / "finding-bar.md").read_text(encoding="utf-8")
    listed = RULE_ROW.findall(bar)
    assert "CP002" in listed
    assert set(listed) <= known
    assert {rule for rule in listed if listed.count(rule) > 1} == {"CP022"}


def test_refactor_never_cites_review_only_rules() -> None:
    cited = {
        path.name: sorted(REVIEW_ONLY & set(RULE_ID.findall(text)))
        for path, text in _refactor_docs().items()
    }
    assert {name: rules for name, rules in cited.items() if rules} == {}


def test_refactor_has_one_outcome_per_finding() -> None:
    banned = re.compile(r"escalate_human|disposition|auto_fixable|clarified")
    hits = {
        path.name: banned.findall(text)
        for path, text in _refactor_docs().items()
        if banned.search(text)
    }
    assert hits == {}
