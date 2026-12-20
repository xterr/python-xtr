"""A Vite build with its dev server, taken to run without asking it, and a package without one."""

from __future__ import annotations

from xtr_dependency_injection import configure

from xtr_asset.bundle import AssetConfig, PackageConfig


@configure
def asset() -> AssetConfig:
    return AssetConfig(
        packages={
            "app": PackageConfig(
                manifest="%kernel.project_dir%/tests/fixtures/manifests/vite.json",
                url_prefix="/build",
                dev_server="http://127.0.0.1:5173",
                dev_server_probe_enabled=False,
            ),
            "static": PackageConfig(url_prefix="/static"),
        },
        default_package="app",
    )
