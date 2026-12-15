"""What is made of a file Gotenberg answers with."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

__all__ = ["ProcessorInterface"]


@runtime_checkable
class ProcessorInterface[T](Protocol):
    """Makes something of a generated file as it arrives: a path, its bytes, a stored object.

    A processor reads the file itself, a chunk at a time, so a file too large to hold is
    written where it goes without ever being held. What it makes — ``T`` — is what the
    result hands back once the last chunk is read.
    """

    async def process(self, file_name: str | None, chunks: AsyncIterator[bytes]) -> T:
        """Read the file to its end and return what was made of it.

        Args:
            file_name: The name Gotenberg gave the file, or ``None`` when it gave none.
            chunks: The file, in the order it arrives. It can be read once.

        Returns:
            What this processor makes of the file.
        """
        ...
