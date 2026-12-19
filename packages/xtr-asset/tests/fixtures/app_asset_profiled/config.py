"""The Vite build at ``/build``, its templates, and the profiles kept where a test reads them.

The folder is read off the process's environment as the configuration is built: the
profiler's storage is made while the bundle loads, before a setting given as ``env(...)``
would be read.
"""

from __future__ import annotations

import os

from xtr_dependency_injection import configure
from xtr_http_kernel.bundle import HttpKernelConfig, ProfilerConfig
from xtr_jinja.bundle import JinjaConfig

from xtr_asset.bundle import AssetConfig, PackageConfig


@configure
def asset() -> AssetConfig:
    return AssetConfig(
        packages={
            "app": PackageConfig(
                manifest="%kernel.project_dir%/tests/fixtures/manifests/vite.json",
                url_prefix="/build",
            )
        }
    )


@configure
def http_kernel() -> HttpKernelConfig:
    return HttpKernelConfig(
        profiler=ProfilerConfig(enabled=True, storage_path=os.environ["PROFILER_FOLDER"])
    )


@configure
def jinja() -> JinjaConfig:
    return JinjaConfig(
        default_path="%kernel.project_dir%/tests/fixtures/app_asset_profiled/templates",
        # Nothing is written into the package while its tests run.
        cache=False,
    )
