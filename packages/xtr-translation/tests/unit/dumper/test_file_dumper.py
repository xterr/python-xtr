"""What every file dumper shares: one file per domain, ICU messages in a file of their own."""

from __future__ import annotations

from typing import TYPE_CHECKING, override
from urllib.parse import urlencode

import pytest

from xtr_translation.dumper import DumperInterface, FileDumper
from xtr_translation.exception import InvalidArgumentError
from xtr_translation.message_catalogue import MessageCatalogue

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface


class _ConcreteFileDumper(FileDumper):
    @override
    def format_catalogue(
        self,
        messages: MessageCatalogueInterface,
        domain: str,
        options: Mapping[str, object] | None = None,
    ) -> str:
        return urlencode(messages.all(domain))

    @override
    def _get_extension(self) -> str:
        return "concrete"


def test_it_is_a_dumper() -> None:
    assert isinstance(_ConcreteFileDumper(), DumperInterface)


def test_dump(tmp_path: Path) -> None:
    catalogue = MessageCatalogue("en")
    catalogue.add({"foo": "bar"})

    _ConcreteFileDumper().dump(catalogue, {"path": tmp_path})

    assert (tmp_path / "messages.en.concrete").read_text(encoding="utf-8") == "foo=bar"


def test_dump_accepts_the_path_as_text(tmp_path: Path) -> None:
    catalogue = MessageCatalogue("en", {"messages": {"foo": "bar"}})

    _ConcreteFileDumper().dump(catalogue, {"path": str(tmp_path)})

    assert (tmp_path / "messages.en.concrete").is_file()


def test_dump_intl(tmp_path: Path) -> None:
    catalogue = MessageCatalogue("en")
    catalogue.add({"foo": "bar"}, "d1")
    catalogue.add({"bar": "foo"}, "d1+intl-icu")
    catalogue.add({"bar": "foo"}, "d2+intl-icu")

    _ConcreteFileDumper().dump(catalogue, {"path": tmp_path})

    assert (tmp_path / "d1.en.concrete").read_text(encoding="utf-8") == "foo=bar"
    assert (tmp_path / "d1+intl-icu.en.concrete").read_text(encoding="utf-8") == "bar=foo"
    assert not (tmp_path / "d2.en.concrete").exists()
    assert (tmp_path / "d2+intl-icu.en.concrete").read_text(encoding="utf-8") == "bar=foo"


def test_dump_intl_leaves_the_catalogue_as_it_was(tmp_path: Path) -> None:
    catalogue = MessageCatalogue("en", {"d1": {"foo": "bar"}, "d1+intl-icu": {"bar": "foo"}})

    _ConcreteFileDumper().dump(catalogue, {"path": tmp_path})

    assert catalogue.all("d1+intl-icu") == {"bar": "foo"}
    assert catalogue.all("d1") == {"bar": "foo", "foo": "bar"}


def test_dump_creates_nested_directories_and_file(tmp_path: Path) -> None:
    catalogue = MessageCatalogue("en")
    catalogue.add({"foo": "bar"})
    dumper = _ConcreteFileDumper()
    dumper.set_relative_path_template("test/translations/%domain%.%locale%.%extension%")

    dumper.dump(catalogue, {"path": tmp_path})

    assert (tmp_path / "test/translations/messages.en.concrete").is_file()


def test_dump_into_a_directory_that_already_exists(tmp_path: Path) -> None:
    (tmp_path / "translations").mkdir()
    catalogue = MessageCatalogue("en", {"messages": {"foo": "bar"}})
    dumper = _ConcreteFileDumper()
    dumper.set_relative_path_template("translations/%domain%.%locale%.%extension%")

    dumper.dump(catalogue, {"path": tmp_path})

    assert (tmp_path / "translations/messages.en.concrete").read_text(encoding="utf-8") == (
        "foo=bar"
    )


@pytest.mark.parametrize("options", [None, {}, {"path": 42}])
def test_the_dumper_needs_a_path_option(options: Mapping[str, object] | None) -> None:
    catalogue = MessageCatalogue("en", {"messages": {"foo": "bar"}})

    with pytest.raises(InvalidArgumentError, match="path option"):
        _ConcreteFileDumper().dump(catalogue, options)
