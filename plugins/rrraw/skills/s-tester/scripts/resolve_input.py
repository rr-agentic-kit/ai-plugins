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
from dataclasses import dataclass, field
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


@dataclass(frozen=True)
class _ParseError:
    code: str
    message: str
    details: dict[str, Any] = field(default_factory=dict)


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


@dataclass
class _ParseState:
    flags_seen: list[str] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)
    scope_kind: str | None = None
    scope_paths: list[str] = field(default_factory=list)
    target: str = "auto"
    output: str = "md"
    max_epochs: int = 3


def _flag_error(code: str, message: str, st: _ParseState) -> _ParseError:
    return _ParseError(code, message, {"flags_seen": st.flags_seen})


def _apply_scope(st: _ParseState, val: str) -> _ParseError | None:
    if val.startswith("paths:"):
        if st.scope_kind is not None and st.scope_kind != "paths":
            return _flag_error(
                "INVALID_SCOPE_COMBINATION",
                "paths: cannot combine with other scope kinds",
                st,
            )
        st.scope_kind = "paths"
        parts = [p.strip() for p in val[6:].split(",") if p.strip()]
        st.scope_paths = sorted(set(parts))
        if not st.scope_paths:
            return _flag_error("INVALID_SCOPE_COMBINATION", "empty paths: list", st)
        return None
    if val in SCOPE_KINDS:
        if st.scope_kind is not None and st.scope_kind != val:
            return _flag_error("INVALID_SCOPE_COMBINATION", "multiple scope kinds", st)
        st.scope_kind = val
        return None
    return _flag_error("INVALID_SCOPE_COMBINATION", f"unknown scope: {val}", st)


def _apply_max_epochs(st: _ParseState, raw: str) -> _ParseError | None:
    try:
        value = int(raw)
    except ValueError:
        value = 0
    if value < 1:
        return _flag_error(
            "CONFLICTING_FLAGS", "--max-epochs must be a positive integer", st
        )
    st.max_epochs = value
    st.flags_seen.append(raw)
    return None


def _consume_valued_flag(
    st: _ParseState, tok: str, value: str | None
) -> _ParseError | None:
    """Apply one value-taking flag; return a structured error on invalid input."""
    if tok == "--scope":
        if value is None:
            return _flag_error(
                "INVALID_SCOPE_COMBINATION", "--scope requires a value", st
            )
        st.flags_seen.append(value)
        return _apply_scope(st, value)
    if tok == "--target":
        if value is None:
            return _flag_error("UNSUPPORTED_TARGET", "--target requires a value", st)
        st.target = value
        st.flags_seen.append(value)
        if value not in TARGETS:
            return _flag_error("UNSUPPORTED_TARGET", f"target not allowed: {value}", st)
        return None
    if tok == "--output":
        if value is None:
            return _flag_error("CONFLICTING_FLAGS", "--output requires a value", st)
        st.output = value
        st.flags_seen.append(value)
        if value not in OUTPUTS:
            return _flag_error("CONFLICTING_FLAGS", f"unsupported output: {value}", st)
        return None
    if value is None:  # --max-epochs
        return _flag_error("CONFLICTING_FLAGS", "--max-epochs requires a value", st)
    return _apply_max_epochs(st, value)


_VALUED_FLAGS = frozenset({"--scope", "--target", "--output", "--max-epochs"})


def _scan_flags(flags: list[str], st: _ParseState) -> _ParseError | None:
    i = 0
    while i < len(flags):
        tok = flags[i]
        st.flags_seen.append(tok)
        if tok in PRIMARY:
            st.actions.append(PRIMARY[tok])
            i += 1
        elif tok in _VALUED_FLAGS:
            value = flags[i + 1] if i + 1 < len(flags) else None
            error = _consume_valued_flag(st, tok, value)
            if error is not None:
                return error
            i += 2
        else:
            # Unknown flag — ignore for NL residue
            i += 1
    return None


def _resolve_nl_action(
    st: _ParseState, nl: str | None
) -> tuple[str | None, _ParseError | None]:
    if st.actions or not nl:
        return None, None
    unique = sorted(set(_map_nl(nl)))
    if len(unique) == 1:
        st.actions = unique
        return unique[0], None
    if len(unique) > 1:
        return None, _ParseError(
            "AMBIGUOUS_ACTION",
            "multiple NL intent signals",
            {
                "resolution_trace": {
                    "source": "nl",
                    "flags_seen": st.flags_seen,
                    "nl_matched": unique,
                    "errors": ["AMBIGUOUS_ACTION"],
                }
            },
        )
    return None, None


def _resolve_action(
    st: _ParseState, nl: str | None
) -> tuple[str | None, str | None, _ParseError | None]:
    """Return (action, nl_matched, error)."""
    nl_matched, nl_err = _resolve_nl_action(st, nl)
    if nl_err is not None:
        return None, None, nl_err
    trace: dict[str, Any] = {
        "source": "flags" if st.flags_seen else "nl",
        "flags_seen": st.flags_seen,
        "nl_matched": nl_matched,
        "actions": st.actions,
    }
    if "init" in st.actions and any(a != "init" for a in st.actions):
        trace["errors"] = ["CONFLICTING_FLAGS"]
        return (
            None,
            None,
            _ParseError(
                "CONFLICTING_FLAGS",
                "--init mutually exclusive with other primary actions",
                {"flags_seen": st.flags_seen, "resolution_trace": trace},
            ),
        )
    if len(st.actions) != 1:
        trace["errors"] = ["AMBIGUOUS_ACTION"]
        return (
            None,
            None,
            _ParseError(
                "AMBIGUOUS_ACTION",
                "zero or multiple primary actions",
                {"resolution_trace": trace},
            ),
        )
    return st.actions[0], nl_matched, None


def _build_payload(
    st: _ParseState, action: str, nl_matched: str | None
) -> dict[str, Any]:
    output_alias = None
    output = st.output
    if output == "report":
        output = "md"
        output_alias = "report→md"
    return {
        "action": action,
        "scope": {"kind": st.scope_kind or "diff", "paths": st.scope_paths},
        "target": st.target,
        "output": output,
        "max_epochs": st.max_epochs,
        "chain": CHAIN.get(action, [action]),
        "write_mode": WRITE_MODE.get(action),
        "resolution_trace": {
            "source": (
                "flags" if any(f.startswith("--") for f in st.flags_seen) else "nl"
            ),
            "flags_seen": st.flags_seen,
            "nl_matched": nl_matched,
            "errors": [],
            "output_alias": output_alias,
        },
    }


def _parse(flags: list[str], nl: str | None) -> dict[str, Any] | int:
    st = _ParseState()
    error = _scan_flags(flags, st)
    if error is not None:
        return _emit_error(error.code, error.message, error.details)
    action, nl_matched, error = _resolve_action(st, nl)
    if error is not None:
        return _emit_error(error.code, error.message, error.details)
    if action is None:
        return 2
    print(json.dumps(_build_payload(st, action, nl_matched), indent=2, sort_keys=True))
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
