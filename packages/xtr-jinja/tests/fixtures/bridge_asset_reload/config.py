"""One Vite package read from the manifest ``ASSET_MANIFEST`` names, and the fixture's templates."""

from __future__ import annotations

from xtr_asset.bundle import AssetConfig, PackageConfig
from xtr_dependency_injection import configure, env

from xtr_jinja.bundle import JinjaConfig


@configure
def jinja() -> JinjaConfig:
    return JinjaConfig(
        default_path="%kernel.project_dir%/tests/fixtures/bridge_asset_reload/templates",
        # Nothing is written into the package while its tests run.
        cache=False,
    )


@configure
def asset() -> AssetConfig:
    return AssetConfig(
        packages={"app": PackageConfig(manifest=env("ASSET_MANIFEST"), url_prefix="/build")}
    )
