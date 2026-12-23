"""Decision backlog: schema, cross-checks, and the validate_dir hook."""

from __future__ import annotations

import copy
import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import validate_planning_script as vp
import yaml
from helpers import VALID_FILES, VALID_LEDGER, error_codes, write_planning
from jsonschema import Draft202012Validator
from validate_planning_script.schema_check import (
    UnsupportedSchemaError,
    check_against_schema,
)

SCHEMA: dict[str, Any] = json.loads(vp.DECISIONS_SCHEMA_PATH.read_text("utf-8"))
REF = vp.DECISIONS_SCHEMA_PATH.parents[1] / "decision-horizons.md"

VALID: dict[str, Any] = {
    "version": 1,
    "postures": {"0.1": "greenfield", "0.2": "brownfield"},
    "decisions": [
        {
            "id": "dec-001",
            "question": "Buy or build auth?",
            "class": "structural",
            "due": "H0",
            "decider": "user",
            "approval": "confirm",
            "default": "buy",
            "chosen": "buy",
            "reversible": False,
            "status": "decided",
            "track": "0.1",
            "owner_skill": "rr-requirements",
            "rationale_ref": "business#r-001",
        },
        {
            "id": "dec-002",
            "question": "How many retries?",
            "class": "parametric",
            "due": "B2",
            "decider": "tech-lead",
            "approval": "confirm",
            "default": 3,
            "chosen": None,
            "reversible": True,
            "status": "assumed",
            "track": "0.2",
            "owner_skill": "s-prepare",
        },
    ],
}

type Edit = Callable[[dict[str, Any]], object]


def _edited(edit: Edit) -> dict[str, Any]:
    data = copy.deepcopy(VALID)
    edit(data)
    return data


def _set(field: str, value: object, index: int = 0) -> Edit:
    return lambda data: data["decisions"][index].update({field: value})


def _drop(field: str) -> Edit:
    return lambda data: data["decisions"][0].pop(field)


def _all_of(*edits: Edit) -> Edit:
    return lambda data: [edit(data) for edit in edits]


@pytest.fixture
def area(tmp_path: Path) -> Path:
    """A business area whose ledger holds r-001."""
    path = tmp_path / "docs" / "rr" / "0.1" / "business"
    (path / "_state").mkdir(parents=True)
    (path / "_state" / "decision-ledger.yaml").write_text(VALID_LEDGER, "utf-8")
    return path


def _check_text(area: Path, text: str) -> list[vp.Issue]:
    (area.parents[1] / vp.DECISIONS_NAME).write_text(text, "utf-8")
    return vp.check_decisions(area)


def _check(area: Path, data: object) -> list[vp.Issue]:
    return _check_text(area, yaml.safe_dump(data, sort_keys=False))


def test_valid_file_has_no_issues(area: Path):
    assert _check(area, VALID) == []


@pytest.mark.parametrize("chosen", [None, "buy"])
def test_superseded_entry_may_have_a_chosen_or_not(area: Path, chosen: str | None):
    edit = _all_of(_set("status", "superseded"), _set("chosen", chosen))
    assert _check(area, _edited(edit)) == []


def test_empty_backlog_is_valid(area: Path):
    assert _check(area, {"version": 1, "postures": {}, "decisions": []}) == []


_REQUIRED_FIELDS = (
    "id",
    "question",
    "class",
    "due",
    "decider",
    "approval",
    "default",
    "chosen",
    "reversible",
    "status",
    "track",
    "owner_skill",
)

_KEBAB = "^[a-z][a-z0-9]*(-[a-z0-9]+)*$"
_ID = "^dec-[0-9]{3,}$"
_TRACK = "^[0-9]+\\.[0-9]+$"

