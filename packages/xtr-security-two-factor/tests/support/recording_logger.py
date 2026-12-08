"""A logger that keeps every record, with its level and its context."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, final, override

from xtr_logging_contracts import AbstractLogger

if TYPE_CHECKING:
    from xtr_logging_contracts import Context, LevelLike

__all__ = ["LoggedRecord", "RecordingLogger"]


@final
@dataclass(frozen=True, slots=True)
class LoggedRecord:
    """One record, as the logger was handed it."""

    level: object
    message: str
    context: dict[str, object] = field(default_factory=dict)


@final
class RecordingLogger(AbstractLogger):
    """Keeps each record it is handed, in order."""

    def __init__(self) -> None:
        self.records: list[LoggedRecord] = []

    @override
    def log(self, level: LevelLike, message: str, /, context: Context | None = None) -> None:
        self.records.append(LoggedRecord(level, message, dict(context or {})))
