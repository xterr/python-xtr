"""The processor that makes a stored file of a file."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_gotenberg.exception import ProcessorError

from .processor_interface import ProcessorInterface

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Callable

    from xtr_storage import StorageWriterInterface

__all__ = ["StorageProcessor"]


@final
class StorageProcessor(ProcessorInterface[str]):
    """Writes a generated file to a storage of xtr-storage, as it arrives.

    The storage is handed the file a chunk at a time, so where a large file is kept
    meanwhile is the storage's business, never this library's: on local disk it is written
    as it downloads.

    Nothing is deleted when a write fails — the transfer broke, the storage refused, the
    task was cancelled. The adapters xtr-storage ships write a file whole or not at all, so
    a failed write leaves the location as it was: empty, or holding the file stored there
    before, which deleting the location would take with it.

    xtr-storage is only needed by an application that uses this processor; nothing here
    imports it until a file is processed.
    """

    __slots__ = ("_location", "_writer")

    def __init__(
        self,
        writer: StorageWriterInterface,
        location: str | Callable[[str | None], str],
    ) -> None:
        """Write each file through ``writer``, at ``location``.

        Args:
            writer: The storage the file goes to.
            location: Where in the storage the file goes: a path, or what works one out
                from the name Gotenberg gave the file — ``None`` when it gave none.
        """
        self._writer = writer
        self._location = location

    @override
    async def process(self, file_name: str | None, chunks: AsyncIterator[bytes]) -> str:
        """Write the file to the storage and return where it is.

        Args:
            file_name: The name Gotenberg gave the file, handed to what works out the
                location.
            chunks: The file, in the order it arrives.

        Returns:
            The location the file was written at.

        Raises:
            ProcessorError: When the storage refused the file.
        """
        from xtr_storage import StorageError  # noqa: PLC0415 — xtr-storage is optional.

        location = self._location if isinstance(self._location, str) else self._location(file_name)
        try:
            await self._writer.write_stream(location, chunks)
        except StorageError as refusal:
            raise ProcessorError(
                f"The storage refused the file at '{location}': {refusal}"
            ) from refusal

        return location
