from __future__ import annotations

import pytest

from tests.support.manifests import VITE_MANIFEST
from xtr_asset import ManifestVersionStrategy, Package, StaticVersionStrategy, ViteManifest

pytestmark = pytest.mark.anyio


async def test_a_path_is_versioned_and_nothing_more() -> None:
    url = await Package(StaticVersionStrategy("v1")).url("css/app.css")

    assert url == "css/app.css?v1"


@pytest.mark.parametrize(
    "path",
    [
        "https://cdn.example.com/app.css",
        "HTTPS://CDN.EXAMPLE.COM/app.css",
        "//cdn.example.com/app.css",
        "data:image/png;base64,AAAA",
        "mailto:someone@example.com",
    ],
)
async def test_an_absolute_url_passes_through_unversioned(path: str) -> None:
    url = await Package(StaticVersionStrategy("v1")).url(path)

    assert url == path


async def test_the_version_is_the_one_the_strategy_gives() -> None:
    version = await Package(StaticVersionStrategy("v1")).version("css/app.css")

    assert version == "v1"


async def test_the_base_url_is_the_path_never_versioned() -> None:
    package = Package(ManifestVersionStrategy(ViteManifest(VITE_MANIFEST, reload=False)))

    base_url = await package.base_url("assets/main-A1.js")

    assert base_url == "assets/main-A1.js"
