from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from xtr_http_kernel.data_collector import RequestTrace

from tests.support.manifests import VITE_MANIFEST
from xtr_asset import (
    ManifestVersionStrategy,
    NullContext,
    PackageNotFoundError,
    Packages,
    PathPackage,
    StaticVersionStrategy,
    UrlPackage,
    ViteManifest,
)
from xtr_asset.data_collector import AssetLookup, TraceablePackages

if TYPE_CHECKING:
    from xtr_asset import PackageInterface

pytestmark = pytest.mark.anyio

AT_THE_ROOT = NullContext("", secure=False)
BUILD = PathPackage(
    "/build", ManifestVersionStrategy(ViteManifest(VITE_MANIFEST, reload=False)), AT_THE_ROOT
)
CDN = UrlPackage(["https://cdn.example.com"], StaticVersionStrategy("v1"), AT_THE_ROOT)


def _traced(
    default: PackageInterface = BUILD,
) -> tuple[TraceablePackages, RequestTrace[AssetLookup]]:
    """A registry of the ``app`` build — the default unless ``default`` says — and a CDN."""
    trace: RequestTrace[AssetLookup] = RequestTrace("test_asset_lookups")
    trace.begin()
    return TraceablePackages(Packages(default, {"app": BUILD, "cdn": CDN}), trace), trace


def test_it_stands_in_for_the_registry_it_decorates() -> None:
    packages, _ = _traced()

    assert isinstance(packages, Packages)


def test_the_default_package_is_known_by_the_name_the_decorated_registry_gives() -> None:
    packages, _ = _traced(CDN)

    assert packages.default_package_name == "cdn"


def test_a_package_is_the_one_the_decorated_registry_hands_out() -> None:
    packages, _ = _traced()

    assert (packages.package(), packages.package("cdn")) == (BUILD, CDN)


async def test_a_url_is_resolved_by_the_decorated_registry_and_noted() -> None:
    packages, trace = _traced()

    url = await packages.url("app.css", "cdn")

    assert url == "https://cdn.example.com/app.css?v1"
    assert trace.entries() == (AssetLookup("url", "app.css", "cdn", url),)


async def test_a_version_is_noted() -> None:
    packages, trace = _traced()

    _ = await packages.version("app.css", "cdn")

    assert trace.entries() == (AssetLookup("version", "app.css", "cdn", "v1"),)


async def test_a_url_never_versioned_is_noted() -> None:
    packages, trace = _traced()

    _ = await packages.base_url("app.css", "cdn")

    assert trace.entries() == (
        AssetLookup("base_url", "app.css", "cdn", "https://cdn.example.com/app.css"),
    )


async def test_a_path_naming_no_package_is_noted_under_the_default_packages_name() -> None:
    packages, trace = _traced()

    _ = await packages.url("src/main.ts")

    assert trace.entries() == (
        AssetLookup("url", "src/main.ts", "app", "/build/assets/main-A1.js"),
    )


async def test_a_lookup_that_fails_is_not_noted_and_raises_unchanged() -> None:
    packages, trace = _traced()

    with pytest.raises(PackageNotFoundError, match='"nope"'):
        _ = await packages.url("app.css", "nope")

    assert trace.entries() == ()


async def test_outside_a_profiled_request_nothing_is_noted() -> None:
    trace: RequestTrace[AssetLookup] = RequestTrace("test_asset_lookups")
    packages = TraceablePackages(Packages(BUILD, {"app": BUILD}), trace)

    _ = await packages.url("src/main.ts")

    assert trace.entries() == ()
