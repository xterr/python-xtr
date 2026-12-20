from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import pytest
from xtr_dependency_injection import Kernel, ServiceLocator, unit_of_work
from xtr_dependency_injection.testing import assert_zero_config
from xtr_http_kernel.bundle import HttpKernelBundle

from xtr_asset import (
    ContextInterface,
    DevServer,
    EntryTagRenderer,
    InvalidConfigurationError,
    ManifestError,
    ManifestInterface,
    NullContext,
    PackageInterface,
    Packages,
    RenderedTags,
    RequestContext,
    StoragePackage,
)
from xtr_asset.bundle import AssetBundle, AssetConfig, AssetPackageDescriptions
from xtr_asset.event_listener import AssetRequestListener

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio

APP = "tests.fixtures.app_asset"
SEVERAL = "tests.fixtures.app_asset_several"
STORAGE = "tests.fixtures.app_asset_storage"
STORAGE_MISSING = "tests.fixtures.app_asset_storage_missing"
RELOAD = "tests.fixtures.app_asset_reload"
DEV = "tests.fixtures.app_asset_dev"
DELIVERY = "tests.fixtures.app_asset_delivery.config"


def _kernel(package: str) -> Kernel:
    return Kernel(package, env="test", bundles={AssetBundle: {"all": True}}, resources=(package,))


def _served(package: str, *resources: str) -> Kernel:
    """Return the kernel of ``package``, scanning ``resources``, with the HTTP kernel's bundle."""
    return Kernel(
        package,
        env="test",
        bundles={HttpKernelBundle: {"all": True}, AssetBundle: {"all": True}},
        resources=resources,
    )


def _listed(package: str) -> Kernel:
    """Return the kernel of ``package`` listing the bundles its ``bundles.py`` does."""
    return Kernel(package, env="test")


def _unconfigured() -> Kernel:
    return Kernel(
        "xtr_asset.bundle", env="test", bundles={AssetBundle: {"all": True}}, resources=()
    )


async def test_zero_config_boots_and_shuts_down() -> None:
    await assert_zero_config(AssetBundle)


async def test_with_no_package_a_path_is_left_unversioned_at_the_root() -> None:
    async with await _unconfigured().boot() as booted:
        url = await (await booted.container.get(Packages)).url("app.css")

    assert url == "/app.css"


async def test_without_the_http_kernel_urls_are_placed_where_the_configuration_says() -> None:
    async with await _unconfigured().boot() as booted:
        context = await booted.container.get(ContextInterface)
        read = (type(context), await context.base_path(), await context.is_secure())

    assert read == (NullContext, "", False)


async def test_with_the_http_kernel_urls_are_placed_where_the_request_was_sent() -> None:
    kernel = Kernel(
        "xtr_asset.bundle",
        env="test",
        bundles={HttpKernelBundle: {"all": True}, AssetBundle: {"all": True}},
        resources=(),
    )

    async with await kernel.boot() as booted:
        context = await booted.container.get(ContextInterface)

    assert type(context) is RequestContext


async def test_a_package_with_a_root_is_handed_out_by_a_request_listener() -> None:
    async with await _served(DELIVERY, DELIVERY).boot() as booted:
        listener = await booted.container.get(AssetRequestListener)

    assert type(listener) is AssetRequestListener


@pytest.mark.parametrize("kernel", [_served("xtr_asset.bundle"), _served(APP, APP)])
async def test_with_no_package_to_hand_out_no_request_listener_is_registered(
    kernel: Kernel,
) -> None:
    async with await kernel.boot() as booted:
        registered = booted.container.has(AssetRequestListener)

    assert registered is False


async def test_without_the_http_kernel_no_request_listener_is_registered() -> None:
    async with await _kernel(DELIVERY).boot() as booted:
        registered = booted.container.has(AssetRequestListener)

    assert registered is False


async def test_the_default_package_is_the_one_named() -> None:
    async with await _kernel(APP).boot() as booted:
        url = await (await booted.container.get(Packages)).url("src/main.ts")

    assert url == "/build/assets/main-A1.js"


async def test_a_lone_package_is_the_default_one() -> None:
    async with await _listed(STORAGE).boot() as booted:
        url = await (await booted.container.get(Packages)).url("logo.png")

    assert url == "https://files.example.com/v1/logo.png"


async def test_with_several_packages_and_none_named_the_default_leaves_paths_alone() -> None:
    async with await _kernel(SEVERAL).boot() as booted:
        url = await (await booted.container.get(Packages)).url("app.css")

    assert url == "/app.css"


