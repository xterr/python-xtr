from __future__ import annotations

import io
import re
import tracemalloc
from pathlib import Path
from typing import TYPE_CHECKING, BinaryIO, cast, override

import anyio.lowlevel
import pytest
from xtr_http_client_contracts import MultipartFile

from xtr_http_client.exception import InvalidArgumentError, TransportError
from xtr_http_client.internal.multipart_stream import CHUNK_SIZE, MultipartStream

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Mapping

pytestmark = pytest.mark.anyio

_MIB = 1024 * 1024
_LARGE = 64 * _MIB
_PEAK = 2 * _MIB


async def _pieces(*parts: bytes) -> AsyncIterator[bytes]:
    for part in parts:
        await anyio.lowlevel.checkpoint()
        yield part


async def _watched(started: list[bool], *parts: bytes) -> AsyncIterator[bytes]:
    started.append(True)
    for part in parts:
        yield part


async def _not_bytes() -> AsyncIterator[bytes]:
    await anyio.lowlevel.checkpoint()
    yield cast("bytes", cast("object", ["not", "bytes"]))


async def _repeated(piece: bytes, times: int) -> AsyncIterator[bytes]:
    for _ in range(times):
        await anyio.lowlevel.checkpoint()
        yield piece


async def _body(fields: Mapping[str, object], boundary: str = "b0") -> bytes:
    stream = await MultipartStream.build(fields, boundary)

    return b"".join([chunk async for chunk in stream])


async def _drain(stream: MultipartStream, sent: bytearray) -> None:
    """Read ``stream`` into ``sent``, which keeps what came out before the stream failed."""
    async for chunk in stream:
        sent.extend(chunk)


def _plain(name: str, content: bytes) -> bytes:
    return (
        b'--b0\r\nContent-Disposition: form-data; name="' + name.encode() + b'"\r\n\r\n' + content
    )


