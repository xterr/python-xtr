"""One flat package whose manifest the ``ASSET_MANIFEST`` environment variable names."""

from __future__ import annotations

from xtr_dependency_injection import configure, env

from xtr_asset.bundle import AssetConfig, PackageConfig


@configure
def asset() -> AssetConfig:
    return AssetConfig(
        packages={"app": PackageConfig(manifest=env("ASSET_MANIFEST"), manifest_format="flat")}
    )
