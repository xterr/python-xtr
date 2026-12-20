"""Two packages, neither of them the default: a path naming none is left alone."""

from __future__ import annotations

from xtr_dependency_injection import configure

from xtr_asset.bundle import AssetConfig, PackageConfig


@configure
def asset() -> AssetConfig:
    return AssetConfig(
        packages={
            "app": PackageConfig(version="v1", url_prefix="/build"),
            "cdn": PackageConfig(base_urls=("https://cdn.example.com",)),
        }
    )
