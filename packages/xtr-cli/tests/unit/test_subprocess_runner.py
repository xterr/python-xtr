from __future__ import annotations

import subprocess
import sys
from typing import TYPE_CHECKING, final

import pytest

from xtr_cli import ProcessRunnerInterface, SubprocessRunner
from xtr_cli.subprocess_runner import NOT_FOUND

if TYPE_CHECKING:
    from pathlib import Path


def test_it_is_a_process_runner() -> None:
    assert isinstance(SubprocessRunner(), ProcessRunnerInterface)


def test_it_returns_the_exit_code_of_the_command_run_where_asked(tmp_path: Path) -> None:
    script = "import pathlib, sys; pathlib.Path('ran').touch(); sys.exit(3)"

    assert SubprocessRunner().run((sys.executable, "-c", script), tmp_path) == 3
    assert (tmp_path / "ran").is_file()


def test_a_command_not_on_the_path_ends_as_a_shell_reports_it(tmp_path: Path) -> None:
    assert SubprocessRunner().run(("xtr-cli-no-such-program",), tmp_path) == NOT_FOUND


def test_the_active_virtual_environment_is_not_passed_on(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("VIRTUAL_ENV", "/somewhere/.venv")
    script = "import os, sys; sys.exit(0 if 'VIRTUAL_ENV' not in os.environ else 1)"

    assert SubprocessRunner().run((sys.executable, "-c", script), tmp_path) == 0


def test_extra_variables_are_set_for_the_command(tmp_path: Path) -> None:
    script = "import os, sys; sys.exit(0 if os.environ['WEB_PORT'] == '9000' else 1)"

    assert (
        SubprocessRunner().run((sys.executable, "-c", script), tmp_path, {"WEB_PORT": "9000"}) == 0
    )


@final
class _InterruptedOnce:
    """A process whose first wait is interrupted by Ctrl-C, as a running server's is."""

    def __init__(self, *args: object, **kwargs: object) -> None:
        self.waits = 0

    def wait(self) -> int:
        self.waits += 1
        if self.waits == 1:
            raise KeyboardInterrupt
        return 0


def test_ctrl_c_waits_for_the_command_to_finish_shutting_down(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(subprocess, "Popen", _InterruptedOnce)

    assert SubprocessRunner().run(("uv", "run", "shop-web"), tmp_path) == 0


def test_on_start_receives_the_pid_of_the_started_command(tmp_path: Path) -> None:
    script = "import os, pathlib; pathlib.Path('pid').write_text(str(os.getpid()))"
    seen: list[int] = []

    code = SubprocessRunner().run((sys.executable, "-c", script), tmp_path, on_start=seen.append)

    assert code == 0
    assert seen == [int((tmp_path / "pid").read_text(encoding="utf-8"))]


def test_on_start_is_not_called_for_a_command_not_on_the_path(tmp_path: Path) -> None:
    seen: list[int] = []

    code = SubprocessRunner().run(("xtr-cli-no-such-program",), tmp_path, on_start=seen.append)

    assert code == NOT_FOUND
    assert seen == []


def test_a_failing_on_start_propagates(tmp_path: Path) -> None:
    def refuse(_pid: int) -> None:
        raise OSError("read-only state directory")

    with pytest.raises(OSError, match="read-only state directory"):
        _ = SubprocessRunner().run((sys.executable, "-c", "pass"), tmp_path, on_start=refuse)


def test_an_interrupt_during_on_start_still_waits_for_the_command(tmp_path: Path) -> None:
    def interrupt(_pid: int) -> None:
        raise KeyboardInterrupt

    assert SubprocessRunner().run((sys.executable, "-c", "pass"), tmp_path, on_start=interrupt) == 0
