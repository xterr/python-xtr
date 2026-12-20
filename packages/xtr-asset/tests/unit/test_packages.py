from __future__ import annotations

import re

import pytest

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

pytestmark = pytest.mark.anyio

AT_THE_ROOT = NullContext("", secure=False)
BUILD = PathPackage(
    "/build", ManifestVersionStrategy(ViteManifest(VITE_MANIFEST, reload=False)), AT_THE_ROOT
)
CDN = UrlPackage(["https://cdn.example.com"], StaticVersionStrategy("v1"), AT_THE_ROOT)


def _packages() -> Packages:
    return Packages(BUILD, {"cdn": CDN})


def test_without_a_name_the_default_package_is_handed_out() -> None:
    assert _packages().package(None) is BUILD


def test_a_name_hands_out_the_package_registered_under_it() -> None:
    assert _packages().package("cdn") is CDN


def test_the_default_package_is_known_by_the_name_it_is_registered_under() -> None:
    assert Packages(CDN, {"build": BUILD, "cdn": CDN}).default_package_name == "cdn"


def test_a_default_package_registered_under_no_name_has_none() -> None:
    assert _packages().default_package_name is None


def test_an_unknown_name_is_refused_naming_the_known_ones() -> None:
    packages = Packages(BUILD, {"cdn": CDN, "images": CDN})

    with pytest.raises(PackageNotFoundError, match=re.escape('Known packages: "cdn", "images".')):
        _ = packages.package("nope")


async def test_a_url_comes_from_the_default_package_unless_one_is_named() -> None:
    packages = _packages()

    urls = (await packages.url("src/main.ts"), await packages.url("app.css", "cdn"))

    assert urls == ("/build/assets/main-A1.js", "https://cdn.example.com/app.css?v1")


async def test_a_version_comes_from_the_default_package_unless_one_is_named() -> None:
    packages = _packages()

    versions = (await packages.version("src/main.ts"), await packages.version("app.css", "cdn"))

    assert versions == ("assets/main-A1.js", "v1")


async def test_a_base_url_comes_from_the_default_package_unless_one_is_named() -> None:
    packages = _packages()

    base_urls = (
        await packages.base_url("assets/main-A1.js"),
        await packages.base_url("app.css", "cdn"),
    )

    assert base_urls == ("/build/assets/main-A1.js", "https://cdn.example.com/app.css")


async def test_an_unknown_name_is_refused_when_resolving_a_url() -> None:
    with pytest.raises(PackageNotFoundError, match='"nope"'):
        _ = await _packages().url("app.css", "nope")