# field of the first entry -> (bad value, message after the field path)
_BAD_VALUES: dict[str, tuple[str, object, str]] = {
    "bad-class": (
        "class",
        "tactical",
        "must be structural|parametric|evidence, got 'tactical'",
    ),
    "class-is-a-list": ("class", ["structural"], "must be string, got a list"),
    "class-is-a-mapping": ("class", {"a": 1}, "must be string, got a mapping"),
    "unknown-due": ("due", "H9", "must be H0|H1|H2|H3|B0|B1|B2|B3|B4, got 'H9'"),
    "decider-with-space": (
        "decider",
        "tech lead",
        f"must match {_KEBAB}, got 'tech lead'",
    ),
    "bad-owner-skill": ("owner_skill", "rr_x", f"must match {_KEBAB}, got 'rr_x'"),
    "bad-approval": ("approval", "maybe", "must be notify|confirm, got 'maybe'"),
    "bad-status": (
        "status",
        "done",
        "must be open|assumed|decided|superseded, got 'done'",
    ),
    "blank-question": ("question", "  ", "must match \\S, got '  '"),
    "null-default": (
        "default",
        None,
        "must be string or number or boolean, got null",
    ),
    "default-is-a-list": (
        "default",
        ["a"],
        "must be string or number or boolean, got a list",
    ),
    "blank-default": ("default", " ", "must match \\S, got ' '"),
    "blank-chosen": ("chosen", " ", "must match \\S, got ' '"),
    "chosen-is-a-list": (
        "chosen",
        ["a"],
        "must be string or number or boolean or null, got a list",
    ),
    **{
        f"{field}-is-a-number": (field, 3, "must be string, got 3 (quote it)")
        for field in ("question", "decider", "rationale_ref")
    },
    "reversible-is-text": ("reversible", "yes", "must be boolean, got 'yes'"),
    "track-is-a-float": ("track", 0.1, "must be string, got 0.1 (quote it)"),
    "track-is-a-path": ("track", "../x", f"must match {_TRACK}, got '../x'"),
    "ref-without-area": (
        "rationale_ref",
        "r-001",
        "must match ^(business|requirements|solution)#r-[0-9]{3,}$, got 'r-001'",
    ),
}

# id -> (edit, message, item_id)
_SCHEMA_CASES: dict[str, tuple[Edit, str, str | None]] = {
    **{
        name: (_set(field, value), f"decisions[0].{field}: {message}", "dec-001")
        for name, (field, value, message) in _BAD_VALUES.items()
    },
    **{
        f"id-{value}": (
            _set("id", value),
            f"decisions[0].id: must match {_ID}, got {value!r}",
            value,
        )
        for value in ("D1", "dec-1", "x-dec-001")
    },
    "id-is-a-list": (
        _set("id", ["dec-001"]),
        "decisions[0].id: must be string, got a list",
        None,
    ),
    **{
        f"missing-{name}": (
            _drop(name),
            f"decisions[0]: missing required field {name!r}",
            None if name == "id" else "dec-001",
        )
        for name in _REQUIRED_FIELDS
    },
    **{
        f"missing-{name}": (
            lambda data, name=name: data.pop(name),
            f"missing required field {name!r}",
            None,
        )
        for name in ("version", "postures", "decisions")
    },
    "posture-key-is-a-float": (
        lambda data: data["postures"].update({0.3: "greenfield"}),
        "postures: field name must be string, got 0.3 (quote it)",
        None,
    ),
    "posture-not-recordable": (
        lambda data: data["postures"].update({"0.1": "docs_ahead"}),
        "postures.0.1: must be greenfield|brownfield, got 'docs_ahead'",
        None,
    ),
    "extra-entry-field": (
        _set("owner", "ana"),
        "decisions[0]: unknown field 'owner'",
        "dec-001",
    ),
    "extra-top-field": (
        lambda data: data.update({"notes": []}),
        "unknown field 'notes'",
        None,
    ),
    "version-is-true": (
        lambda data: data.update({"version": True}),
        "version: must be 1, got true",
        None,
    ),
    "entry-is-text": (
        lambda data: data["decisions"].append("dec-003"),
        "decisions[2]: must be object, got 'dec-003'",
        None,
    ),
    "decisions-is-a-mapping": (
        lambda data: data.update({"decisions": {"dec-001": {}}}),
        "decisions: must be array, got a mapping",
        None,
    ),
}


@pytest.mark.parametrize("case", _SCHEMA_CASES.values(), ids=_SCHEMA_CASES.keys())
def test_schema_violation_is_reported(area: Path, case: tuple[Edit, str, str | None]):
    edit, message, item_id = case
    assert _check(area, _edited(edit)) == [
        vp.Issue.error("DECISIONS_SCHEMA", f"decisions.yaml {message}", item_id)
    ]


