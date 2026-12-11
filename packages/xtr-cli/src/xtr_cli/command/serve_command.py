"""``server:start``: serve the application the current directory belongs to."""

from __future__ import annotations

import shlex
import sys
from pathlib import Path  # noqa: TC003 — the console reads annotations at runtime.
from typing import TYPE_CHECKING, Annotated, final

from xtr_console import ConsoleStyle, ExitCode, Option, Range, as_command, escape

from xtr_cli import (
    LocalServerConfig,
    ServerRecord,
    ServerRegistry,
    WorkerSupervisor,
    command_support,
)
from xtr_cli.exception import AmbiguousWebEntryPointError, CliError, WebEntryPointNotFoundError
from xtr_cli.server_port import choose_port
from xtr_cli.subprocess_runner import NOT_FOUND
from xtr_cli.web_entry_point import DEFAULT_PORT
from xtr_cli.web_entry_point_finder import WebEntryPointFinder

if TYPE_CHECKING:
    from xtr_cli.process_runner_interface import ProcessRunnerInterface
    from xtr_cli.web_entry_point import WebEntryPoint
    from xtr_cli.worker_config import WorkerConfig

__all__ = ["ServeCommand"]

_NONE_FOUND = (
    "no console script imports a server or is named *-web, and no module defines a "
    "FastAPI(), Starlette() or Litestar() application; pass --entrypoint"
)


@as_command("server:start", aliases="serve")
@final
class ServeCommand:
    """Serve the application the current directory belongs to.

    The web entry point is found in the project — its web console script, or
    else a module-level ASGI application — and run in the project's own
    environment with ``uv run``. The project's ``.xtr.local.toml``, when there
    is one, sets the host and the port (a forced port, or a preferred one that
    scans past busy ports) and the workers to run beside the server. The
    server restarts on every source change unless ``--no-reload`` is given.
    Ctrl-C stops the server, and waits for the application to shut down.
    """

    async def __call__(  # noqa: PLR0913 — one parameter per option.
        self,
        io: ConsoleStyle,
        *,
        project_dir: Path | None = None,
        entrypoint: str | None = None,
        host: str | None = None,
        port: Annotated[
            int | None,
            Option(
                validator=Range(gte=1, lte=65535),
                help="The port to listen on; the entry point's own default when left out.",
            ),
        ] = None,
        reload: Annotated[
            bool,
            Option(
                negative="--no-reload",
                help="Restart the server when a source file changes; --no-reload turns it off.",
            ),
        ] = True,
        no_workers: bool = False,
        dry_run: bool = False,
    ) -> int:
        """Serve the application the current directory belongs to.

        Args:
            io: Where the choice is asked and the command reported.
            project_dir: The project to serve; the nearest one at or above the
                current directory by default.
            entrypoint: What to serve: a console script, or a module:attribute
                ASGI application. Found in the project when left out.
            host: Where to listen; the entry point's own default when left out.
            port: The port to listen on.
            reload: Restart the server when a source file changes; on by default,
                --no-reload turns it off.
            no_workers: Run the server without the workers the local config names.
            dry_run: Print the command, and run nothing.

        Returns:
            The server's exit code, or a failure when there is nothing to serve.
        """
        finder = WebEntryPointFinder()
        try:
            directory = finder.project_dir(project_dir)
            config = LocalServerConfig.load(directory)
            chosen = (
                finder.resolve(directory, entrypoint)
                if entrypoint is not None
                else _choose(io, finder.find(directory), directory)
            )
            # An explicitly-set flag wins; the config fills what is left unset.
            host = host if host is not None else config.host
            port = port if port is not None else config.port
            if port is not None:
                port = choose_port(port, None)
            elif config.http_present:
                preferred = (
                    config.preferred_port if config.preferred_port is not None else DEFAULT_PORT
                )
                port = choose_port(None, preferred)
        except CliError as error:
            io.error(escape(str(error)))
            return ExitCode.FAILURE
        argv, environment = chosen.command(host, port, reload=reload)
        listen_host, listen_port = chosen.address(host, port)
        workers = () if no_workers or config.no_workers else config.workers
        assignments = [f"{key}={shlex.quote(value)}" for key, value in environment.items()]
        io.text(escape(f"Serving {chosen.label} from {directory}"))
        io.text(escape("  " + " ".join((*assignments, shlex.join(argv)))))
        if dry_run:
            for worker in workers:
                io.text(escape(f"  worker {worker.name}: {shlex.join(worker.cmd)}"))
            return ExitCode.SUCCESS
        if workers:
            if sys.platform == "win32":
                io.error("workers are supported on macOS and Linux only.")
                return ExitCode.FAILURE
            return await _serve_supervised(
                io,
                directory,
                workers=workers,
                argv=argv,
                environment=environment,
                entrypoint=chosen.label,
                host=listen_host,
                port=listen_port,
            )
        runner = command_support.build_runner()
        if sys.platform == "win32":
            # The registry's liveness and signal semantics are POSIX ones;
            # serving works everywhere, remembering the server does not.
            code = runner.run(argv, directory, environment)
        else:
            code = _serve_recorded(
                io,
                runner,
                argv=argv,
                directory=directory,
                environment=environment,
                entrypoint=chosen.label,
                host=listen_host,
                port=listen_port,
            )
        if code == NOT_FOUND:
            io.error("uv is not on the PATH: install it from https://docs.astral.sh/uv/")
        return code


