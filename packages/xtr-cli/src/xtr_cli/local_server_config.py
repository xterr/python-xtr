"""LocalServerConfig: what ``.xtr.local.toml`` asks of ``server:start``."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, final

from .exception import InvalidLocalConfigError
from .web_entry_point_finder import WebEntryPointFinder
from .worker_config import WorkerConfig

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

__all__ = ["MANIFEST", "LocalServerConfig"]

MANIFEST: Final = ".xtr.local.toml"
"""The file, at the project root, that configures serving for this project."""

_TOP_KEYS: Final = frozenset({"no_workers", "http", "workers"})
_HTTP_KEYS: Final = frozenset({"port", "preferred_port", "host"})
_WORKER_KEYS: Final = frozenset({"cmd", "watch"})
_MAX_PORT: Final = 65535
_COMPOSE_WATCH: Final = (
    "compose.yaml",
    "compose.override.yaml",
    "compose.yml",
    "compose.override.yml",
    "docker-compose.yml",
    "docker-compose.override.yml",
    "docker-compose.yaml",
    "docker-compose.override.yaml",
)


@final
@dataclass(frozen=True, slots=True)
class LocalServerConfig:
    """The project's own serving settings, read once from ``.xtr.local.toml``.

    A forced ``port`` is used or refused; a ``preferred_port`` is the start of
    a scan past busy ports. Explicitly-set command-line flags win over these
    values; with no file at all, serving keeps the entry point's own defaults.

    Attributes:
        port: The forced port, or ``None``.
        preferred_port: Where the port scan starts, or ``None``.
        host: Where to listen, or ``None`` for the entry point's own.
        no_workers: Whether the configured workers are left unstarted.
        workers: The workers to run beside the server, in file order.
        http_present: Whether an ``[http]`` table exists at all — an empty one
            still asks for the default port scan.
    """

    port: int | None
    preferred_port: int | None
    host: str | None
    no_workers: bool
    workers: tuple[WorkerConfig, ...]
    http_present: bool

    @classmethod
    def load(cls, project_dir: Path) -> LocalServerConfig:
        """Read the project's ``.xtr.local.toml``, or the defaults when there is none.

        Raises:
            InvalidLocalConfigError: When the file cannot be read, holds an
                unknown key, a value of the wrong type or range, a worker
                without a command, or a preset that is not known.
        """
        file = project_dir / MANIFEST
        if not file.is_file():
            return cls(
                port=None,
                preferred_port=None,
                host=None,
                no_workers=False,
                workers=(),
                http_present=False,
            )
        try:
            data = tomllib.loads(file.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
            raise InvalidLocalConfigError(str(file), f"cannot be read: {error}") from error
        name = str(file)
        _only(name, "the top level", data, _TOP_KEYS)
        no_workers = data.get("no_workers", False)
        if not isinstance(no_workers, bool):
            raise InvalidLocalConfigError(name, "no_workers must be a boolean")
        http_present = "http" in data
        http = _table(name, data, "http", _HTTP_KEYS)
        workers = _table(name, data, "workers", frozenset())
        return cls(
            port=_port(name, http, "port"),
            preferred_port=_port(name, http, "preferred_port"),
            host=_host(name, http),
            no_workers=no_workers,
            workers=_workers(name, project_dir, workers),
            http_present=http_present,
        )


def _only(name: str, where: str, data: Mapping[str, object], allowed: frozenset[str]) -> None:
    """Refuse a key ``allowed`` does not hold, so a typo is not silently ignored."""
    unknown = sorted(set(data) - allowed)
    if unknown:
        raise InvalidLocalConfigError(name, f"unknown key {unknown[0]!r} in {where}")


def _table(
    name: str, data: Mapping[str, object], key: str, allowed: frozenset[str]
) -> Mapping[str, object]:
    """Return the table ``key``, empty when absent; ``allowed`` empty means any key."""
    table = data.get(key, {})
    if not isinstance(table, dict):
        raise InvalidLocalConfigError(name, f"{key} must be a table")
    if allowed:
        _only(name, f"[{key}]", table, allowed)
    return table


def _port(name: str, http: Mapping[str, object], key: str) -> int | None:
    value = http.get(key)
    if value is None:
        return None
    if not isinstance(value, int) or isinstance(value, bool) or not 1 <= value <= _MAX_PORT:
        raise InvalidLocalConfigError(name, f"http.{key} must be a port from 1 to {_MAX_PORT}")
    return value


def _host(name: str, http: Mapping[str, object]) -> str | None:
    value = http.get("host")
    if value is None:
        return None
    if not isinstance(value, str) or not value:
        raise InvalidLocalConfigError(name, "http.host must be a non-empty string")
    return value


def _workers(
    name: str, project_dir: Path, workers: Mapping[str, object]
) -> tuple[WorkerConfig, ...]:
    configured: list[WorkerConfig] = []
    for worker_name, entry in workers.items():
        if not isinstance(entry, dict):
            raise InvalidLocalConfigError(name, f"workers.{worker_name} must be a table")
        _only(name, f"[workers.{worker_name}]", entry, _WORKER_KEYS)
        if not entry:
            configured.append(_preset(name, project_dir, worker_name))
            continue
        cmd = _strings(name, entry, "cmd", f"workers.{worker_name}.cmd")
        if not cmd:
            raise InvalidLocalConfigError(name, f"workers.{worker_name}.cmd must not be empty")
        watch = _strings(name, entry, "watch", f"workers.{worker_name}.watch")
        configured.append(WorkerConfig(name=worker_name, cmd=cmd, watch=watch))
    return tuple(configured)


def _strings(name: str, table: Mapping[str, object], key: str, dotted: str) -> tuple[str, ...]:
    value = table.get(key, [])
    if not isinstance(value, list) or not all(isinstance(each, str) for each in value):
        raise InvalidLocalConfigError(name, f"{dotted} must be a list of strings")
    return tuple(value)


def _preset(name: str, project_dir: Path, worker_name: str) -> WorkerConfig:
    """Expand a worker written as an empty table, refusing one that is not known."""
    if worker_name == "docker_compose":
        return WorkerConfig(
            name=worker_name, cmd=("docker", "compose", "up", "--wait"), watch=_COMPOSE_WATCH
        )
    if worker_name == "messenger_consume":
        scripts = WebEntryPointFinder.console_scripts(project_dir)
        if len(scripts) != 1:
            found = ", ".join(scripts) if scripts else "none"
            need = "the messenger_consume preset needs exactly one console script"
            raise InvalidLocalConfigError(name, f"{need} in [project.scripts]; found {found}")
        return WorkerConfig(
            name=worker_name,
            cmd=("uv", "run", scripts[0], "messenger:consume", "async"),
            watch=("src", "config"),
        )
    raise InvalidLocalConfigError(name, f"unknown preset {worker_name!r} in [workers]")
