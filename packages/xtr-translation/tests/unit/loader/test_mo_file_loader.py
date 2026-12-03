"""Messages read from a compiled gettext MO file."""

from __future__ import annotations

import struct
from typing import TYPE_CHECKING

import pytest

from tests.support.fixtures import FIXTURES
from xtr_translation.dumper.mo_file_dumper import MoFileDumper
from xtr_translation.exception import InvalidResourceError, NotFoundResourceError
from xtr_translation.loader.mo_file_loader import MoFileLoader
from xtr_translation.message_catalogue import MessageCatalogue

if TYPE_CHECKING:
    from pathlib import Path

_HEADER = MoFileLoader.MO_HEADER_SIZE


def _write(tmp_path: Path, content: bytes) -> Path:
    resource = tmp_path / "messages.en.mo"
    _ = resource.write_bytes(content)
    return resource


def _big_endian(entries: list[tuple[bytes, bytes]]) -> bytes:
    """Lay out ``entries`` as a big-endian file would, strings after the two tables."""
    count = len(entries)
    strings_start = _HEADER + 16 * count
    tables = b""
    blob = b""
    for column in ([entry[0] for entry in entries], [entry[1] for entry in entries]):
        for text in column:
            tables += struct.pack(">2I", len(text), strings_start + len(blob))
            blob += text + b"\0"
    header = struct.pack(
        ">7I",
        MoFileLoader.MO_LITTLE_ENDIAN_MAGIC,
        0,
        count,
        _HEADER,
        _HEADER + 8 * count,
        0,
        strings_start,
    )
    return header + tables + blob


def test_load() -> None:
    resource = FIXTURES / "resources.mo"

    catalogue = MoFileLoader().load(resource, "en", "domain1")

    assert catalogue.all("domain1") == {"foo": "bar"}
    assert catalogue.get_locale() == "en"
    assert catalogue.get_resources() == [resource.resolve()]


def test_load_plurals() -> None:
    resource = FIXTURES / "plurals.mo"

    catalogue = MoFileLoader().load(resource, "en", "domain1")

    assert catalogue.all("domain1") == {
        "foo|foos": "bar|bars",
        "{0} no foos|one foo|%count% foos": "{0} no bars|one bar|%count% bars",
    }
    assert catalogue.get_resources() == [resource.resolve()]


def test_load_non_existing_resource() -> None:
    with pytest.raises(NotFoundResourceError):
        _ = MoFileLoader().load(FIXTURES / "non-existing.mo", "en", "domain1")


def test_load_invalid_resource() -> None:
    with pytest.raises(InvalidResourceError):
        _ = MoFileLoader().load(FIXTURES / "empty.mo", "en", "domain1")


def test_load_zero_messages(tmp_path: Path) -> None:
    messages = {"": "header", "0": "zero", "count": "0", "empty": "", "normal": "text"}
    catalogue = MessageCatalogue("en", {"messages": messages})
    content = MoFileDumper().format_catalogue(catalogue, "messages")
    resource = _write(tmp_path, content.encode("latin-1"))

    loaded = MoFileLoader().load(resource, "en").all("messages")

    assert loaded == {"0": "zero", "count": "0", "normal": "text"}


def test_load_empty_translation() -> None:
    resource = FIXTURES / "empty-translation.mo"

    catalogue = MoFileLoader().load(resource, "en", "message")

    assert catalogue.all("message") == {}
    assert catalogue.get_resources() == [resource.resolve()]


def test_a_big_endian_file_is_read(tmp_path: Path) -> None:
    content = _big_endian(
        [(b"", b"header"), (b"foo\0foos", b"bar\0bars"), (b"caf\xc3\xa9", b"th\xc3\xa9")]
    )

    loaded = MoFileLoader().load(_write(tmp_path, content), "en").all("messages")

    assert loaded == {"foo|foos": "bar|bars", "caf\u00e9": "th\u00e9"}


def test_a_truncated_file_cannot_be_loaded(tmp_path: Path) -> None:
    content = (FIXTURES / "resources.mo").read_bytes()

    with pytest.raises(InvalidResourceError):
        _ = MoFileLoader().load(_write(tmp_path, content[:-2]), "en")


def test_a_file_shorter_than_its_header_cannot_be_loaded(tmp_path: Path) -> None:
    content = (FIXTURES / "resources.mo").read_bytes()[: _HEADER - 1]

    with pytest.raises(InvalidResourceError):
        _ = MoFileLoader().load(_write(tmp_path, content), "en")


def test_a_file_with_another_magic_number_cannot_be_loaded(tmp_path: Path) -> None:
    content = b"\x00\x00\x00\x00" + (FIXTURES / "resources.mo").read_bytes()[4:]

    with pytest.raises(InvalidResourceError, match="not a compiled gettext"):
        _ = MoFileLoader().load(_write(tmp_path, content), "en")


def test_a_string_past_the_end_of_the_file_cannot_be_loaded(tmp_path: Path) -> None:
    content = bytearray((FIXTURES / "resources.mo").read_bytes())
    struct.pack_into("<I", content, _HEADER + 4, 1_000_000)

    with pytest.raises(InvalidResourceError, match="past the end"):
        _ = MoFileLoader().load(_write(tmp_path, bytes(content)), "en")


def test_a_count_of_strings_the_file_cannot_hold_is_refused(tmp_path: Path) -> None:
    content = bytearray((FIXTURES / "resources.mo").read_bytes())
    struct.pack_into("<I", content, 8, 0xFFFFFFFF)

    with pytest.raises(InvalidResourceError, match="past the end"):
        _ = MoFileLoader().load(_write(tmp_path, bytes(content)), "en")


def test_text_that_is_not_utf8_cannot_be_loaded(tmp_path: Path) -> None:
    content = _big_endian([(b"foo", b"\xff")])

    with pytest.raises(InvalidResourceError, match="UTF-8"):
        _ = MoFileLoader().load(_write(tmp_path, content), "en")


def test_c_escapes_in_a_translation_are_read(tmp_path: Path) -> None:
    content = _big_endian([(b"foo", b"one\\ttwo")])

    loaded = MoFileLoader().load(_write(tmp_path, content), "en").all("messages")

    assert loaded == {"foo": "one\ttwo"}
