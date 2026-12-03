"""A domain written as a gettext PO file."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.support.fixtures import FIXTURES
from xtr_translation.dumper.po_file_dumper import PoFileDumper
from xtr_translation.loader.po_file_loader import PoFileLoader
from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.message_catalogue_interface import INTL_DOMAIN_SUFFIX

if TYPE_CHECKING:
    from pathlib import Path


def test_format_catalogue() -> None:
    catalogue = MessageCatalogue("en")
    catalogue.add({"foo": "bar", "bar": "foo", "foo_bar": "foobar", "bar_foo": "barfoo"})
    catalogue.set_metadata(
        "foo_bar",
        {
            "comments": ["Comment 1", "Comment 2"],
            "flags": ["fuzzy", "another"],
            "sources": ["src/file_1", "src/file_2:50"],
        },
    )
    catalogue.set_metadata(
        "bar_foo", {"comments": "Comment", "flags": "fuzzy", "sources": "src/file_1"}
    )

    formatted = PoFileDumper().format_catalogue(catalogue, "messages")

    assert formatted == (FIXTURES / "resources.po").read_text(encoding="utf-8")


def test_dump_intl_domain_keeps_pipes() -> None:
    message_id = "{{subject}} must not be an instance of {{class|quote}}"
    catalogue = MessageCatalogue("en")
    catalogue.set(message_id, message_id, "messages" + INTL_DOMAIN_SUFFIX)

    dump = PoFileDumper().format_catalogue(catalogue, "messages" + INTL_DOMAIN_SUFFIX)

    assert f'msgid "{message_id}"' in dump
    assert "msgid_plural" not in dump


def test_dump_plurals() -> None:
    catalogue = MessageCatalogue("en")
    catalogue.add(
        {
            "foo|foos": "bar|bars",
            "{0} no foos|one foo|%count% foos": "{0} no bars|one bar|%count% bars",
        }
    )

    formatted = PoFileDumper().format_catalogue(catalogue, "messages")

    assert formatted == (FIXTURES / "plurals.po").read_text(encoding="utf-8")


def test_an_escaped_pipe_stays_inside_its_form() -> None:
    catalogue = MessageCatalogue("en", {"messages": {"a||b|c": "x||y|z"}})

    formatted = PoFileDumper().format_catalogue(catalogue, "messages")

    assert 'msgid "a|b"\nmsgid_plural "c"\nmsgstr[0] "x|y"\nmsgstr[1] "z"\n' in formatted


def test_control_characters_quotes_and_backslashes_are_escaped() -> None:
    catalogue = MessageCatalogue(
        "en", {"messages": {'say "hi"': "a\\b\n\t\r\x07\x0b\x08\x0c\x00\x1f"}}
    )

    formatted = PoFileDumper().format_catalogue(catalogue, "messages")

    assert 'msgid "say \\"hi\\""\nmsgstr "a\\\\b\\n\\t\\r\\a\\v\\b\\f\\000\\037"\n' in formatted


def test_a_dumped_domain_loads_back_unchanged(tmp_path: Path) -> None:
    messages = {
        "foo|foos": "bar|bars",
        "quote": 'say "hi"',
        "multi": "one\ntwo",
        "caf\u00e9": "th\u00e9",
        "back\\slash": "x",
    }
    catalogue = MessageCatalogue("fr", {"messages": messages})

    PoFileDumper().dump(catalogue, {"path": tmp_path})

    loaded = PoFileLoader().load(tmp_path / "messages.fr.po", "fr")
    assert loaded.all("messages") == messages
