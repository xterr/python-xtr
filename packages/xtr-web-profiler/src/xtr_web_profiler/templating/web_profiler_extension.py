"""The filters and the function every profiler page and panel draws its values with."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Final, final, override

from xtr_jinja import AbstractExtension

from .dump import dump

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

__all__ = ["WebProfilerExtension", "format_bytes", "format_ms", "format_time"]

_UNITS: Final = ("B", "KiB", "MiB", "GiB", "TiB")
_STEP: Final = 1024.0


@final
class WebProfilerExtension(AbstractExtension):
    """Adds to the application's template environment what the profiler's templates use.

    Filters:

    - ``profiler_dump`` — a value a collector kept, as browsable HTML;
    - ``format_bytes`` — ``1536`` as ``1.5 KiB``;
    - ``format_ms`` — ``12.345`` as ``12.3 ms``;
    - ``format_time`` — seconds since the epoch, as an ISO date in UTC;
    - ``file_link`` — a file and line as an editor link, or ``None`` when no
      ``file_link_format`` is set: ``{{ frame.file | file_link(frame.line) }}``.

    The function ``dump(value)`` draws a kept value as ``profiler_dump`` does.
    """

    __slots__ = ("_file_link_format",)

    def __init__(self, file_link_format: str | None) -> None:
        """Link files with ``file_link_format``, ``{file}`` and ``{line}`` standing for them.

        ``None`` links no file to an editor.
        """
        self._file_link_format = file_link_format

    @override
    def get_filters(self) -> Mapping[str, Callable[..., object]]:
        """Return the filters drawing kept values, sizes, durations, times and file links."""
        return {
            "profiler_dump": dump,
            "format_bytes": format_bytes,
            "format_ms": format_ms,
            "format_time": format_time,
            "file_link": self.file_link,
        }

    @override
    def get_functions(self) -> Mapping[str, Callable[..., object]]:
        """Return ``dump``, which draws a kept value."""
        return {"dump": dump}

    def file_link(self, file: str, line: int = 1) -> str | None:
        """Return the editor link to ``line`` of ``file``, or ``None`` with no link format."""
        if self._file_link_format is None:
            return None
        return self._file_link_format.replace("{file}", file).replace("{line}", str(line))


def format_bytes(value: float | None) -> str:
    """Return a size in bytes in the largest binary unit it fills, or ``n/a``."""
    if value is None:
        return "n/a"
    size = float(value)
    for unit in _UNITS:
        if size < _STEP or unit == _UNITS[-1]:
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= _STEP
    return f"{size:.1f} {_UNITS[-1]}"  # pragma: no cover — the loop always returns


def format_ms(value: float | None) -> str:
    """Return a duration in milliseconds to one decimal, or ``n/a``."""
    return "n/a" if value is None else f"{value:.1f} ms"


def format_time(value: float | None) -> str:
    """Return seconds since the epoch as ``YYYY-MM-DD HH:MM:SS`` in UTC, or ``n/a``."""
    if value is None:
        return "n/a"
    return datetime.fromtimestamp(value, UTC).strftime("%Y-%m-%d %H:%M:%S")
