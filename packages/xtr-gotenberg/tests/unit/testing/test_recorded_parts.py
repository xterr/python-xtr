from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from xtr_http_client_contracts import InvalidArgumentError, MultipartFile

from xtr_gotenberg.testing import RecordedPart
from xtr_gotenberg.testing._recorded_parts import recorded_parts

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator
    from pathlib import Path

pytestmark = pytest.mark.anyio


async def _produced(*pieces: bytes) -> AsyncGenerator[bytes]:
    for piece in pieces:
        yield piece


async def test_a_text_field_is_a_part_holding_no_file() -> None:
    assert await recorded_parts({"landscape": "true"}) == (
        RecordedPart("landscape", None, None, "true"),
    )


async def test_the_files_under_one_name_are_parts_of_their_own_in_order() -> None:
    files = (
        MultipartFile(b"%PDF-a", "a.pdf", "application/pdf"),
        MultipartFile(b"%PDF-b", "b.pdf", "application/x-pdf"),
    )

    assert await recorded_parts({"files": files}) == (
        RecordedPart("files", "a.pdf", "application/pdf", b"%PDF-a"),
        RecordedPart("files", "b.pdf", "application/x-pdf", b"%PDF-b"),
    )


async def test_the_parts_keep_the_order_of_the_fields() -> None:
    parts = await recorded_parts(
        {"b": "2", "files": (MultipartFile(b"x", "x.pdf"),), "a": "1"},
    )

    assert [part.name for part in parts] == ["b", "files", "a"]


async def test_a_file_given_no_type_is_sent_as_the_type_its_name_suggests() -> None:
    [part] = await recorded_parts({"files": (MultipartFile(b"<p/>", "index.html"),)})

    assert part.content_type == "text/html"


async def test_a_path_is_recorded_with_the_bytes_of_its_file(tmp_path: Path) -> None:
    document = tmp_path / "a.pdf"
    _ = document.write_bytes(b"%PDF-on-disk")

    [part] = await recorded_parts({"files": (MultipartFile(document, "a.pdf"),)})

    assert part.value == b"%PDF-on-disk"


async def test_an_async_iterable_is_recorded_with_all_it_produced() -> None:
    file = MultipartFile(_produced(b"%PDF", b"-streamed"), "a.pdf")

    [part] = await recorded_parts({"files": (file,)})

    assert part.value == b"%PDF-streamed"


async def test_a_path_naming_no_file_is_refused_naming_the_field_and_the_path(
    tmp_path: Path,
) -> None:
    missing = tmp_path / "missing.pdf"

    with pytest.raises(InvalidArgumentError, match=r'field "files".*missing\.pdf'):
        _ = await recorded_parts({"files": (MultipartFile(missing, "missing.pdf"),)})


async def test_a_path_naming_a_directory_is_refused(tmp_path: Path) -> None:
    with pytest.raises(InvalidArgumentError):
        _ = await recorded_parts({"files": (MultipartFile(tmp_path, "a.pdf"),)})
