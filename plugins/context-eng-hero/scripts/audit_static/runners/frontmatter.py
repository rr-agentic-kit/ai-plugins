from __future__ import annotations

from audit_static.models import AuditContext, CheckResult
from audit_static.report import check

FM_DELIMITERS = "static.frontmatter.delimiters"
FM_PARSEABLE = "static.frontmatter.parseable"
OPTIONAL_FM_TYPES = frozenset(
    {
        "workflow",
        "skill-readme",
        "ref-file",
        "inline-executor",
        "acronyms",
        "glossary",
        "unknown",
    }
)


def _optional_frontmatter_results(label: str) -> list[CheckResult]:
    return [
        check(FM_DELIMITERS, "critical", True, f"{label}: frontmatter optional"),
        check(FM_PARSEABLE, "critical", True, f"{label}: no frontmatter required"),
    ]


def run_frontmatter(ctx: AuditContext) -> list[CheckResult]:
    if ctx.artifact_type in OPTIONAL_FM_TYPES and not ctx.has_fm:
        return _optional_frontmatter_results(ctx.artifact_type)

    delimiter_ok = ctx.has_fm and ctx.fm_err not in (
        "missing opening --- delimiter",
        "missing closing --- delimiter",
    )
    return [
        check(
            FM_DELIMITERS,
            "critical",
            delimiter_ok,
            (
                "bounded by --- lines"
                if delimiter_ok
                else (ctx.fm_err or "no frontmatter")
            ),
        ),
        check(
            FM_PARSEABLE,
            "critical",
            ctx.fm is not None,
            ("YAML parsed" if ctx.fm is not None else (ctx.fm_err or "unparseable")),
        ),
    ]