def test_every_schema_violation_is_reported(area: Path):
    issues = _check(
        area, _edited(_all_of(_set("class", "tactical"), _set("approval", "maybe", 1)))
    )
    assert [(i.code, i.item_id) for i in issues] == [
        ("DECISIONS_SCHEMA", "dec-001"),
        ("DECISIONS_SCHEMA", "dec-002"),
    ]


@pytest.mark.parametrize("tag", ["!!omap", "!!pairs"])
def test_tagged_list_is_not_expanded_in_the_message(area: Path, tag: str):
    """These tags give tuples, which an alias bomb could hide in."""
    issues = _check_text(area, f"decisions: {tag} [a: 1]\nversion: {tag} [b: 2]\n")
    messages = [i.message for i in issues]
    assert "decisions.yaml version: must be 1, got a list" in messages
    assert "decisions.yaml decisions[0]: must be object, got a list" in messages


def test_huge_number_as_a_key_is_reported(area: Path):
    text = f"version: 1\ndecisions: []\npostures:\n  ? 0x{'f' * 5000}\n  : other\n"
    issues = _check_text(area, text)
    assert error_codes(issues) == {"DECISIONS_SCHEMA"}
    assert any("postures[a huge number]: must be" in i.message for i in issues)


def test_huge_number_is_reported(area: Path):
    issues = _check_text(area, f"version: 0x{'f' * 5000}\n")
    assert "decisions.yaml version: must be 1, got a huge number" in [
        i.message for i in issues
    ]


@pytest.mark.parametrize("text", ["", "just text\n", "- dec-001\n", "2026-01-01\n"])
def test_content_that_is_not_a_mapping_is_a_schema_issue(area: Path, text: str):
    issues = _check_text(area, text)
    assert error_codes(issues) == {"DECISIONS_SCHEMA"}
    assert len(issues) == 1
    assert "must be object" in issues[0].message


@pytest.mark.parametrize(
    "text",
    ["decisions: [", "a: 1\n---\nb: 2\n", "due: 2026-99-99\n", "[" * 5000],
    ids=["unclosed", "two-documents", "bad-date", "deep-nesting"],
)
def test_unparseable_yaml_is_one_parse_issue(area: Path, text: str):
    issues = _check_text(area, text)
    assert [(i.severity, i.code) for i in issues] == [("error", "DECISIONS_PARSE")]


def test_long_value_is_cut_in_the_message(area: Path):
    issues = _check(area, _edited(_set("class", "x" * 5000)))
    assert len(issues[0].message) < 250


# --- rules the schema cannot express ---------------------------------------


@pytest.mark.parametrize(
    ("index", "due", "expected"),
    [(0, "B1", "H0|H1|H2|H3"), (1, "H1", "B0|B1|B2|B3|B4")],
    ids=["brownfield-due-on-greenfield", "greenfield-due-on-brownfield"],
)
def test_due_must_belong_to_the_posture(
    area: Path, index: int, due: str, expected: str
):
    issues = _check(area, _edited(_set("due", due, index)))
    assert [(i.severity, i.code, i.item_id) for i in issues] == [
        ("error", "DECISIONS_DUE", f"dec-00{index + 1}")
    ]
    assert expected in issues[0].message


# id -> (edit, code, message fragment)
_CROSS_CHECK_CASES: dict[str, tuple[Edit, str, str]] = {
    "track-without-posture": (
        _set("track", "0.9"),
        "DECISIONS_POSTURE",
        "track 0.9 has no entry",
    ),
    "duplicate-id": (
        _set("id", "dec-001", 1),
        "DECISIONS_DUPLICATE_ID",
        "used by 2 entries",
    ),
    "decided-without-chosen": (
        _set("chosen", None),
        "DECISIONS_CHOSEN",
        "status decided needs a chosen",
    ),
    "open-with-chosen": (
        _set("status", "open"),
        "DECISIONS_CHOSEN",
        "must be null while status is open",
    ),
    "assumed-with-chosen": (
        _set("status", "assumed"),
        "DECISIONS_CHOSEN",
        "must be null while status is assumed",
    ),
    "unknown-rationale": (
        _set("rationale_ref", "business#r-999"),
        "DECISIONS_RATIONALE",
        "has no r-999",
    ),
    "area-without-ledger": (
        _set("rationale_ref", "requirements#r-001"),
        "DECISIONS_RATIONALE",
        "does not exist",
    ),
}


