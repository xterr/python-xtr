"""Messages read from two-column CSV rows."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest

from tests.support.fixtures import FIXTURES
from xtr_translation.exception import InvalidResourceError, NotFoundResourceError
from xtr_translation.loader import CsvFileLoader

if TYPE_CHECKING:
    from pathlib import Path


def test_load() -> None:
    resource = FIXTURES / "resources.csv"

    catalogue = CsvFileLoader().load(resource, "en", "domain1")

    assert catalogue.all("domain1") == {"foo": "bar"}
    assert catalogue.get_locale() == "en"
    assert catalogue.get_resources() == [resource.resolve()]


def test_load_does_nothing_if_empty() -> None:
    resource = FIXTURES / "empty.csv"

    catalogue = CsvFileLoader().load(resource, "en", "domain1")

    assert catalogue.all("domain1") == {}
    assert catalogue.get_locale() == "en"
    assert catalogue.get_resources() == [resource.resolve()]


def test_load_edge_cases() -> None:
    catalogue = CsvFileLoader().load(FIXTURES / "csv-edge-cases.csv", "en", "domain1")

    assert catalogue.all("domain1") == {
        "foo": "bar",
        "multi\nline": "value",
        "with;delimiter": "ok",
    }


def test_load_non_existing_resource() -> None:
    with pytest.raises(NotFoundResourceError):
        _ = CsvFileLoader().load(FIXTURES / "not-exists.csv", "en", "domain1")


def test_load_non_local_resource() -> None:
    with pytest.raises(InvalidResourceError):
        _ = CsvFileLoader().load("http://example.com/resources.csv", "en", "domain1")


def test_set_csv_control(tmp_path: Path) -> None:
    resource = tmp_path / "messages.en.csv"
    _ = resource.write_text("'a,b',c\n#x,y\nd,'e''f'\n", encoding="utf-8")
    loader = CsvFileLoader()

    loader.set_csv_control(",", "'")

    assert loader.load(resource, "en").all("messages") == {"a,b": "c", "d": "e'f"}


def test_an_unterminated_quote_cannot_be_loaded(tmp_path: Path) -> None:
    resource = tmp_path / "messages.en.csv"
    _ = resource.write_text('foo;"bar\n', encoding="utf-8")

    with pytest.raises(InvalidResourceError, match=re.escape(str(resource))):
        _ = CsvFileLoader().load(resource, "en")
