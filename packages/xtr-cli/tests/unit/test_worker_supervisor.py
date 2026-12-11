from __future__ import annotations

import asyncio
import io
import os
import sys
from pathlib import Path

import pytest
from xtr_clock import MonotonicClock
from xtr_console import ConsoleStyle

from tests.support import write_project
from xtr_cli import ServerRegistry, WorkerConfig
from xtr_cli.worker_supervisor import WorkerSupervisor

pytestmark = pytest.mark.anyio

_SLEEPER = (sys.executable, "-c", "import time; time.sleep(30)")
_QUICK_EXIT = (sys.executable, "-c", "import sys; sys.exit(3)")
_ONE_SECOND = (sys.executable, "-c", "import time; time.sleep(1)")


def _supervisor(  # noqa: PLR0913 — one keyword per setting the tests vary.
    directory: Path,
    workers: tuple[WorkerConfig, ...],
    output: io.StringIO | None = None,
    *,
    stop_timeout: float = 2.0,
    max_restarts: int = 5,
    crash_window: float = 60.0,
    restart_backoff: float = 1.0,
) -> WorkerSupervisor:
    project = write_project(directory, {}, {})
    return WorkerSupervisor(
        project,
        workers,
        ServerRegistry(),
        MonotonicClock(),
        ConsoleStyle(output=output if output is not None else io.StringIO(), width=400),
        entrypoint="app:app",
        host="127.0.0.1",
        port=8000,
        stop_timeout=stop_timeout,
        poll_interval=0.05,
        max_restarts=max_restarts,
        crash_window=crash_window,
        restart_backoff=restart_backoff,
    )


async def _until_dead(pid: int) -> None:
    for _ in range(200):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return
        await asyncio.sleep(0.05)
    raise AssertionError(f"pid {pid} is still alive")


async def test_the_servers_exit_code_is_returned_and_the_records_removed(tmp_path: Path) -> None:
    supervisor = _supervisor(tmp_path, (WorkerConfig(name="sleeper", cmd=_SLEEPER, watch=()),))

    code = await supervisor.run(_QUICK_EXIT, {})

    assert code == 3
    assert ServerRegistry().read_all() == ()


async def test_the_worker_output_goes_to_its_log(tmp_path: Path) -> None:
    marker = tmp_path / "printed"
    script = (
        f"import pathlib; print('hello worker', flush=True); "
        f"pathlib.Path({str(marker)!r}).write_text('done')"
    )
    worker = WorkerConfig(name="greeter", cmd=(sys.executable, "-c", script), watch=())
    supervisor = _supervisor(tmp_path, (worker,))
    # The server lives until the worker has printed, so the log is proven
    # against output that really happened.
    server_script = (
        f"import pathlib, time\nwhile not pathlib.Path({str(marker)!r}).exists():\n"
        "    time.sleep(0.05)\ntime.sleep(0.2)"
    )

    _ = await supervisor.run((sys.executable, "-c", server_script), {})

    state = os.environ["XDG_STATE_HOME"]
    logs = list((Path(state) / "xtr" / "logs").rglob("greeter.log"))
    assert len(logs) == 1
    assert "hello worker" in logs[0].read_text(encoding="utf-8")


async def test_the_records_exist_while_the_server_runs(tmp_path: Path) -> None:
    supervisor = _supervisor(tmp_path, (WorkerConfig(name="sleeper", cmd=_SLEEPER, watch=()),))

    task = asyncio.create_task(supervisor.run(_ONE_SECOND, {}))
    await asyncio.sleep(0.3)
    records = ServerRegistry().read_all()

    assert {one.kind for one in records} == {"server", "worker"}
    worker = next(one for one in records if one.kind == "worker")
    assert worker.entrypoint == "sleeper"
    assert worker.cmd == _SLEEPER
    server = next(one for one in records if one.kind == "server")
    assert (server.entrypoint, server.host, server.port) == ("app:app", "127.0.0.1", 8000)
    assert await task == 0
    assert ServerRegistry().read_all() == ()


async def test_cancellation_stops_the_server_and_the_workers(tmp_path: Path) -> None:
    supervisor = _supervisor(tmp_path, (WorkerConfig(name="sleeper", cmd=_SLEEPER, watch=()),))

    task = asyncio.create_task(supervisor.run(_SLEEPER, {}))
    await asyncio.sleep(0.3)
    pids = [one.pid for one in ServerRegistry().read_all()]
    _ = task.cancel()
    with pytest.raises(asyncio.CancelledError):
        _ = await task

    assert ServerRegistry().read_all() == ()
    for pid in pids:
        await _until_dead(pid)


async def test_a_workers_own_children_are_stopped_too(tmp_path: Path) -> None:
    marker = tmp_path / "grand.pid"
    script = (
        "import pathlib, subprocess, sys, time; "
        f"child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)']); "
        f"pathlib.Path({str(marker)!r}).write_text(str(child.pid)); "
        "time.sleep(30)"
    )
    worker = WorkerConfig(name="parent", cmd=(sys.executable, "-c", script), watch=())
    supervisor = _supervisor(tmp_path, (worker,))
    # The server lives until the worker has spawned its child, so the group
    # stop is proven against a grandchild that really exists.
    server_script = (
        f"import pathlib, time\nwhile not pathlib.Path({str(marker)!r}).exists():\n"
        "    time.sleep(0.05)\ntime.sleep(0.2)"
    )

    _ = await supervisor.run((sys.executable, "-c", server_script), {})

    grandchild = int(marker.read_text(encoding="utf-8"))
    await _until_dead(grandchild)


