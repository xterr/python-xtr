from __future__ import annotations

import pytest

from xtr_asset import AssetError, InvalidConfigurationError


def test_it_names_the_setting_and_what_is_wrong_with_it() -> None:
    error = InvalidConfigurationError("cache", "only a package with a manifest is immutable")

    assert str(error) == 'invalid "cache" setting: only a package with a manifest is immutable'


def test_it_keeps_what_it_reports_for_a_caller_to_read() -> None:
    error = InvalidConfigurationError("cache", "only a package with a manifest is immutable")

    assert (error.setting, error.reason) == (
        "cache",
        "only a package with a manifest is immutable",
    )


def test_it_is_caught_as_an_asset_error() -> None:
    with pytest.raises(AssetError):
        raise InvalidConfigurationError("cache", "wrong")


def test_it_is_caught_as_a_value_error() -> None:
    with pytest.raises(ValueError, match="cache"):
        raise InvalidConfigurationError("cache", "wrong")
