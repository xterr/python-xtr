"""A logger that writes nothing and keeps what it was told."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_logging_contracts import AbstractLogger, Level

if TYPE_CHECKING:
    from xtr_logging_contracts import Context, LevelLike

__all__ = ["RecordingLogger"]


@final
class RecordingLogger(AbstractLogger):
    """Keeps every record, so a test reads what was logged and at which level."""

    def __init__(self) -> None:
        self.records: list[tuple[Level, Context | None]] = []

    @override
    def log(self, level: LevelLike, message: str, /, context: Context | None = None) -> None:
        self.records.append((Level.parse(level), context))
