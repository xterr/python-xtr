"""WorkerConfig: one helper process the local configuration asks serve to run."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

__all__ = ["WorkerConfig"]


@final
@dataclass(frozen=True, slots=True)
class WorkerConfig:
    """One worker: a command to run beside the server, and what to watch for it.

    The command is an argv, run without a shell in the project directory.
    The watched paths restart the worker when they change; empty means the
    worker is only restarted by hand or by a crash.

    Attributes:
        name: The worker's name in ``[workers.<name>]``.
        cmd: The command to run, as an argv.
        watch: The paths whose changes restart the worker.
    """

    name: str
    cmd: tuple[str, ...]
    watch: tuple[str, ...]
