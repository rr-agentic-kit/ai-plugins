"""Shared by the tests of YAML files whose format is a schema file."""

from __future__ import annotations

import copy
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from validate_planning_script.schema_check import check_against_schema

type Edit = Callable[[dict[str, Any]], object]

UNPARSEABLE_YAML: dict[str, bytes] = {
    "unclosed": b"a: [",
    "two-documents": b"a: 1\n---\nb: 2\n",
    "bad-date": b"due: 2026-99-99\n",
    "bad-utf8": b"\xff\xfe\xfa",
    "deep-nesting": b"[" * 5000,
}


def edited(data: dict[str, Any], edit: Edit) -> dict[str, Any]:
    """A copy of ``data`` with ``edit`` applied."""
    changed = copy.deepcopy(data)
    edit(changed)
    return changed


def all_of(*edits: Edit) -> Edit:
    return lambda data: [edit(data) for edit in edits]


def ref_example(ref: Path) -> str:
    """The yaml block under ``### Example`` of a ref."""
    text = ref.read_text("utf-8")
    example = re.search(r"^### Example\n+```yaml\n(.*?)^```", text, re.M | re.S)
    assert example is not None
    return example[1]


def ref_codes(ref: Path, prefix: str) -> set[str]:
    """The issue codes in the Validator surface table of a ref."""
    text = ref.read_text("utf-8")
    return set(re.findall(rf"^\| `({prefix}_[A-Z_]+)` \|", text, re.M))


def assert_agrees_with_jsonschema(data: object, schema: dict[str, Any]) -> None:
    errors = Draft202012Validator(schema).iter_errors(data)
    theirs = {tuple(error.absolute_path) for error in errors}
    ours = {violation.path for violation in check_against_schema(data, schema)}
    assert ours == theirs