@pytest.mark.parametrize(
    "case", _CROSS_CHECK_CASES.values(), ids=_CROSS_CHECK_CASES.keys()
)
def test_cross_check_is_reported(area: Path, case: tuple[Edit, str, str]):
    edit, code, fragment = case
    data = _edited(edit)
    if code != "DECISIONS_RATIONALE":  # the ref follows the edited track
        del data["decisions"][0]["rationale_ref"]
    issues = _check(area, data)
    assert [(i.severity, i.code, i.item_id) for i in issues] == [
        ("error", code, "dec-001")
    ]
    assert fragment in issues[0].message


def test_every_cross_check_issue_is_reported(area: Path):
    edits = _all_of(
        _set("due", "B1"),
        _set("chosen", None),
        _set("status", "decided", 1),
        _set("rationale_ref", "business#r-999"),
        _set("rationale_ref", "business#r-001", 1),
    )
    issues = _check(area, _edited(edits))
    assert sorted((i.item_id or "", i.code) for i in issues) == [
        ("dec-001", "DECISIONS_CHOSEN"),
        ("dec-001", "DECISIONS_DUE"),
        ("dec-001", "DECISIONS_RATIONALE"),
        ("dec-002", "DECISIONS_CHOSEN"),
        ("dec-002", "DECISIONS_RATIONALE"),
    ]


def test_ledger_shared_by_entries_is_read_once(
    area: Path, monkeypatch: pytest.MonkeyPatch
):
    """Parsing a ledger is slow, and a backlog can cite one many times."""
    entries = [{**VALID["decisions"][0], "id": f"dec-{n:03}"} for n in range(1, 21)]
    reads: list[str] = []
    read_text = Path.read_text

    def counting(path: Path, *args: Any, **kwargs: Any) -> str:
        reads.append(path.name)
        return read_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", counting)
    assert _check(area, {**VALID, "decisions": entries}) == []
    assert reads.count("decision-ledger.yaml") == 1


def test_each_entry_is_checked_in_its_own_ledger(area: Path):
    other = area.parent / "requirements" / "_state" / "decision-ledger.yaml"
    other.parent.mkdir(parents=True)
    other.write_text("rationales: {}\n", "utf-8")
    first = VALID["decisions"][0]
    no_ref = {key: first[key] for key in first if key != "rationale_ref"}
    entries = [
        {**no_ref, "id": "dec-001"},
        {**first, "id": "dec-002", "rationale_ref": "business#r-001"},
        {**first, "id": "dec-003", "rationale_ref": "requirements#r-001"},
    ]
    issues = _check(area, {**VALID, "decisions": entries})
    assert [(i.code, i.item_id) for i in issues] == [("DECISIONS_RATIONALE", "dec-003")]


@pytest.mark.parametrize("chosen", [False, 0])
def test_falsy_chosen_counts_as_chosen(area: Path, chosen: object):
    assert _check(area, _edited(_set("chosen", chosen))) == []


def test_rationale_resolves_on_the_track_of_the_entry(area: Path):
    issues = _check(area, _edited(_set("rationale_ref", "business#r-001", 1)))
    assert [(i.code, i.item_id) for i in issues] == [("DECISIONS_RATIONALE", "dec-002")]


@pytest.mark.parametrize(
    ("ledger", "fragment"),
    [
        (b"rationales: [", "is not valid YAML"),
        (b"\xff\xfe\xfa", "is not valid YAML"),
        (b"- r-001\n", "has no r-001"),
        (b"rationales: [r-001]\n", "has no r-001"),
    ],
    ids=["unclosed", "bad-utf8", "list", "rationales-list"],
)
def test_broken_ledger_does_not_resolve(area: Path, ledger: bytes, fragment: str):
    (area / "_state" / "decision-ledger.yaml").write_bytes(ledger)
    issues = _check(area, VALID)
    assert [i.code for i in issues] == ["DECISIONS_RATIONALE"]
    assert fragment in issues[0].message


