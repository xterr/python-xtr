"""``server:list``: every running server, across every project."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING, final

from xtr_console import ConsoleStyle, ExitCode, as_command, escape

from xtr_cli import ServerRegistry, command_support

if TYPE_CHECKING:
    from xtr_cli.server_record import ServerRecord

__all__ = ["ServerListCommand"]


@as_command("server:list")
@final
class ServerListCommand:
    """Show the web servers ``server:start`` left running, in every project.

    A record whose process is gone — or is no longer the recorded server —
    is leftovers, and is forgotten as the list is made, so what is shown is
    what is actually running.
    """

    async def __call__(self, io: ConsoleStyle) -> int:
        """Show every running server: its project, address, pid and entry point.

        Args:
            io: Where the table is written.

        Returns:
            Success, whether or not any server is running.
        """
        if sys.platform == "win32":
            io.error("server:list is supported on macOS and Linux only.")
            return ExitCode.FAILURE
        server_registry = ServerRegistry()
        process_checker = command_support.build_process_checker()
        running: list[ServerRecord] = []
        for record in server_registry.read_all():
            ours = (
                process_checker.is_our_worker(record)
                if record.kind == "worker"
                else process_checker.is_our_server(record)
            )
            if ours:
                running.append(record)
            else:
                server_registry.remove(record.pid)
        if not running:
            io.text("No servers running.")
            return ExitCode.SUCCESS
        io.table(
            ["Directory", "Kind", "Address", "PID", "Entrypoint"],
            (
                (
                    escape(_shortened(record.project_dir)),
                    escape(record.kind),
                    escape(_address(record)),
                    escape(str(record.pid)),
                    escape(record.entrypoint),
                )
                for record in running
            ),
        )
        return ExitCode.SUCCESS


def _address(server_record: ServerRecord) -> str:
    """Return the address as far as it is known; a script's own default is not."""
    host, port = server_record.host, server_record.port
    if host is not None and port is not None:
        return f"{host}:{port}"
    if host is not None:
        return host
    if port is not None:
        return str(port)
    return "—"


def _shortened(directory: str) -> str:
    """Return the directory with the user's home written as ``~``."""
    home = str(Path.home())
    if directory == home:
        return "~"
    if directory.startswith(home + "/"):
        return "~" + directory[len(home) :]
    return directory
