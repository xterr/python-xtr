"""Rebuild the Gotenberg 9.14.0 field table from the pinned OpenAPI snapshot.

From the package directory::

    VIRTUAL_ENV= uv run python -m tests.support.field_table          # rewrite the table
    VIRTUAL_ENV= uv run python -m tests.support.field_table --check  # fail when it is stale

The table lists every route with its method, the headers it reads, its form fields (name, type,
whether the value travels as JSON, required, default, allowed values) and what it answers; the
stages with their options; and the enumerations, each with the source file its members are read
from. Everything comes from the snapshot, but what the snapshot states only in prose, which
``tests.support.gotenberg_facts`` holds; the run fails when the two disagree, so a new snapshot
cannot slip past the facts unnoticed. The output is byte-for-byte the same for the same inputs.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Final, cast

import yaml

from tests.support.gotenberg_facts import (
    ENUMERATIONS,
    JSON_TYPES,
    LAST_STAGES,
    LITHO,
    ONCE_STAGES,
    SOURCE,
    STAGE_FILE_OPTIONS,
    STAGE_OPTIONS,
)

__all__ = ["SNAPSHOT", "TABLE", "VERSION", "build_table", "main"]

VERSION: Final = "9.14.0"
_FIXTURES: Final = Path(__file__).resolve().parents[1] / "fixtures" / "gotenberg"
SNAPSHOT: Final = _FIXTURES / f"openapi-{VERSION}.yaml"
TABLE: Final = _FIXTURES / f"fields-{VERSION}.json"

_DESCRIBED_DEFAULT: Final = re.compile(r"Default: `([^`\s]+)`")
_UPLOAD_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})
_READ_ANSWER: Final = "application/json"

type Json = str | int | float | bool | list[Json] | dict[str, Json] | None


class SnapshotError(Exception):
    """The snapshot is not shaped as expected, or disagrees with the facts."""


def _mapping(value: object, where: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise SnapshotError(f"{where} is not a mapping")
    return {str(key): item for key, item in cast("dict[object, object]", value).items()}


def _sequence(value: object, where: str) -> list[object]:
    if not isinstance(value, list):
        raise SnapshotError(f"{where} is not a list")
    return list(cast("list[object]", value))


def _text(value: object, where: str) -> str:
    if not isinstance(value, str):
        raise SnapshotError(f"{where} is not a string")
    return value


def _reference(value: object, where: str) -> str:
    """Return the last segment of a ``$ref``: the name of the component it points at."""
    return _text(_mapping(value, where)["$ref"], where).rsplit("/", 1)[1]


def _allowed(path: str, name: str) -> tuple[str, list[Json]] | None:
    """Return the enumeration a field takes its value from, and the values, or ``None``."""
    for enumeration, facts in ENUMERATIONS.items():
        if name in facts.fields or f"{path}:{name}" in facts.fields:
            return enumeration, list(facts.values)
    return None


def _default(prop: dict[str, object]) -> Json:
    """Return the schema's default, else the single-token default its description states."""
    if "default" in prop:
        return cast("Json", prop["default"])
    described = _DESCRIBED_DEFAULT.search(str(prop.get("description", "")))
    return described.group(1) if described else None


def _field(path: str, name: str, prop: dict[str, object], required: list[object]) -> Json:
    kind = _text(prop["type"], f"{path} {name} type")
    if kind == "array":
        kind = "file[]"
    is_json = prop.get("contentMediaType") == "application/json"
    if is_json and name not in JSON_TYPES:
        raise SnapshotError(f"{path} {name} is JSON, and the facts give it no JSON type")
    allowed = _allowed(path, name)
    return {
        "name": name,
        "type": kind,
        "json": is_json,
        "json_type": JSON_TYPES[name] if is_json else None,
        "required": name in required,
        "default": _default(prop),
        "enum": allowed[0] if allowed else None,
        "allowed": allowed[1] if allowed else None,
        "repeatable": name == "profile",
    }


def _fields(path: str, operation: dict[str, object]) -> list[Json]:
    if "requestBody" not in operation:
        return []
    body = _mapping(operation["requestBody"], f"{path} requestBody")
    content = _mapping(body["content"], f"{path} content")
    schema = _mapping(content["multipart/form-data"], f"{path} form")["schema"]
    schema = _mapping(schema, f"{path} schema")
    required = _sequence(schema.get("required", []), f"{path} required")
    properties = _mapping(schema["properties"], f"{path} properties")
    return [
        _field(path, name, _mapping(prop, f"{path} {name}"), required)
        for name, prop in properties.items()
    ]


def _responses(
    path: str, operation: dict[str, object], components: dict[str, object]
) -> dict[str, Json]:
    shared = _mapping(components["responses"], "components.responses")
    answers: dict[str, Json] = {}
    for status, answer in _mapping(operation["responses"], f"{path} responses").items():
        described = _mapping(answer, f"{path} {status}")
        if "$ref" in described:
            described = _mapping(shared[_reference(described, status)], status)
        content = _mapping(described.get("content", {}), f"{path} {status} content")
        answers[status] = list(content)
    return answers


