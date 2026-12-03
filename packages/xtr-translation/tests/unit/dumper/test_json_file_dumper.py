"""A domain written as a JSON object."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.support.fixtures import FIXTURES
from xtr_translation.dumper import JsonFileDumper
from xtr_translation.exception import InvalidArgumentError
from xtr_translation.loader import JsonFileLoader
from xtr_translation.message_catalogue import MessageCatalogue

if TYPE_CHECKING:
    from pathlib import Path


def test_format_catalogue() -> None:
    catalogue = MessageCatalogue("en")
    catalogue.add({"foo": "bar"})

    formatted = JsonFileDumper().format_catalogue(catalogue, "messages")

    assert formatted == (FIXTURES / "resources.json").read_text(encoding="utf-8")


def test_dump_with_custom_encoding() -> None:
    catalogue = MessageCatalogue("en")
    catalogue.add({"foo": '"bar"', "caf\u00e9": "th\u00e9"})

    formatted = JsonFileDumper().format_catalogue(
        catalogue, "messages", {"indent": None, "ensure_ascii": True}
    )

    assert formatted == '{"foo": "\\"bar\\"", "caf\\u00e9": "th\\u00e9"}'


def test_text_beyond_ascii_is_written_as_is_by_default() -> None:
    catalogue = MessageCatalogue("fr", {"messages": {"caf\u00e9": "th\u00e9"}})

    formatted = JsonFileDumper().format_catalogue(catalogue, "messages")

    assert formatted == '{\n    "caf\u00e9": "th\u00e9"\n}'


@pytest.mark.parametrize("options", [{"indent": "4"}, {"indent": True}, {"ensure_ascii": 1}])
def test_an_option_of_the_wrong_type_is_refused(options: dict[str, object]) -> None:
    catalogue = MessageCatalogue("en", {"messages": {"foo": "bar"}})

    with pytest.raises(InvalidArgumentError, match=next(iter(options))):
        _ = JsonFileDumper().format_catalogue(catalogue, "messages", options)


def test_a_dumped_domain_loads_back_unchanged(tmp_path: Path) -> None:
    messages = {"a.b": "c", "quote": 'say "hi"', "multi": "one\ntwo", "caf\u00e9": "th\u00e9"}
    catalogue = MessageCatalogue("fr", {"messages": messages})

    JsonFileDumper().dump(catalogue, {"path": tmp_path})

    loaded = JsonFileLoader().load(tmp_path / "messages.fr.json", "fr")
    assert loaded.all("messages") == messages
