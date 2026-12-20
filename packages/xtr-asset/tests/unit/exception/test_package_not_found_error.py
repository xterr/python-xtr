from __future__ import annotations

import pytest

from xtr_asset import AssetError, PackageNotFoundError


def test_it_names_the_package_and_lists_the_known_ones() -> None:
    error = PackageNotFoundError("nope", ("cdn", "images"))

    assert str(error) == 'Asset package "nope" not found. Known packages: "cdn", "images".'


def test_it_says_so_when_no_package_is_named() -> None:
    error = PackageNotFoundError("nope", ())

    assert str(error) == 'Asset package "nope" not found. No package is named.'


def test_it_keeps_what_it_reports_for_a_caller_to_read() -> None:
    error = PackageNotFoundError("nope", ("cdn",))

    assert (error.name, error.known_names) == ("nope", ("cdn",))


def test_it_is_caught_as_an_asset_error() -> None:
    with pytest.raises(AssetError):
        raise PackageNotFoundError("nope", ())
