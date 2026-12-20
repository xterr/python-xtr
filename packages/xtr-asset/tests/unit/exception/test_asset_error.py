from __future__ import annotations

import pytest

from xtr_asset import AssetError


def test_it_is_caught_as_an_ordinary_exception() -> None:
    with pytest.raises(Exception, match="no such asset") as caught:
        raise AssetError("no such asset")

    assert isinstance(caught.value, AssetError)
