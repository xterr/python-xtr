from __future__ import annotations

import pytest

from xtr_asset import StaticVersionStrategy

pytestmark = pytest.mark.anyio


async def test_the_version_is_added_as_a_query_by_default() -> None:
    versioned = await StaticVersionStrategy("v1").apply_version("css/app.css")

    assert versioned == "css/app.css?v1"


async def test_the_format_places_the_path_and_the_version() -> None:
    strategy = StaticVersionStrategy("v1", version_format="{version}/{path}")

    versioned = await strategy.apply_version("css/app.css")

    assert versioned == "v1/css/app.css"


async def test_a_leading_slash_stays_in_front_of_whatever_the_format_puts_first() -> None:
    strategy = StaticVersionStrategy("v1", version_format="{version}/{path}")

    versioned = await strategy.apply_version("/css/app.css")

    assert versioned == "/v1/css/app.css"


async def test_a_fragment_is_put_back_after_the_version() -> None:
    versioned = await StaticVersionStrategy("v1").apply_version("/images/icons.svg#home")

    assert versioned == "/images/icons.svg?v1#home"


async def test_the_version_is_the_one_given_whatever_the_path() -> None:
    version = await StaticVersionStrategy("v1").version("/images/icons.svg#home")

    assert version == "v1"
