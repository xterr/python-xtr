from __future__ import annotations

import asyncio
from typing import assert_type

import pytest
from xtr_storage import InMemoryAdapter, ReadOnlyAdapter, Storage, StorageError

from tests.support.chunk_sources import SourceBrokeError, Stalling, arriving, breaking_after
from xtr_gotenberg.exception import ProcessorError
from xtr_gotenberg.processor import ProcessorInterface, StorageProcessor

pytestmark = pytest.mark.anyio


@pytest.fixture
def storage() -> Storage:
    return Storage(InMemoryAdapter())


def test_it_is_a_processor(storage: Storage) -> None:
    assert isinstance(StorageProcessor(storage, "invoices/42.pdf"), ProcessorInterface)


async def test_it_writes_the_file_at_the_location(storage: Storage) -> None:
    processor = StorageProcessor(storage, "invoices/42.pdf")

    _ = await processor.process("report.pdf", arriving(b"%PDF", b"-1.7"))

    assert await storage.read("invoices/42.pdf") == b"%PDF-1.7"


async def test_it_makes_the_location_the_file_was_written_at(storage: Storage) -> None:
    made = await StorageProcessor(storage, "invoices/42.pdf").process(None, arriving(b"%PDF"))

    _ = assert_type(made, str)
    assert made == "invoices/42.pdf"


async def test_a_location_may_be_worked_out_from_the_name_of_the_file(storage: Storage) -> None:
    processor = StorageProcessor(storage, lambda name: f"invoices/2026/{name}")

    made = await processor.process("report.pdf", arriving(b"%PDF"))

    assert made == "invoices/2026/report.pdf"
    assert await storage.read("invoices/2026/report.pdf") == b"%PDF"


async def test_what_works_out_the_location_is_told_when_the_file_has_no_name(
    storage: Storage,
) -> None:
    named: list[str | None] = []

    def location(name: str | None) -> str:
        named.append(name)
        return "invoices/unnamed.pdf"

    _ = await StorageProcessor(storage, location).process(None, arriving(b"%PDF"))

    assert named == [None]


async def test_a_transfer_that_breaks_leaves_nothing_at_the_location(storage: Storage) -> None:
    with pytest.raises(SourceBrokeError):
        _ = await StorageProcessor(storage, "invoices/42.pdf").process(
            "report.pdf", breaking_after(b"%PDF")
        )

    assert not await storage.file_exists("invoices/42.pdf")


async def test_a_transfer_that_breaks_leaves_an_earlier_file_as_it_was(storage: Storage) -> None:
    await storage.write("invoices/42.pdf", b"the invoice as it was stored last time")

    with pytest.raises(SourceBrokeError):
        _ = await StorageProcessor(storage, "invoices/42.pdf").process(
            "report.pdf", breaking_after(b"%PDF")
        )

    assert await storage.read("invoices/42.pdf") == b"the invoice as it was stored last time"


async def test_being_cancelled_half_way_leaves_an_earlier_file_as_it_was(storage: Storage) -> None:
    await storage.write("invoices/42.pdf", b"the invoice as it was stored last time")
    source = Stalling(b"%PDF")
    processing = asyncio.ensure_future(
        StorageProcessor(storage, "invoices/42.pdf").process("report.pdf", source.chunks())
    )
    _ = await source.stalled.wait()

    _ = processing.cancel()

    with pytest.raises(asyncio.CancelledError):
        _ = await processing
    assert await storage.read("invoices/42.pdf") == b"the invoice as it was stored last time"


async def test_a_storage_that_refuses_the_file_is_a_processor_error() -> None:
    read_only = Storage(ReadOnlyAdapter(InMemoryAdapter()))

    with pytest.raises(ProcessorError, match=r"invoices/42\.pdf") as refused:
        _ = await StorageProcessor(read_only, "invoices/42.pdf").process(
            "report.pdf", arriving(b"%PDF")
        )

    assert isinstance(refused.value.__cause__, StorageError)
    assert "write" in str(refused.value.__cause__)