def _write_large(path: Path, size: int) -> None:
    piece = bytes(range(256)) * (CHUNK_SIZE // 256)
    with path.open("wb") as file:
        for _ in range(size // len(piece)):
            _ = file.write(piece)


class _Unseekable(io.BytesIO):
    @override
    def seekable(self) -> bool:
        return False


# ── framing ─────────────────────────────────────────────────────────────────


async def test_a_form_is_framed_part_by_part_in_order_and_closed() -> None:
    body = await _body({"first": "1", "second": b"two"})

    assert body == (
        b'--b0\r\nContent-Disposition: form-data; name="first"\r\n\r\n1\r\n'
        b'--b0\r\nContent-Disposition: form-data; name="second"\r\n\r\ntwo\r\n'
        b"--b0--\r\n"
    )


async def test_plain_values_are_written_as_text_one_part_per_item() -> None:
    body = await _body({"t": True, "f": False, "z": None, "n": 3, "r": 1.5, "l": ["a", 2]})

    assert body == b"\r\n".join(
        [
            _plain("t", b"true"),
            _plain("f", b"false"),
            _plain("z", b""),
            _plain("n", b"3"),
            _plain("r", b"1.5"),
            _plain("l", b"a"),
            _plain("l", b"2"),
            b"--b0--\r\n",
        ]
    )


async def test_a_file_part_carries_its_file_name_and_its_type() -> None:
    body = await _body({"notes": MultipartFile(b"line\r\n", "notes.txt")})

    assert body == (
        b'--b0\r\nContent-Disposition: form-data; name="notes"; filename="notes.txt"\r\n'
        b"Content-Type: text/plain\r\n\r\nline\r\n\r\n--b0--\r\n"
    )


async def test_a_list_of_files_repeats_the_name_once_per_file_in_the_lists_order() -> None:
    body = await _body(
        {
            "files": [
                MultipartFile(b"second", "b.txt"),
                MultipartFile(_pieces(b"fir", b"st"), "a.bin", "application/pdf"),
            ],
            "landscape": True,
        }
    )

    assert body == (
        b'--b0\r\nContent-Disposition: form-data; name="files"; filename="b.txt"\r\n'
        b"Content-Type: text/plain\r\n\r\nsecond\r\n"
        b'--b0\r\nContent-Disposition: form-data; name="files"; filename="a.bin"\r\n'
        b"Content-Type: application/pdf\r\n\r\nfirst\r\n"
        b'--b0\r\nContent-Disposition: form-data; name="landscape"\r\n\r\ntrue\r\n'
        b"--b0--\r\n"
    )


async def test_a_file_of_no_guessable_type_is_bytes_and_a_typed_one_keeps_its_type() -> None:
    body = await _body(
        {
            "blob": MultipartFile(b"", "blob"),
            "notes": MultipartFile(b"", "notes.txt", "text/markdown"),
        }
    )

    assert re.findall(rb"Content-Type: ([^\r]+)", body) == [
        b"application/octet-stream",
        b"text/markdown",
    ]


async def test_a_quote_and_a_backslash_in_a_name_are_escaped_as_a_quoted_string_does() -> None:
    body = await _body({'say "hi" \\ there': "x"})

    assert b'name="say \\"hi\\" \\\\ there"\r\n' in body


async def test_a_line_break_in_a_file_name_is_percent_encoded_and_writes_no_header() -> None:
    body = await _body({"f": MultipartFile(b"x", "a\r\nX-Injected: 1\tb.txt")})

    assert b'filename="a%0D%0AX-Injected: 1%09b.txt"\r\n' in body
    assert b"\r\nX-Injected" not in body


async def test_a_name_beyond_ascii_is_written_in_utf_8() -> None:
    body = await _body({"cv": MultipartFile(b"x", "résumé.pdf")})

    assert 'filename="résumé.pdf"'.encode() in body


async def test_the_boundary_is_picked_at_random_when_none_is_named() -> None:
    one = await MultipartStream.build({"a": "1"}, None)
    other = await MultipartStream.build({"a": "1"}, None)

    assert re.fullmatch(r"multipart/form-data; boundary=[0-9a-f]{32}", one.content_type)
    assert one.content_type != other.content_type


async def test_the_named_boundary_is_the_one_the_body_is_written_with() -> None:
    stream = await MultipartStream.build({"a": "1"}, "xtr-boundary")

    body = b"".join([chunk async for chunk in stream])
    assert body.startswith(b"--xtr-boundary\r\n")
    assert body.endswith(b"--xtr-boundary--\r\n")
    assert stream.content_type == "multipart/form-data; boundary=xtr-boundary"


async def test_small_pieces_are_gathered_into_one_write() -> None:
    stream = await MultipartStream.build({"a": "1", "b": "2", "c": MultipartFile(b"3", "c")}, "b0")

    assert len([chunk async for chunk in stream]) == 1


# ── what a file part holds ──────────────────────────────────────────────────


async def test_a_path_is_read_from_disk_piece_by_piece(tmp_path: Path) -> None:
    content = bytes(range(256)) * 1000
    scan = tmp_path / "scan.bin"
    _ = scan.write_bytes(content)
    stream = await MultipartStream.build({"scan": MultipartFile(scan, "scan.bin")}, "b0")

    chunks = [chunk async for chunk in stream]

    assert max(len(chunk) for chunk in chunks) <= CHUNK_SIZE
    assert content in b"".join(chunks)


async def test_an_async_iterable_is_passed_on_as_it_produces() -> None:
    body = await _body({"log": MultipartFile(_pieces(b"first ", b"", b"second"), "log.txt")})

    assert b"\r\n\r\nfirst second\r\n--b0--\r\n" in body


async def test_a_piece_that_is_not_bytes_fails_the_transfer_naming_the_field() -> None:
    stream = await MultipartStream.build({"log": MultipartFile(_not_bytes(), "log.txt")}, "b0")

    with pytest.raises(TransportError, match='field "log" produced "list"'):
        _ = [chunk async for chunk in stream]


async def test_a_binary_file_object_is_read_from_its_start_and_named_after_itself(
    tmp_path: Path,
) -> None:
    photo = tmp_path / "photo.png"
    _ = photo.write_bytes(b"\x89PNG")

    with photo.open("rb") as file:
        _ = file.read()
        body = await _body({"photo": file, "doc": MultipartFile(b"", "doc.pdf")})

    assert body.startswith(
        b'--b0\r\nContent-Disposition: form-data; name="photo"; filename="photo.png"\r\n'
        b"Content-Type: image/png\r\n\r\n\x89PNG\r\n"
    )


async def test_a_binary_file_object_that_cannot_seek_is_read_from_where_it_stands() -> None:
    file = _Unseekable(b"skipped|kept")
    _ = file.read(8)

    body = await _body({"data": file})

    assert b"\r\n\r\nkept\r\n--b0--" in body


async def test_a_body_sent_again_reads_its_files_again(tmp_path: Path) -> None:
    scan = tmp_path / "scan.bin"
    _ = scan.write_bytes(b"scanned")
    stream = await MultipartStream.build(
        {"scan": MultipartFile(scan, "scan.bin"), "data": io.BytesIO(b"in memory")}, "b0"
    )

    first = b"".join([chunk async for chunk in stream])
    second = b"".join([chunk async for chunk in stream])

    assert second == first


# ── the length declared ─────────────────────────────────────────────────────


async def test_the_length_is_the_whole_body_when_every_size_is_known(tmp_path: Path) -> None:
    scan = tmp_path / "scan.bin"
    _ = scan.write_bytes(b"scanned")
    stream = await MultipartStream.build(
        {
            "caption": "hello",
            "tags": ["a", "b"],
            "scan": MultipartFile(scan, "scan.bin"),
            "notes": MultipartFile(b"notes", "notes.txt"),
            "data": io.BytesIO(b"in memory"),
        },
        None,
    )

    body = b"".join([chunk async for chunk in stream])

    assert stream.content_length() == len(body)


async def test_the_length_counts_every_file_of_a_list(tmp_path: Path) -> None:
    scan = tmp_path / "scan.bin"
    _ = scan.write_bytes(b"scanned")
    stream = await MultipartStream.build(
        {"files": (MultipartFile(scan, "scan.bin"), MultipartFile(b"notes", "notes.txt"))}, None
    )

    body = b"".join([chunk async for chunk in stream])

    assert stream.content_length() == len(body)


async def test_the_length_is_unknown_once_a_list_holds_an_async_iterable() -> None:
    stream = await MultipartStream.build(
        {"files": [MultipartFile(b"x", "a.txt"), MultipartFile(_pieces(b"x"), "log.txt")]}, None
    )

    assert stream.content_length() is None


async def test_the_length_is_unknown_once_an_async_iterable_is_among_the_parts() -> None:
    stream = await MultipartStream.build(
        {"caption": "hello", "log": MultipartFile(_pieces(b"x"), "log.txt")}, None
    )

    assert stream.content_length() is None


async def test_the_length_is_unknown_once_a_file_object_cannot_seek() -> None:
    stream = await MultipartStream.build({"data": _Unseekable(b"x")}, None)

    assert stream.content_length() is None


# ── refusals ────────────────────────────────────────────────────────────────


async def test_a_missing_path_is_refused_by_name_before_any_part_is_produced(
    tmp_path: Path,
) -> None:
    started: list[bool] = []
    missing = tmp_path / "absent.pdf"

    with pytest.raises(InvalidArgumentError) as refusal:
        _ = await MultipartStream.build(
            {
                "log": MultipartFile(_watched(started, b"x"), "log.txt"),
                "report": MultipartFile(missing, "report.pdf"),
            },
            None,
        )

    assert str(refusal.value) == (
        f'Option "body" field "report" names no file to read: "{missing}".'
    )
    assert started == []


async def test_a_list_mixing_a_file_and_a_plain_value_is_refused_before_any_part_is_produced() -> (
    None
):
    started: list[bool] = []

    with pytest.raises(InvalidArgumentError, match='field "files" holds a MultipartFile beside'):
        _ = await MultipartStream.build(
            {
                "log": MultipartFile(_watched(started, b"x"), "log.txt"),
                "files": [MultipartFile(b"a", "a.txt"), 1],
            },
            None,
        )

    assert started == []


async def test_a_file_gone_by_the_time_the_body_is_sent_fails_the_transfer(
    tmp_path: Path,
) -> None:
    scan = tmp_path / "scan.bin"
    _ = scan.write_bytes(b"scanned")
    stream = await MultipartStream.build({"scan": MultipartFile(scan, "scan.bin")}, None)
    scan.unlink()

    with pytest.raises(TransportError, match=re.escape(f'"{scan}" could not be read')):
        _ = [chunk async for chunk in stream]


@pytest.mark.parametrize("now", [b"scan", b"scanned and more"])
async def test_a_file_resized_after_the_body_was_put_together_fails_naming_both_sizes(
    tmp_path: Path,
    now: bytes,
) -> None:
    scan = tmp_path / "scan.bin"
    _ = scan.write_bytes(b"scanned")
    stream = await MultipartStream.build({"scan": MultipartFile(scan, "scan.bin")}, None)
    _ = scan.write_bytes(now)

    with pytest.raises(TransportError, match=rf'"{re.escape(str(scan))}".*\b7\b.*\b{len(now)}\b'):
        _ = [chunk async for chunk in stream]


async def test_a_file_grown_after_the_body_was_put_together_sends_no_more_than_it_declared(
    tmp_path: Path,
) -> None:
    scan = tmp_path / "scan.bin"
    _ = scan.write_bytes(bytes(CHUNK_SIZE))
    stream = await MultipartStream.build({"scan": MultipartFile(scan, "scan.bin")}, None)
    with scan.open("ab") as file:
        _ = file.write(b"\xff" * CHUNK_SIZE)
    sent = bytearray()

    with pytest.raises(TransportError):
        await _drain(stream, sent)

    assert b"\xff" not in sent


async def test_a_file_object_resized_after_the_body_was_put_together_fails_naming_both_sizes() -> (
    None
):
    data = io.BytesIO(b"in memory")
    stream = await MultipartStream.build({"data": data}, None)
    _ = data.seek(0, io.SEEK_END)
    _ = data.write(b" and more")

    with pytest.raises(TransportError, match=r'field "data".*\b9\b.*\b18\b'):
        _ = [chunk async for chunk in stream]


# ── resources ───────────────────────────────────────────────────────────────


async def test_a_file_is_closed_when_the_body_is_abandoned_part_way(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    scan = tmp_path / "scan.bin"
    _write_large(scan, 4 * CHUNK_SIZE)
    opened: list[BinaryIO] = []
    original = Path.open

    def recording(path: Path, mode: str = "r") -> BinaryIO:
        file = cast("BinaryIO", original(path, mode))
        opened.append(file)
        return file

    monkeypatch.setattr(Path, "open", recording)
    stream = await MultipartStream.build({"scan": MultipartFile(scan, "scan.bin")}, None)
    chunks = aiter(stream)
    _ = await anext(chunks)
    _ = await anext(chunks)
    assert [file.closed for file in opened] == [False]

    await chunks.aclose()

    assert [file.closed for file in opened] == [True]


# ── bounded ─────────────────────────────────────────────────────────────────


async def test_a_large_path_and_a_large_stream_are_sent_without_being_held(
    tmp_path: Path,
) -> None:
    scan = tmp_path / "scan.bin"
    _write_large(scan, _LARGE)
    piece = bytes(CHUNK_SIZE)
    stream = await MultipartStream.build(
        {
            "scan": MultipartFile(scan, "scan.bin"),
            "log": MultipartFile(_repeated(piece, _LARGE // CHUNK_SIZE), "log.bin"),
        },
        None,
    )
    sent = 0

    tracemalloc.start()
    try:
        async for chunk in stream:
            sent += len(chunk)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    assert sent > 2 * _LARGE
    assert peak < _PEAK
