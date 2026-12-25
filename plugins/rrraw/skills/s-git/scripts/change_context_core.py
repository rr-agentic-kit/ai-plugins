"""Core types, constants, and process helpers for change_context."""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

CRG_NAME = "code-review-graph"
CRG_SPEC = "code-review-graph>=2.4,<3"
CRG_BIN_ENV = "RR_CRG_BIN"
MIN_VERSION = (2, 4)
MAX_MAJOR = 2
EXIT_LOCKED = 75
SKILLS_DIR = Path(__file__).resolve().parents[2]
RR_CI_PROJECT = SKILLS_DIR / "s-ci" / "scripts"
TAIL_CHARS = 600
BUDGETS = {"compact": 25, "standard": 100}
TESTS_MAX_FILES = 500
SCAN_LIMIT = 1000
HOTSPOT_DIRS = 20
HOTSPOT_KINDS = ("Function", "Class")
_TEST_PATH = re.compile(
    r"(^|/)(tests?|__tests__|specs?|testing)/"
    r"|(^|/)test_[^/]+\.py$"
    r"|_test\.(py|go|rs|exs?)$"
    r"|\.(test|spec)\.[cm]?[jt]sx?$"
    r"|(Test|Tests|IT|Spec)\.(java|kt|kts|scala|cs|swift|php)$"
    r"|_spec\.rb$"
)
Runner = Callable[[Sequence[str], Path], subprocess.CompletedProcess[str]]


def run_cmd(cmd: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(cmd), cwd=cwd, capture_output=True, text=True, check=False
    )


class ChangeContextError(Exception):
    def __init__(self, code: str, message: str, **extra: Any) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.extra = {k: v for k, v in extra.items() if v is not None}


def _tail(text: str) -> str:
    return text.strip()[-TAIL_CHARS:]


def is_test_path(path: str) -> bool:
    return bool(_TEST_PATH.search(path))


def _parse_json(text: str) -> Any:
    starts = [i for i in (text.find("{"), text.find("[")) if i >= 0]
    if not starts:
        raise ValueError("no JSON in output")
    return json.loads(text[min(starts) :])