# --- where the file is looked up -------------------------------------------


def test_absent_file_has_no_issues(area: Path):
    assert vp.check_decisions(area) == []


def test_dir_outside_the_rr_layout_is_not_checked(tmp_path: Path):
    (tmp_path / vp.DECISIONS_NAME).write_text("broken", "utf-8")
    elsewhere = tmp_path / "0.1" / "business"
    elsewhere.mkdir(parents=True)
    assert vp.check_decisions(elsewhere) == []
    assert vp.check_decisions(tmp_path) == []


def test_rr_dir_that_is_not_a_track_is_not_checked(area: Path):
    _check_text(area, "broken")
    slice_dir = area.parents[1] / "slices" / "s1"
    slice_dir.mkdir(parents=True)
    assert vp.check_decisions(slice_dir) == []


def test_dir_below_an_area_finds_the_file(area: Path):
    (area / "_state" / "status.yaml").write_text("levels: {}\n", "utf-8")
    _check_text(area, "broken")
    assert error_codes(vp.check_decisions(area / "_state")) == {"DECISIONS_SCHEMA"}


def test_ledger_of_an_unmigrated_area_resolves(area: Path):
    (area / "_state" / "decision-ledger.yaml").rename(area / "decision-ledger.yaml")
    assert _check(area, VALID) == []


def test_relative_area_dir_finds_the_file(area: Path, monkeypatch: pytest.MonkeyPatch):
    _check(area, _edited(_set("class", "tactical")))
    monkeypatch.chdir(area.parent)
    assert error_codes(vp.check_decisions(Path("business"))) == {"DECISIONS_SCHEMA"}


@pytest.mark.parametrize("name", ["business", "requirements"])
def test_validate_dir_reports_the_backlog(tmp_path: Path, name: str):
    track = tmp_path / "docs" / "rr" / "0.1"
    discovery = {k: v for k, v in VALID_FILES.items() if k != "prd.md"}
    write_planning(track / "business", discovery, ledger=VALID_LEDGER)
    write_planning(track / "requirements", {"prd.md": VALID_FILES["prd.md"]})
    before = vp.validate_dir(track / name)
    assert "DECISIONS_SCHEMA" not in error_codes(before)

    backlog = track.parent / vp.DECISIONS_NAME
    backlog.write_text(yaml.safe_dump(VALID), "utf-8")
    assert vp.validate_dir(track / name) == before

    broken = _edited(_set("class", "tactical"))
    backlog.write_text(yaml.safe_dump(broken), "utf-8")
    after = vp.validate_dir(track / name)
    assert [i for i in after if i.code != "DECISIONS_SCHEMA"] == before
    assert len(after) == len(before) + 1


def test_validate_dir_reports_the_backlog_of_a_stale_area(area: Path):
    """A stale cascade doc stops the other checks, not this one."""
    (area / "mrd.yaml").write_text("items: []\n", "utf-8")
    _check_text(area, "broken")
    assert error_codes(vp.validate_dir(area)) == {"STALE_FORMAT", "DECISIONS_SCHEMA"}


# --- the ref, the schema and the checker agree ------------------------------


def test_example_in_the_ref_passes(area: Path):
    example = re.search(
        r"^### Example\n+```yaml\n(.*?)^```", REF.read_text("utf-8"), re.M | re.S
    )
    assert example is not None
    ledger = area.parent / "requirements" / "_state" / "decision-ledger.yaml"
    ledger.parent.mkdir(parents=True)
    ledger.write_text("rationales: {r-014: {}}\n", "utf-8")
    assert _check_text(area, example[1]) == []
    entries = yaml.safe_load(example[1])["decisions"]
    fields = SCHEMA["$defs"]["decision"]["properties"]
    assert {e["class"] for e in entries} == set(fields["class"]["enum"])


