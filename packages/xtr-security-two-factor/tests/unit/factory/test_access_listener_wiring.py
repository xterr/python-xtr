"""Registering the chain step a firewall's second step adds to its firewall."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, cast

import pytest
from xtr_clock import ClockInterface, MockClock
from xtr_dependency_injection import ServiceLocator, Target
from xtr_event_dispatcher import EventDispatcher
from xtr_http_kernel import RequestEvent
from xtr_http_kernel.bridge import StarletteHttpFactory
from xtr_http_message.factory import HttpFactory
from xtr_security.bundle import AccessControlConfig, FirewallConfig, LogoutConfig, SecurityConfig
from xtr_security_core.authentication.token.storage.token_storage import TokenStorage
from xtr_security_http.firewall.firewall_listener_interface import FirewallListenerInterface
from xtr_security_http.http_utils import HttpUtils

from tests.support.answers import Answers
from tests.support.sign_in import a_first_factor_token, a_request
from tests.support.trusted_devices import TrustedDevices
from tests.support.wiring import OneServiceLocator, RecordingConfigurator, with_security
from xtr_security_two_factor._parked_sign_in import parked_sign_in
from xtr_security_two_factor.authentication.default_authentication_required_handler import (
    DefaultAuthenticationRequiredHandler,
)
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.bundle.two_factor_authenticator_config import (
    TwoFactorAuthenticatorConfig,
)
from xtr_security_two_factor.factory._access_listener_wiring import register_access_listener
from xtr_security_two_factor.firewall.two_factor_access_listener import TwoFactorAccessListener
from xtr_security_two_factor.trusted_device.trusted_device_manager_interface import (
    TrustedDeviceManagerInterface,
)

pytestmark = pytest.mark.anyio

_NOW = 1_700_000_000

#: Two firewalls a second step runs on: ``main`` opens the inbox to anyone
#: and logs out on ``/bye``; ``plain`` keeps the inbox to admins and has
#: no logout.
_SECURITY = SecurityConfig(
    firewalls={
        "main": FirewallConfig(
            authenticators=(TwoFactorAuthenticatorConfig(),),
            logout=LogoutConfig(path="/bye"),
        ),
        "plain": FirewallConfig(authenticators=(TwoFactorAuthenticatorConfig(),)),
    },
    access_control=(
        AccessControlConfig(path="^/inbox", attribute="PUBLIC_ACCESS", firewall="main"),
        AccessControlConfig(path="^/inbox", attribute="ROLE_ADMIN", firewall="plain"),
        AccessControlConfig(path="^/", attribute="IS_AUTHENTICATED_FULLY"),
    ),
)


def _registered(
    firewall_name: str = "main",
    settings: TwoFactorAuthenticatorConfig | None = None,
    *peers: str,
) -> tuple[RecordingConfigurator, str]:
    configurator = RecordingConfigurator()
    qualifier = register_access_listener(
        configurator.as_configurator(),
        with_security(_SECURITY, *peers),
        firewall_name,
        settings if settings is not None else TwoFactorAuthenticatorConfig(),
    )
    return configurator, qualifier


def _built(
    firewall_name: str = "main",
    settings: TwoFactorAuthenticatorConfig | None = None,
) -> TwoFactorAccessListener:
    """Return the step of ``firewall_name``, holding a pending sign-in of it."""
    configurator, qualifier = _registered(firewall_name, settings)
    storage = TokenStorage()
    first_factor = a_first_factor_token(firewall_name=firewall_name)
    storage.set_token(TwoFactorToken(first_factor, firewall_name, ["totp"], _NOW))
    build = configurator.registered(TwoFactorAccessListener, qualifier).provider
    http_utils = HttpUtils(HttpFactory())
    return cast(
        "TwoFactorAccessListener",
        build(
            token_storage=storage,
            authentication_required_handler=Answers(),
            event_dispatcher=EventDispatcher(),
            http_utils=http_utils,
            bridge=StarletteHttpFactory(),
            clock=MockClock(datetime.fromtimestamp(_NOW, tz=UTC)),
        ),
    )


async def _requested(listener: TwoFactorAccessListener, path: str) -> RequestEvent:
    event = RequestEvent(a_request(path), {})
    await listener.authenticate(event)
    return event


def test_the_step_is_built_per_request_under_its_firewalls_name() -> None:
    configurator, qualifier = _registered()

    assert qualifier == "main#two_factor_access_listener"
    assert configurator.registered(TwoFactorAccessListener, qualifier).lifetime == "scoped"


def test_the_step_joins_the_firewalls_chain_through_its_contract() -> None:
    configurator, qualifier = _registered()

    assert configurator.aliases == {
        (FirewallListenerInterface, qualifier): (TwoFactorAccessListener, qualifier),
    }


@pytest.mark.parametrize(
    ("firewall_name", "waits"),
    [("main", False), ("plain", True)],
)
async def test_the_step_decides_with_its_firewalls_own_rules(
    firewall_name: str,
    waits: bool,
) -> None:
    event = await _requested(_built(firewall_name), "/inbox")

    assert (event.response is not None) is waits


@pytest.mark.parametrize(
    ("firewall_name", "waits"),
    [("main", False), ("plain", True)],
)
async def test_the_firewalls_logout_path_is_open_to_a_pending_sign_in(
    firewall_name: str,
    waits: bool,
) -> None:
    event = await _requested(_built(firewall_name), "/bye")

    assert (event.response is not None) is waits


async def test_the_step_reads_its_paths_from_the_settings() -> None:
    listener = _built(settings=TwoFactorAuthenticatorConfig(check_path="/verify"))

    event = await _requested(listener, "/verify")

    assert event.response is None


async def test_the_form_names_its_forgery_token_only_when_it_carries_one() -> None:
    listener = _built(settings=TwoFactorAuthenticatorConfig(enable_csrf=True))

    event = await _requested(listener, "/2fa")

    parked = parked_sign_in(event.state)
    assert parked is not None
    assert (parked.form.csrf_token_id, parked.form.logout_path) == ("two_factor", "/bye")


def test_the_step_answers_with_the_firewalls_required_handler() -> None:
    configurator, qualifier = _registered()

    build = configurator.registered(TwoFactorAccessListener, qualifier).provider

    expected = Annotated[
        DefaultAuthenticationRequiredHandler,
        Target("main#two_factor_authentication_required_handler"),
    ]
    assert build.__annotations__["authentication_required_handler"] == expected


def test_the_step_reads_the_applications_clock_when_it_has_one() -> None:
    configurator, qualifier = _registered("main", None, "clock")

    build = configurator.registered(TwoFactorAccessListener, qualifier).provider

    assert build.__annotations__["clock"] is ClockInterface


def test_the_step_reads_the_system_clock_without_the_clock_bundle() -> None:
    configurator, qualifier = _registered()

    build = configurator.registered(TwoFactorAccessListener, qualifier).provider

    assert "clock" not in build.__annotations__


def test_where_users_trust_no_browser_the_step_asks_for_no_manager_of_them() -> None:
    configurator, qualifier = _registered()

    build = configurator.registered(TwoFactorAccessListener, qualifier).provider

    assert "trusted_device_managers" not in build.__annotations__


def _trusting() -> tuple[RecordingConfigurator, str]:
    configurator = RecordingConfigurator()
    qualifier = register_access_listener(
        configurator.as_configurator(),
        with_security(_SECURITY),
        "main",
        TwoFactorAuthenticatorConfig(),
        trusted_devices=True,
    )
    return configurator, qualifier


def test_where_users_may_trust_a_browser_the_step_asks_for_a_locator_of_their_manager() -> None:
    configurator, qualifier = _trusting()

    build = configurator.registered(TwoFactorAccessListener, qualifier).provider

    wanted = ServiceLocator[TrustedDeviceManagerInterface]
    assert build.__annotations__["trusted_device_managers"] == wanted


async def _built_trusting(*, pending: bool) -> OneServiceLocator[TrustedDeviceManagerInterface]:
    """Build the step over a locator of the manager, serve one request, and return the locator."""
    configurator, qualifier = _trusting()
    storage = TokenStorage()
    if pending:
        storage.set_token(TwoFactorToken(a_first_factor_token(), "main", ["totp"], _NOW))
    managers = OneServiceLocator[TrustedDeviceManagerInterface](TrustedDevices().manager)
    build = configurator.registered(TwoFactorAccessListener, qualifier).provider
    listener = cast(
        "TwoFactorAccessListener",
        build(
            token_storage=storage,
            authentication_required_handler=Answers(),
            event_dispatcher=EventDispatcher(),
            http_utils=HttpUtils(HttpFactory()),
            bridge=StarletteHttpFactory(),
            clock=MockClock(datetime.fromtimestamp(_NOW, tz=UTC)),
            trusted_device_managers=managers.as_locator(),
        ),
    )
    if await listener.supports(a_request("/login")):
        _ = await _requested(listener, "/2fa")
    return managers


async def test_a_request_with_no_pending_sign_in_never_builds_the_manager() -> None:
    managers = await _built_trusting(pending=False)

    assert managers.asked == 0


async def test_a_pending_sign_in_builds_the_manager_to_offer_trusting_the_browser() -> None:
    managers = await _built_trusting(pending=True)

    assert managers.asked == 1
