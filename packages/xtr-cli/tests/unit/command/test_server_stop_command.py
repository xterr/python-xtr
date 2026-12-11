from __future__ import annotations

import os
import signal
import sys
from typing import TYPE_CHECKING

import pytest
from xtr_clock import MockClock
from xtr_console import ApplicationTester, ExitCode

from tests.support import FAKE_PID, build_tester, write_project
from xtr_cli import ServerProcessChecker, ServerRecord, ServerRegistry, command_support
from xtr_cli.exception import ProjectNotFoundError
from xtr_cli.web_entry_point_finder import WebEntryPointFinder

if TYPE_CHECKING:
    from pathlib import Path

    from xtr_clock import ClockInterface

pytestmark = pytest.mark.anyio


@pytest.fixture
def tester() -> ApplicationTester:
    return build_tester()


def _record(
    pid: int = FAKE_PID, project_dir: str = "/home/ada/shop", entrypoint: str = "shop-web"
) -> ServerRecord:
    return ServerRecord(
        pid=pid, project_dir=project_dir, entrypoint=entrypoint, host=None, port=None
    )


def _ours(monkeypatch: pytest.MonkeyPatch, *, ours: bool) -> None:
    def answer(_self: ServerProcessChecker, _server_record: ServerRecord) -> bool:
        return ours

    monkeypatch.setattr(ServerProcessChecker, "is_our_server", answer)


def _alive(monkeypatch: pytest.MonkeyPatch, *, alive: bool) -> None:
    def answer(_self: ServerProcessChecker, _pid: int) -> bool:
        return alive

    monkeypatch.setattr(ServerProcessChecker, "alive", answer)


def _kill_calls(monkeypatch: pytest.MonkeyPatch) -> list[tuple[int, int]]:
    calls: list[tuple[int, int]] = []

    def kill(pid: int, sig: int) -> None:
        calls.append((pid, sig))

    monkeypatch.setattr(os, "kill", kill)
    return calls


def _frozen_clock(monkeypatch: pytest.MonkeyPatch) -> MockClock:
    clock = MockClock("2026-01-01T00:00:00+00:00")

    def build() -> ClockInterface:
        return clock

    monkeypatch.setattr(command_support, "build_clock", build)
    return clock


