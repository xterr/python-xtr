from __future__ import annotations

from pathlib import Path

from tests.support import FAKE_PID, RecordingRunner
from xtr_cli import ProcessRunnerInterface
from xtr_cli.subprocess_runner import NOT_FOUND


def test_the_recording_fake_honours_the_contract() -> None:
    runner = RecordingRunner((5,))

    assert isinstance(runner, ProcessRunnerInterface)
    assert runner.run(("uv", "add"), Path("shop")) == 5
    assert runner.run(("git", "init"), Path("shop")) == 0
    assert runner.calls == [(("uv", "add"), Path("shop")), (("git", "init"), Path("shop"))]


def test_the_recording_fake_reports_the_started_pid() -> None:
    runner = RecordingRunner()
    seen: list[int] = []

    assert runner.run(("uv", "run", "shop-web"), Path("shop"), on_start=seen.append) == 0
    assert seen == [FAKE_PID]
    assert runner.started == [FAKE_PID]


def test_the_recording_fake_reports_no_pid_for_a_missing_command() -> None:
    runner = RecordingRunner((NOT_FOUND,))
    seen: list[int] = []

    assert runner.run(("uv",), Path("shop"), on_start=seen.append) == NOT_FOUND
    assert seen == []
    assert runner.started == []
