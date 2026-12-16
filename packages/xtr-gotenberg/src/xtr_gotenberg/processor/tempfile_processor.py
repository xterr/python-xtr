"""The processor that makes a temporary file of a file."""

from __future__ import annotations

import asyncio
import tempfile
from typing import IO, TYPE_CHECKING, final, override

from xtr_gotenberg.exception import ProcessorError

from ._opening import opened_in_thread
from .processor_interface import ProcessorInterface

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

__all__ = ["TempfileProcessor"]


@final
class TempfileProcessor(ProcessorInterface[IO[bytes]]):
    """Writes a generated file to a temporary file and hands that file back, open.

    For a file too large to hold that is needed only for a while: it is written as it
    arrives, in a worker thread, and read back from its first byte. The file has no name
    anyone else can open it by, and is gone once the caller closes it — which the caller has
    to do.
    """

    __slots__ = ()

    @override
    async def process(self, file_name: str | None, chunks: AsyncIterator[bytes]) -> IO[bytes]:
        """Write the file to a temporary file and return it, at its first byte.

        Args:
            file_name: The name Gotenberg gave the file; unused, the temporary file has none.
            chunks: The file, in the order it arrives.

        Returns:
            The temporary file, open for reading. Closing it removes it.

        Raises:
            ProcessorError: When the temporary file could not be made or written. Nothing
                is left of it then, nor when the transfer breaks or the task is cancelled.
        """
        del file_name
        try:
            return await _written(chunks)
        except OSError as error:
            raise ProcessorError(
                f"The file could not be kept in a temporary file: {error}"
            ) from error


async def _written(chunks: AsyncIterator[bytes]) -> IO[bytes]:
    """A temporary file holding ``chunks``, closed — and so removed — unless all were written."""
    file = await opened_in_thread(_opened)
    try:
        async for chunk in chunks:
            _ = await asyncio.to_thread(file.write, chunk)
        _ = await asyncio.to_thread(file.seek, 0)
    except BaseException:
        file.close()
        raise

    return file


def _opened() -> IO[bytes]:
    """A temporary file with no name to open it by, removed once it is closed."""
    return tempfile.TemporaryFile()
