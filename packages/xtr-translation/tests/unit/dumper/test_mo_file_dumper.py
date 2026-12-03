"""A domain written as a compiled gettext MO file."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.support.fixtures import FIXTURES
from xtr_translation.dumper.mo_file_dumper import MoFileDumper
from xtr_translation.loader.mo_file_loader import MoFileLoader
from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.message_catalogue_interface import INTL_DOMAIN_SUFFIX

if TYPE_CHECKING:
    from pathlib import Path


def test_format_catalogue() -> None:
    catalogue = MessageCatalogue("en")
    catalogue.add({"foo": "bar"})

    formatted = MoFileDumper().format_catalogue(catalogue, "messages")

    assert formatted.encode("latin-1") == (FIXTURES / "resources.mo").read_bytes()


def test_dump_writes_the_bytes_of_the_file(tmp_path: Path) -> None:
    catalogue = MessageCatalogue("en", {"messages": {"foo": "bar"}})

    MoFileDumper().dump(catalogue, {"path": tmp_path})

    assert (tmp_path / "messages.en.mo").read_bytes() == (FIXTURES / "resources.mo").read_bytes()


def test_dump_writes_icu_messages_to_a_file_of_their_own(tmp_path: Path) -> None:
    catalogue = MessageCatalogue(
        "en",
        {"messages": {"plain": "text"}, "messages" + INTL_DOMAIN_SUFFIX: {"icu": "{n, number}"}},
    )

    MoFileDumper().dump(catalogue, {"path": tmp_path})

    loader = MoFileLoader()
    plain = loader.load(tmp_path / "messages.en.mo", "en").all("messages")
    icu = loader.load(tmp_path / f"messages{INTL_DOMAIN_SUFFIX}.en.mo", "en").all("messages")
    assert (plain, icu) == ({"plain": "text"}, {"icu": "{n, number}"})
    assert catalogue.all("messages" + INTL_DOMAIN_SUFFIX) == {"icu": "{n, number}"}


def test_a_domain_of_icu_messages_only_writes_no_plain_file(tmp_path: Path) -> None:
    catalogue = MessageCatalogue("en", {"messages" + INTL_DOMAIN_SUFFIX: {"icu": "x"}})

    MoFileDumper().dump(catalogue, {"path": tmp_path})

    assert sorted(path.name for path in tmp_path.iterdir()) == [
        f"messages{INTL_DOMAIN_SUFFIX}.en.mo"
    ]


def test_a_dumped_domain_loads_back_unchanged(tmp_path: Path) -> None:
    messages = {"foo|foos": "bar|bars", "caf\u00e9": "th\u00e9 \u2603", "multi": "one\ntwo"}
    catalogue = MessageCatalogue("fr", {"messages": messages})

    MoFileDumper().dump(catalogue, {"path": tmp_path})

    loaded = MoFileLoader().load(tmp_path / "messages.fr.mo", "fr")
    assert loaded.all("messages") == messages
