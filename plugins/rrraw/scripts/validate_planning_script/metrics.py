"""KPIs and events of a track: ``docs/rr/{track}/requirements/metrics.yaml``.

The schema file owns the format. This module adds the rules that compare two
places: a KPI with the business case, an event with the KPIs it feeds, and both
with the track's posture.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .constants import (
    BUSINESS_CASE_NAME,
    DECISIONS_NAME,
    HORIZONS_BY_POSTURE,
    METRICS_NAME,
    METRICS_SCHEMA_PATH,
    REQUIREMENTS_DIR,
)
from .decisions import due_problem, load_decisions, rr_dir_for
from .models import Issue
from .schema_check import show_value
from .workspace import load_business_case, phase_name, phase_root
from .yaml_file import SchemaFile, duplicate_id_issues

type Entry = dict[str, Any]

_METRICS_FILE = SchemaFile(
    name=METRICS_NAME,
    schema_path=METRICS_SCHEMA_PATH,
    parse_code="METRICS_PARSE",
    schema_code="METRICS_SCHEMA",
    id_fields={"kpis": "id", "events": "name"},
)


def _check_thresholds(kpis: list[Entry]) -> list[Issue]:
    return [
        Issue.error(
            "METRICS_THRESHOLD", "needs a target or a kill_threshold", kpi["id"]
        )
        for kpi in kpis
        if kpi["target"] is None and kpi["kill_threshold"] is None
    ]


def _metric_fields(business_case: dict[str, Any]) -> dict[str, object]:
    """Field -> metric name; only text is a name, and null means unused."""
    inputs = business_case.get("input_metrics")
    return {
        "north_star": business_case.get("north_star"),
        "omtm": business_case.get("omtm"),
        **{
            f"input_metrics[{index}]": value
            for index, value in enumerate(inputs if isinstance(inputs, list) else ())
        },
    }


def _check_metric_refs(kpis: list[Entry], area: Path) -> list[Issue]:
    if not kpis:
        return []
    business_case, load_issues = load_business_case(area)
    if business_case is None:  # one cause, so one issue and not one per KPI
        return [
            Issue.error("METRICS_REF", f"cannot check metric_ref: {issue.message}")
            for issue in load_issues
        ]
    fields = _metric_fields(business_case)
    names = {value.strip() for value in fields.values() if isinstance(value, str)}
    unresolved = [
        Issue.error(
            "METRICS_REF",
            f"metric_ref {show_value(kpi['metric_ref'])} is not the north_star, an "
            f"input_metrics entry or the omtm of {BUSINESS_CASE_NAME}",
            kpi["id"],
        )
        for kpi in kpis
        if kpi["metric_ref"].strip() not in names
    ]
    return unresolved + (_unreadable_names(fields) if unresolved else [])


def _unreadable_names(fields: dict[str, object]) -> list[Issue]:
    """Why a name that is in the file may not resolve: ``a: b`` is a mapping."""
    return [
        Issue.error(
            "METRICS_REF",
            f"{field} of {BUSINESS_CASE_NAME} must be text, got {show_value(value)} "
            "(quote it)",
        )
        for field, value in fields.items()
        if value is not None and not isinstance(value, str)
    ]


def _check_feeds(kpis: list[Entry], events: list[Entry]) -> list[Issue]:
    known = {kpi["id"] for kpi in kpis}
    return [
        Issue.error(
            "METRICS_FEEDS", f"feeds_kpi {kpi_id} is not in kpis", event["name"]
        )
        for event in events
        for kpi_id in event["feeds_kpi"]
        if kpi_id not in known
    ]


def _check_event_order(
    kpis: list[Entry], events: list[Entry], horizons: tuple[str, ...]
) -> list[Issue]:
    """An event is due no later than the first KPI that needs it."""
    order = {horizon: position for position, horizon in enumerate(horizons)}
    kpi_due = {kpi["id"]: kpi["due"] for kpi in kpis if kpi["due"] in order}
    issues: list[Issue] = []
    for event in events:
        fed = [kpi_id for kpi_id in event["feeds_kpi"] if kpi_id in kpi_due]
        if not fed or event["due"] not in order:
            continue
        first = min(fed, key=lambda kpi_id: order[kpi_due[kpi_id]])
        if order[event["due"]] > order[kpi_due[first]]:
            message = (
                f"due {event['due']} is later than {kpi_due[first]} of {first}, "
                "which it feeds"
            )
            issues.append(Issue.error("METRICS_DUE", message, event["name"]))
    return issues


def _check_due(kpis: list[Entry], events: list[Entry], area: Path) -> list[Issue]:
    rr, track = area.parent.parent, area.parent.name
    backlog, backlog_issues = load_decisions(rr)
    if backlog_issues:  # check_decisions reports them
        return []
    posture = backlog["postures"].get(track) if backlog else None
    if posture is None:
        message = f"track {track} has no entry in postures of {DECISIONS_NAME}"
        return [Issue.error("METRICS_POSTURE", message)]
    named = [(kpi["id"], kpi["due"]) for kpi in kpis]
    named += [(event["name"], event["due"]) for event in events]
    wrong_set = [
        Issue.error("METRICS_DUE", problem, name)
        for name, due in named
        if (problem := due_problem(due, posture, track)) is not None
    ]
    return wrong_set + _check_event_order(kpis, events, HORIZONS_BY_POSTURE[posture])


def check_metrics(planning_dir: Path) -> list[Issue]:
    """Validate the track's KPIs and events from its requirements area.

    No file is fine: it is created with the first KPI. Schema errors come alone,
    because the other checks need well-formed entries.
    """
    area = phase_root(planning_dir.resolve())
    if rr_dir_for(area) is None or phase_name(area) != REQUIREMENTS_DIR:
        return []
    data, issues = _METRICS_FILE.load(area / METRICS_NAME)
    if data is None:
        return issues
    kpis, events = data["kpis"], data["events"]
    if not kpis and not events:
        return []
    return [
        *duplicate_id_issues("METRICS_DUPLICATE_ID", (kpi["id"] for kpi in kpis)),
        *duplicate_id_issues(
            "METRICS_DUPLICATE_ID", (event["name"] for event in events)
        ),
        *_check_thresholds(kpis),
        *_check_metric_refs(kpis, area),
        *_check_feeds(kpis, events),
        *_check_due(kpis, events, area),
    ]
