"""Opening the file a processor writes to, away from the event loop."""

from __future__ import annotations

import asyncio
from contextlib import suppress
from typing import IO, TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

__all__ = ["opened_in_thread"]


async def opened_in_thread[FileT: IO[bytes]](open_file: Callable[[], FileT]) -> FileT:
    """Open a file in a worker thread, without losing it to a cancellation.

    A thread cannot be stopped once it runs. A caller cancelled while its file is being
    opened would never see the file the thread goes on to open: it would stay open, and on
    disk, with nobody left to close or remove it. So a cancelled caller waits for the thread
    and closes what it opened before the cancellation carries on.

    Args:
        open_file: Opens the file. Called once, in a worker thread.

    Returns:
        The file ``open_file`` opened.

    Raises:
        OSError: When ``open_file`` could not open it.
    """
    opening = asyncio.get_running_loop().run_in_executor(None, open_file)
    try:
        # Waiting leaves ``opening`` alone when the caller is cancelled. A shield would too,
        # but some Python releases report what ``opening`` raises afterwards to the loop's
        # exception handler, though it is awaited below.
        _ = await asyncio.wait((opening,))
    except asyncio.CancelledError:
        # A file that could not be opened leaves nothing to close; the caller was cancelled
        # either way.
        with suppress(OSError):
            (await opening).close()
        raise
    return opening.result()
