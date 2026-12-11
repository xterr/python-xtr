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
        live = _live_records(server_registry, process_checker, directory, all_servers=all_servers)
        if not live:
            io.success("No server is running.")
            return ExitCode.SUCCESS
        clock = command_support.build_clock()
        stopped = 0
        failed = False
        for record in live:
            if await _stop_one(io, record, server_registry, process_checker, clock):
                stopped += 1
            else:
                failed = True
        if stopped:
            io.success("Stopped 1 server." if stopped == 1 else f"Stopped {stopped} servers.")
        return ExitCode.FAILURE if failed else ExitCode.SUCCESS


async def _stop_one(
    io: ConsoleStyle,
    record: ServerRecord,
    server_registry: ServerRegistry,
    process_checker: ServerProcessChecker,
    clock: ClockInterface,
) -> bool:
    """Signal one server and wait for it; report whether it stopped.

    A record is kept when the server would not exit or may not be signalled,
    so a later stop can try again; it is removed as soon as the process is gone.
    """
    io.text(escape(f"Stopping {record.entrypoint} (pid {record.pid})"))
    try:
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


def _live_records(
    server_registry: ServerRegistry,
    process_checker: ServerProcessChecker,
    directory: Path | None,
    *,
    all_servers: bool,
) -> list[ServerRecord]:
    """Return the records that are still servers, forgetting the rest.

    A dead or reused pid is leftovers, not a server: its record is removed
    here, so neither a later stop nor a list ever shows it again.
    """
    live: list[ServerRecord] = []
    for record in server_registry.read_all():
        if not all_servers and not _same_project(record.project_dir, directory):
            continue
        if process_checker.is_our_server(record):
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
