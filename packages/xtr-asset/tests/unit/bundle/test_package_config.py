from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from xtr_asset import InvalidConfigurationError
from xtr_asset.bundle import PackageConfig

if TYPE_CHECKING:
    from collections.abc import Callable

MANIFEST = "%kernel.project_dir%/frontend/dist/.vite/manifest.json"
ROOT = "%kernel.project_dir%/frontend/dist"


def test_it_builds_with_no_arguments_as_an_unversioned_package_at_the_root() -> None:
    config = PackageConfig()

    assert (
        config.manifest,
        config.version,
        config.url_prefix,
        config.base_urls,
        config.storage,
        config.root,
        config.cache,
        config.allow,
        config.dev_server,
    ) == (None, None, "", (), None, None, "validators", (), None)


def test_by_default_a_manifest_is_read_as_a_vite_one_and_a_dev_server_is_probed() -> None:
    config = PackageConfig()

    assert (config.manifest_format, config.dev_server_probe_enabled) == ("vite", True)


def test_a_vite_build_served_by_the_application_from_a_dev_server_is_accepted() -> None:
    config = PackageConfig(
        manifest=MANIFEST,
        root=ROOT,
        url_prefix="/build",
        cache="immutable",
        dev_server="http://localhost:5173",
    )

    assert config.dev_server == "http://localhost:5173"


def test_the_public_files_of_a_build_are_served_through_an_allow_list() -> None:
    config = PackageConfig(root=ROOT, url_prefix="/static", allow=("favicon.ico", "robots.txt"))

    assert config.allow == ("favicon.ico", "robots.txt")


@pytest.mark.parametrize(
    ("build", "setting"),
    [
        pytest.param(lambda: PackageConfig(manifest=MANIFEST, version="v1"), "version", id="both"),
        pytest.param(
            lambda: PackageConfig(url_prefix="/build", base_urls=("https://cdn.example.com",)),
            "base_urls",
            id="prefix-and-urls",
        ),
        pytest.param(
            lambda: PackageConfig(url_prefix="/build", storage="assets"),
            "storage",
            id="prefix-and-storage",
        ),
        pytest.param(
            lambda: PackageConfig(base_urls=("https://cdn.example.com",), storage="assets"),
            "storage",
            id="urls-and-storage",
        ),
        pytest.param(lambda: PackageConfig(cache="immutable"), "cache", id="immutable-unnamed"),
        pytest.param(
            lambda: PackageConfig(manifest=MANIFEST, root=ROOT, url_prefix="/b", allow=("*.js",)),
            "allow",
            id="allow-and-manifest",
        ),
        pytest.param(lambda: PackageConfig(root=ROOT), "root", id="root-without-prefix"),
        pytest.param(
            lambda: PackageConfig(root=ROOT, url_prefix="/"), "root", id="root-at-the-root"
        ),
        pytest.param(
            lambda: PackageConfig(root=ROOT, base_urls=("https://cdn.example.com",)),
            "root",
            id="root-and-urls",
        ),
        pytest.param(
            lambda: PackageConfig(root=ROOT, storage="assets"), "root", id="root-and-storage"
        ),
        pytest.param(
            lambda: PackageConfig(url_prefix="/b", allow=("*.js",)), "allow", id="allow-no-root"
        ),
        pytest.param(
            lambda: PackageConfig(dev_server="http://localhost:5173"),
            "dev_server",
            id="dev-server-without-manifest",
        ),
        pytest.param(
            lambda: PackageConfig(
                manifest=MANIFEST, manifest_format="flat", dev_server="http://localhost:5173"
            ),
            "dev_server",
            id="dev-server-with-flat-manifest",
        ),
        pytest.param(
            lambda: PackageConfig(manifest=MANIFEST, dev_server="localhost:5173"),
            "dev_server",
            id="dev-server-without-scheme",
        ),
        pytest.param(
            lambda: PackageConfig(manifest=MANIFEST, dev_server="ws://localhost:5173"),
            "dev_server",
            id="dev-server-not-http",
        ),
        pytest.param(
            lambda: PackageConfig(manifest=MANIFEST, dev_server="http://localhost:5173/build"),
            "dev_server",
            id="dev-server-with-path",
        ),
        pytest.param(
            lambda: PackageConfig(base_urls=("https://cdn.example.com", "cdn2.example.com")),
            "base_urls",
            id="base-url-without-host",
        ),
        pytest.param(
            lambda: PackageConfig(base_urls=("localhost:8080",)),
            "base_urls",
            id="base-url-scheme-without-host",
        ),
    ],
)
def test_a_configuration_that_cannot_be_served_names_the_setting_at_fault(
    build: Callable[[], PackageConfig], setting: str
) -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = build()

    assert caught.value.setting == setting


def test_two_places_to_serve_from_are_both_named() -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = PackageConfig(url_prefix="/build", storage="assets")

    assert ("url_prefix" in caught.value.reason, "storage" in caught.value.reason) == (True, True)


def test_a_base_url_naming_no_host_is_quoted() -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = PackageConfig(base_urls=("cdn.example.com",))

    assert '"cdn.example.com"' in caught.value.reason


@pytest.mark.parametrize(
    "dev_server", ["http://localhost:5173", "https://dev.example.com", "HTTP://127.0.0.1:5173"]
)
def test_a_dev_server_origin_is_accepted(dev_server: str) -> None:
    config = PackageConfig(manifest=MANIFEST, dev_server=dev_server)

    assert config.dev_server == dev_server


def test_a_protocol_relative_base_url_is_accepted() -> None:
    config = PackageConfig(base_urls=("//cdn.example.com/build",))

    assert config.base_urls == ("//cdn.example.com/build",)
