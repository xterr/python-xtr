"""A logger that keeps every record, with its level and its context."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_logging_contracts import AbstractLogger

if TYPE_CHECKING:
    from xtr_logging_contracts import Context, LevelLike

__all__ = ["RecordingLogger"]


@final
class RecordingLogger(AbstractLogger):
    """Keeps each record it is handed, in order, as ``(level, message, context)``."""

    def __init__(self) -> None:
        self.records: list[tuple[LevelLike, str, dict[str, object]]] = []

    @override
    def log(self, level: LevelLike, message: str, /, context: Context | None = None) -> None:
        self.records.append((level, message, dict(context or {})))
