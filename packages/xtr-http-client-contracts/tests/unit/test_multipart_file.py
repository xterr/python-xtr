from __future__ import annotations

import dataclasses
import re
from pathlib import Path
from typing import TYPE_CHECKING, cast

import pytest

from xtr_http_client_contracts import InvalidArgumentError, MultipartFile

if TYPE_CHECKING:
    from collections.abc import AsyncIterator


async def _pieces() -> AsyncIterator[bytes]:
    yield b"%PDF-1.7"


def test_it_takes_the_path_of_the_file_to_send() -> None:
    path = Path("reports") / "q3.pdf"

    file = MultipartFile(path, "q3.pdf")

    assert file.content is path


def test_it_takes_bytes_already_held() -> None:
    file = MultipartFile(b"%PDF-1.7", "q3.pdf")

    assert file.content == b"%PDF-1.7"


def test_it_takes_an_async_iterable_produced_as_the_body_goes_out() -> None:
    pieces = _pieces()

    file = MultipartFile(pieces, "q3.pdf")

    assert file.content is pieces


def test_it_keeps_the_file_name_it_was_given() -> None:
    file = MultipartFile(Path("scans") / "0001.pdf", "q3.pdf")

    assert file.filename == "q3.pdf"


def test_its_content_type_is_left_to_be_guessed_by_default() -> None:
    assert MultipartFile(b"", "q3.pdf").content_type is None


def test_it_keeps_the_content_type_it_was_given() -> None:
    file = MultipartFile(b"", "q3.pdf", "application/x-pdf")

    assert file.content_type == "application/x-pdf"


def test_a_string_content_is_refused_as_neither_bytes_nor_a_path() -> None:
    text = cast("bytes", cast("object", "reports/q3.pdf"))

    with pytest.raises(InvalidArgumentError, match=r"bytes.*os\.PathLike"):
        _ = MultipartFile(text, "q3.pdf")


def test_an_empty_file_name_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="file name"):
        _ = MultipartFile(b"", "")


@pytest.mark.parametrize("filename", ["reports/q3.pdf", "reports\\q3.pdf", "/q3.pdf"])
def test_a_file_name_holding_a_path_separator_is_refused(filename: str) -> None:
    with pytest.raises(InvalidArgumentError, match=re.escape(filename)):
        _ = MultipartFile(b"", filename)


def test_it_cannot_be_changed() -> None:
    file = MultipartFile(b"", "q3.pdf")
    field = "filename"  # by name, so the type checkers let the test try what they forbid

    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(file, field, "other.pdf")


def test_repr_leaves_the_content_out() -> None:
    file = MultipartFile(b"-----BEGIN PRIVATE KEY-----", "key.pem")

    assert "PRIVATE" not in repr(file)
    assert "key.pem" in repr(file)
