from __future__ import annotations

import io
from typing import TYPE_CHECKING

import anyio.lowlevel
import pytest
from xtr_http_client_contracts import MultipartFile

from xtr_http_client.exception import InvalidArgumentError
from xtr_http_client.internal.multipart_part import (
    OnDisk,
    file_label,
    guessed_type,
    named_boundary,
    part_values,
    parts,
    size,
)

if TYPE_CHECKING:
    from collections.abc import AsyncIterator
    from pathlib import Path

pytestmark = pytest.mark.anyio


async def _pieces(*parts: bytes) -> AsyncIterator[bytes]:
    for part in parts:
        await anyio.lowlevel.checkpoint()
        yield part


@pytest.mark.parametrize(
    ("content_type", "expected"),
    [
        ("multipart/form-data; boundary=b1", "b1"),
        ('multipart/form-data; charset=utf-8; boundary="quoted b"', "quoted b"),
        ("multipart/form-data", None),
        ("Multipart/Form-Data; boundary=b1", None),
        ("application/json", None),
    ],
)
def test_a_boundary_is_read_off_a_multipart_content_type(
    content_type: str,
    expected: str | None,
) -> None:
    assert named_boundary(content_type) == expected


def test_a_scalar_is_one_value_and_a_list_one_value_per_item() -> None:
    assert part_values("l", ["a", 1, None]) == ("a", 1, None)
    assert part_values("s", b"x") == (b"x",)


@pytest.mark.parametrize(("value", "given"), [({"a": 1}, "dict"), ([[1]], "list")])
def test_a_value_no_part_can_hold_is_refused_naming_the_field(value: object, given: str) -> None:
    with pytest.raises(InvalidArgumentError) as refusal:
        _ = part_values("m", value)

    assert str(refusal.value) == (
        'Option "body" field "m" must be a string, a number, a boolean, None or a list of '
        f'them when the body is multipart, "{given}" given.'
    )


def test_a_file_object_with_no_name_goes_as_unknown_bytes() -> None:
    assert file_label(io.BytesIO(b"x")) == ("unknown", "application/octet-stream")


def test_a_file_is_typed_after_its_name_else_as_bytes() -> None:
    assert guessed_type("photo.png") == "image/png"
    assert guessed_type("blob") == "application/octet-stream"


async def test_a_path_is_measured_when_its_part_is_made(tmp_path: Path) -> None:
    scan = tmp_path / "scan.bin"
    _ = scan.write_bytes(b"scanned")

    [part] = await parts(b"--b0", "scan", MultipartFile(scan, "scan.bin"))

    assert part.content == OnDisk(scan, 7)


async def test_a_directory_is_refused_as_no_file_to_read(tmp_path: Path) -> None:
    with pytest.raises(InvalidArgumentError) as refusal:
        _ = await parts(b"--b0", "report", MultipartFile(tmp_path, "report.pdf"))

    assert (
        str(refusal.value) == f'Option "body" field "report" names no file to read: "{tmp_path}".'
    )


async def test_the_size_of_what_a_part_holds_is_known_but_for_an_async_iterable() -> None:
    produced = _pieces(b"x")

    assert size(b"four") == 4
    assert size(produced) is None
