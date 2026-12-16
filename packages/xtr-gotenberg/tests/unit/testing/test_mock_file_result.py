from __future__ import annotations

from contextlib import aclosing
from typing import TYPE_CHECKING

import pytest

from xtr_gotenberg.exception import ProcessorError
from xtr_gotenberg.result import GotenbergFileResult
from xtr_gotenberg.testing import mock_file_result
from xtr_gotenberg.version import version_policy

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio


async def _read(result: GotenbergFileResult) -> bytes:
    async with aclosing(result.chunks()) as chunks:
        return b"".join([chunk async for chunk in chunks])


def test_it_is_what_a_file_builder_hands_back() -> None:
    assert isinstance(mock_file_result(b"%PDF-1.7"), GotenbergFileResult)


async def test_it_carries_the_content() -> None:
    assert await _read(mock_file_result(b"%PDF-1.7")) == b"%PDF-1.7"


async def test_a_path_gives_the_bytes_of_its_file(tmp_path: Path) -> None:
    document = tmp_path / "a.pdf"
    _ = document.write_bytes(b"%PDF-on-disk")

    assert await _read(mock_file_result(document)) == b"%PDF-on-disk"


def test_it_carries_the_name_it_is_given() -> None:
    assert mock_file_result(b"%PDF-1.7", "invoice.pdf").get_file_name() == "invoice.pdf"


def test_it_carries_the_type_it_is_given() -> None:
    result = mock_file_result(b"PK", "pages.zip", "application/zip")

    assert result.get_content_type() == "application/zip"


def test_its_type_is_the_one_its_name_suggests_when_none_is_given() -> None:
    assert mock_file_result(b"\x89PNG", "shot.png").get_content_type() == "image/png"


def test_it_is_a_pdf_named_document_by_default() -> None:
    result = mock_file_result(b"%PDF-1.7")

    assert (result.get_file_name(), result.get_content_type()) == (
        "document.pdf",
        "application/pdf",
    )


def test_its_size_is_announced() -> None:
    assert mock_file_result(b"%PDF-1.7").get_content_length() == 8


def test_it_comes_from_the_pinned_gotenberg() -> None:
    assert mock_file_result(b"%PDF-1.7").get_gotenberg_version() == version_policy.PINNED


async def test_it_is_read_once_as_a_result_of_gotenberg_is() -> None:
    result = mock_file_result(b"%PDF-1.7")
    _ = await _read(result)

    with pytest.raises(ProcessorError):
        _ = result.chunks()
