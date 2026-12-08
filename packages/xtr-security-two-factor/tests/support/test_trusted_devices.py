"""The browser and the manager the trusted-browser tests drive."""

from __future__ import annotations

import pytest

from tests.support.sign_in import a_user
from tests.support.trusted_devices import COOKIE_NAME, FIRST_SEEN, Browser, TrustedDevices

pytestmark = pytest.mark.anyio


def test_a_browser_presents_the_cookie_it_holds() -> None:
    request = Browser("held").request()

    assert request.get_cookie_params() == {COOKIE_NAME: "held"}


def test_a_browser_holding_nothing_presents_no_cookie() -> None:
    assert Browser().request().get_cookie_params() == {}


async def test_a_browser_keeps_the_cookie_it_is_handed() -> None:
    trusted = TrustedDevices()
    browser = Browser()

    await trusted.manager.add_trusted_device(a_user(), browser.request(), "main")
    handed = browser.take()

    assert handed is not None
    assert browser.cookie == handed.value


def test_the_managers_clock_starts_at_the_first_moment() -> None:
    assert TrustedDevices().clock.now() == FIRST_SEEN
