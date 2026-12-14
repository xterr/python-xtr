"""The collector of the ``jinja`` profiler panel: what each profiled request rendered.

The collector reads the recorder of :mod:`xtr_jinja.profiler`, which keeps each request's
renderings apart with xtr-http-kernel, so only the bundle imports this package, and only when
that kernel's profiler is on.
"""

from __future__ import annotations

from .jinja_data_collector import JinjaDataCollector

__all__ = ["JinjaDataCollector"]
