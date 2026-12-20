"""The templates, the asset package and the enforced policy of the served fixture."""

from __future__ import annotations

from xtr_asset.bundle import AssetConfig, PackageConfig
from xtr_csp.bundle import CspConfig
from xtr_dependency_injection import configure

from xtr_jinja.bundle import JinjaConfig


@configure
def jinja() -> JinjaConfig:
    return JinjaConfig(
        default_path="%kernel.project_dir%/tests/fixtures/bridge_asset_csp_app/templates",
        # Nothing is written into the package while its tests run.
        cache=False,
    )


@configure
def asset() -> AssetConfig:
    return AssetConfig(
        packages={
            "app": PackageConfig(
                manifest="tests/fixtures/bridge_asset_csp_app/manifest.json", url_prefix="/build"
            )
        }
    )


@configure
def csp() -> CspConfig:
    return CspConfig(enforce={"default-src": ("self",)})
