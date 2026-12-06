#!/usr/bin/env python3
"""Normalize s-tester flags / NL into NormalizedPayload JSON (stdout).

Aligned with refs/input-resolution.md. Run — do not load as docs.

  python3 skills/s-tester/scripts/resolve_input.py -- --assess --scope diff
  python3 skills/s-tester/scripts/resolve_input.py --tokens '--complete-missing-tests'
  python3 skills/s-tester/scripts/resolve_input.py --nl 'assess uncommitted tests'

Stdout: NormalizedPayload JSON (+ resolution_trace).
Exit 0 on ok; 2 on deterministic PhaseError (AMBIGUOUS_ACTION, …).
"""

from __future__ import annotations

import argparse
import json
import shlex
import sys
from typing import Any

PRIMARY: dict[str, str] = {
    "--init": "init",
    "--assess": "assess",
    "--identify-missing": "identify-missing",
    "--identify-redundant-tests": "identify-redundant",
    "--write-tests": "write",
    "--complete-missing-tests": "complete-missing",
    "--generate-test-data": "write-data",
    "--write-parameterized-tests": "write-parameterized",
    "--plan-test-strategy": "plan",
    "--design-test-architecture": "plan-architecture",
    "--define-testing-pyramid": "plan-pyramid",
    "--audit-test-performance": "perf-audit",
    "--fix-broken-tests": "fix-broken",
    "--refactor-tests": "refactor",
    "--migrate-tests": "migrate",
    "--reduce-duplication": "reduce-duplication",
    "--diagnose-flaky": "flaky",
    "--debug-failing": "debug",
}

WRITE_MODE: dict[str, str] = {
    "write": "standard",
    "write-data": "test-data",
    "write-parameterized": "parameterized",
}

CHAIN: dict[str, list[str]] = {
    "complete-missing": [
        "assess",
        "identify-missing",
        "plan",
        "write",
        "verify",
        "assess",
    ],
    "fix-broken": ["fix", "verify", "assess"],
    "migrate": ["migrate", "verify", "assess"],
}

# Longer / more specific phrases first (first match wins).
NL_MAP: list[tuple[tuple[str, ...], str]] = [
    (("init", "bootstrap", "discover stack", "setup testing"), "init"),
    (("complete missing", "close gaps", "full loop"), "complete-missing"),
    (("redundant tests", "duplicate coverage"), "identify-redundant"),
    (("missing tests", "untested", "identify missing"), "identify-missing"),
    (("write tests", "add tests", "generate tests"), "write"),
    (("assess", "review tests", "quality check"), "assess"),
    (("plan strategy", "test strategy"), "plan"),
    (("fix tests", "broken tests"), "fix-broken"),
    (("migrate tests", "port framework"), "migrate"),
    (("flaky", "intermittent failure"), "flaky"),
    (("debug test", "failing test"), "debug"),
    (("slow tests", "performance audit"), "perf-audit"),
]

TARGETS = frozenset({"frontend", "backend", "devops", "scripts", "auto"})
OUTPUTS = frozenset({"md", "text", "json", "report"})
SCOPE_KINDS = frozenset({"repo", "diff", "uncommitted"})


