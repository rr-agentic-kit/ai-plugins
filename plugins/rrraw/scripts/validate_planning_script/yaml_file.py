"""Read planning YAML files, and check the ones whose format is a schema file."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .models import Issue
from .schema_check import Violation, check_against_schema


def read_text(path: Path) -> tuple[str, str | None]:
    """The file as text, or no text and the reason it cannot be read."""
    try:
        return path.read_text(encoding="utf-8-sig"), None
    except (OSError, UnicodeDecodeError) as exc:
        return "", str(exc)


def parse_yaml(text: str) -> tuple[object, str | None]:
    """Parsed content, or None and the reason it is not valid."""
    try:
        return yaml.safe_load(text), None
    # ValueError: bad date. RecursionError: absurd nesting.
    except (yaml.YAMLError, ValueError, RecursionError) as exc:
        return None, str(exc)
    # What the constructors of PyYAML let through for a tag like ``!!bool x``.
    except (LookupError, AttributeError, TypeError, ArithmeticError) as exc:
        return None, f"a value does not fit its tag ({type(exc).__name__}: {exc})"


def read_yaml(path: Path) -> tuple[object, str | None]:
    """Parsed content, or None and the reason it cannot be read."""
    text, problem = read_text(path)
    return (None, problem) if problem is not None else parse_yaml(text)


def duplicate_id_issues(code: str, ids: Iterable[str]) -> list[Issue]:
    return [
        Issue.error(code, f"used by {count} entries", entry_id)
        for entry_id, count in Counter(ids).items()
        if count > 1
    ]


@dataclass(frozen=True)
class SchemaFile:
    """A YAML file whose format is owned by a schema file."""

    name: str
    schema_path: Path
    parse_code: str
    schema_code: str
    id_fields: Mapping[str, str]  # top-level list -> field that names its entries

    def load(self, path: Path) -> tuple[dict[str, Any] | None, list[Issue]]:
        """Content that passes the schema, or None and why it does not.

        None without an issue means that there is no file.
        """
        if not path.is_file():
            return None, []
        data, problem = read_yaml(path)
        if problem is not None:
            message = f"{self.name} is not valid YAML: {problem}"
            return None, [Issue.error(self.parse_code, message)]
        issues = self._check_schema(data)
        if issues or not isinstance(data, dict):
            return None, issues
        return data, []

    def _check_schema(self, data: object) -> list[Issue]:
        schema = json.loads(self.schema_path.read_text(encoding="utf-8"))
        return [
            Issue.error(
                self.schema_code,
                f"{self.name} {violation.format()}",
                self._entry_id(data, violation),
            )
            for violation in check_against_schema(data, schema)
        ]

    def _entry_id(self, data: object, violation: Violation) -> str | None:
        """Id of the entry a violation is in, when the entry has a readable one."""
        match violation.path:
            case (str(section), int(index), *_) if (
                isinstance(data, dict) and section in self.id_fields
            ):
                entry = data[section][index]
                id_field = self.id_fields[section]
                entry_id = entry.get(id_field) if isinstance(entry, dict) else None
                return entry_id if isinstance(entry_id, str) else None
        return None
