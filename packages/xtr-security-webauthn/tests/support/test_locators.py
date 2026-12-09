"""The locators handing out services a test built."""

from __future__ import annotations

import pytest

from tests.support.locators import KeyedServiceLocator, OneServiceLocator

pytestmark = pytest.mark.anyio


async def test_one_service_is_held_under_no_key_and_each_ask_counted() -> None:
    locator = OneServiceLocator("service")

    assert None in locator
    assert "other" not in locator
    assert await locator.as_locator().get(None) == "service"
    assert locator.asked == 1


async def test_any_other_key_names_nothing() -> None:
    with pytest.raises(LookupError):
        _ = await OneServiceLocator("service").get("other")


async def test_keyed_services_are_held_by_their_keys() -> None:
    locator = KeyedServiceLocator({"main": 1, None: 2})

    assert await locator.as_locator().get("main") == 1
    assert await locator.get(None) == 2
    assert "admin" not in locator
    with pytest.raises(LookupError):
        _ = await locator.get("admin")
