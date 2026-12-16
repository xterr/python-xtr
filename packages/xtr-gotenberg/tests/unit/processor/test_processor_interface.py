from __future__ import annotations

from typing import TYPE_CHECKING, assert_type

import pytest

from xtr_gotenberg.processor import ProcessorInterface

if TYPE_CHECKING:
    from collections.abc import AsyncIterator


class _Joined:
    """A processor written without the interface, which still satisfies it by shape."""

    async def process(
        self, file_name: str | None, chunks: AsyncIterator[bytes]
    ) -> tuple[str | None, bytes]:
        return file_name, b"".join([chunk async for chunk in chunks])


async def _chunks() -> AsyncIterator[bytes]:
    yield b"%PDF"
    yield b"-1.7"


def test_a_structural_match_satisfies_the_interface() -> None:
    assert isinstance(_Joined(), ProcessorInterface)


def test_a_class_without_process_does_not_satisfy_the_interface() -> None:
    class _WithoutProcess:
        pass

    assert not isinstance(_WithoutProcess(), ProcessorInterface)


@pytest.mark.anyio
async def test_a_processor_makes_what_it_says_of_the_file() -> None:
    processor: ProcessorInterface[tuple[str | None, bytes]] = _Joined()

    made = await processor.process("report.pdf", _chunks())

    _ = assert_type(made, tuple[str | None, bytes])
    assert made == ("report.pdf", b"%PDF-1.7")


@pytest.mark.anyio
async def test_a_processor_is_told_when_the_file_has_no_name() -> None:
    assert await _Joined().process(None, _chunks()) == (None, b"%PDF-1.7")


def test_a_processor_of_anything_narrower_is_a_processor_of_what_it_makes() -> None:
    narrow: ProcessorInterface[tuple[str | None, bytes]] = _Joined()

    # What lets a builder hold any processor: the type checker refuses this line unless what
    # a processor makes is only ever handed out, never taken in.
    wide: ProcessorInterface[object] = narrow

    assert wide is narrow
