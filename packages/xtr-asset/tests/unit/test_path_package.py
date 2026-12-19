from __future__ import annotations

import pytest

from tests.support.manifests import VITE_MANIFEST
from xtr_asset import (
    EmptyVersionStrategy,
    ManifestVersionStrategy,
    NullContext,
    PathPackage,
    StaticVersionStrategy,
    ViteManifest,
)

pytestmark = pytest.mark.anyio

AT_THE_ROOT = NullContext("", secure=False)


def _manifest_package(base_path: str) -> PathPackage:
    strategy = ManifestVersionStrategy(ViteManifest(VITE_MANIFEST, reload=False))
    return PathPackage(base_path, strategy, AT_THE_ROOT)


async def test_a_path_is_versioned_under_the_base_path() -> None:
    url = await _manifest_package("/build").url("src/main.ts")

    assert url == "/build/assets/main-A1.js"


@pytest.mark.parametrize(
    ("base_path", "expected"),
    [
        ("/build", "/build/app.css"),
        ("build", "/build/app.css"),
        ("build/", "/build/app.css"),
        ("/build/", "/build/app.css"),
        ("/static/build", "/static/build/app.css"),
        ("", "/app.css"),
        ("/", "/app.css"),
    ],
)
async def test_the_base_path_is_read_as_a_directory_from_the_root(
    base_path: str, expected: str
) -> None:
    package = PathPackage(base_path, EmptyVersionStrategy(), AT_THE_ROOT)

    url = await package.url("app.css")

    assert url == expected


async def test_the_base_path_of_the_context_comes_first() -> None:
    package = PathPackage("/build", EmptyVersionStrategy(), NullContext("/shop", secure=False))

    url = await package.url("app.css")

    assert url == "/shop/build/app.css"


async def test_a_context_base_path_ending_in_a_slash_is_not_doubled() -> None:
    package = PathPackage("/build", EmptyVersionStrategy(), NullContext("/shop/", secure=False))

    url = await package.url("app.css")

    assert url == "/shop/build/app.css"


async def test_a_root_relative_path_is_versioned_but_not_prefixed() -> None:
    package = PathPackage("/build", StaticVersionStrategy("v1"), NullContext("/shop", secure=False))

    url = await package.url("/favicon.ico")

    assert url == "/favicon.ico?v1"


async def test_a_root_relative_version_is_not_prefixed_again() -> None:
    strategy = StaticVersionStrategy("v1", version_format="/{version}/{path}")
    package = PathPackage("/build", strategy, NullContext("/shop", secure=False))

    url = await package.url("app.css")

    assert url == "/v1/app.css"


async def test_an_absolute_version_is_not_prefixed() -> None:
    strategy = StaticVersionStrategy(
        "v1", version_format="https://cdn.example.com/{version}/{path}"
    )
    package = PathPackage("/build", strategy, NullContext("/shop", secure=False))

    url = await package.url("app.css")

    assert url == "https://cdn.example.com/v1/app.css"


@pytest.mark.parametrize(
    "path",
    ["https://cdn.example.com/app.css", "//cdn.example.com/app.css", "data:,x", "mailto:a@b.c"],
)
async def test_an_absolute_url_passes_through_unversioned(path: str) -> None:
    package = PathPackage("/build", StaticVersionStrategy("v1"), AT_THE_ROOT)

    url = await package.url(path)

    assert url == path


async def test_the_version_is_the_one_the_strategy_gives() -> None:
    version = await _manifest_package("/build").version("src/main.ts")

    assert version == "assets/main-A1.js"


async def test_the_base_url_is_prefixed_but_never_versioned() -> None:
    package = PathPackage(
        "/build",
        ManifestVersionStrategy(ViteManifest(VITE_MANIFEST, reload=False)),
        NullContext("/shop", secure=False),
    )

    base_url = await package.base_url("assets/main-A1.js")

    assert base_url == "/shop/build/assets/main-A1.js"


@pytest.mark.parametrize("path", ["/favicon.ico", "https://cdn.example.com/app.css", "data:,x"])
async def test_the_base_url_of_a_root_relative_or_absolute_path_is_the_path(path: str) -> None:
    base_url = await _manifest_package("/build").base_url(path)

    assert base_url == path
