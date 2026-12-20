"""The profiler's asset panel: the entry tags a profiled request wrote, and the paths it resolved.

:class:`TraceableEntryTagRenderer` wraps the entry tag renderer and notes each entry — the
tags written, and the dev server they load from — and :class:`TraceablePackages` wraps the
registry and notes each URL and version it resolves, into the traces
:class:`AssetDataCollector` owns and reads back. Needs xtr-http-kernel, whose profiler the
collector plugs into; the bundle registers them only while that profiler is on.
"""

from __future__ import annotations

from .asset_data_collector import AssetDataCollector
from .asset_lookup import AssetLookup
from .rendered_entry import RenderedEntry
from .traceable_entry_tag_renderer import TraceableEntryTagRenderer
from .traceable_packages import TraceablePackages

__all__ = [
    "AssetDataCollector",
    "AssetLookup",
    "RenderedEntry",
    "TraceableEntryTagRenderer",
    "TraceablePackages",
]
