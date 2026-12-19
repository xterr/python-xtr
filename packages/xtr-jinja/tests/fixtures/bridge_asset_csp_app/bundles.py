"""The bundles the served fixture activates: templates, assets and the content security policy."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_asset.bundle import AssetBundle
from xtr_csp.bundle import CspBundle

from xtr_jinja.bundle import JinjaBundle

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_dependency_injection.bundle.bundle import AnyBundle

BUNDLES: Mapping[type[AnyBundle], Mapping[str, bool]] = {
    JinjaBundle: {"all": True},
    AssetBundle: {"all": True},
    CspBundle: {"all": True},
}
