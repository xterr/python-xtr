"""The xtr-dependency-injection bundle for xtr-asset.

List :class:`AssetBundle` and configure it with :class:`AssetConfig`, one
:class:`PackageConfig` per package: templates and code then resolve asset URLs
through the :class:`~xtr_asset.Packages` it registers.
"""

from __future__ import annotations

from .asset_bundle import AssetBundle
from .asset_config import AssetConfig
from .asset_package_descriptions import AssetPackageDescriptions
from .package_config import PackageConfig

__all__ = [
    "AssetBundle",
    "AssetConfig",
    "AssetPackageDescriptions",
    "PackageConfig",
]
