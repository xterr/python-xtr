from __future__ import annotations

from pathlib import Path
from typing import Literal

import pytest

from tests.support.manifests import FLAT_MANIFEST, VITE_MANIFEST
from xtr_asset import FlatManifest, NullContext, RequestContext, ViteManifest
from xtr_asset.bundle._factories import (
    dev_server_factory,
    manifest_factory,
    null_context,
    request_context,
    static_version_strategy_factory,
)

pytestmark = pytest.mark.anyio

PACKAGE_DIR = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize(
    ("manifest_format", "manifest_class"), [("vite", ViteManifest), ("flat", FlatManifest)]
)
def test_a_manifest_is_read_in_the_format_configured(
    manifest_format: Literal["vite", "flat"], manifest_class: type
) -> None:
    factory = manifest_factory("app", manifest_format)

    manifest = factory(path=str(VITE_MANIFEST), project_dir="/nowhere", reload=False)

    assert type(manifest) is manifest_class


async def test_a_relative_manifest_path_is_read_from_the_project_directory() -> None:
    factory = manifest_factory("images", "flat")

    manifest = factory(
        path="tests/fixtures/manifests/flat.json", project_dir=str(PACKAGE_DIR), reload=False
    )

    assert (await manifest.entry("images/logo.png")).file == "images/logo.9f2c.png"


async def test_an_absolute_manifest_path_is_read_as_given() -> None:
    factory = manifest_factory("images", "flat")

    manifest = factory(path=str(FLAT_MANIFEST), project_dir="/nowhere", reload=False)

    assert (await manifest.entry("images/logo.png")).file == "images/logo.9f2c.png"


async def test_one_version_is_added_as_a_query_unless_a_format_is_given() -> None:
    factory = static_version_strategy_factory("static")

    versioned = (
        await factory(version="v1", version_format=None).apply_version("app.css"),
        await factory(version="v1", version_format="{version}/{path}").apply_version("app.css"),
    )

    assert versioned == ("app.css?v1", "v1/app.css")


async def test_a_dev_server_serves_its_package_under_the_prefix_at_its_origin() -> None:
    factory = dev_server_factory("app")

    dev_server = factory(origin="http://localhost:5173", url_prefix="/build", probe_enabled=False)

    assert (dev_server.url("src/main.ts"), await dev_server.running()) == (
        "http://localhost:5173/build/src/main.ts",
        True,
    )


async def test_outside_a_request_the_request_context_answers_with_what_it_is_given() -> None:
    context = request_context(base_path="/shop", secure=True)

    read = (type(context), await context.base_path(), await context.is_secure())

    assert read == (RequestContext, "/shop", True)


async def test_the_null_context_answers_with_what_it_is_given() -> None:
    context = null_context(base_path="/shop", secure=False)

    read = (type(context), await context.base_path(), await context.is_secure())

    assert read == (NullContext, "/shop", False)
