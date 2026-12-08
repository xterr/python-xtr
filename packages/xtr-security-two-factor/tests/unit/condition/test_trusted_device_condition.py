"""Skipping the second step for a browser the user trusted."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from xtr_http_foundation import MemorySessionStorage, Session
from xtr_security_http._security_state import security_state_of
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.sign_in import a_context, a_user
from tests.support.trusted_devices import Browser, TrustedDevices
from tests.support.wiring import OneServiceLocator
from xtr_security_two_factor.authentication.token.two_factor_token_attributes import (
    TwoFactorTokenAttributes,
)
from xtr_security_two_factor.condition.trusted_device_condition import TrustedDeviceCondition
from xtr_security_two_factor.trusted_device._lazy_trusted_device_manager import (
    trusted_device_manager_on_first_use,
)
from xtr_security_two_factor.trusted_device.trusted_device_manager_interface import (
    TrustedDeviceManagerInterface,
)

if TYPE_CHECKING:
    from xtr_http_message import ServerRequest

pytestmark = pytest.mark.anyio

_ADA = a_user()


async def _trusted_browser(trusted: TrustedDevices) -> Browser:
    browser = Browser()
    await trusted.manager.add_trusted_device(_ADA, browser.request(), "main")
    _ = browser.take()
    return browser


async def _re_authenticating(browser: Browser) -> ServerRequest:
    """Return a request of ``browser`` whose session marks a re-authentication pending."""
    request = browser.request()
    session = Session(MemorySessionStorage())
    await session.set(SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE, "oidc_prompt_login")
    security_state_of(browser.bag).attributes[SecurityRequestAttributes.SESSION] = session
    return request


async def test_a_trusted_browser_skips_the_step() -> None:
    trusted = TrustedDevices()
    browser = await _trusted_browser(trusted)

    condition = TrustedDeviceCondition(trusted.manager)

    assert not await condition.should_perform_two_factor_authentication(
        a_context(request=browser.request()),
    )


async def test_a_sign_in_a_trusted_browser_skipped_is_marked_on_its_token() -> None:
    trusted = TrustedDevices()
    browser = await _trusted_browser(trusted)
    context = a_context(request=browser.request())

    _ = await TrustedDeviceCondition(trusted.manager).should_perform_two_factor_authentication(
        context,
    )

    assert context.get_token().get_attribute(TwoFactorTokenAttributes.TRUSTED_DEVICE) is True


async def test_a_browser_nobody_trusted_goes_through_the_step() -> None:
    context = a_context(request=Browser().request())

    assert await TrustedDeviceCondition(
        TrustedDevices().manager,
    ).should_perform_two_factor_authentication(context)
    assert not context.get_token().has_attribute(TwoFactorTokenAttributes.TRUSTED_DEVICE)


async def test_a_browser_is_weighed_in_the_sign_ins_realm() -> None:
    trusted = TrustedDevices()
    browser = await _trusted_browser(trusted)

    assert await TrustedDeviceCondition(trusted.manager).should_perform_two_factor_authentication(
        a_context(request=browser.request(), realm="staff"),
    )


async def test_a_re_authentication_goes_through_the_step_and_spends_nothing() -> None:
    trusted = TrustedDevices()
    browser = await _trusted_browser(trusted)
    held = browser.cookie
    request = await _re_authenticating(browser)

    assert await TrustedDeviceCondition(trusted.manager).should_perform_two_factor_authentication(
        a_context(request=request),
    )
    assert browser.take() is None
    assert browser.cookie == held


async def test_a_re_authentication_asked_by_the_request_itself_goes_through_the_step() -> None:
    trusted = TrustedDevices()
    browser = await _trusted_browser(trusted)
    request = browser.request().with_attribute(
        SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE,
        "IS_AUTHENTICATED_RECENTLY",
    )

    assert await TrustedDeviceCondition(trusted.manager).should_perform_two_factor_authentication(
        a_context(request=request),
    )


async def test_a_deployment_may_honour_a_trusted_browser_on_a_re_authentication_too() -> None:
    trusted = TrustedDevices()
    browser = await _trusted_browser(trusted)
    request = await _re_authenticating(browser)
    condition = TrustedDeviceCondition(trusted.manager, honored_on_re_authentication=True)

    assert not await condition.should_perform_two_factor_authentication(a_context(request=request))


async def test_a_manager_built_on_first_use_weighs_the_browser() -> None:
    trusted = TrustedDevices()
    browser = await _trusted_browser(trusted)
    managers = OneServiceLocator[TrustedDeviceManagerInterface](trusted.manager)
    manager = trusted_device_manager_on_first_use(managers.as_locator())

    assert not await TrustedDeviceCondition(manager).should_perform_two_factor_authentication(
        a_context(request=browser.request()),
    )


async def test_a_re_authentication_never_builds_the_manager() -> None:
    managers = OneServiceLocator[TrustedDeviceManagerInterface](TrustedDevices().manager)
    manager = trusted_device_manager_on_first_use(managers.as_locator())
    request = await _re_authenticating(Browser())

    assert await TrustedDeviceCondition(manager).should_perform_two_factor_authentication(
        a_context(request=request),
    )
    assert managers.asked == 0
