"""The processor that makes nothing of a file."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from .processor_interface import ProcessorInterface

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

__all__ = ["NullProcessor"]


@final
class NullProcessor(ProcessorInterface[None]):
    """Reads a generated file to its end and keeps none of it.

    What a result runs when its builder was given no processor: the file still has to be
    read, since the connection it comes through is only free again once it has arrived.
    """

    __slots__ = ()

    @override
    async def process(self, file_name: str | None, chunks: AsyncIterator[bytes]) -> None:
        """Read the file to its end.

        Args:
            file_name: The name Gotenberg gave the file; unused.
            chunks: The file, in the order it arrives.
        """
        del file_name
        async for _ in chunks:
            pass
