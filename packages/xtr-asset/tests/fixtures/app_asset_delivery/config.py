"""Three packages: a Vite build handed out for good, files it lists, and one left to others.

The build's root is named relative to the project directory, the listed files'
through its placeholder, so both ways of naming a directory are read the same.
"""

from __future__ import annotations

from xtr_dependency_injection import configure

from xtr_asset.bundle import AssetConfig, PackageConfig


@configure
def asset() -> AssetConfig:
    return AssetConfig(
        packages={
            "app": PackageConfig(
                manifest="%kernel.project_dir%/tests/fixtures/manifests/vite.json",
                root="tests/fixtures/dist",
                url_prefix="/build",
                cache="immutable",
            ),
            "public": PackageConfig(
                root="%kernel.project_dir%/tests/fixtures/dist",
                url_prefix="/public",
                allow=("assets/*.css",),
                cache="no_store",
            ),
            "static": PackageConfig(version="v7", url_prefix="/static"),
        },
        default_package="app",
    )
