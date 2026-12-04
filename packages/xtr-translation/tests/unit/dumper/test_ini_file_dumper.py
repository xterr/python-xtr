"""A domain written as INI keys with quoted values."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.support.fixtures import FIXTURES
from xtr_translation.dumper import IniFileDumper
from xtr_translation.loader import IniFileLoader
from xtr_translation.message_catalogue import MessageCatalogue

if TYPE_CHECKING:
    from pathlib import Path


def test_format_catalogue() -> None:
    catalogue = MessageCatalogue("en")
    catalogue.add({"foo": "bar"})

    formatted = IniFileDumper().format_catalogue(catalogue, "messages")

    assert formatted == (FIXTURES / "resources.ini").read_text(encoding="utf-8")


def test_quotes_in_a_message_are_escaped() -> None:
    catalogue = MessageCatalogue("en", {"messages": {"say": 'He said "hi"'}})

    formatted = IniFileDumper().format_catalogue(catalogue, "messages")

    assert formatted == 'say="He said \\"hi\\""\n'


def test_a_dumped_domain_loads_back_unchanged(tmp_path: Path) -> None:
    messages = {"Say": 'He said "hi"', "rate": "100% of %(x)s", "ends": "back\\", "a.b": "c"}
    catalogue = MessageCatalogue("en", {"messages": messages})

    IniFileDumper().dump(catalogue, {"path": tmp_path})

    loaded = IniFileLoader().load(tmp_path / "messages.en.ini", "en")
    assert loaded.all("messages") == messages
