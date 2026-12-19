from __future__ import annotations

import pytest

from xtr_asset import AssetError, AssetNotFoundError


def test_it_names_the_asset_and_where_it_was_looked_for() -> None:
    error = AssetNotFoundError("src/mian.ts", 'the manifest "dist/manifest.json"', ())

    assert str(error) == 'Asset "src/mian.ts" not found in the manifest "dist/manifest.json".'


def test_it_suggests_the_alternatives_it_was_given() -> None:
    error = AssetNotFoundError("main", "the manifest", ("src/main.ts", "src/main.css"))

    assert str(error) == (
        'Asset "main" not found in the manifest.'
        ' Did you mean one of these? "src/main.ts", "src/main.css".'
    )


def test_it_keeps_what_it_reports_for_a_caller_to_read() -> None:
    error = AssetNotFoundError("main", "the manifest", ("src/main.ts",))

    assert (error.name, error.source, error.alternatives) == (
        "main",
        "the manifest",
        ("src/main.ts",),
    )


def test_it_is_caught_as_an_asset_error() -> None:
    with pytest.raises(AssetError):
        raise AssetNotFoundError("main", "the manifest", ())
