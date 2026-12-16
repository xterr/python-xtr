"""The processor that makes the bytes of a file."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from .processor_interface import ProcessorInterface

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

__all__ = ["InMemoryProcessor"]


@final
class InMemoryProcessor(ProcessorInterface[bytes]):
    """Holds a generated file in memory and hands back its bytes.

    For a file small enough to hold: an invoice to attach to a message, a screenshot to
    compare. A file that may be large belongs on disk or in a storage instead, where it is
    written as it arrives.
    """

    __slots__ = ()

    @override
    async def process(self, file_name: str | None, chunks: AsyncIterator[bytes]) -> bytes:
        """Read the file to its end and return all of it.

        Args:
            file_name: The name Gotenberg gave the file; unused.
            chunks: The file, in the order it arrives.

        Returns:
            Every byte of the file.
        """
        del file_name
        return b"".join([chunk async for chunk in chunks])
