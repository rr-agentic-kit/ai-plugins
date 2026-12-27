"""Regexes, enums, path constants."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TypeGuard

DISCOVERY_STEMS: tuple[str, ...] = ("executive-summary", "mrd", "brd")
PLAN_STEMS: tuple[str, ...] = ("prd",)
# Requirement leaves a long PRD may hold apart from its spine: prd/requirements.md.
SPLIT_LEAVES_NAME = "requirements.md"
DOC_STEMS: tuple[str, ...] = (*DISCOVERY_STEMS, *PLAN_STEMS)
# Legacy stem accepted on read / migrate; writers emit DOC_STEMS only.
LEGACY_DOC_STEMS: dict[str, str] = {"exec-summary": "executive-summary"}
DOCS_ROOT_NAME = "docs"
RR_DIR = "rr"
TASKS_DIR = "tasks"
SLICES_DIR = "slices"
INBOX_DIR = "inbox"
STATUS_NAME = "status.yaml"
# Areas under ``docs/rr/{track}/``: named by artifact, not by the writing skill.
BUSINESS_DIR = "business"
REQUIREMENTS_DIR = "requirements"
SOLUTION_DIR = "solution"
STATE_DIR = "_state"
# Legacy names: read during the migration window, never written.
RRR_STATUS_NAME = "rrr-status.yaml"
DISCOVERY_DIR = "discovery"
PLAN_DIR = "plan"
LEGACY_PLANS_DIR = "plans"
LEGACY_PLANNING_DIR = "planning"
YAML_SKIP_KEYS = frozenset(
    {
        "title",
        "body",
        "doc_type",
        "version",
        "created",
        "traces_from",
        "item_index",
        "track",
        "doc_rev",
        "maturity",
        "pins",
    }
)
CANONICAL_KEY_ORDER: tuple[str, ...] = (
    "parent",
    "kind",
    "spec",
    "status",
    "priority",
    "tag",
    "goal-type",
    "reach",
    "impact",
    "confidence",
    "effort",
    "moscow",
    "kano",
    "rationale",
    "supersedes",
    "superseded-by",
)
EM_DASH = "\u2014"
NATIVE_INDEX_COL: dict[str, str] = {
    "executive-summary": "MoSCoW",
    "mrd": "Kano",
    "brd": "MoSCoW",
    "prd": "RICE",
}

PREFIX_TO_DOC: dict[str, str] = {
    "ES": "executive-summary",
    "MRD": "mrd",
    "BRD": "brd",
    "PRD": "prd",
}

DOC_TO_PREFIX: dict[str, str] = {v: k for k, v in PREFIX_TO_DOC.items()}
PREFIX_LEVEL: dict[str, int] = {"ES": 0, "MRD": 1, "BRD": 2, "PRD": 3}
DOC_METHOD: dict[str, str] = {
    "executive-summary": "moscow",
    "mrd": "kano",
    "brd": "moscow",
    "prd": "rice",
}

HEADING_RE = re.compile(r"^(#{2,4}) (ES|MRD|BRD|PRD)-(\d+(?:\.\d+)?): (.+)$")
LIST_META_RE = re.compile(r"^- \*\*([^*\n]+):\*\* ([^\n]+)$")
INLINE_KEY_RE = re.compile(r"^_([a-z][a-z0-9-]*)_:\s*")
META_SPLIT_RE = re.compile(r"\s+\|\s+(?=_[a-z][a-z0-9-]*_:)")
BODY_QUOTE_RE = re.compile(r"^> ?(.*)$")
ATX_HEADING_RE = re.compile(r"^#{1,6} ")
ID_RE = re.compile(r"^(ES|MRD|BRD|PRD)-(\d+)(?:\.(\d+))?$")
RATIONALE_RE = re.compile(r"^r-\d{3,}$")
EVIDENCE_ID_RE = re.compile(r"^e-\d{3,}$")
LEDGER_NAME = "decision-ledger.yaml"
DECISIONS_NAME = "decisions.yaml"  # docs/rr/decisions.yaml, one per project
METRICS_NAME = "metrics.yaml"  # docs/rr/{track}/requirements/metrics.yaml
# Decision horizons in order, by the posture a track is recorded with.
HORIZONS_BY_POSTURE: dict[str, tuple[str, ...]] = {
    "greenfield": ("H0", "H1", "H2", "H3"),
    "brownfield": ("B0", "B1", "B2", "B3", "B4"),
}
ALL_HORIZONS: tuple[str, ...] = tuple(
    horizon for horizons in HORIZONS_BY_POSTURE.values() for horizon in horizons
)
# Frontmatter values of docs/rr/tasks/{slice_id}/{NNNN}.md.
TASK_KINDS: tuple[str, ...] = ("foundation", "ui", "other")
TASK_RISKS: tuple[str, ...] = ("low", "medium", "high")
# In order. SoT: skills/rr-builder/refs/slice-pipeline.md § Cursor persistence.
BUILDER_STAGES: tuple[str, ...] = (
    "prepare",
    "plan",
    "build",
    "refactor",
    "review",
    "step_validate",
    "ship",
    "pr_validate",
    "task_validate",
    "slice_validate",
    "delivered",
)
FLIP_KINDS = frozenset({"metric", "fact", "event"})
CONDITION_STRENGTHS = frozenset({"measurable", "observable", "vague"})
RATIONALE_DECISIONS = frozenset({"accept", "reject", "postpone", "pivot"})
RATIONALE_STATUSES = frozenset({"live", "invalidated", "superseded"})
EVIDENCE_STATUSES = frozenset({"supported", "refuted", "unknown", "superseded"})
METRIC_OPS = frozenset({"<", "<=", ">", ">=", "==", "!="})
QUEUE_STATUSES = frozenset({"open", "decided", "dismissed"})

CLOSED_KEYS = frozenset(CANONICAL_KEY_ORDER)
REQUIRED_KEYS = frozenset({"parent", "kind", "spec"})
YAML_KEY_MAP: dict[str, str] = {
    "Parent": "parent",
    "Kind": "kind",
    "Spec": "spec",
    "Status": "status",
    "Priority": "priority",
    "Tag": "tag",
    "Goal-type": "goal-type",
    "Reach": "reach",
    "Impact": "impact",
    "Confidence": "confidence",
    "Effort": "effort",
    "MoSCoW": "moscow",
    "Kano": "kano",
    "Rationale": "rationale",
    "Supersedes": "supersedes",
    "Superseded-by": "superseded-by",
}
KIND_VALUES = frozenset({"container", "leaf"})
SPEC_VALUES = frozenset({"idea", "draft", "ready", "deprecated"})
# Doc-level only (cascade frontmatter + status levels.<stem>) — not an item spec.
MATURITY_VALUES = frozenset({"code-extraction", "draft"})
MOSCOW_VALUES = frozenset({"Must", "Should", "Could", "Won't"})
KANO_VALUES = frozenset({"basic", "performance", "delighter"})
IMPACT_VALUES = frozenset({"0.25", "0.5", "1", "2", "3"})
CONFIDENCE_VALUES = frozenset({"low", "medium", "high"})
EFFORT_VALUES = frozenset({"S", "M", "L", "XL"})
# Point values of PRDs written before the T-shirt sizes: readable, never written.
# Any whole number, since a feature may hold the sum of its parts.
POINT_VALUE_RE = re.compile(r"[1-9]\d*")
GOAL_TYPE_VALUES = frozenset({"primary", "support"})
STATUS_VALUES = frozenset({"deferred", "selected", "in_progress", "delivered"})
PRIORITY_VALUES = frozenset({"P1", "P2", "P3"})
RICE_FACTOR_KEYS = frozenset({"reach", "impact", "confidence", "effort"})
NULL_SENTINELS = frozenset({"\u2014", "-", "\u2013", "\u2212", "null", ""})
JSON_ITEM_KEYS = frozenset(
    {
        "id",
        "parent",
        "kind",
        "spec",
        "status",
        "priority",
        "tag",
        "goal_type",
        "reach",
        "impact",
        "confidence",
        "effort",
        "supersedes",
        "superseded_by",
        "priority_method",
        "moscow",
        "kano",
        "rationale",
        "title",
        "doc",
    }
)

PLUGIN_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = PLUGIN_ROOT / "refs" / "planning" / "schemas" / "items.schema.json"
DECISIONS_SCHEMA_PATH = SCHEMA_PATH.with_name("decisions.schema.json")
METRICS_SCHEMA_PATH = SCHEMA_PATH.with_name("metrics.schema.json")
AGENT_CONFIG_PATH = PLUGIN_ROOT / "refs" / "planning" / "agent-config.md"

AGENT_PLAN_NAME = "agent.plan.md"
AGENT_PLAN_TEMPLATE_PATH = AGENT_CONFIG_PATH.with_name(AGENT_PLAN_NAME)
FUTURE_NAME = "future.md"
TECH_NAME = "tech.md"
LATER_NAME = "later.md"
INBOX_NAMES: tuple[str, ...] = (FUTURE_NAME, TECH_NAME, LATER_NAME)
# Areas that own cascade docs and a status.yaml (solution/ has none yet).
AREA_DIRS: tuple[str, ...] = (BUSINESS_DIR, REQUIREMENTS_DIR)
LEGACY_AREA_ALIASES: dict[str, str] = {
    DISCOVERY_DIR: BUSINESS_DIR,
    PLAN_DIR: REQUIREMENTS_DIR,
}
AREA_STEMS: dict[str, tuple[str, ...]] = {
    BUSINESS_DIR: DISCOVERY_STEMS,
    REQUIREMENTS_DIR: PLAN_STEMS,
}
AREA_OWNERS: dict[str, str] = {
    BUSINESS_DIR: "rr-discovery",
    REQUIREMENTS_DIR: "rr-requirements",
}
SESSION_STATE_NAME = "session-state.json"
ITEMS_NAME = "items.json"
RAW_HISTORY_NAME = "raw-history"
NOTES_SUFFIX = ".notes.yaml"
CHALLENGE_REPORT_SUFFIX = ".challenge.report.md"
BUSINESS_CASE_NAME = "business-case.yaml"
# Compact Plan handoff — required keys (omtm / positioning_angle optional).
BUSINESS_CASE_REQUIRED_FIELDS: frozenset[str] = frozenset(
    {
        "track",
        "docs",
        "product",
        "vision",
        "problem",
        "premises",
        "viability_verdict",
        "north_star",
        "input_metrics",
        "cost_position",
        "defensibility",
        "market_read",
        "beachhead_icp",
        "objectives",
        "stakeholders",
        "capabilities",
        "constraints",
        "non_goals",
        "gtm_motion",
        "open_holds",
        "artifact_refs",
        "ledger_pins",
    }
)
EXECUTE_SLICE_NAME = "execute-slice.yaml"  # legacy, one per plan/ dir
SLICE_NAME = "slice.yaml"  # docs/rr/slices/{slice_id}/slice.yaml
BRIEF_NAME = "brief.md"  # docs/rr/slices/{slice_id}/brief.md
TASK_SUMMARY_NAME = "task-summary.md"  # docs/rr/tasks/{slice_id}/task-summary.md
# Compact Execute kernel — required top-level keys when the file is present.
EXECUTE_SLICE_REQUIRED_FIELDS: frozenset[str] = frozenset(
    {
        "track",
        "docs",
        "product",
        "slice_id",
        "why",
        "capabilities",
        "constraints",
        "non_goals",
        "success_signal",
        "pins",
    }
)
# Pins added together; a kernel frozen before them has none of the three.
SLICE_SCOPE_PINS: tuple[str, ...] = ("horizon", "posture", "metrics")
CHALLENGE_STATUSES = frozenset({"dirty", "clean", "dirty-accepted"})
CHALLENGE_KEYS = ("challenge", "next_challenge")
MINT_EXCLUDED_KEYS = frozenset(
    {
        "claude_config_version",
        "mint_hash",
        "product_status",
        "challenge",
        "next_challenge",
        "discovery_complete",
        "owner",
    }
)
ROOT_SOT_FILENAMES: frozenset[str] = frozenset(
    {"CLAUDE.md", "AGENTS.md", "GEMINI.md", "CODEX.md", "CURSOR.md"}
)
PARENT_DOC: dict[str, str] = {
    "mrd": "executive-summary",
    "brd": "mrd",
    "prd": "brd",
}


def canonicalize_doc_stem(stem: str | None) -> str | None:
    """Map legacy stems to canonical DOC_STEMS; pass through known stems."""
    if stem is None:
        return None
    if stem in LEGACY_DOC_STEMS:
        return LEGACY_DOC_STEMS[stem]
    if stem in DOC_STEMS:
        return stem
    return stem


TRACK_DIR_RE = re.compile(r"^\d+\.\d+$")
SAFE_SLICE_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}")


def is_safe_slice_id(value: object) -> TypeGuard[str]:
    """True when value can name one directory under ``docs/rr/slices/``."""
    return (
        isinstance(value, str)
        and SAFE_SLICE_ID_RE.fullmatch(value) is not None
        and ".." not in value
    )


FRONTMATTER_RE = re.compile(r"^---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)
INJECTION_FENCE_RE = re.compile(r"```yaml\n(injection:.*?)\n```", re.DOTALL)
_CREATED_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_CREATED_TIME_RE = re.compile(r"^[T ]\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:?\d{2})?$")


_DATE_LEN = len("YYYY-MM-DD")


def matches_created_ts(value: str) -> bool:
    stamp = value.strip()
    if _CREATED_DATE_RE.fullmatch(stamp):
        return True
    if len(stamp) <= _DATE_LEN:
        return False
    return _CREATED_DATE_RE.fullmatch(stamp[:_DATE_LEN]) is not None and (
        _CREATED_TIME_RE.fullmatch(stamp[_DATE_LEN:]) is not None
    )


CREATED_TS_RE = _CREATED_DATE_RE
DEFAULT_TRACK = "0.1"
STUB_FRONTMATTER_KEYS = frozenset({"version", "traces_from"})
SUMMARY_SECTION = "summary status.yaml"
SETUP_SECTIONS: tuple[str, ...] = (
    "docs root",
    "rr directory",
    "layout migrate",
    "tasks directory",
    "business directory",
    "requirements directory",
    "root SoT load line",
    AGENT_PLAN_NAME,
    SUMMARY_SECTION,
    "business status.yaml",
    "requirements status.yaml",
    "cascade format",
    "cascade versioning",
)
FRONTMATTER_KEYS: tuple[str, ...] = (
    "doc_type",
    "track",
    "doc_rev",
    "pins",
    "created",
)
