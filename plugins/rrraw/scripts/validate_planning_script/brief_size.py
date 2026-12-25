"""Token size of a slice brief, from the plugin's own ``context_budget.sh``.

A separate process, because the interpreter of this validator may lack tiktoken.
"""

from __future__ import annotations

import json
import shutil
import subprocess  # nosec B404
from dataclasses import dataclass
from pathlib import Path

_BUDGET_SCRIPT = Path(__file__).resolve().parents[1] / "context_budget.sh"
# The first run may download the tokenizer.
_TIMEOUT_SECONDS = 120


@dataclass(frozen=True)
class BriefSize:
    tokens: int
    tier: str  # "ok" when it is within the budget


def measure_brief(path: Path) -> BriefSize | str:
    """The size, or why it cannot be measured."""
    command = [shutil.which("sh") or "/bin/sh", str(_BUDGET_SCRIPT), "--file"]
    try:
        # Fixed argv list, no shell=True; the path is one argument.
        result = subprocess.run(  # nosec B603
            [*command, str(path.resolve())],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return str(exc)
    try:
        report = json.loads(result.stdout)["files"][0]
        return BriefSize(int(report["tokens"]), str(report["tier"]))
    except ValueError, LookupError, TypeError:
        # The last line names the cause; a traceback goes before it.
        error_lines = result.stderr.strip().splitlines()
        reason = error_lines[-1] if error_lines else "no JSON output"
        return f"{_BUDGET_SCRIPT.name} exit {result.returncode}: {reason}"