def _emit_error(code: str, message: str, details: dict[str, Any] | None = None) -> int:
    payload = {
        "error": {"code": code, "message": message, "details": details or {}},
        "resolution_trace": details.get("resolution_trace", {}) if details else {},
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 2


def _tokenize(raw: list[str], tokens_blob: str | None) -> list[str]:
    if tokens_blob is not None:
        return shlex.split(tokens_blob)
    return list(raw)


def _map_nl(text: str) -> list[str]:
    """First match wins (refs/input-resolution.md NL intent fallback)."""
    lower = text.lower().strip()
    for phrases, action in NL_MAP:
        if any(p in lower for p in phrases):
            return [action]
    return []


def _parse(flags: list[str], nl: str | None) -> dict[str, Any] | int:
    flags_seen: list[str] = []
    actions: list[str] = []
    scope_kind: str | None = None
    scope_paths: list[str] = []
    target = "auto"
    output = "md"
    max_epochs = 3
    i = 0
    while i < len(flags):
        tok = flags[i]
        flags_seen.append(tok)
        if tok in PRIMARY:
            actions.append(PRIMARY[tok])
            i += 1
            continue
        if tok == "--scope":
            if i + 1 >= len(flags):
                return _emit_error(
                    "INVALID_SCOPE_COMBINATION",
                    "--scope requires a value",
                    {"flags_seen": flags_seen},
                )
            val = flags[i + 1]
            flags_seen.append(val)
            i += 2
            if val.startswith("paths:"):
                if scope_kind is not None and scope_kind != "paths":
                    return _emit_error(
                        "INVALID_SCOPE_COMBINATION",
                        "paths: cannot combine with other scope kinds",
                        {"flags_seen": flags_seen},
                    )
                scope_kind = "paths"
                parts = [p.strip() for p in val[6:].split(",") if p.strip()]
                scope_paths = sorted(set(parts))
                if not scope_paths:
                    return _emit_error(
                        "INVALID_SCOPE_COMBINATION",
                        "empty paths: list",
                        {"flags_seen": flags_seen},
                    )
            elif val in SCOPE_KINDS:
                if scope_kind is not None and scope_kind != val:
                    return _emit_error(
                        "INVALID_SCOPE_COMBINATION",
                        "multiple scope kinds",
                        {"flags_seen": flags_seen},
                    )
                scope_kind = val
            else:
                return _emit_error(
                    "INVALID_SCOPE_COMBINATION",
                    f"unknown scope: {val}",
                    {"flags_seen": flags_seen},
                )
            continue
        if tok == "--target":
            if i + 1 >= len(flags):
                return _emit_error(
                    "UNSUPPORTED_TARGET",
                    "--target requires a value",
                    {"flags_seen": flags_seen},
                )
            target = flags[i + 1]
            flags_seen.append(target)
            i += 2
            if target not in TARGETS:
                return _emit_error(
                    "UNSUPPORTED_TARGET",
                    f"target not allowed: {target}",
                    {"flags_seen": flags_seen},
                )
            continue
        if tok == "--output":
            if i + 1 >= len(flags):
                return _emit_error(
                    "CONFLICTING_FLAGS",
                    "--output requires a value",
                    {"flags_seen": flags_seen},
                )
            output = flags[i + 1]
            flags_seen.append(output)
            i += 2
            if output not in OUTPUTS:
                return _emit_error(
                    "CONFLICTING_FLAGS",
                    f"unsupported output: {output}",
                    {"flags_seen": flags_seen},
                )
            continue
        if tok == "--max-epochs":
            if i + 1 >= len(flags):
                return _emit_error(
                    "CONFLICTING_FLAGS",
                    "--max-epochs requires a value",
                    {"flags_seen": flags_seen},
                )
            try:
                max_epochs = int(flags[i + 1])
            except ValueError:
                return _emit_error(
                    "CONFLICTING_FLAGS",
                    "--max-epochs must be a positive integer",
                    {"flags_seen": flags_seen},
                )
            if max_epochs < 1:
                return _emit_error(
                    "CONFLICTING_FLAGS",
                    "--max-epochs must be a positive integer",
                    {"flags_seen": flags_seen},
                )
            flags_seen.append(flags[i + 1])
            i += 2
            continue
        # Unknown flag — ignore for NL residue; conflict if looks like primary misspelling
        i += 1

    nl_matched: str | None = None
    if not actions and nl:
        hits = _map_nl(nl)
        unique = sorted(set(hits))
        if len(unique) == 1:
            actions = unique
            nl_matched = unique[0]
        elif len(unique) > 1:
            return _emit_error(
                "AMBIGUOUS_ACTION",
                "multiple NL intent signals",
                {
                    "resolution_trace": {
                        "source": "nl",
                        "flags_seen": flags_seen,
                        "nl_matched": unique,
                        "errors": ["AMBIGUOUS_ACTION"],
                    }
                },
            )

    # --init exclusivity before generic multi-primary (input-resolution Deterministic errors).
    if "init" in actions and any(a != "init" for a in actions):
        return _emit_error(
            "CONFLICTING_FLAGS",
            "--init mutually exclusive with other primary actions",
            {
                "flags_seen": flags_seen,
                "resolution_trace": {
                    "source": "flags" if flags_seen else "nl",
                    "flags_seen": flags_seen,
                    "nl_matched": nl_matched,
                    "errors": ["CONFLICTING_FLAGS"],
                    "actions": actions,
                },
            },
        )

    if len(actions) != 1:
        return _emit_error(
            "AMBIGUOUS_ACTION",
            "zero or multiple primary actions",
            {
                "resolution_trace": {
                    "source": "flags" if flags_seen else "nl",
                    "flags_seen": flags_seen,
                    "nl_matched": nl_matched,
                    "errors": ["AMBIGUOUS_ACTION"],
                    "actions": actions,
                }
            },
        )

    action = actions[0]

    if output == "report":
        output = "md"
        output_alias = "report→md"
    else:
        output_alias = None

    if scope_kind is None:
        scope_kind = "diff"

    chain = CHAIN.get(action, [action])
    write_mode = WRITE_MODE.get(action)

    payload: dict[str, Any] = {
        "action": action,
        "scope": {"kind": scope_kind, "paths": scope_paths},
        "target": target,
        "output": output,
        "max_epochs": max_epochs,
        "chain": chain,
        "write_mode": write_mode,
        "resolution_trace": {
            "source": "flags" if any(f.startswith("--") for f in flags_seen) else "nl",
            "flags_seen": flags_seen,
            "nl_matched": nl_matched,
            "errors": [],
            "output_alias": output_alias,
        },
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokens", help="shlex blob of flags")
    parser.add_argument("--nl", help="natural-language intent when no primary flag")
    parser.add_argument(
        "raw",
        nargs="*",
        help="flags after -- (e.g. -- --assess --scope diff)",
    )
    args = parser.parse_args()
    # Support `-- --assess` style: argparse may leave `--` out of raw
    raw = list(args.raw)
    if raw and raw[0] == "--":
        raw = raw[1:]
    flags = _tokenize(raw, args.tokens)
    result = _parse(flags, args.nl)
    return result if isinstance(result, int) else 0


if __name__ == "__main__":
    raise SystemExit(main())
