"""What every file loader shares: finding the file, reading it, recording it."""

from __future__ import annotations

import os
import re
from typing import TYPE_CHECKING, override

import pytest

from xtr_translation.exception import InvalidResourceError, NotFoundResourceError
from xtr_translation.loader import FileLoader

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path


class _TextFileLoader(FileLoader):
    """Reads each line ``id=text`` of a file; an empty file reads as nothing at all."""

    @override
    def _load_resource(self, path: Path) -> object:
        text = self._read_text(path)
        if not text:
            return None
        if text == "scalar":
            return 42
        return dict(line.split("=", 1) for line in text.splitlines())


class _ReturningLoader(FileLoader):
    def __init__(self, produce: Callable[[], object]) -> None:
        self._produce: Callable[[], object] = produce

    @override
    def _load_resource(self, path: Path) -> object:
        return self._produce()


def test_load_records_the_resolved_file(tmp_path: Path) -> None:
    file = tmp_path / "messages.en.txt"
    _ = file.write_text("foo=bar", encoding="utf-8")

    catalogue = _TextFileLoader().load(str(file), "en", "domain1")

    assert catalogue.all("domain1") == {"foo": "bar"}
    assert catalogue.get_locale() == "en"
    assert catalogue.get_resources() == [file.resolve()]
    assert catalogue.is_cacheable()


def test_load_accepts_a_path(tmp_path: Path) -> None:
    file = tmp_path / "messages.en.txt"
    _ = file.write_text("a.b=c", encoding="utf-8")

    catalogue = _TextFileLoader().load(file, "en")

    assert catalogue.all("messages") == {"a.b": "c"}


def test_an_empty_resource_loads_no_messages(tmp_path: Path) -> None:
    file = tmp_path / "empty.txt"
    file.touch()

    catalogue = _TextFileLoader().load(file, "en")

    assert catalogue.all("messages") == {}
    assert catalogue.get_resources() == [file.resolve()]


def test_a_resource_that_is_no_mapping_cannot_be_loaded(tmp_path: Path) -> None:
    file = tmp_path / "scalar.txt"
    _ = file.write_text("scalar", encoding="utf-8")

    with pytest.raises(InvalidResourceError, match=re.escape(f'Unable to load file "{file}"')):
        _ = _TextFileLoader().load(file, "en")


def test_nested_messages_are_flattened(tmp_path: Path) -> None:
    file = tmp_path / "nested.txt"
    file.touch()

    catalogue = _ReturningLoader(lambda: {"a": {"b": "c"}}).load(file, "en")

    assert catalogue.all("messages") == {"a.b": "c"}


def test_load_non_existing_resource(tmp_path: Path) -> None:
    with pytest.raises(NotFoundResourceError, match="not found"):
        _ = _TextFileLoader().load(tmp_path / "missing.txt", "en")


def test_a_directory_is_not_found_as_a_file(tmp_path: Path) -> None:
    with pytest.raises(NotFoundResourceError):
        _ = _TextFileLoader().load(tmp_path, "en")


@pytest.mark.parametrize(
    "resource", ["http://example.com/resources.csv", "ftp://example.com/messages.en.txt"]
)
def test_load_non_local_resource(resource: str) -> None:
    with pytest.raises(InvalidResourceError, match="not a local file"):
        _ = _TextFileLoader().load(resource, "en")


@pytest.mark.parametrize("resource", [42, None, {"foo": "bar"}])
def test_a_resource_that_is_no_path_is_refused(resource: object) -> None:
    with pytest.raises(InvalidResourceError, match="not a local file"):
        _ = _TextFileLoader().load(resource, "en")


def test_text_that_is_not_utf8_cannot_be_loaded(tmp_path: Path) -> None:
    file = tmp_path / "latin1.txt"
    _ = file.write_bytes("foo=caf\u00e9".encode("latin-1"))

    with pytest.raises(InvalidResourceError, match="UTF-8"):
        _ = _TextFileLoader().load(file, "en")


def test_a_byte_order_mark_is_not_part_of_the_text(tmp_path: Path) -> None:
    file = tmp_path / "bom.txt"
    _ = file.write_bytes(b"\xef\xbb\xbffoo=bar")

    catalogue = _TextFileLoader().load(file, "en")

    assert catalogue.all("messages") == {"foo": "bar"}


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="needs POSIX permissions")
def test_a_file_that_cannot_be_opened_is_not_found(tmp_path: Path) -> None:
    file = tmp_path / "locked.txt"
    _ = file.write_text("foo=bar", encoding="utf-8")
    file.chmod(0)

    try:
        with pytest.raises(NotFoundResourceError, match="Error opening file"):
            _ = _TextFileLoader().load(file, "en")
    finally:
        file.chmod(0o600)