async def test_each_package_is_registered_under_its_name() -> None:
    async with await _kernel(APP).boot() as booted:
        registered = [
            name
            for name in ("app", "images", "static", "default")
            if booted.container.has(PackageInterface, name)
        ]

    assert registered == ["app", "images", "static"]


async def test_each_manifest_is_found_by_the_name_of_its_package() -> None:
    async with await _kernel(APP).boot() as booted:
        manifests = await booted.container.get(ServiceLocator[ManifestInterface])

    assert set(manifests.provided_services()) == {"app", "images"}


async def test_the_configured_packages_are_described_in_order() -> None:
    async with await _kernel(APP).boot() as booted:
        descriptions = await booted.container.get(AssetPackageDescriptions)
        config = await booted.container.get(AssetConfig)

    assert descriptions.packages == tuple(config.packages.items())


async def test_a_package_kept_in_a_storage_addresses_paths_through_it() -> None:
    async with await _listed(STORAGE).boot() as booted:
        package = await booted.container.get(PackageInterface, "uploads")

    assert type(package) is StoragePackage


async def test_a_package_kept_in_a_storage_needs_the_storage_bundle() -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = _kernel(STORAGE_MISSING).build()

    assert (caught.value.setting, '"uploads"' in caught.value.reason) == ("storage", True)


async def _url_after_a_rebuild(tmp_path: Path, *, debug: bool) -> str:
    manifest = tmp_path / "manifest.json"
    _ = await asyncio.to_thread(manifest.write_text, '{"app.css": "app.1.css"}')
    kernel = Kernel(
        RELOAD,
        env="test",
        debug=debug,
        bundles={AssetBundle: {"all": True}},
        resources=(RELOAD,),
        environ={"ASSET_MANIFEST": str(manifest)},
    )
    async with await kernel.boot() as booted:
        packages = await booted.container.get(Packages)
        _ = await packages.url("app.css")
        _ = await asyncio.to_thread(manifest.write_text, '{"app.css": "app.second.css"}')
        return await packages.url("app.css")


async def _main_scripts(*, debug: bool) -> str:
    kernel = Kernel(
        DEV, env="test", debug=debug, bundles={AssetBundle: {"all": True}}, resources=(DEV,)
    )
    async with await kernel.boot() as booted:
        renderer = await booted.container.get(EntryTagRenderer)
        return await renderer.script_tags("src/main.ts", RenderedTags(), None, {})


async def test_each_dev_server_is_found_by_the_name_of_its_package() -> None:
    async with await _kernel(DEV).boot() as booted:
        dev_servers = await booted.container.get(ServiceLocator[DevServer])
        origin = (await dev_servers.get("app")).origin

    assert (set(dev_servers.provided_services()), origin) == ({"app"}, "http://127.0.0.1:5173")


async def test_outside_debug_mode_the_entry_tags_load_the_build() -> None:
    assert await _main_scripts(debug=False) == (
        '<script type="module" src="/build/assets/main-A1.js" integrity="sha384-TEST"'
        ' crossorigin="anonymous"></script>\n'
        '<link rel="modulepreload" href="/build/assets/vendor-C3.js">\n'
        '<link rel="modulepreload" href="/build/assets/shared-B2.js">'
    )


async def test_in_debug_mode_the_entry_tags_load_from_the_dev_server() -> None:
    assert await _main_scripts(debug=True) == (
        '<script type="module" src="http://127.0.0.1:5173/build/@vite/client"></script>\n'
        '<script type="module" src="http://127.0.0.1:5173/build/src/main.ts"></script>'
    )


async def test_with_no_package_the_entry_tags_need_one_named() -> None:
    async with await _unconfigured().boot() as booted:
        renderer = await booted.container.get(EntryTagRenderer)
        with pytest.raises(ManifestError, match="default asset package"):
            _ = await renderer.script_tags("src/main.ts", RenderedTags(), None, {})


async def test_each_unit_of_work_renders_its_own_tags() -> None:
    async with await _unconfigured().boot() as booted:
        async with unit_of_work(booted.container) as unit:
            first = await unit.get(RenderedTags)
            again = await unit.get(RenderedTags)
        async with unit_of_work(booted.container) as unit:
            second = await unit.get(RenderedTags)

    assert (first is again, first is second) == (True, False)


async def test_in_debug_mode_a_rebuilt_manifest_is_read_again(tmp_path: Path) -> None:
    assert await _url_after_a_rebuild(tmp_path, debug=True) == "/app.second.css"


async def test_outside_debug_mode_the_first_read_of_a_manifest_is_kept(tmp_path: Path) -> None:
    assert await _url_after_a_rebuild(tmp_path, debug=False) == "/app.1.css"
