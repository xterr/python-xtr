"""A domain written as a Qt TS document."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.support.catalogue_without_metadata import CatalogueWithoutMetadata
from tests.support.fixtures import FIXTURES
from xtr_translation.dumper.qt_file_dumper import QtFileDumper
from xtr_translation.loader.qt_file_loader import QtFileLoader
from xtr_translation.message_catalogue import MessageCatalogue

if TYPE_CHECKING:
    from pathlib import Path


def test_format_catalogue() -> None:
    catalogue = MessageCatalogue("en")
    catalogue.add({"foo": "bar", "foo_bar": "foobar", "bar_foo": "barfoo"}, "resources")
    catalogue.set_metadata(
        "foo_bar",
        {
            "comments": ["Comment 1", "Comment 2"],
            "flags": ["fuzzy", "another"],
            "sources": ["src/file_1", "src/file_2:50"],
        },
        "resources",
    )
    catalogue.set_metadata(
        "bar_foo",
        {"comments": "Comment", "flags": "fuzzy", "sources": "src/file_1"},
        "resources",
    )

    formatted = QtFileDumper().format_catalogue(catalogue, "resources")

    assert formatted == (FIXTURES / "resources.ts").read_text(encoding="utf-8")


def test_a_domain_without_messages_holds_only_its_name() -> None:
    catalogue = MessageCatalogue("en")

    formatted = QtFileDumper().format_catalogue(catalogue, "empty")

    assert formatted == (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<TS>\n"
        "  <context>\n"
        "    <name>empty</name>\n"
        "  </context>\n"
        "</TS>\n"
    )


def test_text_and_locations_are_escaped() -> None:
    catalogue = MessageCatalogue("en", {"messages": {"a & <b>": "", "x": "one\r\ntwo"}})
    catalogue.set_metadata("x", {"sources": ['dir/"q" & <t>\t.py:7:8']})

    formatted = QtFileDumper().format_catalogue(catalogue, "messages")

    assert "<source>a &amp; &lt;b&gt;</source>\n      <translation/>" in formatted
    assert "<translation>one&#13;\ntwo</translation>" in formatted
    assert '<location filename="dir/&quot;q&quot; &amp; &lt;t&gt;&#9;.py" line="7:8"/>' in formatted


def test_metadata_that_is_not_a_mapping_is_ignored() -> None:
    catalogue = MessageCatalogue("en", {"messages": {"x": "y"}})
    catalogue.set_metadata("x", "src/file_1")

    formatted = QtFileDumper().format_catalogue(catalogue, "messages")

    assert "<location" not in formatted


def test_sources_set_to_none_give_no_location() -> None:
    catalogue = MessageCatalogue("en", {"messages": {"x": "y"}})
    catalogue.set_metadata("x", {"sources": None})

    formatted = QtFileDumper().format_catalogue(catalogue, "messages")

    assert "<location" not in formatted


def test_a_catalogue_keeping_no_metadata_is_written_without_locations() -> None:
    catalogue = CatalogueWithoutMetadata("en", {"messages": {"x": "y"}})

    formatted = QtFileDumper().format_catalogue(catalogue, "messages")

    assert "<location" not in formatted
    assert "<source>x</source>\n      <translation>y</translation>" in formatted


def test_a_dumped_domain_loads_back_unchanged(tmp_path: Path) -> None:
    messages = {
        "a.b": "c",
        "quote": 'say "hi" & <go>',
        "multi": "one\r\ntwo\n",
        "caf\u00e9": "th\u00e9",
    }
    catalogue = MessageCatalogue("fr", {"messages": messages})
    catalogue.set_metadata("a.b", {"sources": ["src/app.py:3"]})

    QtFileDumper().dump(catalogue, {"path": tmp_path})

    loaded = QtFileLoader().load(tmp_path / "messages.fr.ts", "fr")
    assert loaded.all("messages") == messages
