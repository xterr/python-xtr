"""A logger that writes nothing and keeps what it was told, for asserting on."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_logging_contracts import AbstractLogger, Level

if TYPE_CHECKING:
    from xtr_logging_contracts import Context, LevelLike

__all__ = ["RecordingLogger"]


@final
class RecordingLogger(AbstractLogger):
    """Keeps ``(level, message, context)`` for every call, in order."""

    def __init__(self) -> None:
        self.records: list[tuple[Level, str, dict[str, object]]] = []

    @override
    def log(self, level: LevelLike, message: str, /, context: Context | None = None) -> None:
        self.records.append((Level.parse(level), message, dict(context or {})))
