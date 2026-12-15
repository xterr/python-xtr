"""The processor that hands one file to several processors at once."""

from __future__ import annotations

import asyncio
from contextlib import aclosing, suppress
from typing import TYPE_CHECKING, Final, final, override

from .processor_interface import ProcessorInterface

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, AsyncIterator

__all__ = ["ChainProcessor"]

# How many chunks may wait for a processor that is slower than the file arrives. Past that
# the file is read no further until it catches up, so what waits never grows with the file.
_WAITING_CHUNKS: Final = 4


@final
class ChainProcessor(ProcessorInterface[tuple[object, ...]]):
    """Hands a generated file to several processors, each reading all of it as it arrives.

    The file can be read once, so each chunk is passed to every processor in turn rather
    than the file being read once per processor: a file kept on disk and sent to a storage
    is written to both while it downloads, and held by neither.

    The processors run side by side. A chunk is not asked for until the slowest of them has
    room for it, which bounds what is held however large the file is. A processor done with
    the file before its end no longer holds the others up.

    When one of them fails the others are cancelled, each leaving no half-written file
    behind, and that failure is what is raised.
    """

    __slots__ = ("_processors",)

    def __init__(self, *processors: ProcessorInterface[object]) -> None:
        """Hand each file to every one of ``processors``.

        Args:
            *processors: What reads the file, in the order their results are handed back.
        """
        self._processors = processors

    @override
    async def process(
        self, file_name: str | None, chunks: AsyncIterator[bytes]
    ) -> tuple[object, ...]:
        """Pass the file to every processor and return what each made of it.

        Args:
            file_name: The name Gotenberg gave the file, passed on to each processor.
            chunks: The file, in the order it arrives.

        Returns:
            What each processor made, in the order the processors were given.

        Raises:
            ProcessorError: When a processor could not take the file. Whatever a processor
                raises is raised as it is, once the others have been cancelled.
        """
        queues = [asyncio.Queue[bytes](_WAITING_CHUNKS) for _ in self._processors]
        reading: list[asyncio.Task[object]] = []
        try:
            async with asyncio.TaskGroup() as group:
                for processor, queue in zip(self._processors, queues, strict=True):
                    # The current context is right: each processor works for the caller, in
                    # the unit of work the file is made in, and is done before this returns.
                    # ast-grep-ignore: task-without-context
                    reading.append(group.create_task(_fed(processor, file_name, queue)))
                async for chunk in chunks:
                    for queue in queues:
                        # Shut down by a processor that is done with the file.
                        with suppress(asyncio.QueueShutDown):
                            await queue.put(chunk)
                for queue in queues:
                    queue.shutdown()
        except BaseExceptionGroup as failures:
            # A task group reports even a single failure as a group; the caller is owed the
            # error itself, which is what it catches.
            if len(failures.exceptions) == 1:
                raise failures.exceptions[0] from None
            raise

        return tuple(task.result() for task in reading)


async def _fed[T](
    processor: ProcessorInterface[T], file_name: str | None, queue: asyncio.Queue[bytes]
) -> T:
    """Run ``processor`` over the chunks put on ``queue``."""
    try:
        async with aclosing(_taken_from(queue)) as chunks:
            return await processor.process(file_name, chunks)
    finally:
        # Done with the file, read to its end or not: nothing more is kept for this
        # processor, and nobody waits for room on a queue it no longer empties.
        queue.shutdown(immediate=True)


async def _taken_from(queue: asyncio.Queue[bytes]) -> AsyncGenerator[bytes]:
    """The chunks put on ``queue``, until it is shut down and empty."""
    with suppress(asyncio.QueueShutDown):
        while True:
            yield await queue.get()
