"""ServerRegistry: where the running servers of every project are remembered."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import cast, final

from .server_record import ServerRecord

__all__ = ["ServerRegistry", "state_directory"]


def state_directory() -> Path:
    """Return the user's own xtr state directory, read from the environment now.

    ``${XDG_STATE_HOME:-~/.local/state}/xtr``; the XDG spec says a relative
    value is invalid and must be ignored.
    """
    home = Path.home() / ".local" / "state"
    raw = os.environ.get("XDG_STATE_HOME") or str(home)
    base = Path(raw)
    return (base if base.is_absolute() else home) / "xtr"


@final
class ServerRegistry:
    """One JSON file per running server, under the user's own state directory.

    The files live in ``${XDG_STATE_HOME:-~/.local/state}/xtr/servers/``, named
    ``<pid>.json`` — a pid is unique while the process lives, where a project
    can be served on several ports at once and a script's port is often
    unknown. The directory is private (0700) and the files are too (0600): a
    record is a signal target, so nobody else may plant one. Writes go through
    a temporary file and a rename, so a reader never sees half a record.
    """

    __slots__ = ()

    @property
    def directory(self) -> Path:
        """Where the records live, read from the environment at call time."""
        return state_directory() / "servers"

    def write(self, server_record: ServerRecord) -> None:
        """Remember one running server, atomically and privately.

        Raises:
            OSError: When the directory or the file cannot be written; the
                caller decides whether serving may continue without a record.
        """
        directory = self.directory
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        with tempfile.NamedTemporaryFile(
            dir=directory,
            prefix=f"{server_record.pid}.",
            suffix=".tmp",
            mode="w",
            encoding="utf-8",
            delete=False,
        ) as temporary:
            name = Path(temporary.name)
            try:
                _ = temporary.write(server_record.as_json())
                temporary.flush()
                name.chmod(0o600)
                _ = name.replace(directory / f"{server_record.pid}.json")
            finally:
                name.unlink(missing_ok=True)

    def remove(self, pid: int) -> None:
        """Forget one server; a record already gone is not an error."""
        (self.directory / f"{pid}.json").unlink(missing_ok=True)

    def read_all(self) -> tuple[ServerRecord, ...]:
        """Return every valid record, sorted by project then pid.

        A file that cannot be read or does not parse is deleted: it can only
        be leftovers of a crash, and keeping it would show a server that is
        not there.
        """
        directory = self.directory
        if not directory.is_dir():
            return ()
        records: list[ServerRecord] = []
        for file in sorted(directory.glob("*.json")):
            try:
                raw = cast("object", json.loads(file.read_text(encoding="utf-8")))
            except OSError, ValueError:
                file.unlink(missing_ok=True)
                continue
            record = ServerRecord.parse(raw)
            if record is None:
                file.unlink(missing_ok=True)
                continue
            records.append(record)
        return tuple(sorted(records, key=lambda record: (record.project_dir, record.pid)))
