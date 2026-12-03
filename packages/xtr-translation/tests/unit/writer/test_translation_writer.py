"""Catalogues written out by the dumper added for a format."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, final, override

import pytest

from xtr_translation.dumper import CsvFileDumper, DumperInterface, JsonFileDumper
from xtr_translation.exception import InvalidArgumentError
from xtr_translation.loader import JsonFileLoader
from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.reader import TranslationReader
from xtr_translation.writer import TranslationWriter, TranslationWriterInterface

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface


@final
class _RecordingDumper(DumperInterface):
    """Remembers every catalogue it was asked to write, with the options it was given."""

    def __init__(self) -> None:
        self.calls: list[tuple[MessageCatalogueInterface, Mapping[str, object] | None]] = []

    @override
    def dump(
        self, messages: MessageCatalogueInterface, options: Mapping[str, object] | None = None
    ) -> None:
        self.calls.append((messages, options))


@final
class _FlatDumper(DumperInterface):
    """Writes one file straight into the ``path`` option, creating no directory of its own."""

    @override
    def dump(
        self, messages: MessageCatalogueInterface, options: Mapping[str, object] | None = None
    ) -> None:
        directory = (options or {})["path"]
        assert isinstance(directory, Path)
        _ = (directory / f"{messages.get_locale()}.txt").write_text("", encoding="utf-8")


def test_it_is_a_translation_writer() -> None:
    assert isinstance(TranslationWriter(), TranslationWriterInterface)


def test_write() -> None:
    dumper = _RecordingDumper()
    writer = TranslationWriter()
    writer.add_dumper("test", dumper)
    catalogue = MessageCatalogue("en")

    writer.write(catalogue, "test")

    assert dumper.calls == [(catalogue, None)]


def test_write_hands_the_options_to_the_dumper(tmp_path: Path) -> None:
    dumper = _RecordingDumper()
    writer = TranslationWriter()
    writer.add_dumper("test", dumper)
    catalogue = MessageCatalogue("en")
    options = {"path": tmp_path, "indent": 2}

    writer.write(catalogue, "test", options)

    assert dumper.calls == [(catalogue, options)]


def test_get_formats() -> None:
    writer = TranslationWriter()
    writer.add_dumper("foo", JsonFileDumper())
    writer.add_dumper("bar", CsvFileDumper())

    assert writer.get_formats() == ["foo", "bar"]


def test_format_is_not_supported() -> None:
    writer = TranslationWriter()

    with pytest.raises(
        InvalidArgumentError, match=re.escape('There is no dumper associated with format "foo".')
    ):
        writer.write(MessageCatalogue("en"), "foo")


def test_a_dumper_added_again_for_a_format_replaces_the_first() -> None:
    first = _RecordingDumper()
    second = _RecordingDumper()
    writer = TranslationWriter()
    writer.add_dumper("foo", first)
    writer.add_dumper("foo", second)
    catalogue = MessageCatalogue("en")

    writer.write(catalogue, "foo")

    assert (first.calls, second.calls) == ([], [(catalogue, None)])


def test_the_path_is_created_with_its_parents_before_the_dumper_runs(tmp_path: Path) -> None:
    writer = TranslationWriter()
    writer.add_dumper("flat", _FlatDumper())

    writer.write(MessageCatalogue("en"), "flat", {"path": tmp_path / "a" / "b"})

    assert (tmp_path / "a" / "b" / "en.txt").is_file()


def test_the_path_may_be_given_as_text(tmp_path: Path) -> None:
    writer = TranslationWriter()
    writer.add_dumper("json", JsonFileDumper())

    writer.write(MessageCatalogue("en"), "json", {"path": str(tmp_path / "translations")})

    assert (tmp_path / "translations").is_dir()


def test_unwritable_directory(tmp_path: Path) -> None:
    dumper = _RecordingDumper()
    writer = TranslationWriter()
    writer.add_dumper("foo", dumper)
    path = tmp_path / "file"
    path.touch()

    with pytest.raises(FileExistsError):
        writer.write(MessageCatalogue("en"), "foo", {"path": path})

    assert dumper.calls == []


@pytest.mark.parametrize("path", [42, b"translations"])
def test_a_path_option_naming_no_directory_is_refused(path: object) -> None:
    dumper = _RecordingDumper()
    writer = TranslationWriter()
    writer.add_dumper("foo", dumper)

    with pytest.raises(InvalidArgumentError, match="path option"):
        writer.write(MessageCatalogue("en"), "foo", {"path": path})

    assert dumper.calls == []


def test_a_written_catalogue_reads_back_unchanged(tmp_path: Path) -> None:
    written = MessageCatalogue(
        "fr",
        {
            "messages": {"hello": "Bonjour", "a.b": "c"},
            "messages+intl-icu": {"files": "{n, plural, one {# fichier} other {# fichiers}}"},
            "app.admin": {"title": "Administration"},
        },
    )
    writer = TranslationWriter()
    writer.add_dumper("json", JsonFileDumper())
    reader = TranslationReader()
    reader.add_loader("json", JsonFileLoader())
    read_back = MessageCatalogue("fr")

    writer.write(written, "json", {"path": tmp_path / "translations"})
    reader.read(tmp_path / "translations", read_back)

    assert (read_back.all(), read_back.all("messages+intl-icu")) == (
        written.all(),
        written.all("messages+intl-icu"),
    )