async def test_nothing_running_is_a_success(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = write_project(tmp_path, {}, {})
    calls = _kill_calls(monkeypatch)

    code = await tester.execute(["server:stop", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.SUCCESS
    assert "No server is running." in tester.display
    assert calls == []


async def test_a_running_server_is_stopped_and_forgotten(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = write_project(tmp_path, {}, {})
    ServerRegistry().write(_record(project_dir=str(project)))
    _ours(monkeypatch, ours=True)
    _alive(monkeypatch, alive=False)
    calls = _kill_calls(monkeypatch)

    code = await tester.execute(["server:stop", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.SUCCESS
    assert calls == [(FAKE_PID, signal.SIGTERM)]
    assert ServerRegistry().read_all() == ()
    assert f"Stopping shop-web (pid {FAKE_PID})" in tester.display
    assert "Stopped 1 server." in tester.display


async def test_a_stale_record_is_removed_without_a_signal(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = write_project(tmp_path, {}, {})
    ServerRegistry().write(_record(project_dir=str(project)))
    _ours(monkeypatch, ours=False)
    calls = _kill_calls(monkeypatch)

    code = await tester.execute(["server:stop", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.SUCCESS
    assert calls == []
    assert ServerRegistry().read_all() == ()
    assert "No server is running." in tester.display


async def test_a_server_that_will_not_exit_times_out(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = write_project(tmp_path, {}, {})
    ServerRegistry().write(_record(project_dir=str(project)))
    _ours(monkeypatch, ours=True)
    _alive(monkeypatch, alive=True)
    _ = _frozen_clock(monkeypatch)
    calls = _kill_calls(monkeypatch)

    code = await tester.execute(["server:stop", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.FAILURE
    assert calls == [(FAKE_PID, signal.SIGTERM)]
    assert f"pid {FAKE_PID} is still running after 30 s" in tester.display
    assert ServerRegistry().read_all() == (_record(project_dir=str(project)),)


async def test_a_permission_error_is_reported_and_the_record_kept(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = write_project(tmp_path, {}, {})
    ServerRegistry().write(_record(project_dir=str(project)))
    _ours(monkeypatch, ours=True)

    def kill(_pid: int, _sig: int) -> None:
        raise PermissionError

    monkeypatch.setattr(os, "kill", kill)

    code = await tester.execute(["server:stop", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.FAILURE
    assert f"cannot stop pid {FAKE_PID}: permission denied" in tester.display
    assert ServerRegistry().read_all() == (_record(project_dir=str(project)),)


async def test_a_pid_gone_before_the_signal_is_already_stopped(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = write_project(tmp_path, {}, {})
    ServerRegistry().write(_record(project_dir=str(project)))
    _ours(monkeypatch, ours=True)

    def kill(_pid: int, _sig: int) -> None:
        raise ProcessLookupError

    monkeypatch.setattr(os, "kill", kill)

    code = await tester.execute(["server:stop", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.SUCCESS
    assert ServerRegistry().read_all() == ()
    assert "Stopped 1 server." in tester.display


async def test_all_stops_every_projects_servers(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ServerRegistry().write(_record(pid=101, project_dir=str(tmp_path / "a")))
    ServerRegistry().write(_record(pid=102, project_dir=str(tmp_path / "b")))
    _ours(monkeypatch, ours=True)
    _alive(monkeypatch, alive=False)
    calls = _kill_calls(monkeypatch)

    code = await tester.execute(["server:stop", "--all"], interactive=False)

    assert code == ExitCode.SUCCESS
    assert calls == [(101, signal.SIGTERM), (102, signal.SIGTERM)]
    assert ServerRegistry().read_all() == ()
    assert "Stopped 2 servers." in tester.display


async def test_all_with_a_project_dir_is_refused(tester: ApplicationTester, tmp_path: Path) -> None:
    code = await tester.execute(
        ["server:stop", "--all", "--project-dir", str(tmp_path)], interactive=False
    )

    assert code == ExitCode.INVALID
    assert '"--all" cannot be combined with "--project-dir".' in tester.display


async def test_outside_a_project_is_refused(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def missing(_start: Path | None = None) -> Path:
        raise ProjectNotFoundError(tmp_path)

    monkeypatch.setattr(WebEntryPointFinder, "project_dir", missing)

    code = await tester.execute(["server:stop"], interactive=False)

    assert code == ExitCode.FAILURE
    assert "no pyproject.toml" in tester.display


async def test_windows_is_refused(
    tester: ApplicationTester, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "platform", "win32")
    calls = _kill_calls(monkeypatch)

    code = await tester.execute(["server:stop", "--all"], interactive=False)

    assert code == ExitCode.FAILURE
    assert "server:stop is supported on macOS and Linux only." in tester.display
    assert calls == []


async def test_only_this_projects_servers_are_stopped(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = write_project(tmp_path / "a", {}, {})
    other = write_project(tmp_path / "b", {}, {})
    ServerRegistry().write(_record(pid=101, project_dir=str(project)))
    ServerRegistry().write(_record(pid=102, project_dir=str(other)))
    _ours(monkeypatch, ours=True)
    _alive(monkeypatch, alive=False)
    calls = _kill_calls(monkeypatch)

    code = await tester.execute(["server:stop", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.SUCCESS
    assert calls == [(101, signal.SIGTERM)]
    assert ServerRegistry().read_all() == (_record(pid=102, project_dir=str(other)),)


async def test_a_record_reached_through_a_symlink_matches(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = write_project(tmp_path / "shop", {}, {})
    link = tmp_path / "link"
    link.symlink_to(project, target_is_directory=True)
    ServerRegistry().write(_record(project_dir=str(link)))
    _ours(monkeypatch, ours=True)
    _alive(monkeypatch, alive=False)
    calls = _kill_calls(monkeypatch)

    code = await tester.execute(["server:stop", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.SUCCESS
    assert calls == [(FAKE_PID, signal.SIGTERM)]


async def test_a_record_of_a_deleted_directory_is_left_for_all(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = write_project(tmp_path, {}, {})
    gone = str(tmp_path / "gone")
    ServerRegistry().write(_record(project_dir=gone))
    _ours(monkeypatch, ours=True)
    calls = _kill_calls(monkeypatch)

    code = await tester.execute(["server:stop", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.SUCCESS
    assert calls == []
    assert ServerRegistry().read_all() == (_record(project_dir=gone),)
    assert "No server is running." in tester.display


def _worker_record(
    pid: int = FAKE_PID, project_dir: str = "/home/ada/shop", name: str = "sleeper"
) -> ServerRecord:
    return ServerRecord(
        pid=pid,
        project_dir=project_dir,
        entrypoint=name,
        host=None,
        port=None,
        kind="worker",
        cmd=("sleep", "300"),
    )


def _our_workers(monkeypatch: pytest.MonkeyPatch, *, ours: bool) -> None:
    def answer(_self: ServerProcessChecker, _server_record: ServerRecord) -> bool:
        return ours

    monkeypatch.setattr(ServerProcessChecker, "is_our_worker", answer)


def _killpg_calls(monkeypatch: pytest.MonkeyPatch) -> list[tuple[int, int]]:
    calls: list[tuple[int, int]] = []

    def killpg(pid: int, sig: int) -> None:
        calls.append((pid, sig))

    monkeypatch.setattr(os, "killpg", killpg)
    return calls


async def test_an_orphaned_worker_is_stopped_by_the_group(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = write_project(tmp_path, {}, {})
    ServerRegistry().write(_worker_record(project_dir=str(project)))
    _our_workers(monkeypatch, ours=True)
    _alive(monkeypatch, alive=False)
    calls = _killpg_calls(monkeypatch)

    code = await tester.execute(["server:stop", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.SUCCESS
    assert calls == [(FAKE_PID, signal.SIGTERM)]
    assert ServerRegistry().read_all() == ()
    assert f"Stopping worker sleeper (pid {FAKE_PID})" in tester.display
    assert "Stopped 1 process." in tester.display


async def test_a_stale_worker_record_is_removed_without_a_signal(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = write_project(tmp_path, {}, {})
    ServerRegistry().write(_worker_record(project_dir=str(project)))
    _our_workers(monkeypatch, ours=False)
    calls = _killpg_calls(monkeypatch)

    code = await tester.execute(["server:stop", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.SUCCESS
    assert calls == []
    assert ServerRegistry().read_all() == ()
    assert "No server is running." in tester.display


async def test_a_worker_that_will_not_exit_times_out(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = write_project(tmp_path, {}, {})
    ServerRegistry().write(_worker_record(project_dir=str(project)))
    _our_workers(monkeypatch, ours=True)
    _alive(monkeypatch, alive=True)
    _ = _frozen_clock(monkeypatch)
    calls = _killpg_calls(monkeypatch)

    code = await tester.execute(["server:stop", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.FAILURE
    assert calls == [(FAKE_PID, signal.SIGTERM)]
    assert f"pid {FAKE_PID} is still running after 30 s" in tester.display
    assert ServerRegistry().read_all() == (_worker_record(project_dir=str(project)),)


async def test_a_server_and_a_worker_are_stopped_together(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = write_project(tmp_path, {}, {})
    ServerRegistry().write(_record(pid=101, project_dir=str(project)))
    ServerRegistry().write(_worker_record(pid=102, project_dir=str(project)))
    _ours(monkeypatch, ours=True)
    _our_workers(monkeypatch, ours=True)
    _alive(monkeypatch, alive=False)
    kills = _kill_calls(monkeypatch)
    killpgs = _killpg_calls(monkeypatch)

    code = await tester.execute(["server:stop", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.SUCCESS
    assert kills == [(101, signal.SIGTERM)]
    assert killpgs == [(102, signal.SIGTERM)]
    assert ServerRegistry().read_all() == ()
    assert "Stopped 2 processes." in tester.display


async def test_all_sweeps_every_projects_workers(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ServerRegistry().write(_worker_record(pid=101, project_dir=str(tmp_path / "a")))
    ServerRegistry().write(_worker_record(pid=102, project_dir=str(tmp_path / "b")))
    _our_workers(monkeypatch, ours=True)
    _alive(monkeypatch, alive=False)
    calls = _killpg_calls(monkeypatch)

    code = await tester.execute(["server:stop", "--all"], interactive=False)

    assert code == ExitCode.SUCCESS
    assert calls == [(101, signal.SIGTERM), (102, signal.SIGTERM)]
    assert ServerRegistry().read_all() == ()
    assert "Stopped 2 processes." in tester.display


async def test_a_worker_permission_error_is_reported_and_the_record_kept(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = write_project(tmp_path, {}, {})
    ServerRegistry().write(_worker_record(project_dir=str(project)))
    _our_workers(monkeypatch, ours=True)

    def killpg(_pid: int, _sig: int) -> None:
        raise PermissionError

    monkeypatch.setattr(os, "killpg", killpg)

    code = await tester.execute(["server:stop", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.FAILURE
    assert f"cannot stop pid {FAKE_PID}: permission denied" in tester.display
    assert ServerRegistry().read_all() == (_worker_record(project_dir=str(project)),)
