"""What the profiler's pages are drawn with: its template extension and the filters it adds."""

from __future__ import annotations

from .dump import dump
from .web_profiler_extension import WebProfilerExtension, format_bytes, format_ms, format_time

__all__ = [
    "WebProfilerExtension",
    "dump",
    "format_bytes",
    "format_ms",
    "format_time",
]
