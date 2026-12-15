"""The processor that makes a file on disk of a file."""

from __future__ import annotations

import asyncio
import secrets
from contextlib import suppress
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, final, override

from xtr_gotenberg.exception import ProcessorError

from ._opening import opened_in_thread
from .processor_interface import ProcessorInterface

if TYPE_CHECKING:
    import os
    from collections.abc import AsyncIterator
    from io import BufferedWriter

__all__ = ["FileProcessor"]


@final
class FileProcessor(ProcessorInterface[Path]):
    """Writes a generated file into a directory, under the name Gotenberg gave it.

    The file is written as it arrives, in a worker thread, so one too large to hold never is
    and the event loop is never kept waiting for the disk.

    It is written beside where it goes, under a name of its own, and put in place in one
    step once the last chunk is in: the directory never holds half a file, an earlier file
    of that name is replaced whole, and a transfer that breaks — or a task that is
    cancelled — leaves the directory as it was.
    """

    __slots__ = ("_directory",)

    def __init__(self, directory: os.PathLike[str]) -> None:
        """Write into ``directory``, which is made when the first file is written.

        Args:
            directory: Where the files go.
        """
        self._directory = Path(directory)

    @override
    async def process(self, file_name: str | None, chunks: AsyncIterator[bytes]) -> Path:
        """Write the file into the directory and return where it is.

        Args:
            file_name: The name Gotenberg gave the file. ``None`` has it written under a
                name made up for it, which has no extension: nothing says what the file is.
            chunks: The file, in the order it arrives.

        Returns:
            The path of the file.

        Raises:
            ProcessorError: When ``file_name`` is not the name of a file in the directory —
                it leads elsewhere — or when the file could not be written.
        """
        target = self._directory / _plain(file_name)
        # Beside the target, so putting it in place never crosses to another disk.
        staged = target.with_name(f".{target.name}.{secrets.token_hex(8)}.part")
        try:
            await _put_in_place(staged, target, chunks)
        except OSError as error:
            raise ProcessorError(f"The file could not be written to '{target}': {error}") from error

        return target


def _plain(file_name: str | None) -> str:
    """The name a file is written under: the one it was given, when it is only a name.

    The name comes off an HTTP header, so one that would put the file anywhere but in the
    directory is refused rather than followed.
    """
    if file_name is None:
        return f"gotenberg-{secrets.token_hex(16)}"
    if file_name in {"", ".."} or Path(file_name).name != file_name:
        raise ProcessorError(
            f"'{file_name}' is not the name of a file in the directory: a file is written "
            "under a plain name, such as 'report.pdf'"
        )

    return file_name


async def _put_in_place(staged: Path, target: Path, chunks: AsyncIterator[bytes]) -> None:
    """Write ``chunks`` at ``staged`` and move it to ``target``; ``staged`` never outlives this."""
    try:
        file = await opened_in_thread(partial(_opened, staged))
        with file:
            async for chunk in chunks:
                _ = await asyncio.to_thread(file.write, chunk)
        _ = await asyncio.to_thread(staged.replace, target)
    except BaseException:
        # What went wrong is what gets reported, not a part that could not be removed —
        # there is none to remove when the file was never made.
        with suppress(OSError):
            await asyncio.to_thread(staged.unlink)
        raise


def _opened(staged: Path) -> BufferedWriter:
    """A new file at ``staged``, its directory made on the way."""
    staged.parent.mkdir(parents=True, exist_ok=True)

    return staged.open("xb")
