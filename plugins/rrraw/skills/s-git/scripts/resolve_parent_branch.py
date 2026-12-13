#!/usr/bin/env python3
"""Resolve merge target (parent branch tip) for s-git merge-from-target.

  python3 resolve_parent_branch.py
  python3 resolve_parent_branch.py --target main
  python3 resolve_parent_branch.py --branch feature
  python3 resolve_parent_branch.py --repo <path>

Stdout: key=value. Exit 0 on ok; 1 on error.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

KIND_ORDER = ("upstream", "origin", "local")
RR_CI = Path(__file__).resolve().parents[2] / "s-ci" / "scripts" / "cli.py"


def _emit(**kwargs: object) -> None:
    for key, value in kwargs.items():
        if value is None:
            continue
        print(f"{key}={value}")


def _fail(error: str, message: str, remediation: str = "") -> int:
    _emit(status="error", error=error, message=message, remediation=remediation or None)
    print(f"error: {message}", file=sys.stderr)
    if remediation:
        print(remediation, file=sys.stderr)
    return 1


def _run(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=False,
        capture_output=True,
        text=True,
    )


def _ref_exists(repo: Path, ref: str) -> bool:
    return _run(repo, "rev-parse", "--verify", ref).returncode == 0


def _rev_parse(repo: Path, ref: str) -> str | None:
    result = _run(repo, "rev-parse", ref)
    if result.returncode != 0:
        return None
    return result.stdout.strip() or None


def _is_ancestor(repo: Path, ancestor: str, descendant: str) -> bool:
    if ancestor == descendant:
        return True
    result = _run(repo, "merge-base", "--is-ancestor", ancestor, descendant)
    return result.returncode == 0


def _short_branch_name(repo: Path) -> str | None:
    result = _run(repo, "branch", "--show-current")
    if result.returncode != 0:
        return None
    name = result.stdout.strip()
    return name or None


def _normalize_short_name(ref: str) -> str:
    ref = ref.strip()
    if ref.startswith("refs/heads/"):
        return ref.removeprefix("refs/heads/")
    if ref.startswith("refs/remotes/"):
        rest = ref.removeprefix("refs/remotes/")
        if "/" in rest:
            return rest.split("/", 1)[1]
        return rest
    if "/" in ref and not ref.startswith("@"):
        # origin/main → main; keep single-segment names as-is
        remote_prefixes = ("origin/", "upstream/")
        for prefix in remote_prefixes:
            if ref.startswith(prefix):
                return ref[len(prefix) :]
    return ref


def _branch_upstream_short(repo: Path, branch_short: str) -> str | None:
    result = _run(repo, "rev-parse", "--abbrev-ref", f"{branch_short}@{{upstream}}")
    if result.returncode != 0:
        return None
    upstream = result.stdout.strip()
    if not upstream or upstream == "HEAD":
        return None
    short = _normalize_short_name(upstream)
    if short == branch_short:
        return None
    remote_current = f"origin/{branch_short}"
    if upstream in (branch_short, remote_current):
        return None
    return short


def _head_upstream_short(repo: Path) -> str | None:
    current = _short_branch_name(repo)
    if not current:
        return None
    return _branch_upstream_short(repo, current)


def _default_base_short(repo: Path) -> str | None:
    for name in ("master", "main"):
        if _ref_exists(repo, f"refs/remotes/origin/{name}"):
            return name
        if _ref_exists(repo, f"refs/heads/{name}"):
            return name
    return None


def _detected_base(repo: Path, branch: str) -> tuple[str | None, str, str]:
    """Return ``(base short name, source, error message)`` for a local branch.

    Without origin refs, or on an integration branch (``self``), trunk is the
    parent; otherwise ``rr-ci resolve-base`` decides and its errors are final.
    """
    if not _run(repo, "for-each-ref", "refs/remotes/origin/").stdout.strip():
        return _default_base_short(repo), "default-base", ""
    command = [sys.executable, str(RR_CI), "resolve-base"]
    result = subprocess.run(
        [*command, "--branch", branch, "--no-fetch"],
        cwd=repo,
        check=False,
        capture_output=True,
        text=True,
    )
    try:
        envelope = json.loads(result.stdout)
        if not envelope["ok"]:
            return None, "resolve-base", envelope["error"]["message"]
        found = envelope["result"]
        if found["source"] == "self":
            return _default_base_short(repo), "default-base", ""
        return found["base_branch"], "resolve-base", ""
    except json.JSONDecodeError, KeyError, TypeError:
        return None, "resolve-base", result.stderr.strip() or "resolve-base failed"


def _branch_upstream_ref(repo: Path, short_name: str) -> str | None:
    result = _run(repo, "rev-parse", "--abbrev-ref", f"{short_name}@{{upstream}}")
    if result.returncode != 0:
        return None
    upstream = result.stdout.strip()
    return upstream if upstream and upstream != "HEAD" else None


def _candidates_for_short(repo: Path, short_name: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    upstream = _branch_upstream_ref(repo, short_name)
    if upstream and _ref_exists(repo, upstream):
        out.append(("upstream", upstream))
    origin = f"origin/{short_name}"
    if _ref_exists(repo, origin):
        out.append(("origin", origin))
    local = f"refs/heads/{short_name}"
    if _ref_exists(repo, local):
        out.append(("local", local))
    return out


def _pick_newest_ref(
    repo: Path, candidates: list[tuple[str, str]]
) -> tuple[str, str] | None:
    existing: list[tuple[str, str, str]] = []
    for kind, ref in candidates:
        sha = _rev_parse(repo, ref)
        if sha:
            existing.append((kind, ref, sha))

    if not existing:
        return None
    if len(existing) == 1:
        return existing[0][0], existing[0][1]

    maximal: list[tuple[str, str, str]] = []
    for kind, ref, sha in existing:
        dominated = False
        for _k2, _r2, sha2 in existing:
            if sha != sha2 and _is_ancestor(repo, sha, sha2):
                dominated = True
                break
        if not dominated:
            maximal.append((kind, ref, sha))

    if not maximal:
        maximal = existing

    order = {k: i for i, k in enumerate(KIND_ORDER)}
    maximal.sort(key=lambda item: order.get(item[0], 99))
    kind, ref, _sha = maximal[0]
    return kind, ref


def _resolve_head(
    repo: Path, branch: str | None
) -> tuple[str | None, tuple[str, str] | None]:
    """Return (head, (error_code, message))."""
    if branch is None:
        head = _short_branch_name(repo)
        if not head:
            return None, ("no_head", "detached HEAD or not a branch checkout")
        return head, None
    head = _normalize_short_name(branch.strip())
    if not head:
        return None, ("bad_branch", "empty --branch")
    if not _ref_exists(repo, f"refs/heads/{head}"):
        return None, ("no_branch", f"local branch {head!r} does not exist")
    return head, None


def _parent_short_name(
    repo: Path, head: str, explicit_target: str | None
) -> tuple[str | None, str, str]:
    """Return (parent_short, source, detect_error)."""
    if explicit_target:
        return _normalize_short_name(explicit_target), "explicit", ""
    upstream = _branch_upstream_short(repo, head)
    if upstream:
        return upstream, "upstream", ""
    return _detected_base(repo, head)


def resolve_parent(
    repo: Path,
    explicit_target: str | None,
    branch: str | None = None,
) -> tuple[dict[str, str] | None, str | None, str]:
    head, head_error = _resolve_head(repo, branch)
    if head_error is not None or head is None:
        code, message = head_error or ("no_head", "unresolved head")
        return None, code, message

    parent_short, source, detect_error = _parent_short_name(repo, head, explicit_target)
    if not parent_short:
        return (
            None,
            "no_parent",
            detect_error
            or "could not resolve parent branch name (no upstream and no main/master)",
        )

    candidates = _candidates_for_short(repo, parent_short)
    picked = _pick_newest_ref(repo, candidates)
    if not picked:
        return (
            None,
            "no_target",
            f"no ref exists for parent short name {parent_short!r}",
        )

    target_kind, target_ref = picked
    out = {
        "status": "ok",
        "head": head,
        "parent": parent_short,
        "target": target_ref,
        "source": source,
        "target_kind": target_kind,
    }
    return out, None, ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Resolve merge parent branch tip")
    parser.add_argument(
        "--repo",
        type=Path,
        default=None,
        help="Git repo root (default: cwd)",
    )
    parser.add_argument(
        "--target",
        type=str,
        default=None,
        help="Explicit merge source short name or ref",
    )
    parser.add_argument(
        "--branch",
        type=str,
        default=None,
        help="Resolve parent as if this local branch were HEAD (default: current branch)",
    )
    args = parser.parse_args(argv)

    repo = (args.repo or Path.cwd()).resolve()
    if _run(repo, "rev-parse", "--show-toplevel").returncode != 0:
        return _fail("not_repo", f"not a git repository: {repo}")

    if args.target is not None and not str(args.target).strip():
        return _fail("bad_target", "empty --target")
    if args.branch is not None and not str(args.branch).strip():
        return _fail("bad_branch", "empty --branch")

    payload, err, message = resolve_parent(
        repo, args.target, args.branch.strip() if args.branch else None
    )
    if err:
        remediation = (
            "Pass --target <branch>, or set upstream on HEAD, "
            "or ensure main/master exists."
        )
        if err == "no_parent":
            remediation = "Set branch upstream or pass --target <ref>."
        if err == "no_branch":
            remediation = "Pass an existing local branch name to --branch."
        return _fail(err, message, remediation)

    assert payload is not None
    _emit(**payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
