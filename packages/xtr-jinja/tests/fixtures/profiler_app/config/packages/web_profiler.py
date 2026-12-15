"""Adds no toolbar to the pages, so a profile holds the templates of the page alone."""

from __future__ import annotations

from xtr_dependency_injection import configure
from xtr_web_profiler.bundle import WebProfilerConfig


@configure
def web_profiler() -> WebProfilerConfig:
    return WebProfilerConfig(toolbar=False)