async def _serve_supervised(  # noqa: PLR0913 — one parameter per thing the supervisor holds.
    io: ConsoleStyle,
    directory: Path,
    *,
    workers: tuple[WorkerConfig, ...],
    argv: tuple[str, ...],
    environment: dict[str, str],
    entrypoint: str,
    host: str | None,
    port: int | None,
) -> int:
    """Run the server and its workers under supervision; a missing uv is named."""
    supervisor = WorkerSupervisor(
        directory,
        workers,
        ServerRegistry(),
        command_support.build_clock(),
        io,
        entrypoint=entrypoint,
        host=host,
        port=port,
    )
    try:
        return await supervisor.run(argv, environment)
    except FileNotFoundError:
        io.error("uv is not on the PATH: install it from https://docs.astral.sh/uv/")
        return NOT_FOUND


def _serve_recorded(  # noqa: PLR0913 — one parameter per thing the record holds.
    io: ConsoleStyle,
    runner: ProcessRunnerInterface,
    *,
    argv: tuple[str, ...],
    directory: Path,
    environment: dict[str, str],
    entrypoint: str,
    host: str | None,
    port: int | None,
) -> int:
    """Run the server, remembered in the registry for as long as it lives.

    A registry that cannot be written is a warning, not a failure: the server
    still serves, only ``server:stop`` and ``server:list`` will not see it.
    The record is removed when the run ends and the process is gone; a process
    still shutting down keeps its record, for the registry's stale cleanup.
    """
    server_registry = ServerRegistry()
    process_checker = command_support.build_process_checker()
    # A list, not an int | None: the callback sets it through nonlocal, which
    # the type checker cannot see, and a narrowed None would read as unreachable.
    recorded_pids: list[int] = []

    def on_start(pid: int) -> None:
        record = ServerRecord(
            pid=pid, project_dir=str(directory), entrypoint=entrypoint, host=host, port=port
        )
        try:
            server_registry.write(record)
        except OSError as error:
            detail = f"could not record this server ({error})"
            io.warning(escape(f"{detail}; server:stop and server:list will not see it"))
        else:
            recorded_pids.append(pid)

    try:
        return runner.run(argv, directory, environment, on_start=on_start)
    finally:
        if recorded_pids and not process_checker.alive(recorded_pids[0]):
            server_registry.remove(recorded_pids[0])


def _choose(
    io: ConsoleStyle, candidates: tuple[WebEntryPoint, ...], directory: Path
) -> WebEntryPoint:
    """Return the one candidate, or the one picked; with no question possible, refuse."""
    if not candidates:
        raise WebEntryPointNotFoundError(directory, _NONE_FOUND)
    if len(candidates) == 1:
        return candidates[0]
    labels = tuple(candidate.label for candidate in candidates)
    if not io.interactive:
        raise AmbiguousWebEntryPointError(labels)
    picked = io.ask("Web entry point", labels[0], choices=labels)
    return candidates[labels.index(picked)]
