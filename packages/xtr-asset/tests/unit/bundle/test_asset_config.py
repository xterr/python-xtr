from __future__ import annotations

import pytest

from xtr_asset import InvalidConfigurationError
from xtr_asset.bundle import AssetConfig, PackageConfig


def test_it_builds_with_no_arguments_with_no_package() -> None:
    config = AssetConfig()

    assert (dict(config.packages), config.default_package) == ({}, None)


def test_by_default_urls_built_outside_a_request_are_at_the_root_over_plain_http() -> None:
    config = AssetConfig()

    assert (config.cli_base_path, config.cli_secure) == ("", False)


def test_two_defaults_share_no_mapping() -> None:
    assert AssetConfig().packages is not AssetConfig().packages


def test_the_default_package_is_one_of_the_packages() -> None:
    config = AssetConfig(packages={"app": PackageConfig()}, default_package="app")

    assert config.default_package == "app"


def test_a_default_package_that_is_not_configured_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = AssetConfig(packages={"app": PackageConfig()}, default_package="ap")

    assert (caught.value.setting, '"ap"' in caught.value.reason) == ("default_package", True)
