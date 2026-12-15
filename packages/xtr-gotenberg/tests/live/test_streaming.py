"""Files too large to hold, streamed to Gotenberg and back: 32 MiB attached to a PDF.

Neither the file sent nor the PDF answered is ever held whole by the test process.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import TYPE_CHECKING, Final

from xtr_http_client_contracts import MultipartFile

from tests.live.answers import PDF
from tests.live.marks import LIVE
from xtr_gotenberg.processor import FileProcessor

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Iterator

    from tests.live.samples import Samples
    from xtr_gotenberg import GotenbergInterface

pytestmark = list(LIVE)

_MIB: Final = 1024 * 1024
_SIZE_IN_MIB: Final = 32


def _blob() -> Iterator[bytes]:
    """The file sent, a mebibyte at a time: the same bytes on every run, none repeated."""
    for index in range(_SIZE_IN_MIB):
        yield hashlib.shake_256(index.to_bytes(4)).digest(_MIB)


async def _streamed() -> AsyncIterator[bytes]:
    """The file sent as an upload of no size known beforehand."""
    for chunk in _blob():
        yield chunk


async def test_a_32_mib_upload_streamed_from_an_iterable_arrives_whole(
    gotenberg: GotenbergInterface, samples: Samples
) -> None:
    sent = hashlib.sha256()
    for chunk in _blob():
        sent.update(chunk)
    pdf = gotenberg.pdf()
    attached = await (
        pdf.attach()
        .files(samples.document)
        .file(MultipartFile(_streamed(), "blob.bin", "application/octet-stream"))
        .generate()
    )
    # The PDF answered goes straight back up, as it arrives, for the file to be taken out.
    extracted = await (
        pdf.extract_attachments()
        .files(MultipartFile(attached.chunks(), "attached.pdf", "application/pdf"))
        .generate()
    )

    received = hashlib.sha256()
    async for chunk in extracted.chunks():
        received.update(chunk)

    assert received.hexdigest() == sent.hexdigest()


async def test_an_unbuffered_answer_is_written_to_disk_whole_by_the_file_processor(
    gotenberg: GotenbergInterface, samples: Samples, tmp_path: Path
) -> None:
    blob = tmp_path / "blob.bin"
    with blob.open("wb") as file:
        file.writelines(_blob())
    result = await (
        gotenberg.pdf()
        .attach()
        .files(samples.document)
        .file(blob)
        .processor(FileProcessor(tmp_path / "received"))
        .generate()
    )

    written = await result.process()

    assert isinstance(written, Path)
    with written.open("rb") as file:
        starts_with = file.read(len(PDF))
    assert (written.parent, written.stat().st_size, starts_with) == (
        tmp_path / "received",
        result.get_content_length(),
        PDF,
    )
