"""argparse CLI."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .constants import (
    DOCS_ROOT_NAME,
    LEGACY_PLANS_DIR,
    RR_DIR,
    SCHEMA_PATH,
    TRACK_DIR_RE,
)
from .delivery_findings import DeliveryReport, Stopped
from .delivery_plan import check_delivery_plan
from .models import Issue
from .rewrite import rewrite_planning_dir
from .setup import find_repo_root, run_migrate, run_setup, sync_agent_injection
from .sync_status import sync_status
from .validate import validate_dir
from .workspace import docs_root, has_cascade_docs, phase_name, phase_root


def require_python() -> None:
    if sys.version_info < (3, 14):  # noqa: UP036
        print(
            "validate_planning: need CPython 3.14+ with PyYAML "
            "(tried uv, python3.14, python3, python). From plugin root: "
            "python3 -m pip install -r "
            "scripts/validate_planning_script/requirements.txt",
            file=sys.stderr,
        )
        raise SystemExit(127)


def _error_count(issues: list[Issue]) -> int:
    return sum(1 for issue in issues if issue.severity == "error")


def _print_issues(issues: list[Issue]) -> int:
    for issue in issues:
        stream = sys.stderr if issue.severity == "error" else sys.stdout
        print(issue.format(), file=stream)
    count = _error_count(issues)
    if count:
        print(f"{count} error(s)", file=sys.stderr)
    return count


def _docs_from_phase(planning_dir: Path, repo: Path) -> Path:
    """Resolve ``docs/`` from an area dir under the current or a legacy layout."""
    root = phase_root(planning_dir)
    if phase_name(root) is not None and root.name != LEGACY_PLANS_DIR:
        parent = root.parent
        if TRACK_DIR_RE.fullmatch(parent.name):
            # docs/rr/{track}/{area}
            rr = parent.parent
            if rr.name == RR_DIR:
                return rr.parent
        if parent.name == RR_DIR:
            return parent.parent
        return parent
    return docs_root(repo)


def _resolve_docs(args: argparse.Namespace, repo: Path, planning_dir: Path) -> Path:
    if args.docs_root is not None:
        return docs_root(repo, override=args.docs_root)
    return _docs_from_phase(planning_dir, repo)


def _run_docs_command(args: argparse.Namespace) -> int:
    """``--setup`` / ``--migrate-layout``: work on the docs tree, not on one area."""
    start = args.planning_dir or args.docs_root or Path.cwd()
    repo = args.repo_root or find_repo_root(start)
    try:
        docs = docs_root(repo, override=args.docs_root)
    except ValueError as exc:
        print(f"docs root\tfailed\t{exc}")
        return 1
    if (
        args.planning_dir is not None
        and args.planning_dir.name == LEGACY_PLANS_DIR
        and args.docs_root is None
    ):
        print(
            "note\tok\t--setup and --migrate-layout take no plans-dir; "
            f"using {docs} (legacy docs/plans/ migrates via layout migrate)",
            flush=True,
        )
    if args.migrate_layout or args.dry_run:
        return run_migrate(docs, repo, dry_run=args.dry_run)
    return run_setup(docs, repo)


def _run_delivery_plan(args: argparse.Namespace) -> int:
    """``--delivery-plan``: print one JSON report, whatever happens."""
    repo = args.repo_root or find_repo_root(args.docs_root or Path.cwd())
    try:
        docs = docs_root(repo, override=args.docs_root)
    except ValueError as exc:
        report = DeliveryReport.of([Stopped(None, str(exc))])
    else:
        report = check_delivery_plan(docs, args.delivery_plan)
    print(report.to_json())
    return 0 if report.ok else 1


def _run_sync_rewrite(args: argparse.Namespace) -> int | None:
    """Optional sync/rewrite; return exit code on failure, else None."""
    if args.sync_agent_config:
        repo = args.repo_root or find_repo_root(args.planning_dir)
        docs = _resolve_docs(args, repo, args.planning_dir)
        sync_issues = sync_agent_injection(docs, repo, force=True)
        if _print_issues(sync_issues):
            return 1
    if args.rewrite:
        rewrite_issues = rewrite_planning_dir(args.planning_dir)
        if _print_issues(rewrite_issues):
            return 1
    if args.sync_status:
        changes, status_issues = sync_status(args.planning_dir)
        for line in changes:
            print(line, flush=True)
        if _print_issues(status_issues):
            return 1
    return None


def _add_mode_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--rewrite",
        action="store_true",
        help=(
            "Migrate legacy shapes (ES/PRD, challenge-report, frd), "
            "list-meta, and cascade yaml to canonical md."
        ),
    )
    parser.add_argument(
        "--sync-agent-config",
        action="store_true",
        help="Emit docs/rr/agent.plan.md and append the load line to existing "
        "root agent SoT files.",
    )
    parser.add_argument(
        "--sync-status",
        action="store_true",
        help="Refresh levels digests for open (rev ?) stems from the parsed "
        "docs, dirty stale challenge rows, recompute mint_hash, then "
        "validate. Frozen stems are reported, never changed.",
    )
    parser.add_argument(
        "--setup",
        action="store_true",
        help="Bootstrap or repair docs/rr/: layout migration, area dirs, "
        "summary and area status.yaml files, agent.plan.md, "
        "and cascade frontmatter.",
    )
    parser.add_argument(
        "--migrate-layout",
        action="store_true",
        help="Move older docs layouts to docs/rr/{track}/{business,requirements,"
        "solution}/ and stop. Never overwrites: conflicts stay in place and exit 1.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="With --migrate-layout or --setup: list the layout moves and "
        "conflicts, write nothing, and stop.",
    )
    parser.add_argument(
        "--delivery-plan",
        metavar="SLICE_ID",
        default=None,
        help="Check the brief and the tasks of one slice and print one JSON "
        "object: ok, issues, errors, unchecked. Exit 0 only when ok.",
    )


def _add_path_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Repo root for CLAUDE.md / AGENTS.md sync. Default: git "
        "toplevel from planning_dir or cwd.",
    )
    parser.add_argument(
        "--docs-root",
        type=Path,
        default=None,
        help="Docs tree root for --setup / --migrate-layout / --sync-agent-config "
        "/ --delivery-plan. "
        f"Default: {{repo-root}}/{DOCS_ROOT_NAME}.",
    )
    parser.add_argument("--schema", type=Path, default=SCHEMA_PATH)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Validate rr-requirements markdown item headers, graph, status, "
            "and items.json drift. --setup bootstraps docs/rr/ framework layout. "
            "--delivery-plan checks the tasks of a slice."
        )
    )
    parser.add_argument(
        "planning_dir",
        type=Path,
        nargs="?",
        default=None,
        help=(
            "Area directory to validate/rewrite "
            "(docs/rr/{track}/business or .../requirements). "
            "Optional with --setup and --migrate-layout (they use --docs-root); "
            "not allowed with --delivery-plan."
        ),
    )
    parser.add_argument(
        "--depth",
        choices=("shallow", "standard", "deep"),
        default="standard",
    )
    parser.add_argument(
        "--format",
        choices=("md", "yaml", "json"),
        default=None,
        dest="doc_format",
        help="Human plan doc extension. yaml and json are rejected "
        "(UNSUPPORTED_FORMAT).",
    )
    _add_mode_arguments(parser)
    _add_path_arguments(parser)
    return parser


def _has_other_mode(args: argparse.Namespace) -> bool:
    return args.planning_dir is not None or any(
        (
            args.setup,
            args.migrate_layout,
            args.dry_run,
            args.rewrite,
            args.sync_agent_config,
            args.sync_status,
        )
    )


def _dispatch_special_mode(
    parser: argparse.ArgumentParser, args: argparse.Namespace
) -> int | None:
    if args.delivery_plan is not None:
        if _has_other_mode(args):
            parser.error("--delivery-plan takes no planning_dir and no other mode")
        return _run_delivery_plan(args)
    if args.setup and args.migrate_layout:
        parser.error("--setup already migrates the layout; pass only one of them")
    if args.dry_run and not (args.setup or args.migrate_layout):
        parser.error("--dry-run needs --migrate-layout or --setup")
    if args.setup or args.migrate_layout:
        return _run_docs_command(args)
    if args.planning_dir is None:
        parser.error(
            "planning_dir is required unless --setup, --migrate-layout "
            "or --delivery-plan"
        )
    return None


def main(argv: list[str] | None = None) -> int:
    require_python()
    parser = _build_parser()
    args = parser.parse_args(argv)
    special = _dispatch_special_mode(parser, args)
    if special is not None:
        return special
    if not args.planning_dir.is_dir():
        print(
            f"ERROR [NO_DIR]: {args.planning_dir} is not a directory", file=sys.stderr
        )
        return 1
    if not args.schema.is_file():
        print(f"WARN [SCHEMA_MISSING]: {args.schema} not found", file=sys.stderr)
    early = _run_sync_rewrite(args)
    if early is not None:
        return early
    if (
        args.sync_agent_config
        and not args.rewrite
        and not has_cascade_docs(args.planning_dir)
    ):
        print("OK")
        return 0
    issues = validate_dir(
        args.planning_dir, depth=args.depth, doc_format=args.doc_format
    )
    if _print_issues(issues):
        return 1
    print("OK")
    return 0
