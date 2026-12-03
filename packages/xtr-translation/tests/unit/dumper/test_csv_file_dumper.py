"""A domain written as two-column CSV rows."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.support.fixtures import FIXTURES
from xtr_translation.dumper import CsvFileDumper
from xtr_translation.loader import CsvFileLoader
from xtr_translation.message_catalogue import MessageCatalogue

if TYPE_CHECKING:
    from pathlib import Path


def test_format_catalogue() -> None:
    catalogue = MessageCatalogue("en")
    catalogue.add({"foo": "bar", "bar": "foo\nfoo", "foo;foo": "bar"})

    formatted = CsvFileDumper().format_catalogue(catalogue, "messages")

    assert formatted == (FIXTURES / "valid.csv").read_text(encoding="utf-8")


def test_set_csv_control() -> None:
    catalogue = MessageCatalogue("en", {"messages": {"a,b": "c", "d": "e'f"}})
    dumper = CsvFileDumper()

    dumper.set_csv_control(",", "'")

    assert dumper.format_catalogue(catalogue, "messages") == "'a,b',c\nd,'e''f'\n"


def test_a_dumped_domain_loads_back_unchanged(tmp_path: Path) -> None:
    messages = {"a;b": 'say "hi"', "multi\nline": "one\r\ntwo", "#tag": "x", "empty": ""}
    catalogue = MessageCatalogue("en", {"messages": messages})

    CsvFileDumper().dump(catalogue, {"path": tmp_path})

    loaded = CsvFileLoader().load(tmp_path / "messages.en.csv", "en")
    assert loaded.all("messages") == {
        "a;b": 'say "hi"',
        "multi\nline": "one\r\ntwo",
        "empty": "",
    }
