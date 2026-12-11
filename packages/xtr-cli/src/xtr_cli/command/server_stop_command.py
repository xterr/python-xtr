"""``server:stop``: end the running servers of the project, or of every project."""

from __future__ import annotations

import os
import signal
import sys
from datetime import timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Final, final

from xtr_console import ConsoleStyle, ExitCode, Option, as_command, escape

from xtr_cli import ServerRegistry, command_support
from xtr_cli.exception import CliError
from xtr_cli.web_entry_point_finder import WebEntryPointFinder

if TYPE_CHECKING:
    from collections.abc import Callable
    from typing import Literal

    from xtr_clock import ClockInterface

    from xtr_cli.server_process_checker import ServerProcessChecker
    from xtr_cli.server_record import ServerRecord

__all__ = ["ServerStopCommand"]

_TIMEOUT_SECONDS: Final = 30
_POLL_SECONDS: Final = 0.1


@as_command("server:stop")
@final
class ServerStopCommand:
    """Stop the web servers ``server:start`` left running.

    Each server is verified to still be the one recorded, then sent SIGTERM —
    the signal the ``uv`` launcher always forwards, and one the server under
    it shuts down gracefully on — and waited for, up to 30 seconds. Nothing
    is force-killed: a server that will not exit keeps its record, and the
    error says what to do by hand.
    """

    async def __call__(
        self,
        io: ConsoleStyle,
        *,
        project_dir: Path | None = None,
        all_servers: Annotated[
            bool,
            Option(name="--all", help="Stop the servers of every project, not only this one."),
        ] = False,
    ) -> int:
        """Stop the running servers of the project, or of every project.

        Args:
            io: Where the stopping is reported.
            project_dir: The project whose servers to stop; the nearest one at
                or above the current directory by default.
            all_servers: Stop every project's servers, not only this one's.

        Returns:
            Success once the servers are stopped, or when none was running;
            a failure when one would not exit, or may not be signalled.
        """
        if sys.platform == "win32":
            io.error("server:stop is supported on macOS and Linux only.")
            return ExitCode.FAILURE
        if all_servers and project_dir is not None:
            io.error('"--all" cannot be combined with "--project-dir".')
            return ExitCode.INVALID
        directory: Path | None = None
        if not all_servers:
            try:
                directory = WebEntryPointFinder.project_dir(project_dir)
            except CliError as error:
                io.error(escape(str(error)))
                return ExitCode.FAILURE
        server_registry = ServerRegistry()
        process_checker = command_support.build_process_checker()
        selected = [
            record
            for record in server_registry.read_all()
            if all_servers or _same_project(record.project_dir, directory)
        ]
        live_servers = _live(
            selected, process_checker.is_our_server, server_registry, kind="server"
        )
        live_workers = _live(
            selected, process_checker.is_our_worker, server_registry, kind="worker"
        )
        if not live_servers and not live_workers:
            io.success("No server is running.")
            return ExitCode.SUCCESS
        stopped, worker_stops, failed = await _stop_selected(
            io,
            live_servers=live_servers,
            live_workers=live_workers,
            server_registry=server_registry,
            process_checker=process_checker,
            clock=command_support.build_clock(),
        )
        if stopped:
            noun = "process" if worker_stops else "server"
            plural = "processes" if worker_stops else "servers"
            io.success(
                f"Stopped {stopped} {noun}." if stopped == 1 else f"Stopped {stopped} {plural}."
            )
        return ExitCode.FAILURE if failed else ExitCode.SUCCESS


async def _stop_selected(  # noqa: PLR0913 — one parameter per thing the stopping needs.
    io: ConsoleStyle,
    *,
    live_servers: list[ServerRecord],
    live_workers: list[ServerRecord],
    server_registry: ServerRegistry,
    process_checker: ServerProcessChecker,
    clock: ClockInterface,
) -> tuple[int, int, bool]:
    """Stop the servers first, then the workers; count the stops and any failure.

    The server goes first so its supervisor stops restarting workers; the
    workers are then swept for the case where the supervisor died hard and
    left them orphaned.
    """
    stopped = 0
    worker_stops = 0
    failed = False
    for record in live_servers:
        if await _stop_one(io, record, server_registry, process_checker, clock):
            stopped += 1
        else:
            failed = True
    for record in live_workers:
        if await _stop_one(io, record, server_registry, process_checker, clock, group=True):
            stopped += 1
            worker_stops += 1
        else:
            failed = True
    return stopped, worker_stops, failed


async def _stop_one(  # noqa: PLR0913 — one parameter per thing the stopping needs.
    io: ConsoleStyle,
    record: ServerRecord,
    server_registry: ServerRegistry,
    process_checker: ServerProcessChecker,
    clock: ClockInterface,
    *,
    group: bool = False,
) -> bool:
    """Signal one process and wait for it; report whether it stopped.

    A server is signalled directly — the launcher forwards it. A worker is
    signalled through its whole process group, so the children it spawned
    end with it. A record is kept when the process would not exit or may not
    be signalled, so a later stop can try again.
    """
    what = f"worker {record.entrypoint}" if group else record.entrypoint
    io.text(escape(f"Stopping {what} (pid {record.pid})"))
    try:
        if group:
            os.killpg(record.pid, signal.SIGTERM)
        else:
            os.kill(record.pid, signal.SIGTERM)
    except ProcessLookupError:
        # Gone between the check and the signal: already stopped.
        server_registry.remove(record.pid)
        return True
    except PermissionError:
        io.error(escape(f"cannot stop pid {record.pid}: permission denied"))
        return False
    if await _wait_for_exit(record.pid, process_checker, clock):
        server_registry.remove(record.pid)
        return True
    detail = f"pid {record.pid} is still running after {_TIMEOUT_SECONDS} s"
    advice = f"press Ctrl-C in its terminal, or run kill -9 {record.pid}"
    io.error(escape(f"{detail}; {advice}"))
    return False


def _live(
    records: list[ServerRecord],
    matches: Callable[[ServerRecord], bool],
    server_registry: ServerRegistry,
    *,
    kind: Literal["server", "worker"],
) -> list[ServerRecord]:
    """Return the records of one kind that are still ours, forgetting the rest.

    A dead or reused pid is leftovers, not a process this tool may signal:
    its record is removed here, so neither a later stop nor a list shows it.
    """
    live: list[ServerRecord] = []
    for record in records:
        if record.kind != kind:
            continue
        if matches(record):
            live.append(record)
        else:
            server_registry.remove(record.pid)
    return live


def _same_project(record_dir: str, directory: Path | None) -> bool:
    """Report whether a record belongs to the project, by inode where possible.

    A recorded directory that no longer exists cannot be compared by inode;
    the string comparison then simply does not match, and such a server is
    reached only by ``--all``.
    """
    if directory is None:
        return False
    try:
        return Path(record_dir).samefile(directory)
    except OSError:
        return record_dir == str(directory)


async def _wait_for_exit(
    pid: int, process_checker: ServerProcessChecker, clock: ClockInterface
) -> bool:
    """Wait until the process is gone, or the deadline passes; report which.

    The process is not this command's child, so it cannot be waited for
    directly; signal 0 answers whether it still exists. A suspended serve
    (Ctrl-Z) leaves a zombie that answers until its parent resumes, and the
    wait then ends at the deadline.
    """
    deadline = clock.now() + timedelta(seconds=_TIMEOUT_SECONDS)
    while process_checker.alive(pid):
        if clock.now() >= deadline:
            return False
        await clock.sleep_async(_POLL_SECONDS)
    return True
