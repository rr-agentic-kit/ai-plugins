from __future__ import annotations

from pathlib import Path

from audit_static.models import AuditContext, CheckResult
from audit_static.report import check

_REF_DIR_NAMES = ("refs", "references")


def _skill_dir_from_ctx(ctx: AuditContext) -> Path | None:
    parts = ctx.rel.parts
    if len(parts) < 3 or parts[0] != "skills" or parts[-1].lower() != "skill.md":
        return None
    return ctx.plugin_root / parts[0] / parts[1]


def _ref_skill_md_paths(skill_dir: Path) -> list[str]:
    offenders: list[str] = []
    for ref_name in _REF_DIR_NAMES:
        ref_root = skill_dir / ref_name
        if not ref_root.is_dir():
            continue
        for path in ref_root.rglob("*"):
            if path.is_file() and path.name.lower() == "skill.md":
                offenders.append(path.relative_to(skill_dir).as_posix())
    return sorted(offenders)


def run_skill_refs(ctx: AuditContext) -> list[CheckResult]:
    if ctx.artifact_type != "skill":
        return []
    skill_dir = _skill_dir_from_ctx(ctx)
    if skill_dir is None:
        return []
    offenders = _ref_skill_md_paths(skill_dir)
    ok = not offenders
    evidence = (
        "no refs/**/skill.md basename under skill"
        if ok
        else f"forbidden ref basename skill.md: {', '.join(offenders)}"
    )
    return [
        check(
            "static.skills.no-ref-skill-basename",
            "critical",
            ok,
            evidence,
        )
    ]
