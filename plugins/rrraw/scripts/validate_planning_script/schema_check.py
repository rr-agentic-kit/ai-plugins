"""Check data against a subset of JSON Schema.

The installed scripts have PyYAML but no ``jsonschema``. This checker reads the
schema file itself, so the schema stays the only description of a format. It
refuses a schema with a keyword it does not know instead of ignoring the rule.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

type Schema = dict[str, Any]

_SHOWN_CHARS = 80
_DEFS = "$defs"


class UnsupportedSchemaError(ValueError):
    """The schema uses something this checker does not implement."""


@dataclass(frozen=True)
class Violation:
    path: tuple[object, ...]
    message: str

    def format(self) -> str:
        where = "".join(
            f"[{show_value(part)}]" if isinstance(part, int) else f".{part}"
            for part in self.path
        ).removeprefix(".")
        return f"{where}: {self.message}" if where else self.message


@dataclass(frozen=True)
class _Scope:
    """Where a keyword is applied: its sibling keywords, the root, the data path."""

    schema: Schema
    root: Schema
    path: tuple[object, ...]


_TYPES: dict[str, Callable[[object], bool]] = {
    "null": lambda value: value is None,
    "boolean": lambda value: isinstance(value, bool),
    "number": lambda value: (
        isinstance(value, int | float) and not isinstance(value, bool)
    ),
    "string": lambda value: isinstance(value, str),
    "array": lambda value: isinstance(value, list),
    "object": lambda value: isinstance(value, dict),
}


def show_value(value: object) -> str:
    """Name a value in a message.

    A list or mapping is never printed: a small file of yaml aliases can expand to
    gigabytes of text. ``!!omap`` and ``!!pairs`` give lists of tuples.
    """
    if isinstance(value, dict):
        return "a mapping"
    if isinstance(value, list | tuple):
        return "a list"
    if value is None:
        return "null"
    if isinstance(value, bool):
        return str(value).lower()
    try:
        shown = repr(value) if isinstance(value, str) else str(value)
    except ValueError:  # an integer above Python's limit for printing
        return "a huge number"
    return shown if len(shown) <= _SHOWN_CHARS else f"{shown[:_SHOWN_CHARS]}..."


def _equal(value: object, expected: object) -> bool:
    """JSON equality for a scalar ``expected``: ``true`` is not ``1``."""
    return isinstance(value, bool) == isinstance(expected, bool) and value == expected


def _type_names(arg: Any) -> list[str]:
    return arg if isinstance(arg, list) else [arg]


def _check_type(value: object, arg: Any, scope: _Scope) -> Iterator[Violation]:
    names = _type_names(arg)
    if any(_TYPES[name](value) for name in names):
        return
    # Unquoted yaml such as 0.1, yes or 2026-01-01 is not a string.
    unquoted = "string" in names and not isinstance(value, dict | list | tuple | None)
    hint = " (quote it)" if unquoted else ""
    yield Violation(
        scope.path, f"must be {' or '.join(names)}, got {show_value(value)}{hint}"
    )


def _check_enum(value: object, arg: Any, scope: _Scope) -> Iterator[Violation]:
    if not any(_equal(value, option) for option in arg):
        options = "|".join(str(option) for option in arg)
        yield Violation(scope.path, f"must be {options}, got {show_value(value)}")


def _check_const(value: object, arg: Any, scope: _Scope) -> Iterator[Violation]:
    if not _equal(value, arg):
        yield Violation(
            scope.path, f"must be {show_value(arg)}, got {show_value(value)}"
        )


def _check_pattern(value: object, arg: Any, scope: _Scope) -> Iterator[Violation]:
    if isinstance(value, str) and re.search(arg, value) is None:
        yield Violation(scope.path, f"must match {arg}, got {show_value(value)}")


def _check_required(value: object, arg: Any, scope: _Scope) -> Iterator[Violation]:
    if isinstance(value, dict):
        for name in arg:
            if name not in value:
                yield Violation(scope.path, f"missing required field {name!r}")


def _check_properties(value: object, arg: Any, scope: _Scope) -> Iterator[Violation]:
    if isinstance(value, dict):
        for name, subschema in arg.items():
            if name in value:
                yield from _check(
                    value[name], subschema, scope.root, (*scope.path, name)
                )


def _check_additional(value: object, arg: Any, scope: _Scope) -> Iterator[Violation]:
    if not isinstance(value, dict) or arg is True:
        return
    known = scope.schema.get("properties", {})
    for name, member in value.items():
        if name in known:
            continue
        if arg is False:
            yield Violation(scope.path, f"unknown field {show_value(name)}")
        else:
            yield from _check(member, arg, scope.root, (*scope.path, name))


def _check_property_names(
    value: object, arg: Any, scope: _Scope
) -> Iterator[Violation]:
    if isinstance(value, dict):
        for name in value:
            for violation in _check(name, arg, scope.root, scope.path):
                yield Violation(scope.path, f"field name {violation.message}")


def _check_items(value: object, arg: Any, scope: _Scope) -> Iterator[Violation]:
    if isinstance(value, list):
        for index, member in enumerate(value):
            yield from _check(member, arg, scope.root, (*scope.path, index))


def _check_min_items(value: object, arg: Any, scope: _Scope) -> Iterator[Violation]:
    if isinstance(value, list) and len(value) < arg:
        yield Violation(scope.path, f"must have at least {arg} item(s)")


def _check_ref(value: object, arg: Any, scope: _Scope) -> Iterator[Violation]:
    yield from _check(value, _resolve(arg, scope.root), scope.root, scope.path)


_CHECKS: dict[str, Callable[[object, Any, _Scope], Iterator[Violation]]] = {
    "$ref": _check_ref,
    "type": _check_type,
    "enum": _check_enum,
    "const": _check_const,
    "pattern": _check_pattern,
    "required": _check_required,
    "properties": _check_properties,
    "additionalProperties": _check_additional,
    "propertyNames": _check_property_names,
    "items": _check_items,
    "minItems": _check_min_items,
}
_ANNOTATIONS = frozenset({"$schema", "$id", _DEFS, "title", "description"})


def _check(
    value: object, schema: Schema, root: Schema, path: tuple[object, ...]
) -> Iterator[Violation]:
    scope = _Scope(schema, root, path)
    if "type" in schema:
        wrong_type = list(_check_type(value, schema["type"], scope))
        if wrong_type:  # the other keywords would only repeat it
            yield from wrong_type
            return
    for keyword, arg in schema.items():
        if keyword != "type" and keyword in _CHECKS:
            yield from _CHECKS[keyword](value, arg, scope)


def _resolve(ref: object, root: Schema) -> Schema:
    name = ref.removeprefix("#/$defs/") if isinstance(ref, str) else ""
    target = root.get(_DEFS, {}).get(name)
    if ref != f"#/$defs/{name}" or not isinstance(target, dict):
        raise UnsupportedSchemaError(f"$ref {ref!r} is not an entry of #/$defs")
    return target


def _subschemas(schema: Schema) -> Iterator[tuple[str, object]]:
    for keyword in (_DEFS, "properties"):
        for name, subschema in schema.get(keyword, {}).items():
            yield f"{keyword}/{name}", subschema
    for keyword in ("items", "propertyNames", "additionalProperties"):
        if keyword not in schema:
            continue
        if keyword == "additionalProperties" and isinstance(schema[keyword], bool):
            continue
        yield keyword, schema[keyword]


def _require_supported(schema: object, root: Schema, where: str = "#") -> None:
    if not isinstance(schema, dict):
        raise UnsupportedSchemaError(f"{where}: a schema must be an object")
    unknown = sorted(schema.keys() - _CHECKS.keys() - _ANNOTATIONS)
    if unknown:
        raise UnsupportedSchemaError(f"{where}: unsupported {', '.join(unknown)}")
    for name in _type_names(schema.get("type", [])):
        if name not in _TYPES:
            raise UnsupportedSchemaError(f"{where}: unknown type {name!r}")
    for option in (*schema.get("enum", ()), schema.get("const")):
        if isinstance(option, dict | list):
            raise UnsupportedSchemaError(f"{where}: enum and const take scalars only")
    if "$ref" in schema:
        _resolve(schema["$ref"], root)
    for name, subschema in _subschemas(schema):
        _require_supported(subschema, root, f"{where}/{name}")


def check_against_schema(data: object, schema: Schema) -> list[Violation]:
    """Every way ``data`` breaks ``schema``; empty when it is valid.

    Raises :class:`UnsupportedSchemaError` when any part of the schema, used by
    this data or not, needs a rule that is not implemented here.
    """
    _require_supported(schema, schema)
    return list(_check(data, schema, schema, ()))
