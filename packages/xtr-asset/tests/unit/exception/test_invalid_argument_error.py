from __future__ import annotations

import pytest

from xtr_asset import AssetError, InvalidArgumentError


def test_it_says_what_is_wrong_with_the_argument() -> None:
    error = InvalidArgumentError("a package needs at least one base URL")

    assert str(error) == "a package needs at least one base URL"


def test_it_keeps_what_it_reports_for_a_caller_to_read() -> None:
    error = InvalidArgumentError("a package needs at least one base URL")

    assert error.reason == "a package needs at least one base URL"


def test_it_is_caught_as_an_asset_error() -> None:
    with pytest.raises(AssetError):
        raise InvalidArgumentError("a package needs at least one base URL")


def test_it_is_caught_as_a_value_error() -> None:
    with pytest.raises(ValueError, match="base URL"):
        raise InvalidArgumentError("a package needs at least one base URL")
