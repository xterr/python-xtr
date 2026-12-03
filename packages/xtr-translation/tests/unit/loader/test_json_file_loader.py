"""Messages read from a JSON object."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest

from tests.support.fixtures import FIXTURES
from xtr_translation.exception import InvalidResourceError, NotFoundResourceError
from xtr_translation.loader import JsonFileLoader

if TYPE_CHECKING:
    from pathlib import Path


def test_load() -> None:
    resource = FIXTURES / "resources.json"

    catalogue = JsonFileLoader().load(resource, "en", "domain1")

    assert catalogue.all("domain1") == {"foo": "bar"}
    assert catalogue.get_locale() == "en"
    assert catalogue.get_resources() == [resource.resolve()]


def test_load_does_nothing_if_empty() -> None:
    resource = FIXTURES / "empty.json"

    catalogue = JsonFileLoader().load(resource, "en", "domain1")

    assert catalogue.all("domain1") == {}
    assert catalogue.get_locale() == "en"
    assert catalogue.get_resources() == [resource.resolve()]


def test_load_non_existing_resource() -> None:
    with pytest.raises(NotFoundResourceError):
        _ = JsonFileLoader().load(FIXTURES / "non-existing.json", "en", "domain1")


@pytest.mark.parametrize("contents", ["0", "42", "true", "false", "null", '"foo"', '["foo"]'])
def test_load_scalar_json_resource(tmp_path: Path, contents: str) -> None:
    resource = tmp_path / "translation.json"
    _ = resource.write_text(contents, encoding="utf-8")

    with pytest.raises(InvalidResourceError, match=re.escape(f'Unable to load file "{resource}"')):
        _ = JsonFileLoader().load(resource, "en")


def test_parse_exception() -> None:
    with pytest.raises(InvalidResourceError, match=r"^Error parsing JSON: "):
        _ = JsonFileLoader().load(FIXTURES / "malformed.json", "en", "domain1")


def test_nested_objects_load_as_dotted_ids(tmp_path: Path) -> None:
    resource = tmp_path / "nested.json"
    _ = resource.write_text('{"a": {"b": "c", "d": null}, "n": 5}', encoding="utf-8")

    catalogue = JsonFileLoader().load(resource, "en")

    assert catalogue.all("messages") == {"a.b": "c", "n": "5"}


def test_nesting_too_deep_to_parse_cannot_be_loaded(tmp_path: Path) -> None:
    depth = 200_000
    resource = tmp_path / "deep.json"
    _ = resource.write_text('{"a":' * depth + '"x"' + "}" * depth, encoding="utf-8")

    with pytest.raises(InvalidResourceError, match=r"^Error parsing JSON: Maximum stack depth"):
        _ = JsonFileLoader().load(resource, "en")
