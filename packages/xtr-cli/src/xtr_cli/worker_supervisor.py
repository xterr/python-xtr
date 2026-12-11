"""WorkerSupervisor: the server and its workers, run and stopped as one."""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import os
import signal
from datetime import timedelta
from typing import TYPE_CHECKING, final

from xtr_console import escape

from .server_record import ServerRecord
from .server_registry import state_directory
from .subprocess_runner import build_environment

if TYPE_CHECKING:
    from asyncio.subprocess import Process
    from collections.abc import Mapping, Sequence
    from pathlib import Path

    from xtr_clock import ClockInterface
    from xtr_console import ConsoleStyle

    from .server_registry import ServerRegistry
    from .worker_config import WorkerConfig

__all__ = ["WorkerSupervisor"]


@final
class WorkerSupervisor:
    """Runs the web server and the configured workers, and ends them together.

    The server is the ``uv`` process, remembered in the registry as it always
    is. Each worker runs in its own process group, so stopping it reaches the
    children it spawned too; its output goes to a log file of its own under
    the user's state directory. When the server exits — or the command is
    cancelled by Ctrl-C or SIGTERM — every worker is stopped, politely first
    and firmly if it will not go, and every record is removed.
    """

    __slots__ = (
        "_clock",
        "_entrypoint",
        "_host",
        "_io",
        "_poll_interval",
        "_port",
        "_project_dir",
        "_server_process",
        "_server_registry",
        "_stop_timeout",
        "_worker_processes",
        "_workers",
    )

    def __init__(  # noqa: PLR0913 — one parameter per thing the supervisor holds.
        self,
        project_dir: Path,
        workers: tuple[WorkerConfig, ...],
        server_registry: ServerRegistry,
        clock: ClockInterface,
        io: ConsoleStyle,
        *,
        entrypoint: str,
        host: str | None,
        port: int | None,
        stop_timeout: float = 10.0,
        poll_interval: float = 0.5,
    ) -> None:
        """Hold what the supervisor runs, remembers and reports through."""
        self._project_dir = project_dir
        self._workers = workers
        self._server_registry = server_registry
        self._clock = clock
        self._io = io
        self._entrypoint = entrypoint
        self._host = host
        self._port = port
        self._stop_timeout = stop_timeout
        self._poll_interval = poll_interval
        self._worker_processes: dict[str, Process] = {}
        self._server_process: Process | None = None

    async def run(self, argv: Sequence[str], environment: Mapping[str, str]) -> int:
        """Run the server and the workers until the server ends; return its code.

        The workers are started once the server process exists; the server's
        exit ends the run, and the cleanup runs on cancellation too.
        """
        self._server_process = await asyncio.create_subprocess_exec(
            *argv, cwd=self._project_dir, env=build_environment(environment)
        )
        self._remember(
            ServerRecord(
                pid=self._server_process.pid,
                project_dir=str(self._project_dir),
                entrypoint=self._entrypoint,
                host=self._host,
                port=self._port,
            ),
            f"server {self._entrypoint}",
        )
        try:
            for worker in self._workers:
                await self._start_worker(worker)
            return await self._server_process.wait()
        finally:
            await self._shutdown()

    async def _start_worker(self, worker: WorkerConfig) -> None:
        """Start one worker, logged and remembered; a failure to start is a warning."""
        log = self._log_file(worker.name)
        try:
            with log.open("a", encoding="utf-8") as output:
                process = await asyncio.create_subprocess_exec(
                    *worker.cmd,
                    cwd=self._project_dir,
                    stdout=output,
                    stderr=asyncio.subprocess.STDOUT,
                    start_new_session=True,
                )
        except OSError as error:
            self._io.warning(escape(f"worker {worker.name} cannot start: {error}"))
            return
        self._worker_processes[worker.name] = process
        self._remember(
            ServerRecord(
                pid=process.pid,
                project_dir=str(self._project_dir),
                entrypoint=worker.name,
                host=None,
                port=None,
                kind="worker",
                cmd=worker.cmd,
            ),
            f"worker {worker.name}",
        )
        self._io.text(escape(f"Worker {worker.name} (pid {process.pid}), log: {log}"))

    def _remember(self, record: ServerRecord, what: str) -> None:
        """Write one record; a registry that cannot be written is a warning, not a failure."""
        try:
            self._server_registry.write(record)
        except OSError as error:
            detail = f"could not record {what} ({error})"
            self._io.warning(escape(f"{detail}; server:stop and server:list will not see it"))

    def _log_file(self, name: str) -> Path:
        """Return the worker's log file, under a directory named for the project."""
        digest = hashlib.sha256(str(self._project_dir).encode("utf-8")).hexdigest()[:16]
        directory = state_directory() / "logs" / digest
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        return directory / f"{name}.log"

    async def _shutdown(self) -> None:
        """Stop every worker, then the server if it still lives; forget them all."""
        for name in list(self._worker_processes):
            await self._stop_worker(name)
        process = self._server_process
        if process is None:
            return
        if process.returncode is None:
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.kill(process.pid, signal.SIGTERM)
            _ = await self._wait(process)
        self._server_registry.remove(process.pid)

    async def _stop_worker(self, name: str) -> None:
        """Stop one worker's whole group, firmly if it will not go, and forget it."""
        process = self._worker_processes.pop(name)
        if process.returncode is None:
            self._signal_group(process.pid, signal.SIGTERM)
            if not await self._wait(process):
                self._signal_group(process.pid, signal.SIGKILL)
                _ = await process.wait()
        self._server_registry.remove(process.pid)

    @staticmethod
    def _signal_group(pid: int, sig: int) -> None:
        """Signal the worker's process group; a group already gone is not an error."""
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(pid, sig)

    async def _wait(self, process: Process) -> bool:
        """Wait for the process to exit, up to the stop timeout; report which."""
        deadline = self._clock.now() + timedelta(seconds=self._stop_timeout)
        while process.returncode is None:
            if self._clock.now() >= deadline:
                return False
            await self._clock.sleep_async(self._poll_interval)
        return True