def _answer_headers(path: str, operation: dict[str, object]) -> list[Json]:
    answer = _mapping(_mapping(operation["responses"], path)["200"], f"{path} 200")
    return list(_mapping(answer.get("headers", {}), f"{path} 200 headers"))


def _family(path: str, answers: dict[str, Json]) -> str:
    """Name the kind of route, by the part of the API it belongs to and what it answers."""
    families = {
        "/forms/chromium/convert/": "chromium-convert",
        "/forms/chromium/screenshot/": "chromium-screenshot",
        "/forms/libreoffice/": "libreoffice",
        "/forms/pdf/pipe": "pdf-pipe",
    }
    for prefix, family in families.items():
        if path.startswith(prefix):
            return family
    if not path.startswith("/forms/pdf/"):
        return "system"
    return "pdf-read" if answers["200"] == [_READ_ANSWER] else "pdf-stage"


def _routes(document: dict[str, object]) -> list[Json]:
    components = _mapping(document["components"], "components")
    routes: list[Json] = []
    paths = _mapping(document["paths"], "paths")
    for path in sorted(paths):
        for method, described in sorted(_mapping(paths[path], path).items()):
            operation = _mapping(described, f"{method} {path}")
            answers = _responses(path, operation, components)
            routes.append(
                {
                    "path": path,
                    "method": method.upper(),
                    "operation": _text(operation["operationId"], f"{path} operationId"),
                    "family": _family(path, answers),
                    "headers": [
                        _reference(parameter, f"{path} parameter")
                        for parameter in _sequence(operation.get("parameters", []), path)
                    ],
                    "fields": _fields(path, operation),
                    "responses": answers,
                    "response_headers": _answer_headers(path, operation),
                }
            )
    return routes


def _stage_type(option: dict[str, Json]) -> Json:
    """Return the JSON type an option takes inside a ``stages`` item.

    A flat form field carries a list or an object as JSON text, and a pair of profiles as the
    field repeated; inside a stage they are JSON values of their own.
    """
    if option["repeatable"]:
        return "string|array<string>"
    return option["json_type"] if option["json"] else option["type"]


def _stage(operation: str, route: dict[str, Json]) -> Json:
    fields = cast("list[dict[str, Json]]", route["fields"])
    options = [field for field in fields if field["name"] not in _UPLOAD_FIELDS]
    names = tuple(str(option["name"]) for option in options)
    if names != STAGE_OPTIONS[operation]:
        expected = STAGE_OPTIONS[operation]
        raise SnapshotError(f"{operation}: the snapshot lists {names}, the source {expected}")
    files = STAGE_FILE_OPTIONS.get(operation, ())
    position = {"decrypt": "first"} | dict.fromkeys(LAST_STAGES, "last")
    return {
        "options": [
            {
                "name": option["name"],
                "type": _stage_type(option),
                "required": option["required"],
                "default": option["default"],
                "enum": option["enum"],
                "allowed": option["allowed"],
                "file": option["name"] in files,
            }
            for option in options
        ],
        "position": position.get(operation),
        "once": operation in ONCE_STAGES,
    }


def _stages(routes: list[Json]) -> Json:
    by_path = {str(route["path"]): route for route in cast("list[dict[str, Json]]", routes)}
    operations = ENUMERATIONS["StageOperation"].values
    return {str(op): _stage(str(op), by_path[f"/forms/pdf/{op}"]) for op in operations}


def _enumerations() -> Json:
    return {
        name: {
            "values": list(facts.values),
            "source": facts.source,
            "fields": list(facts.fields),
            "elsewhere": list(facts.elsewhere),
        }
        for name, facts in ENUMERATIONS.items()
    }


def build_table(snapshot: bytes) -> str:
    """Return the field table the snapshot gives, as the JSON text written to disk."""
    # The stubs type a loaded document as Any; _mapping narrows it before anything reads it.
    document = _mapping(cast("object", yaml.safe_load(snapshot)), "the snapshot")
    routes = _routes(document)
    table: dict[str, Json] = {
        "gotenberg": VERSION,
        "sources": {
            "openapi": SNAPSHOT.name,
            "openapi_sha256": hashlib.sha256(snapshot).hexdigest(),
            "gotenberg": SOURCE,
            "litho": LITHO,
        },
        "routes": routes,
        "stages": _stages(routes),
        "enumerations": _enumerations(),
    }
    return json.dumps(table, indent=2, ensure_ascii=False) + "\n"


def main(arguments: list[str]) -> int:
    """Write the table, or with ``--check`` report whether the one on disk is current."""
    table = build_table(SNAPSHOT.read_bytes())
    if arguments == ["--check"]:
        current = TABLE.read_text(encoding="utf-8") == table
        _ = sys.stdout.write(f"{TABLE.name} is {'current' if current else 'stale'}\n")
        return 0 if current else 1
    _ = TABLE.write_text(table, encoding="utf-8")
    _ = sys.stdout.write(f"wrote {TABLE.name}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
