from __future__ import annotations

import pytest

from xtr_asset import AssetNotFoundError, EntryNotFoundError


def test_it_names_the_entry_and_offers_the_entry_points() -> None:
    error = EntryNotFoundError(
        "src/nope.ts", 'the entry points of the "app" asset package', ("src/main.ts",)
    )

    assert str(error) == (
        'Asset "src/nope.ts" not found in the entry points of the "app" asset package.'
        ' Did you mean one of these? "src/main.ts".'
    )


def test_it_is_caught_as_an_asset_not_found() -> None:
    with pytest.raises(AssetNotFoundError):
        raise EntryNotFoundError("src/nope.ts", "the entry points", ())
