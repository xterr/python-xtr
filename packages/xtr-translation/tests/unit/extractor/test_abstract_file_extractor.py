from __future__ import annotations

from typing import TYPE_CHECKING, override

import pytest

from xtr_translation.exception import InvalidArgumentError
from xtr_translation.extractor import AbstractFileExtractor

if TYPE_CHECKING:
    from collections.abc import Iterable
    from os import PathLike
    from pathlib import Path


class _TextExtractor(AbstractFileExtractor):
    """Reads ``.txt`` files; a directory yields its own ``.txt`` files only."""

    __slots__: tuple[str, ...] = ()

    def files(self, resource: str | PathLike[str] | Iterable[str | PathLike[str]]) -> list[Path]:
        return self._extract_files(resource)

    @override
    def _can_be_extracted(self, file: Path) -> bool:
        return file.suffix == ".txt" and self._is_file(file)

    @override
    def _extract_from_directory(self, directory: Path) -> Iterable[Path]:
        return sorted(directory.glob("*.txt"))


def _touch(file: Path) -> Path:
    file.touch()
    return file


def test_a_file_of_its_kind_is_read(tmp_path: Path) -> None:
    file = _touch(tmp_path / "a.txt")

    assert _TextExtractor().files(file) == [file]


def test_a_file_named_as_text_is_read(tmp_path: Path) -> None:
    file = _touch(tmp_path / "a.txt")

    assert _TextExtractor().files(str(file)) == [file]


def test_a_file_of_another_kind_is_left_out(tmp_path: Path) -> None:
    file = _touch(tmp_path / "a.md")

    assert _TextExtractor().files(file) == []


def test_a_directory_yields_what_the_extractor_finds_in_it(tmp_path: Path) -> None:
    first = _touch(tmp_path / "a.txt")
    second = _touch(tmp_path / "b.txt")
    _ = _touch(tmp_path / "c.md")

    assert _TextExtractor().files(tmp_path) == [first, second]


def test_a_path_naming_nothing_is_refused(tmp_path: Path) -> None:
    with pytest.raises(InvalidArgumentError, match="does not exist"):
        _ = _TextExtractor().files(tmp_path / "missing")


def test_of_several_files_those_of_another_kind_are_left_out(tmp_path: Path) -> None:
    text = _touch(tmp_path / "a.txt")
    other = _touch(tmp_path / "b.md")

    assert _TextExtractor().files([str(text), other, tmp_path / "missing.md"]) == [text]


def test_of_several_files_one_of_its_kind_that_does_not_exist_is_refused(tmp_path: Path) -> None:
    with pytest.raises(InvalidArgumentError, match=r'"[^"]*missing\.txt" file does not exist'):
        _ = _TextExtractor().files([tmp_path / "missing.txt"])
