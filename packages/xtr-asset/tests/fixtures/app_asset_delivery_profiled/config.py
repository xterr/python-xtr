"""Profiles every request, keeping each profile in the folder ``PROFILER_FOLDER`` names.

Read off the process's environment as the configuration is built: the profiler's
storage is made while the bundle loads, before a setting given as ``env(...)``
would be read.
"""

from __future__ import annotations

import os

from xtr_dependency_injection import configure
from xtr_http_kernel.bundle import HttpKernelConfig, ProfilerConfig


@configure
def http_kernel() -> HttpKernelConfig:
    return HttpKernelConfig(
        profiler=ProfilerConfig(enabled=True, storage_path=os.environ["PROFILER_FOLDER"])
    )
