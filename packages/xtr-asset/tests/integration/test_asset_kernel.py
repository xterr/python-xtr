"""An application listing the bundle resolves asset URLs through each package it configured."""

from __future__ import annotations

import pytest
from xtr_dependency_injection import Kernel

from xtr_asset import Packages

pytestmark = pytest.mark.anyio

APP = "tests.fixtures.app_asset"


async def _urls(*requests: tuple[str, str | None]) -> list[str]:
    async with await Kernel(APP, env="test").boot() as booted:
        packages = await booted.container.get(Packages)
        return [await packages.url(path, package) for path, package in requests]


async def test_an_entry_of_the_default_package_is_its_built_file_under_the_package_path() -> None:
    assert await _urls(("src/main.ts", None), ("src/main.ts", "app")) == [
        "/build/assets/main-A1.js",
        "/build/assets/main-A1.js",
    ]


async def test_a_file_of_a_flat_manifest_is_its_built_file_on_the_package_host() -> None:
    assert await _urls(("images/logo.png", "images")) == [
        "https://cdn.example.com/images/logo.9f2c.png"
    ]


async def test_a_file_of_a_package_with_one_version_carries_it() -> None:
    assert await _urls(("app.css", "static")) == ["/static/app.css?v7"]


async def test_the_version_of_an_entry_is_its_built_file() -> None:
    async with await Kernel(APP, env="test").boot() as booted:
        version = await (await booted.container.get(Packages)).version("src/main.ts")

    assert version == "assets/main-A1.js"
