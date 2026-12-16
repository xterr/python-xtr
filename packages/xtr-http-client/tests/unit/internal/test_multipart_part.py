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
    multipart_files,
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


async def test_a_list_of_files_is_one_part_per_file_under_the_one_name_in_order(
    tmp_path: Path,
) -> None:
    scan = tmp_path / "scan.bin"
    _ = scan.write_bytes(b"scanned")

    made = await parts(b"--b0", "files", [MultipartFile(b"b", "b.txt"), MultipartFile(scan, "a")])

    assert [(part.name, part.content) for part in made] == [
        ("files", b"b"),
        ("files", OnDisk(scan, 7)),
    ]
    assert [b'filename="b.txt"' in part.head for part in made] == [True, False]


async def test_a_tuple_of_files_is_a_list_of_them() -> None:
    made = await parts(b"--b0", "files", (MultipartFile(b"a", "a.txt"), MultipartFile(b"b", "b")))

    assert [part.content for part in made] == [b"a", b"b"]


@pytest.mark.parametrize(
    ("value", "given"),
    [
        ([MultipartFile(b"a", "a.txt"), "plain"], "str"),
        ((None, MultipartFile(b"a", "a.txt")), "null"),
        ([MultipartFile(b"a", "a.txt"), io.BytesIO(b"x")], "BytesIO"),
    ],
)
async def test_a_list_holding_a_file_beside_anything_else_is_refused_naming_the_field(
    value: object,
    given: str,
) -> None:
    with pytest.raises(InvalidArgumentError) as refusal:
        _ = await parts(b"--b0", "files", value)

    assert str(refusal.value) == (
        f'Option "body" field "files" holds a MultipartFile beside "{given}": a list sends '
        "files alone or plain values alone."
    )


async def test_a_missing_path_in_a_list_of_files_is_refused_naming_the_field(
    tmp_path: Path,
) -> None:
    missing = tmp_path / "absent.pdf"

    with pytest.raises(InvalidArgumentError) as refusal:
        _ = await parts(
            b"--b0", "files", [MultipartFile(b"a", "a.txt"), MultipartFile(missing, "b.pdf")]
        )

    assert str(refusal.value) == f'Option "body" field "files" names no file to read: "{missing}".'


def test_the_files_a_value_holds_are_itself_or_those_a_list_holds() -> None:
    first, second = MultipartFile(b"a", "a.txt"), MultipartFile(b"b", "b.txt")

    assert multipart_files(first) == (first,)
    assert multipart_files([first, second]) == (first, second)
    assert multipart_files((first, "plain")) == (first,)
    assert multipart_files(["plain", 1]) == ()
    assert multipart_files("plain") == ()


async def test_the_size_of_what_a_part_holds_is_known_but_for_an_async_iterable() -> None:
    produced = _pieces(b"x")

    assert size(b"four") == 4
    assert size(produced) is None
