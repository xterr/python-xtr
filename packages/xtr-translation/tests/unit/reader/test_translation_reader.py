"""Translation files found under a directory, read into a catalogue."""

from __future__ import annotations

import os
import re
from typing import TYPE_CHECKING

import pytest

from xtr_translation.exception import NotFoundResourceError
from xtr_translation.loader import CsvFileLoader, JsonFileLoader
from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.reader import TranslationReader, TranslationReaderInterface

if TYPE_CHECKING:
    from pathlib import Path


def _write(file: Path, content: str = '{"x": "y"}') -> Path:
    file.parent.mkdir(parents=True, exist_ok=True)
    _ = file.write_text(content, encoding="utf-8")
    return file


def _read(directory: Path | str, locale: str = "fr") -> MessageCatalogue:
    reader = TranslationReader()
    reader.add_loader("json", JsonFileLoader())
    catalogue = MessageCatalogue(locale)
    reader.read(directory, catalogue)
    return catalogue


def test_it_is_a_translation_reader() -> None:
    assert isinstance(TranslationReader(), TranslationReaderInterface)


def test_every_file_of_the_catalogue_locale_is_read(tmp_path: Path) -> None:
    _ = _write(tmp_path / "messages.fr.json", '{"hello": "Bonjour"}')
    _ = _write(tmp_path / "security.fr.json", '{"denied": "Refus\u00e9"}')

    catalogue = _read(tmp_path)

    assert catalogue.all() == {
        "messages": {"hello": "Bonjour"},
        "security": {"denied": "Refus\u00e9"},
    }


def test_the_domain_is_the_whole_name_before_the_locale(tmp_path: Path) -> None:
    _ = _write(tmp_path / "admin.users.fr.json")

    catalogue = _read(tmp_path)

    assert catalogue.all() == {"admin.users": {"x": "y"}}


def test_files_of_other_locales_and_formats_are_ignored(tmp_path: Path) -> None:
    for name in (
        "messages.en.json",
        "messages.fr_FR.json",
        "messages.FR.json",
        "messages.fr.csv",
        "messages.fr.json.bak",
        "messagesfr.json",
        "fr.json",
    ):
        _ = _write(tmp_path / name)

    catalogue = _read(tmp_path)

    assert catalogue.all() == {}


def test_a_directory_that_does_not_exist_holds_no_messages(tmp_path: Path) -> None:
    catalogue = _read(tmp_path / "missing")

    assert catalogue.all() == {}


def test_a_file_in_place_of_the_directory_holds_no_messages(tmp_path: Path) -> None:
    file = _write(tmp_path / "messages.fr.json")

    catalogue = _read(file)

    assert catalogue.all() == {}


def test_the_directory_may_be_given_as_text(tmp_path: Path) -> None:
    _ = _write(tmp_path / "messages.fr.json")

    catalogue = _read(str(tmp_path))

    assert catalogue.all() == {"messages": {"x": "y"}}


def test_files_in_subdirectories_are_read(tmp_path: Path) -> None:
    _ = _write(tmp_path / "admin" / "users" / "admin.fr.json")

    catalogue = _read(tmp_path)

    assert catalogue.all() == {"admin": {"x": "y"}}


def test_hidden_files_and_directories_are_skipped(tmp_path: Path) -> None:
    _ = _write(tmp_path / ".messages.fr.json")
    _ = _write(tmp_path / ".fr.json")
    _ = _write(tmp_path / ".git" / "messages.fr.json")

    catalogue = _read(tmp_path)

    assert catalogue.all() == {}


def test_the_messages_of_an_icu_file_stay_icu_messages(tmp_path: Path) -> None:
    _ = _write(tmp_path / "messages+intl-icu.fr.json", '{"n": "{n, plural, other {#}}"}')

    catalogue = _read(tmp_path)

    assert catalogue.all("messages+intl-icu") == {"n": "{n, plural, other {#}}"}


