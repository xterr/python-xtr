"""The application's root bundles: AssetBundle beside the storage bundle it reads from."""

from __future__ import annotations

from xtr_storage.bundle import StorageBundle

from xtr_asset.bundle import AssetBundle

BUNDLES = {StorageBundle: {"all": True}, AssetBundle: {"all": True}}
