from __future__ import annotations

import os
import subprocess
import sys
from typing import TYPE_CHECKING

import psutil

from xtr_cli import ServerProcessChecker, ServerRecord

if TYPE_CHECKING:
    import pytest


def _record(entrypoint: str = "shop.app:app") -> ServerRecord:
    return ServerRecord(
        pid=4242, project_dir="/home/ada/shop", entrypoint=entrypoint, host=None, port=None
    )


def test_a_process_that_answers_signal_zero_is_alive(monkeypatch: pytest.MonkeyPatch) -> None:
    def kill(_pid: int, _signal: int) -> None:
        return None

    monkeypatch.setattr(os, "kill", kill)

    assert ServerProcessChecker().alive(4242) is True


def test_a_process_that_is_gone_is_not_alive(monkeypatch: pytest.MonkeyPatch) -> None:
    def kill(_pid: int, _signal: int) -> None:
        raise ProcessLookupError

    monkeypatch.setattr(os, "kill", kill)

    assert ServerProcessChecker().alive(4242) is False


def test_another_users_process_is_still_alive(monkeypatch: pytest.MonkeyPatch) -> None:
    def kill(_pid: int, _signal: int) -> None:
        raise PermissionError

    monkeypatch.setattr(os, "kill", kill)

    assert ServerProcessChecker().alive(4242) is True


def test_the_command_line_of_a_live_process_is_read() -> None:
    line = ServerProcessChecker().command_line(os.getpid())

    assert line is not None
    assert "python" in line.lower()


def test_a_process_that_is_gone_has_no_command_line() -> None:
    process = subprocess.Popen([sys.executable, "-c", "pass"])
    _ = process.wait()

    assert ServerProcessChecker().command_line(process.pid) is None


def test_a_process_we_may_not_inspect_has_no_command_line(monkeypatch: pytest.MonkeyPatch) -> None:
    def denied(_pid: int) -> None:
        raise psutil.AccessDenied

    monkeypatch.setattr(psutil, "Process", denied)

    assert ServerProcessChecker().command_line(4242) is None


def test_a_process_with_an_empty_argv_has_no_command_line(monkeypatch: pytest.MonkeyPatch) -> None:
    class EmptyArgv:
        def __init__(self, _pid: int) -> None:
            pass

        def cmdline(self) -> list[str]:
            return []

    monkeypatch.setattr(psutil, "Process", EmptyArgv)

    assert ServerProcessChecker().command_line(4242) is None


def test_the_argv_is_joined_into_one_line(monkeypatch: pytest.MonkeyPatch) -> None:
    class Argv:
        def __init__(self, _pid: int) -> None:
            pass

        def cmdline(self) -> list[str]:
            return ["uv", "run", "shop.app:app", "--port", "8000"]

    monkeypatch.setattr(psutil, "Process", Argv)

    assert ServerProcessChecker().command_line(4242) == "uv run shop.app:app --port 8000"


def test_a_dead_pid_is_not_our_server(monkeypatch: pytest.MonkeyPatch) -> None:
    def not_alive(_self: ServerProcessChecker, _pid: int) -> bool:
        return False

    monkeypatch.setattr(ServerProcessChecker, "alive", not_alive)

    assert ServerProcessChecker().is_our_server(_record()) is False


def test_a_live_pid_with_no_command_line_is_not_our_server(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def alive(_self: ServerProcessChecker, _pid: int) -> bool:
        return True

    def no_line(_self: ServerProcessChecker, _pid: int) -> str | None:
        return None

    monkeypatch.setattr(ServerProcessChecker, "alive", alive)
    monkeypatch.setattr(ServerProcessChecker, "command_line", no_line)

    assert ServerProcessChecker().is_our_server(_record()) is False


def test_the_launcher_running_the_entry_point_is_our_server(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def alive(_self: ServerProcessChecker, _pid: int) -> bool:
        return True

    def line(_self: ServerProcessChecker, _pid: int) -> str | None:
        return "uv run uvicorn shop.app:app --host 127.0.0.1 --port 8000"

    monkeypatch.setattr(ServerProcessChecker, "alive", alive)
    monkeypatch.setattr(ServerProcessChecker, "command_line", line)

    assert ServerProcessChecker().is_our_server(_record()) is True


def test_the_launcher_running_a_script_entry_point_is_our_server(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def alive(_self: ServerProcessChecker, _pid: int) -> bool:
        return True

    def line(_self: ServerProcessChecker, _pid: int) -> str | None:
        return "uv run shop-web"

    monkeypatch.setattr(ServerProcessChecker, "alive", alive)
    monkeypatch.setattr(ServerProcessChecker, "command_line", line)

    assert ServerProcessChecker().is_our_server(_record(entrypoint="shop-web")) is True


def test_a_reused_pid_running_something_else_is_not_our_server(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def alive(_self: ServerProcessChecker, _pid: int) -> bool:
        return True

    def line(_self: ServerProcessChecker, _pid: int) -> str | None:
        return "/Applications/Editor.app/Contents/MacOS/editor"

    monkeypatch.setattr(ServerProcessChecker, "alive", alive)
    monkeypatch.setattr(ServerProcessChecker, "command_line", line)

    assert ServerProcessChecker().is_our_server(_record()) is False


def _worker_record() -> ServerRecord:
    return ServerRecord(
        pid=4242,
        project_dir="/home/ada/shop",
        entrypoint="build",
        host=None,
        port=None,
        kind="worker",
        cmd=("npm", "run", "watch"),
    )


def test_the_command_running_is_our_worker(monkeypatch: pytest.MonkeyPatch) -> None:
    def alive(_self: ServerProcessChecker, _pid: int) -> bool:
        return True

    def line(_self: ServerProcessChecker, _pid: int) -> str | None:
        return "npm run watch"

    monkeypatch.setattr(ServerProcessChecker, "alive", alive)
    monkeypatch.setattr(ServerProcessChecker, "command_line", line)

    assert ServerProcessChecker().is_our_worker(_worker_record()) is True


def test_a_reused_pid_running_something_else_is_not_our_worker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def alive(_self: ServerProcessChecker, _pid: int) -> bool:
        return True

    def line(_self: ServerProcessChecker, _pid: int) -> str | None:
        return "sleep 300"

    monkeypatch.setattr(ServerProcessChecker, "alive", alive)
    monkeypatch.setattr(ServerProcessChecker, "command_line", line)

    assert ServerProcessChecker().is_our_worker(_worker_record()) is False


def test_a_dead_pid_is_not_our_worker(monkeypatch: pytest.MonkeyPatch) -> None:
    def not_alive(_self: ServerProcessChecker, _pid: int) -> bool:
        return False

    monkeypatch.setattr(ServerProcessChecker, "alive", not_alive)

    assert ServerProcessChecker().is_our_worker(_worker_record()) is False
