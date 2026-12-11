"""ServerRecord: one running server, as the registry holds it."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Final, Literal, cast, final

__all__ = ["ServerRecord"]

_MAX_PORT: Final = 65535


@final
@dataclass(frozen=True, slots=True)
class ServerRecord:
    """What ``server:start`` leaves behind so ``server:stop`` and ``server:list`` can find it.

    The pid is the ``uv`` process the serve command started — the launcher
    forwards a termination signal to the server under it. The host and port
    are the ones asked for; a script entry point's own defaults are unknowable
    without running it, so they stay ``None``.

    Attributes:
        pid: The started process's id; always greater than 1, so a record can
            never name a process group or every process.
        project_dir: The absolute directory of the project being served.
        entrypoint: The web entry point's label, or the worker's name.
        host: The host asked for, or ``None`` when the entry point decides.
        port: The port asked for, or ``None`` when the entry point decides.
        kind: ``"server"`` for the web server, ``"worker"`` for a helper process.
        cmd: The worker's argv, so a reused pid can be told from the real
            worker; ``None`` for a server.
    """

    pid: int
    project_dir: str
    entrypoint: str
    host: str | None
    port: int | None
    kind: Literal["server", "worker"] = "server"
    cmd: tuple[str, ...] | None = None

    @classmethod
    def parse(cls, raw: object) -> ServerRecord | None:
        """Read one record from decoded JSON, refusing anything that is not one.

        A record is a signal target: a pid of 0 or -1 would name a process
        group or every process the user owns, so only a real int above 1 is
        accepted, and every field is checked before the record is trusted.
        """
        if not isinstance(raw, dict):
            return None
        # The container's shape is asserted, every value in it is checked below.
        fields = cast("dict[object, object]", raw)
        pid = fields.get("pid")
        project_dir = fields.get("project_dir")
        entrypoint = fields.get("entrypoint")
        host = fields.get("host")
        port = fields.get("port")
        if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 1:
            return None
        if (
            not isinstance(project_dir, str)
            or not project_dir
            or not isinstance(entrypoint, str)
            or not entrypoint
            or (host is not None and not isinstance(host, str))
            or (
                port is not None
                and (
                    not isinstance(port, int)
                    or isinstance(port, bool)
                    or not 1 <= port <= _MAX_PORT
                )
            )
        ):
            return None
        kind = fields.get("kind", "server")
        cmd = fields.get("cmd")
        if kind == "worker":
            parts = cast("list[object]", cmd) if isinstance(cmd, list) else []
            if not parts or not all(isinstance(part, str) for part in parts):
                return None
            command: tuple[str, ...] | None = tuple(part for part in parts if isinstance(part, str))
            record_kind: Literal["server", "worker"] = "worker"
        elif kind == "server" and cmd is None:
            command = None
            record_kind = "server"
        else:
            return None
        return cls(
            pid=pid,
            project_dir=project_dir,
            entrypoint=entrypoint,
            host=host,
            port=port,
            kind=record_kind,
            cmd=command,
        )

    def as_json(self) -> str:
        """Return the record as the JSON the registry writes."""
        fields: dict[str, object] = {
            "pid": self.pid,
            "project_dir": self.project_dir,
            "entrypoint": self.entrypoint,
            "host": self.host,
            "port": self.port,
            "kind": self.kind,
            "cmd": list(self.cmd) if self.cmd is not None else None,
        }
        return json.dumps(fields)
