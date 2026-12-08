"""Trusting the browser a second step was finished on, when the user asked."""

from __future__ import annotations

import pytest
from xtr_security_http.event.login_success_event import LoginSuccessEvent

from tests.support.logins import a_login_success
from tests.support.sign_in import a_first_factor_token, a_passport, a_user
from tests.support.trusted_devices import Browser, TrustedDevices
from tests.support.wiring import OneServiceLocator
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authenticator.passport.badge.trusted_device_badge import (
    TrustedDeviceBadge,
)
from xtr_security_two_factor.authenticator.passport.credentials.two_factor_code_credentials import (
    TwoFactorCodeCredentials,
)
from xtr_security_two_factor.event_listener.trusted_device_listener import (
    PRIORITY,
    TrustedDeviceListener,
)
from xtr_security_two_factor.trusted_device._lazy_trusted_device_manager import (
    trusted_device_manager_on_first_use,
)
from xtr_security_two_factor.trusted_device.trusted_device_manager_interface import (
    TrustedDeviceManagerInterface,
)

pytestmark = pytest.mark.anyio

_ADA = a_user()


def _second_step_login(
    browser: Browser,
    *,
    asked: bool = True,
    finished: bool = True,
) -> LoginSuccessEvent:
    """Return the success of ada's second step on ``browser``, asking to trust it or not."""
    first_factor = a_first_factor_token(_ADA)
    pending = TwoFactorToken(first_factor, "main", ["totp"], 1_700_000_000)
    passport = a_passport(_ADA, methods=())
    _ = passport.add_badge(TwoFactorCodeCredentials(pending, "123456"))
    if asked:
        _ = passport.add_badge(TrustedDeviceBadge())
    return a_login_success(
        first_factor if finished else pending,
        passport,
        request=browser.request(),
    )


async def _devices_of_ada(trusted: TrustedDevices) -> int:
    return len(await trusted.repository.list("default", "ada"))


def test_the_listener_trusts_the_browser_once_the_login_settled() -> None:
    assert TrustedDeviceListener.get_subscribed_events() == {
        LoginSuccessEvent: ("on_successful_login", PRIORITY),
    }
    assert PRIORITY == 0


async def test_a_finished_step_that_asked_trusts_the_browser_and_stages_its_cookie() -> None:
    trusted, browser = TrustedDevices(), Browser()

    await TrustedDeviceListener(trusted.manager).on_successful_login(_second_step_login(browser))

    assert await _devices_of_ada(trusted) == 1
    staged = browser.take()
    assert staged is not None
    assert staged.value is not None


async def test_a_finished_step_that_did_not_ask_trusts_nothing() -> None:
    trusted, browser = TrustedDevices(), Browser()

    await TrustedDeviceListener(trusted.manager).on_successful_login(
        _second_step_login(browser, asked=False),
    )

    assert await _devices_of_ada(trusted) == 0
    assert browser.take() is None


async def test_a_step_still_owing_a_provider_trusts_nothing_yet() -> None:
    trusted, browser = TrustedDevices(), Browser()

    await TrustedDeviceListener(trusted.manager).on_successful_login(
        _second_step_login(browser, finished=False),
    )

    assert await _devices_of_ada(trusted) == 0


async def test_a_login_that_skipped_the_step_trusts_nothing() -> None:
    trusted, browser = TrustedDevices(), Browser()
    passport = a_passport(_ADA)
    _ = passport.add_badge(TrustedDeviceBadge())

    await TrustedDeviceListener(trusted.manager).on_successful_login(
        a_login_success(a_first_factor_token(_ADA), passport, request=browser.request()),
    )

    assert await _devices_of_ada(trusted) == 0


async def test_the_browser_is_trusted_in_the_firewalls_realm() -> None:
    trusted, browser = TrustedDevices(), Browser()

    await TrustedDeviceListener(trusted.manager, realm="staff").on_successful_login(
        _second_step_login(browser),
    )

    assert len(await trusted.repository.list("staff", "ada")) == 1


async def test_a_manager_built_on_first_use_trusts_the_browser_asked_for() -> None:
    trusted, browser = TrustedDevices(), Browser()
    managers = OneServiceLocator[TrustedDeviceManagerInterface](trusted.manager)
    manager = trusted_device_manager_on_first_use(managers.as_locator())

    await TrustedDeviceListener(manager).on_successful_login(_second_step_login(browser))

    assert await _devices_of_ada(trusted) == 1


async def test_a_login_not_asking_to_trust_its_browser_never_builds_the_manager() -> None:
    managers = OneServiceLocator[TrustedDeviceManagerInterface](TrustedDevices().manager)
    manager = trusted_device_manager_on_first_use(managers.as_locator())

    await TrustedDeviceListener(manager).on_successful_login(
        _second_step_login(Browser(), asked=False),
    )

    assert managers.asked == 0
