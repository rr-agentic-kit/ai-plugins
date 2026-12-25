from __future__ import annotations

import re

from audit_static.models import AuditContext, CheckResult
from audit_static.report import check

NAME_RE = re.compile(r"^[a-z0-9-]{1,64}\Z")


def _check_path_match(ctx: AuditContext, name_val: object) -> CheckResult | None:
    if ctx.artifact_type == "skill":
        folder = ctx.rel.parent.name if len(ctx.rel.parts) >= 2 else ""
        return check(
            "static.name.path-match",
            "critical",
            str(name_val) == folder,
            f"name={name_val!r} folder={folder!r}",
        )
    if ctx.artifact_type in ("command", "agent"):
        stem = ctx.rel.stem
        return check(
            "static.name.path-match",
            "critical",
            str(name_val) == stem,
            f"name={name_val!r} stem={stem!r}",
        )
    return None


def run_naming(ctx: AuditContext) -> list[CheckResult]:
    if ctx.artifact_type not in ("skill", "command", "agent") or not ctx.fm:
        return []
    name_val = ctx.fm.get("name", "")
    ok_format = bool(NAME_RE.match(str(name_val)))
    results = [
        check(
            "static.name.format",
            "critical",
            ok_format,
            f"name={name_val!r}" + ("" if ok_format else " (expected [a-z0-9-]{1,64})"),
        )
    ]
    path_check = _check_path_match(ctx, name_val)
    if path_check is not None:
        results.append(path_check)
    return results
