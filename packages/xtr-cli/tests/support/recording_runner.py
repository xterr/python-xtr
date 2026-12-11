from __future__ import annotations

from typing import TYPE_CHECKING, Final, final

from xtr_cli import Scaffolder, command_support
from xtr_cli.subprocess_runner import NOT_FOUND

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence
    from pathlib import Path

    import pytest

__all__ = ["FAKE_PID", "RecordingRunner", "record_processes", "record_runs"]

FAKE_PID: Final = 424242
"""The pid the recorder reports for every command it pretends to start."""


@final
class RecordingRunner:
    """Answers each command with a prepared code, and remembers what it was asked to run."""

    def __init__(self, codes: Sequence[int] = ()) -> None:
        self.calls: list[tuple[tuple[str, ...], Path]] = []
        self.environments: list[dict[str, str]] = []
        self.started: list[int] = []
        self._codes = tuple(codes)

    def run(
        self,
        argv: Sequence[str],
        cwd: Path,
        env: Mapping[str, str] | None = None,
        *,
        on_start: Callable[[int], None] | None = None,
    ) -> int:
        """Record one call; answer with the code prepared for it, or success."""
        self.calls.append((tuple(argv), cwd))
        self.environments.append(dict(env or {}))
        index = len(self.calls) - 1
        code = self._codes[index] if index < len(self._codes) else 0
        if code != NOT_FOUND and on_start is not None:
            self.started.append(FAKE_PID)
            on_start(FAKE_PID)
        return code


def record_processes(monkeypatch: pytest.MonkeyPatch, *codes: int) -> RecordingRunner:
    """Make every command scaffold through a recorder pinned to version 3.0.0."""
    runner = RecordingRunner(codes)

    def build() -> Scaffolder:
        return Scaffolder(runner, "3.0.0")

    monkeypatch.setattr(command_support, "build_scaffolder", build)
    return runner


def record_runs(monkeypatch: pytest.MonkeyPatch, *codes: int) -> RecordingRunner:
    """Make every command start its processes through a recorder."""
    runner = RecordingRunner(codes)

    def build() -> RecordingRunner:
        return runner

    monkeypatch.setattr(command_support, "build_runner", build)
    return runner
