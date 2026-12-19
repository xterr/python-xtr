"""Two packages: a Vite build served by the application, and images from a CDN.

The Vite manifest is named through the project directory placeholder, the flat
one by a path relative to the project directory, so both ways of naming a file
are read the same.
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
                url_prefix="/build",
            ),
            "images": PackageConfig(
                manifest="tests/fixtures/manifests/flat.json",
                manifest_format="flat",
                base_urls=("https://cdn.example.com",),
            ),
            "static": PackageConfig(version="v7", url_prefix="/static"),
        },
        default_package="app",
    )