async def test_a_worker_that_will_not_stop_is_killed(tmp_path: Path) -> None:
    script = "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(30)"
    worker = WorkerConfig(name="stubborn", cmd=(sys.executable, "-c", script), watch=())
    supervisor = _supervisor(tmp_path, (worker,), stop_timeout=0.3)

    task = asyncio.create_task(supervisor.run(_SLEEPER, {}))
    await asyncio.sleep(0.3)
    pid = next(one.pid for one in ServerRegistry().read_all() if one.kind == "worker")
    _ = task.cancel()
    with pytest.raises(asyncio.CancelledError):
        _ = await task

    await _until_dead(pid)


async def test_a_registry_failure_warns_and_keeps_serving(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = io.StringIO()
    supervisor = _supervisor(tmp_path, (), output)

    def refuse(_self: ServerRegistry, _server_record: object) -> None:
        raise OSError("read-only state directory")

    monkeypatch.setattr(ServerRegistry, "write", refuse)

    assert await supervisor.run(_QUICK_EXIT, {}) == 3
    assert "will not see it" in output.getvalue()


async def test_a_worker_that_cannot_start_is_reported_and_skipped(tmp_path: Path) -> None:
    output = io.StringIO()
    worker = WorkerConfig(name="ghost", cmd=("xtr-no-such-program",), watch=())
    supervisor = _supervisor(tmp_path, (worker,), output)

    assert await supervisor.run(_QUICK_EXIT, {}) == 3
    assert "ghost" in output.getvalue()
    assert ServerRegistry().read_all() == ()


async def test_a_worker_runs_without_the_inherited_virtual_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("VIRTUAL_ENV", "/somewhere/.venv")
    marker = tmp_path / "env.txt"
    script = (
        f"import os, pathlib; "
        f"pathlib.Path({str(marker)!r}).write_text(os.environ.get('VIRTUAL_ENV', 'absent'))"
    )
    worker = WorkerConfig(name="env", cmd=(sys.executable, "-c", script), watch=())
    supervisor = _supervisor(tmp_path, (worker,))
    server_script = (
        f"import pathlib, time\nwhile not pathlib.Path({str(marker)!r}).exists():\n"
        "    time.sleep(0.05)\ntime.sleep(0.2)"
    )

    _ = await supervisor.run((sys.executable, "-c", server_script), {})

    assert marker.read_text(encoding="utf-8") == "absent"


async def _worker_pid() -> int:
    for _ in range(200):
        records = [one for one in ServerRegistry().read_all() if one.kind == "worker"]
        if records:
            return records[0].pid
        await asyncio.sleep(0.05)
    raise AssertionError("no worker record appeared")


async def test_a_watched_change_restarts_the_worker(tmp_path: Path) -> None:
    watched = tmp_path / "watched"
    watched.mkdir()
    _ = (watched / "file.txt").write_text("one", encoding="utf-8")
    worker = WorkerConfig(name="sleeper", cmd=_SLEEPER, watch=("watched",))
    supervisor = _supervisor(tmp_path, (worker,))
    server = (sys.executable, "-c", "import time; time.sleep(3)")

    task = asyncio.create_task(supervisor.run(server, {}))
    first = await _worker_pid()
    _ = (watched / "file.txt").write_text("two", encoding="utf-8")
    second = first
    for _ in range(200):
        second = await _worker_pid()
        if second != first:
            break
        await asyncio.sleep(0.05)

    assert second != first
    assert await task == 0
    await _until_dead(first)


async def test_a_crashing_worker_is_restarted_then_left_stopped(tmp_path: Path) -> None:
    output = io.StringIO()
    worker = WorkerConfig(
        name="crasher", cmd=(sys.executable, "-c", "import sys; sys.exit(1)"), watch=()
    )
    supervisor = _supervisor(tmp_path, (worker,), output, max_restarts=2, restart_backoff=0.05)
    server = (sys.executable, "-c", "import time; time.sleep(1.5)")

    assert await supervisor.run(server, {}) == 0
    assert "crasher" in output.getvalue()
    assert "left stopped" in output.getvalue()
    assert ServerRegistry().read_all() == ()


async def test_a_missing_watch_path_is_ignored(tmp_path: Path) -> None:
    output = io.StringIO()
    worker = WorkerConfig(name="sleeper", cmd=_SLEEPER, watch=("does-not-exist",))
    supervisor = _supervisor(tmp_path, (worker,), output)

    assert await supervisor.run(_ONE_SECOND, {}) == 0
    assert "Worker sleeper" in output.getvalue()
    assert "cannot" not in output.getvalue()


async def test_watch_restarts_do_not_count_as_crashes(tmp_path: Path) -> None:
    output = io.StringIO()
    watched = tmp_path / "watched"
    watched.mkdir()
    _ = (watched / "file.txt").write_text("one", encoding="utf-8")
    worker = WorkerConfig(name="sleeper", cmd=_SLEEPER, watch=("watched",))
    supervisor = _supervisor(tmp_path, (worker,), output, max_restarts=1)
    server = (sys.executable, "-c", "import time; time.sleep(2)")

    task = asyncio.create_task(supervisor.run(server, {}))
    first = await _worker_pid()
    _ = (watched / "file.txt").write_text("two", encoding="utf-8")
    second = first
    for _ in range(200):
        second = await _worker_pid()
        if second != first:
            break
        await asyncio.sleep(0.05)
    _ = (watched / "file.txt").write_text("three", encoding="utf-8")
    third = second
    for _ in range(200):
        third = await _worker_pid()
        if third != second:
            break
        await asyncio.sleep(0.05)

    assert third != second
    assert await task == 0
    assert "left stopped" not in output.getvalue()
