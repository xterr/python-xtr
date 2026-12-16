"""The routes of the pinned field table, and whether a value is sent the way a field reads it."""

from __future__ import annotations

import json
import math
import re
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from typing import TYPE_CHECKING, Final, TypedDict, cast, final

from tests.support.field_table import TABLE

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

__all__ = ["Route", "RouteField", "table_route"]

_INTEGER: Final = re.compile(r"-?\d+")


class _FieldEntry(TypedDict):
    name: str
    type: str
    json_type: str | None
    required: bool
    allowed: list[str | int] | None
    repeatable: bool


class _RouteEntry(TypedDict):
    path: str
    method: str
    headers: list[str]
    fields: list[_FieldEntry]


class _Table(TypedDict):
    routes: list[_RouteEntry]


@final
@dataclass(frozen=True, slots=True)
class RouteField:
    """A form field a route reads, as the table describes it."""

    name: str
    type: str
    json_type: str | None
    required: bool = False
    allowed: frozenset[str] | None = None
    repeatable: bool = False

    def problem(self, value: str | tuple[MultipartFile, ...]) -> str | None:
        """Say how ``value`` — a field of a payload — is not what this field reads, if it is not."""
        if self.type == "file[]":
            return None if isinstance(value, tuple) else "is sent as text, where files are read"
        if isinstance(value, tuple):
            return "is sent as files, where text is read"
        if self.json_type is not None:
            return _json_problem(self.json_type, value)
        if self.repeatable and value.startswith("["):
            # A field Gotenberg takes repeated is sent once, as a JSON array of its values.
            return _json_problem("array<string>", value) or self._items_problem(value)
        return self._scalar_problem(value)

    def _scalar_problem(self, value: str) -> str | None:
        match self.type:
            case "boolean":
                read, wanted = value in {"true", "false"}, "true or false"
            case "integer":
                read, wanted = _INTEGER.fullmatch(value) is not None, "an integer"
            case "number":
                read, wanted = _is_number(value), "a number"
            case _:
                read, wanted = not _is_json_container(value), "plain text"
        if not read:
            return f"holds {value!r}, where {wanted} is read"
        if self.allowed is not None and value not in self.allowed:
            return f"holds {value!r}, where one of {', '.join(sorted(self.allowed))} is read"
        return None

    def _items_problem(self, value: str) -> str | None:
        items = cast("list[str]", json.loads(value))
        refused = [item for item in items if self.allowed is not None and item not in self.allowed]
        return f"holds {', '.join(map(repr, refused))}, which it does not take" if refused else None


@final
@dataclass(frozen=True, slots=True)
class Route:
    """A route of the table: the fields it reads, by name, and the headers it reads."""

    path: str
    fields: Mapping[str, RouteField]
    headers: frozenset[str]

    @property
    def required(self) -> tuple[str, ...]:
        """The fields a request to the route cannot do without."""
        return tuple(name for name, field in self.fields.items() if field.required)


def table_route(path: str) -> Route:
    """Return the ``POST`` route of the table at ``path``, such as ``/forms/pdf/merge``.

    Raises:
        AssertionError: When the table lists no such route.
    """
    routes = _routes()
    if path not in routes:
        raise AssertionError(f"{path!r} is no POST route of {TABLE.name}")
    return routes[path]


@cache
def _routes() -> dict[str, Route]:
    table = cast("_Table", json.loads(TABLE.read_text(encoding="utf-8")))
    return {
        entry["path"]: Route(entry["path"], _fields(entry["fields"]), frozenset(entry["headers"]))
        for entry in table["routes"]
        if entry["method"] == "POST"
    }


def _fields(entries: list[_FieldEntry]) -> dict[str, RouteField]:
    fields = {
        entry["name"]: RouteField(
            entry["name"],
            entry["type"],
            entry["json_type"],
            required=entry["required"],
            allowed=None if entry["allowed"] is None else frozenset(map(str, entry["allowed"])),
            repeatable=entry["repeatable"],
        )
        for entry in entries
    }
    # A route taking stages takes the files they read under ``files``, even one documenting
    # no ``files`` field: the url routes do (live, Gotenberg 9.14.0, todo-1 spike (d)).
    if "stages" in fields and "files" not in fields:
        fields["files"] = RouteField("files", "file[]", None)
    return fields


def _json_problem(json_type: str, text: str) -> str | None:
    """Say how ``text`` is not the JSON ``json_type`` describes: ``array<string>``, ``object``."""
    try:
        parsed = cast("object", json.loads(text))
    except json.JSONDecodeError:
        return f"is not JSON, where a JSON {json_type} is read"
    container, _, kind = json_type.removesuffix(">").partition("<")
    match parsed:
        case list() if container == "array":
            items = cast("list[object]", parsed)
        case dict() if container == "object":
            items = list(cast("dict[str, object]", parsed).values())
        case _:
            return f"is not a JSON {container}, where a JSON {json_type} is read"
    if kind and not all(_is_json(kind, item) for item in items):
        return f"holds an item that is not a JSON {kind}, where a JSON {json_type} is read"
    return None


def _is_json(kind: str, value: object) -> bool:
    match kind:
        case "string":
            return isinstance(value, str)
        case "boolean":
            return isinstance(value, bool)
        case "integer":
            return isinstance(value, int) and not isinstance(value, bool)
        case "object":
            return isinstance(value, dict)
        case _:
            raise AssertionError(f"the table names a JSON kind the harness does not know: {kind}")


def _is_number(value: str) -> bool:
    try:
        return math.isfinite(float(value))
    except ValueError:
        return False


def _is_json_container(value: str) -> bool:
    try:
        return isinstance(cast("object", json.loads(value)), list | dict)
    except json.JSONDecodeError:
        return False
