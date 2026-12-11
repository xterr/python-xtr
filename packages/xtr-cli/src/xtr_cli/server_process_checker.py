"""ServerProcessChecker: whether a recorded pid is still the server we started."""

from __future__ import annotations

import os
import shlex
from typing import TYPE_CHECKING, final

import psutil

if TYPE_CHECKING:
    from .server_record import ServerRecord

__all__ = ["ServerProcessChecker"]


@final
class ServerProcessChecker:
    """Verifies a record against the live process table before anything is signalled.

    A record can outlive its server — a crash, a power loss, a reboot — and the
    pid in it may since have been taken by an unrelated program. Signal 0 says
    whether a pid exists at all; the process's command line says whether it is
    still the launcher running the recorded entry point. Only a record that
    passes both is a server this tool may stop.
    """

    __slots__ = ()

    def alive(self, pid: int) -> bool:
        """Report whether ``pid`` names a live process.

        A process of another user answers with a permission error rather than
        silence; it is still alive, and not this tool's to stop.
        """
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True

    def command_line(self, pid: int) -> str | None:
        """Return the command line of ``pid``, or ``None`` when it has none.

        The argv is read through the OS itself — procfs on Linux, sysctl on
        macOS — so no external tool is needed; a minimal container may ship
        no ``ps`` at all. A pid that is gone, a zombie, or another user's to
        inspect has no readable command line, never an error.
        """
        try:
            argv = psutil.Process(pid).cmdline()
        except psutil.NoSuchProcess, psutil.AccessDenied:
            return None
        return " ".join(argv) or None

    def is_our_server(self, server_record: ServerRecord) -> bool:
        """Report whether the record's pid is still the launcher of its entry point.

        The launcher's command line carries both ``uv`` and the entry point it
        was asked to run; a reused pid running anything else fails this check
        and is treated as stale, never signalled.
        """
        if not self.alive(server_record.pid):
            return False
        line = self.command_line(server_record.pid)
        return line is not None and "uv" in line and server_record.entrypoint in line

    def is_our_worker(self, server_record: ServerRecord) -> bool:
        """Report whether the record's pid is still running the recorded command.

        A worker is identified by its whole argv, not by a launcher's name:
        a reused pid running anything else fails this check and is stale.
        """
        if not self.alive(server_record.pid) or server_record.cmd is None:
            return False
        line = self.command_line(server_record.pid)
        return line is not None and shlex.join(server_record.cmd) in line
