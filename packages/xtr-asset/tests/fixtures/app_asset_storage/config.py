"""An ``uploads`` package addressed through the public URLs of the ``files`` storage."""

from __future__ import annotations

from xtr_dependency_injection import configure
from xtr_storage.bundle import MemoryAdapterConfig, StorageConfig, StorageDefinition

from xtr_asset.bundle import AssetConfig, PackageConfig


@configure
def storage() -> StorageConfig:
    return StorageConfig(
        storages={
            "files": StorageDefinition(
                adapter=MemoryAdapterConfig(), public_url="https://files.example.com/"
            )
        }
    )


@configure
def asset() -> AssetConfig:
    return AssetConfig(
        packages={
            "uploads": PackageConfig(
                version="v1", version_format="{version}/{path}", storage="files"
            )
        }
    )