def test_every_file_read_is_recorded_on_the_catalogue(tmp_path: Path) -> None:
    file = _write(tmp_path / "messages.fr.json")

    catalogue = _read(tmp_path)

    assert catalogue.get_resources() == [file.resolve()]


def test_formats_are_read_in_the_order_their_loaders_were_added(tmp_path: Path) -> None:
    _ = _write(tmp_path / "messages.fr.csv", "shared;from csv\n")
    _ = _write(tmp_path / "messages.fr.json", '{"shared": "from json"}')
    reader = TranslationReader()
    reader.add_loader("json", JsonFileLoader())
    reader.add_loader("csv", CsvFileLoader())
    catalogue = MessageCatalogue("fr")

    reader.read(tmp_path, catalogue)

    assert catalogue.get("shared") == "from csv"


def test_the_files_of_a_directory_are_read_before_those_of_its_subdirectories(
    tmp_path: Path,
) -> None:
    _ = _write(tmp_path / "b" / "messages.fr.json", '{"x": "b"}')
    _ = _write(tmp_path / "a" / "messages.fr.json", '{"x": "a"}')
    _ = _write(tmp_path / "messages.fr.json", '{"x": "top"}')

    catalogue = _read(tmp_path)

    assert catalogue.get("x") == "b"


def test_a_loader_added_again_for_a_format_replaces_the_first(tmp_path: Path) -> None:
    _ = _write(tmp_path / "messages.fr.json", "x;from csv\n")
    reader = TranslationReader()
    reader.add_loader("json", JsonFileLoader())
    reader.add_loader("json", CsvFileLoader())
    catalogue = MessageCatalogue("fr")

    reader.read(tmp_path, catalogue)

    assert catalogue.all() == {"messages": {"x": "from csv"}}


def test_without_a_loader_nothing_is_read(tmp_path: Path) -> None:
    _ = _write(tmp_path / "messages.fr.json")
    catalogue = MessageCatalogue("fr")

    TranslationReader().read(tmp_path, catalogue)

    assert catalogue.all() == {}


def test_a_symbolic_link_to_a_file_is_read(tmp_path: Path) -> None:
    target = _write(tmp_path / "shared" / "source.json")
    translations = tmp_path / "translations"
    translations.mkdir()
    (translations / "messages.fr.json").symlink_to(target)

    catalogue = _read(translations)

    assert catalogue.all() == {"messages": {"x": "y"}}


def test_a_symbolic_link_to_a_directory_is_not_walked_into(tmp_path: Path) -> None:
    _ = _write(tmp_path / "elsewhere" / "messages.fr.json")
    translations = tmp_path / "translations"
    translations.mkdir()
    (translations / "linked").symlink_to(tmp_path / "elsewhere", target_is_directory=True)

    catalogue = _read(translations)

    assert catalogue.all() == {}


def test_a_symbolic_link_back_up_the_tree_does_not_make_the_walk_loop(tmp_path: Path) -> None:
    _ = _write(tmp_path / "messages.fr.json")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "up").symlink_to(tmp_path, target_is_directory=True)

    catalogue = _read(tmp_path)

    assert catalogue.all() == {"messages": {"x": "y"}}


def test_a_link_named_like_a_file_but_leading_to_a_directory_is_skipped(tmp_path: Path) -> None:
    (tmp_path / "target").mkdir()
    (tmp_path / "messages.fr.json").symlink_to(tmp_path / "target", target_is_directory=True)

    catalogue = _read(tmp_path)

    assert catalogue.all() == {}


def test_a_link_named_like_a_file_but_leading_nowhere_is_not_found(tmp_path: Path) -> None:
    looping = tmp_path / "messages.fr.json"
    looping.symlink_to(looping)

    with pytest.raises(NotFoundResourceError, match=re.escape(str(looping))):
        _ = _read(tmp_path)


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="needs POSIX permissions")
def test_a_directory_that_cannot_be_listed_stops_the_read(tmp_path: Path) -> None:
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0)

    try:
        with pytest.raises(PermissionError):
            _ = _read(tmp_path)
    finally:
        locked.chmod(0o700)
