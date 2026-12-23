"""KPIs and events of a track: schema, cross-checks, and the validate_dir hook."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
import validate_planning_script as vp
import yaml
from helpers import VALID_FILES, VALID_LEDGER, error_codes, write_planning
from helpers.schema_files import (
    UNPARSEABLE_YAML,
    Edit,
    all_of,
    assert_agrees_with_jsonschema,
    edited,
    ref_codes,
    ref_example,
)
from jsonschema import Draft202012Validator

SCHEMA: dict[str, Any] = json.loads(vp.METRICS_SCHEMA_PATH.read_text("utf-8"))
REF = vp.METRICS_SCHEMA_PATH.parents[1] / "measurement.md"

BUSINESS_CASE: dict[str, Any] = {
    "north_star": "weekly orders per active shop",
    "input_metrics": ["checkout completion rate", "repeat purchase rate"],
    "omtm": "first order within 7 days",
}

VALID: dict[str, Any] = {
    "version": 1,
    "kpis": [
        {
            "id": "kpi-guest-completion",
            "formula": "count(checkout_completed) / count(checkout_started)",
            "metric_ref": "checkout completion rate",
            "segment": "guests on mobile web",
            "target": ">= 62% within 4 weeks",
            "kill_threshold": 0.45,
            "due": "H2",
        },
        {
            "id": "kpi-weekly-orders",
            "formula": "count(checkout_completed) per shop and week",
            "metric_ref": "weekly orders per active shop",
            "segment": "all shops",
            "target": None,
            "kill_threshold": 0,
            "due": "H1",
        },
    ],
    "events": [
        {
            "name": "checkout_started",
            "trigger": "a guest opens the checkout",
            "properties": {},
            "pii_class": "none",
            "feeds_kpi": ["kpi-guest-completion"],
            "due": "H2",
        },
        {
            "name": "checkout_completed",
            "trigger": "the payment is accepted",
            "properties": {"order_value": "number", "is_guest": "boolean"},
            "pii_class": "pseudonymous",
            "feeds_kpi": ["kpi-guest-completion", "kpi-weekly-orders"],
            "due": "H1",
        },
    ],
}


def _edited(edit: Edit) -> dict[str, Any]:
    return edited(VALID, edit)


def _kpi(field: str, value: object, index: int = 0) -> Edit:
    return lambda data: data["kpis"][index].update({field: value})


def _event(field: str, value: object, index: int = 0) -> Edit:
    return lambda data: data["events"][index].update({field: value})


def _drop(section: str, field: str) -> Edit:
    return lambda data: data[section][0].pop(field)


def _write_backlog(area: Path, postures: dict[str, str]) -> None:
    backlog = {"version": 1, "postures": postures, "decisions": []}
    text = yaml.safe_dump(backlog)
    (area.parents[1] / vp.DECISIONS_NAME).write_text(text, "utf-8")


def _write_business_case(area: Path, data: object) -> None:
    text = yaml.safe_dump(data)
    (area.parent / "business" / vp.BUSINESS_CASE_NAME).write_text(text, "utf-8")


@pytest.fixture
def area(tmp_path: Path) -> Path:
    """A requirements area with a business case, on a greenfield track."""
    track = tmp_path / "docs" / "rr" / "0.1"
    path = track / "requirements"
    path.mkdir(parents=True)
    (track / "business").mkdir()
    _write_business_case(path, BUSINESS_CASE)
    _write_backlog(path, {"0.1": "greenfield"})
    return path


def _check_text(area: Path, text: str) -> list[vp.Issue]:
    (area / vp.METRICS_NAME).write_text(text, "utf-8")
    return vp.check_metrics(area)


def _check(area: Path, data: object) -> list[vp.Issue]:
    return _check_text(area, yaml.safe_dump(data, sort_keys=False))


def _found(issues: list[vp.Issue]) -> list[tuple[str, str, str | None]]:
    return [(issue.severity, issue.code, issue.item_id) for issue in issues]


def test_valid_file_has_no_issues(area: Path):
    assert _check(area, VALID) == []


def test_file_without_entries_needs_nothing_else(area: Path):
    """No posture and no business case is fine until there is a KPI."""
    (area.parents[1] / vp.DECISIONS_NAME).unlink()
    (area.parent / "business" / vp.BUSINESS_CASE_NAME).unlink()
    assert _check(area, {"version": 1, "kpis": [], "events": []}) == []


_KPI_FIELDS = (
    "id",
    "formula",
    "metric_ref",
    "segment",
    "target",
    "kill_threshold",
    "due",
)
_EVENT_FIELDS = ("name", "trigger", "properties", "pii_class", "feeds_kpi", "due")
_KPI_ID = "^kpi-[a-z0-9]+(-[a-z0-9]+)*$"
_EVENT_NAME = "^[a-z][a-z0-9]*(_[a-z0-9]+)+$"
_PROPERTY_NAME = "^[a-z][a-z0-9]*(_[a-z0-9]+)*$"
_HORIZONS = "H0|H1|H2|H3|B0|B1|B2|B3|B4"

# field of the first KPI -> (bad value, message after the field path)
_BAD_KPI_VALUES: dict[str, tuple[str, object, str]] = {
    "blank-formula": ("formula", " ", "must match \\S, got ' '"),
    "null-segment": ("segment", None, "must be string, got null"),
    "metric-ref-is-a-list": ("metric_ref", ["a"], "must be string, got a list"),
    "target-is-a-list": (
        "target",
        [1],
        "must be string or number or null, got a list",
    ),
    "target-is-a-boolean": (
        "target",
        True,
        "must be string or number or null, got true (quote it)",
    ),
    "blank-kill-threshold": ("kill_threshold", "", "must match \\S, got ''"),
    "unknown-due": ("due", "H9", f"must be {_HORIZONS}, got 'H9'"),
}

# field of the first event -> (bad value, path after the field, message)
_BAD_EVENT_VALUES: dict[str, tuple[str, object, str, str]] = {
    "blank-trigger": ("trigger", " ", "", "must match \\S, got ' '"),
    "properties-is-a-list": (
        "properties",
        ["order_value"],
        "",
        "must be object, got a list",
    ),
    "property-name-in-camel-case": (
        "properties",
        {"orderValue": "number"},
        "",
        f"field name must match {_PROPERTY_NAME}, got 'orderValue'",
    ),
    "unknown-property-type": (
        "properties",
        {"order_value": "money"},
        ".order_value",
        "must be string|number|boolean, got 'money'",
    ),
    "unknown-pii-class": (
        "pii_class",
        "low",
        "",
        "must be none|pseudonymous|personal|sensitive, got 'low'",
    ),
    "feeds-nothing": ("feeds_kpi", [], "", "must have at least 1 item(s)"),
    "feeds-is-text": (
        "feeds_kpi",
        "kpi-weekly-orders",
        "",
        "must be array, got 'kpi-weekly-orders'",
    ),
    "feeds-a-metric-name": (
        "feeds_kpi",
        ["checkout completion rate"],
        "[0]",
        f"must match {_KPI_ID}, got 'checkout completion rate'",
    ),
    "unknown-due": ("due", "later", "", f"must be {_HORIZONS}, got 'later'"),
}

# id -> (edit, message, item_id)
_SCHEMA_CASES: dict[str, tuple[Edit, str, str | None]] = {
    **{
        f"kpi-{name}": (
            _kpi(field, value),
            f"kpis[0].{field}: {message}",
            "kpi-guest-completion",
        )
        for name, (field, value, message) in _BAD_KPI_VALUES.items()
    },
    **{
        f"event-{name}": (
            _event(field, value),
            f"events[0].{field}{path}: {message}",
            "checkout_started",
        )
        for name, (field, value, path, message) in _BAD_EVENT_VALUES.items()
    },
    **{
        f"kpi-id-{value}": (
            _kpi("id", value),
            f"kpis[0].id: must match {_KPI_ID}, got {value!r}",
            value,
        )
        for value in ("guest-completion", "kpi-", "kpi-Guest", "kpi_guest")
    },
    **{
        f"event-name-{value}": (
            _event("name", value),
            f"events[0].name: must match {_EVENT_NAME}, got {value!r}",
            value,
        )
        for value in ("checkout", "checkoutStarted", "checkout-started")
    },
    **{
        f"kpi-without-{field}": (
            _drop("kpis", field),
            f"kpis[0]: missing required field {field!r}",
            None if field == "id" else "kpi-guest-completion",
        )
        for field in _KPI_FIELDS
    },
    **{
        f"event-without-{field}": (
            _drop("events", field),
            f"events[0]: missing required field {field!r}",
            None if field == "name" else "checkout_started",
        )
        for field in _EVENT_FIELDS
    },
    **{
        f"without-{field}": (
            lambda data, field=field: data.pop(field),
            f"missing required field {field!r}",
            None,
        )
        for field in ("version", "kpis", "events")
    },
    "extra-kpi-field": (
        _kpi("owner", "ana"),
        "kpis[0]: unknown field 'owner'",
        "kpi-guest-completion",
    ),
    "extra-event-field": (
        _event("code", "cart.ts"),
        "events[0]: unknown field 'code'",
        "checkout_started",
    ),
    "extra-top-field": (
        lambda data: data.update({"track": "0.1"}),
        "unknown field 'track'",
        None,
    ),
    "other-version": (
        lambda data: data.update({"version": 2}),
        "version: must be 1, got 2",
        None,
    ),
    "kpi-is-text": (
        lambda data: data["kpis"].append("kpi-x"),
        "kpis[2]: must be object, got 'kpi-x'",
        None,
    ),
}


@pytest.mark.parametrize("case", _SCHEMA_CASES.values(), ids=_SCHEMA_CASES.keys())
def test_schema_violation_is_reported(area: Path, case: tuple[Edit, str, str | None]):
    edit, message, item_id = case
    assert _check(area, _edited(edit)) == [
        vp.Issue.error("METRICS_SCHEMA", f"metrics.yaml {message}", item_id)
    ]


def test_schema_issues_come_alone(area: Path):
    edits = all_of(_kpi("segment", None), _kpi("metric_ref", "revenue", 1))
    assert _found(_check(area, _edited(edits))) == [
        ("error", "METRICS_SCHEMA", "kpi-guest-completion")
    ]


@pytest.mark.parametrize(
    "content", UNPARSEABLE_YAML.values(), ids=UNPARSEABLE_YAML.keys()
)
def test_unparseable_yaml_is_one_parse_issue(area: Path, content: bytes):
    (area / vp.METRICS_NAME).write_bytes(content)
    issues = vp.check_metrics(area)
    assert _found(issues) == [("error", "METRICS_PARSE", None)]
    assert issues[0].message.startswith("metrics.yaml is not valid YAML: ")


def test_parse_issue_says_what_is_wrong(area: Path):
    assert "while parsing" in _check_text(area, "kpis: [")[0].message


# --- rules the schema cannot express ---------------------------------------

# id -> (edit, code, item_id, message fragment)
_CROSS_CHECK_CASES: dict[str, tuple[Edit, str, str, str]] = {
    "unresolved-metric-ref": (
        _kpi("metric_ref", "revenue"),
        "METRICS_REF",
        "kpi-guest-completion",
        "metric_ref 'revenue' is not the north_star",
    ),
    "metric-ref-in-other-case": (
        _kpi("metric_ref", "Checkout completion rate"),
        "METRICS_REF",
        "kpi-guest-completion",
        "of business-case.yaml",
    ),
    "duplicate-kpi-id": (
        lambda data: data["kpis"].extend([data["kpis"][1]] * 2),
        "METRICS_DUPLICATE_ID",
        "kpi-weekly-orders",
        "used by 3 entries",
    ),
    "duplicate-event-name": (
        lambda data: data["events"].append(data["events"][1]),
        "METRICS_DUPLICATE_ID",
        "checkout_completed",
        "used by 2 entries",
    ),
    "unknown-kpi-fed": (
        _event("feeds_kpi", ["kpi-guest-completion", "kpi-gone"]),
        "METRICS_FEEDS",
        "checkout_started",
        "feeds_kpi kpi-gone is not in kpis",
    ),
    "no-threshold": (
        _kpi("kill_threshold", None, 1),
        "METRICS_THRESHOLD",
        "kpi-weekly-orders",
        "needs a target or a kill_threshold",
    ),
    "kpi-due-of-other-posture": (
        _kpi("due", "B2"),
        "METRICS_DUE",
        "kpi-guest-completion",
        "due must be H0|H1|H2|H3 on greenfield track 0.1, got B2",
    ),
    "event-due-of-other-posture": (
        _event("due", "B0"),
        "METRICS_DUE",
        "checkout_started",
        "due must be H0|H1|H2|H3 on greenfield track 0.1, got B0",
    ),
    "event-later-than-its-first-kpi": (
        _event("due", "H2", 1),
        "METRICS_DUE",
        "checkout_completed",
        "due H2 is later than H1 of kpi-weekly-orders",
    ),
}


@pytest.mark.parametrize(
    "case", _CROSS_CHECK_CASES.values(), ids=_CROSS_CHECK_CASES.keys()
)
def test_cross_check_is_reported(area: Path, case: tuple[Edit, str, str, str]):
    edit, code, item_id, fragment = case
    issues = _check(area, _edited(edit))
    assert _found(issues) == [("error", code, item_id)]
    assert fragment in issues[0].message


def test_every_cross_check_issue_is_reported(area: Path):
    edits = all_of(
        _kpi("metric_ref", "revenue"),
        _kpi("due", "B1"),
        _kpi("kill_threshold", None, 1),
        _event("feeds_kpi", ["kpi-gone"]),
    )
    assert sorted(i.code for i in _check(area, _edited(edits))) == [
        "METRICS_DUE",
        "METRICS_FEEDS",
        "METRICS_REF",
        "METRICS_THRESHOLD",
    ]


def test_kpis_without_events_are_checked(area: Path):
    kpi = {**VALID["kpis"][0], "metric_ref": "revenue"}
    issues = _check(area, {"version": 1, "kpis": [kpi], "events": []})
    assert _found(issues) == [("error", "METRICS_REF", "kpi-guest-completion")]


def test_events_without_kpis_need_a_posture_but_no_business_case(area: Path):
    (area.parents[1] / vp.DECISIONS_NAME).unlink()
    (area.parent / "business" / vp.BUSINESS_CASE_NAME).unlink()
    event = VALID["events"][0]
    issues = _check(area, {"version": 1, "kpis": [], "events": [event]})
    assert _found(issues) == [
        ("error", "METRICS_FEEDS", "checkout_started"),
        ("error", "METRICS_POSTURE", None),
    ]


def test_each_event_with_a_wrong_due_is_reported(area: Path):
    edits = all_of(_event("due", "B0"), _event("due", "H2", 1))
    assert _found(_check(area, _edited(edits))) == [
        ("error", "METRICS_DUE", "checkout_started"),
        ("error", "METRICS_DUE", "checkout_completed"),
    ]


@pytest.mark.parametrize("last", [0, 1])
def test_earliest_kpi_counts_wherever_it_is_listed(area: Path, last: int):
    ids = [VALID["kpis"][1 - last]["id"], VALID["kpis"][last]["id"]]
    edits = all_of(_event("feeds_kpi", ids, 1), _event("due", "H2", 1))
    issues = _check(area, _edited(edits))
    assert _found(issues) == [("error", "METRICS_DUE", "checkout_completed")]
    assert "H1 of kpi-weekly-orders" in issues[0].message


def test_event_may_be_due_before_its_kpis(area: Path):
    assert _check(area, _edited(_event("due", "H0", 1))) == []


@pytest.mark.parametrize("value", [0, 0.0, "0"])
def test_zero_counts_as_a_threshold(area: Path, value: object):
    assert _check(area, _edited(_kpi("kill_threshold", value, 1))) == []


@pytest.mark.parametrize("value", [0, ">= 62%"])
def test_target_alone_is_enough(area: Path, value: object):
    edits = all_of(_kpi("target", value), _kpi("kill_threshold", None))
    assert _check(area, _edited(edits)) == []


@pytest.mark.parametrize(
    ("event_due", "codes"), [("B0", set()), ("B2", set()), ("B3", {"METRICS_DUE"})]
)
def test_guardrail_on_a_brownfield_track(area: Path, event_due: str, codes: set[str]):
    _write_backlog(area, {"0.1": "brownfield"})
    guardrail = {**VALID["kpis"][1], "due": "B2"}
    event = {**VALID["events"][1], "feeds_kpi": [guardrail["id"]], "due": event_due}
    issues = _check(area, {"version": 1, "kpis": [guardrail], "events": [event]})
    assert error_codes(issues) == codes


# --- the business case -----------------------------------------------------


@pytest.mark.parametrize(
    "metric",
    [
        "weekly orders per active shop",
        "repeat purchase rate",
        "first order within 7 days",
    ],
    ids=["north-star", "input-metric", "omtm"],
)
def test_metric_ref_resolves_to_each_kind_of_metric(area: Path, metric: str):
    assert _check(area, _edited(_kpi("metric_ref", f" {metric}\n"))) == []


def test_metric_names_of_the_business_case_are_trimmed(area: Path):
    north_star, inputs = BUSINESS_CASE["north_star"], BUSINESS_CASE["input_metrics"]
    padded = {
        "north_star": f"{north_star}\n",
        "input_metrics": [f" {name} " for name in inputs],
    }
    _write_business_case(area, padded)
    assert _check(area, VALID) == []


@pytest.mark.parametrize(
    "business_case",
    [
        {**BUSINESS_CASE, "omtm": None},
        {**BUSINESS_CASE, "omtm": ["first order within 7 days"]},
        {key: BUSINESS_CASE[key] for key in ("north_star", "input_metrics")},
    ],
    ids=["null", "list", "absent"],
)
def test_omtm_that_is_not_text_is_no_metric(area: Path, business_case: dict[str, Any]):
    _write_business_case(area, business_case)
    assert _check(area, VALID) == []
    edit = _kpi("metric_ref", "first order within 7 days")
    assert error_codes(_check(area, _edited(edit))) == {"METRICS_REF"}


@pytest.mark.parametrize(
    "inputs",
    [None, 3, "checkout completion rate", {"checkout completion rate": 1}],
    ids=["null", "number", "text", "map"],
)
def test_input_metrics_that_are_not_a_list_hold_no_metric(area: Path, inputs: object):
    _write_business_case(area, {**BUSINESS_CASE, "input_metrics": inputs})
    assert _found(_check(area, VALID)) == [
        ("error", "METRICS_REF", "kpi-guest-completion")
    ]


@pytest.mark.parametrize(
    ("content", "fragment"),
    [
        (None, "business-case.yaml is required"),
        (b"- a list\n", "business-case.yaml must be a mapping"),
        (UNPARSEABLE_YAML["bad-utf8"], "business-case.yaml is not valid YAML"),
    ],
    ids=["missing", "list", "bad-utf8"],
)
def test_unreadable_business_case_is_one_issue(
    area: Path, content: bytes | None, fragment: str
):
    path = area.parent / "business" / vp.BUSINESS_CASE_NAME
    path.unlink() if content is None else path.write_bytes(content)
    issues = _check(area, VALID)
    assert _found(issues) == [("error", "METRICS_REF", None)]
    assert fragment in issues[0].message


def test_name_that_is_not_text_is_named_in_an_issue(area: Path):
    """Unquoted ``rate: buyers who order twice`` is a mapping in yaml."""
    north_star, inputs = BUSINESS_CASE["north_star"], BUSINESS_CASE["input_metrics"]
    entries = [*inputs, {"rate": "buyers who order twice"}]
    _write_business_case(area, {"north_star": north_star, "input_metrics": entries})
    assert _check(area, VALID) == []
    issues = _check(area, _edited(_kpi("metric_ref", "rate: buyers who order twice")))
    assert _found(issues) == [
        ("error", "METRICS_REF", "kpi-guest-completion"),
        ("error", "METRICS_REF", None),
    ]
    assert issues[1].message == (
        "input_metrics[2] of business-case.yaml must be text, got a mapping (quote it)"
    )


def test_every_name_that_is_not_text_is_named(area: Path):
    names = {"north_star": ["a"], "omtm": False, "input_metrics": [2026, None]}
    _write_business_case(area, names)
    kpi = {**VALID["kpis"][0], "metric_ref": "2026"}
    issues = _check(area, {"version": 1, "kpis": [kpi], "events": []})
    assert [issue.item_id for issue in issues] == [kpi["id"], None, None, None]
    assert [issue.message for issue in issues[1:]] == [
        f"{field} of business-case.yaml must be text, got {shown} (quote it)"
        for field, shown in (
            ("north_star", "a list"),
            ("omtm", "false"),
            ("input_metrics[0]", "2026"),
        )
    ]


def test_long_metric_ref_is_cut_in_the_message(area: Path):
    issues = _check(area, _edited(_kpi("metric_ref", "x" * 5000)))
    assert len(issues[0].message) < 250


# --- the posture in decisions.yaml -----------------------------------------


def test_track_without_posture_is_one_issue(area: Path):
    _write_backlog(area, {"0.2": "greenfield"})
    issues = _check(area, VALID)
    assert _found(issues) == [("error", "METRICS_POSTURE", None)]
    assert "track 0.1 has no entry in postures" in issues[0].message


def test_absent_backlog_is_a_missing_posture(area: Path):
    (area.parents[1] / vp.DECISIONS_NAME).unlink()
    assert _found(_check(area, VALID)) == [("error", "METRICS_POSTURE", None)]


@pytest.mark.parametrize("text", ["postures: [", "postures: {}\n"])
def test_broken_backlog_is_reported_once(area: Path, text: str):
    """check_decisions reports it; the due checks wait, the others still run."""
    (area.parents[1] / vp.DECISIONS_NAME).write_text(text, "utf-8")
    assert _check(area, _edited(_kpi("due", "B2"))) == []
    issues = _check(area, _edited(_kpi("metric_ref", "revenue")))
    assert error_codes(issues) == {"METRICS_REF"}


# --- where the file is looked up -------------------------------------------


def test_absent_file_has_no_issues(area: Path):
    assert vp.check_metrics(area) == []


def test_other_areas_and_layouts_are_not_checked(area: Path, tmp_path: Path):
    elsewhere = tmp_path / "0.1" / "requirements"
    elsewhere.mkdir(parents=True)
    for path in (area.parent / "business", area.parents[1] / "slices", elsewhere):
        path.mkdir(exist_ok=True)
        (path / vp.METRICS_NAME).write_text("broken", "utf-8")
        assert vp.check_metrics(path) == []


def test_relative_area_dir_finds_every_file(
    area: Path, monkeypatch: pytest.MonkeyPatch
):
    edits = all_of(_kpi("metric_ref", "revenue"), _event("due", "H2", 1))
    issues = _check(area, _edited(edits))
    assert [issue.code for issue in issues] == ["METRICS_REF", "METRICS_DUE"]
    monkeypatch.chdir(area)
    assert vp.check_metrics(Path()) == issues


def test_dir_below_the_area_finds_the_file(area: Path):
    (area / "_state").mkdir()
    (area / "_state" / "status.yaml").write_text("levels: {}\n", "utf-8")
    _check_text(area, "broken")
    assert error_codes(vp.check_metrics(area / "_state")) == {"METRICS_SCHEMA"}


def test_validate_dir_reports_metrics_of_a_stale_area(area: Path):
    """A stale cascade doc stops the other checks, not this one."""
    (area / "prd.yaml").write_text("items: []\n", "utf-8")
    _check_text(area, "broken")
    assert error_codes(vp.validate_dir(area)) == {"STALE_FORMAT", "METRICS_SCHEMA"}


def test_validate_dir_reports_metrics_from_requirements_only(tmp_path: Path):
    track = tmp_path / "docs" / "rr" / "0.1"
    discovery = {k: v for k, v in VALID_FILES.items() if k != "prd.md"}
    business = write_planning(track / "business", discovery, ledger=VALID_LEDGER)
    area = write_planning(
        track / "requirements", {"prd.md": VALID_FILES["prd.md"]}, write_json=False
    )
    before = {path: vp.validate_dir(path) for path in (business, area)}
    _write_business_case(area, BUSINESS_CASE)
    _write_backlog(area, {"0.1": "greenfield"})

    _check(area, VALID)
    assert {path: vp.validate_dir(path) for path in before} == before

    _check(area, _edited(_kpi("metric_ref", "revenue")))
    assert vp.validate_dir(business) == before[business]
    after = vp.validate_dir(area)
    assert [i for i in after if i.code != "METRICS_REF"] == before[area]
    assert len(after) == len(before[area]) + 1


# --- the ref, the schema and the checker agree ------------------------------


def test_example_in_the_ref_passes(area: Path):
    _write_backlog(area, {"0.1": "brownfield"})
    example = yaml.safe_load(ref_example(REF))
    names = sorted({kpi["metric_ref"] for kpi in example["kpis"]})
    _write_business_case(area, {"north_star": names[0], "input_metrics": names[1:]})
    assert _check_text(area, ref_example(REF)) == []


def test_ref_names_every_field():
    text = REF.read_text("utf-8")
    for entry, header in (("kpi", "KPI field"), ("event", "Event field")):
        table = text.split(f"| {header} |", 1)[1].split("\n\n", 1)[0]
        fields = re.findall(r"^\| `(\w+)` \|", table, re.M)
        assert fields == list(SCHEMA["$defs"][entry]["properties"])


def test_ref_defines_every_pii_class():
    text = REF.read_text("utf-8")
    for name in SCHEMA["$defs"]["event"]["properties"]["pii_class"]["enum"]:
        assert f"| `{name}` |" in text


def test_ref_names_every_code():
    codes = {code for _, code, _, _ in _CROSS_CHECK_CASES.values()}
    codes |= {"METRICS_PARSE", "METRICS_SCHEMA", "METRICS_POSTURE"}
    assert codes == ref_codes(REF, "METRICS")


def test_schema_horizons_match_the_horizon_sets():
    horizons = [h for group in vp.HORIZONS_BY_POSTURE.values() for h in group]
    assert SCHEMA["$defs"]["horizon"]["enum"] == horizons


def test_schema_file_is_a_valid_json_schema():
    Draft202012Validator.check_schema(SCHEMA)


_AGREEMENT_DATA: dict[str, object] = {
    "valid": VALID,
    "null": None,
    "empty": {},
    **{name: _edited(case[0]) for name, case in _SCHEMA_CASES.items()},
}


@pytest.mark.parametrize("data", _AGREEMENT_DATA.values(), ids=_AGREEMENT_DATA.keys())
def test_checker_agrees_with_jsonschema(data: object):
    assert_agrees_with_jsonschema(data, SCHEMA)
