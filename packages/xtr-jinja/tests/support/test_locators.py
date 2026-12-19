"""The fixed locator hands out its services by name, as a container's would."""

from __future__ import annotations

import pytest

from tests.support.locators import locator

pytestmark = pytest.mark.anyio


async def test_it_hands_out_each_service_by_its_name() -> None:
    built = locator(str, {"b": "second", "a": "first"})

    assert (await built.get("a"), "a" in built, "c" in built) == ("first", True, False)
