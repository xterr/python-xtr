"""An ``uploads`` package kept in a storage no listed bundle provides."""

from __future__ import annotations

from xtr_dependency_injection import configure

from xtr_asset.bundle import AssetConfig, PackageConfig


@configure
def asset() -> AssetConfig:
    return AssetConfig(packages={"uploads": PackageConfig(storage="files")})
