from __future__ import annotations

from audit_static.models import AuditContext, CheckResult
from audit_static.report import check
from audit_static.runners.frontmatter import OPTIONAL_FM_TYPES

_MAX_LEN = 1024
_REC_LEN = 160


def run_description(ctx: AuditContext) -> list[CheckResult]:
    if ctx.artifact_type in OPTIONAL_FM_TYPES:
        return []

    desc = (ctx.fm or {}).get("description") or ""
    has_desc = bool(str(desc).strip())
    results = [
        check(
            "static.description.present",
            "critical",
            has_desc,
            "description set" if has_desc else "description missing or empty",
        )
    ]
    if ctx.artifact_type == "skill" and has_desc:
        ok_len = len(str(desc)) <= _MAX_LEN
        results.append(
            check(
                "static.description.max-length",
                "major",
                ok_len,
                f"length={len(str(desc))} (max {_MAX_LEN})",
            )
        )
    if ctx.artifact_type in {"skill", "command", "agent"} and has_desc:
        ok_rec = len(str(desc)) <= _REC_LEN
        results.append(
            check(
                "static.description.recommended-length",
                "minor",
                ok_rec,
                f"length={len(str(desc))} (recommended ≤{_REC_LEN})",
            )
        )
    return results