def test_schema_enums_match_the_horizon_sets():
    fields = SCHEMA["$defs"]["decision"]["properties"]
    postures = SCHEMA["properties"]["postures"]["additionalProperties"]["enum"]
    assert postures == list(vp.HORIZONS_BY_POSTURE)
    horizons = [h for group in vp.HORIZONS_BY_POSTURE.values() for h in group]
    assert fields["due"]["enum"] == horizons


def test_ref_names_every_code():
    text = REF.read_text("utf-8")
    codes = {code for _, code, _ in _CROSS_CHECK_CASES.values()}
    codes |= {"DECISIONS_PARSE", "DECISIONS_SCHEMA", "DECISIONS_DUE"}
    assert codes == set(re.findall(r"^\| `(DECISIONS_[A-Z_]+)` \|", text, re.M))


def _assert_agreement(data: object, schema: dict[str, Any]) -> None:
    theirs = {tuple(e.absolute_path) for e in _reference_errors(data, schema)}
    ours = {violation.path for violation in check_against_schema(data, schema)}
    assert ours == theirs


def _reference_errors(data: object, schema: dict[str, Any]) -> list[Any]:
    return list(Draft202012Validator(schema).iter_errors(data))


def test_schema_file_is_a_valid_json_schema():
    Draft202012Validator.check_schema(SCHEMA)


_AGREEMENT_DATA: dict[str, object] = {
    "valid": VALID,
    "null": None,
    "text": "x",
    "empty": {},
    **{name: _edited(case[0]) for name, case in _SCHEMA_CASES.items()},
    **{name: _edited(case[0]) for name, case in _CROSS_CHECK_CASES.items()},
}


@pytest.mark.parametrize("data", _AGREEMENT_DATA.values(), ids=_AGREEMENT_DATA.keys())
def test_checker_agrees_with_jsonschema(data: object):
    _assert_agreement(data, SCHEMA)


@pytest.mark.parametrize(
    "schema",
    [
        {"const": 1},
        {"enum": [0, "a", None]},
        {"type": ["number", "null"]},
        {"type": "array", "items": {"type": "string"}},
        {"items": {"type": "number"}},
        {"pattern": "\\S"},
        {"pattern": "^a"},
        {"required": ["a"]},
        {"propertyNames": {"pattern": "^a"}},
        {"$ref": "#/$defs/x", "$defs": {"x": {"type": "string"}}},
        {"properties": {"a": {"const": 1}}, "additionalProperties": True},
        {"properties": {"a": {}}, "additionalProperties": {"type": "number"}},
    ],
    ids=lambda schema: "+".join(schema),
)
@pytest.mark.parametrize(
    "data",
    [
        *(1, 1.0, True, False, 0, None),
        *("a", " a", ""),
        *([], ["a", 1]),
        *({"a": 1}, {"b": 1}, {"a": 2, "b": "x"}),
    ],
    ids=repr,
)
def test_checker_agrees_with_jsonschema_on_each_keyword(
    data: object, schema: dict[str, Any]
):
    _assert_agreement(data, schema)


@pytest.mark.parametrize(
    ("schema", "fragment"),
    [
        ({"minLength": 1}, "#: unsupported minLength"),
        ({"properties": {"a": {"oneOf": []}}}, "#/properties/a: unsupported oneOf"),
        ({"$defs": {"unused": {"format": "date"}}}, "unsupported format"),
        ({"items": {"type": "integer"}}, "#/items: unknown type 'integer'"),
        ({"items": True}, "#/items: a schema must be an object"),
        ({"enum": [["a"]]}, "scalars only"),
        ({"additionalProperties": {"format": "date"}}, "unsupported format"),
        ({"propertyNames": {"format": "date"}}, "unsupported format"),
        ({"const": ["a"]}, "scalars only"),
        ({"$ref": "#/$defs/missing"}, "is not an entry of #/$defs"),
        ({"properties": {"a": {"$ref": "#/$defs/missing"}}}, "is not an entry"),
        ({"$ref": "x", "$defs": {"x": {}}}, "is not an entry of #/$defs"),
        ({"$ref": "other.json"}, "is not an entry of #/$defs"),
    ],
)
def test_unsupported_schema_is_refused(schema: dict[str, Any], fragment: str):
    with pytest.raises(UnsupportedSchemaError, match=re.escape(fragment)):
        check_against_schema({}, schema)
