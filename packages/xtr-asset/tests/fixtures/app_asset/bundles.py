"""The application's root bundles: only AssetBundle, activated in every env."""

from __future__ import annotations

from xtr_asset.bundle import AssetBundle

BUNDLES = {AssetBundle: {"all": True}}
