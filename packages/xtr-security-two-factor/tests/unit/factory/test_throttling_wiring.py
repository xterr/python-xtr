"""Registering the listener that counts the codes one firewall's second step checks."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, cast

import pytest
from xtr_clock import ClockInterface, MockClock
from xtr_event_dispatcher import EventDispatcher
from xtr_event_dispatcher.bundle import SUBSCRIBER_TAG
from xtr_lock import LockFactory
from xtr_rate_limiter import InMemoryStorage
from xtr_security_core.exception import TooManyLoginAttemptsAuthenticationError
from xtr_security_http.event.check_passport_event import CheckPassportEvent

from tests.support.logins import FirstFactorAuthenticator
from tests.support.sign_in import a_first_factor_token, a_passport
from tests.support.wiring import RecordingConfigurator
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authenticator.passport.credentials.two_factor_code_credentials import (
    TwoFactorCodeCredentials,
)
from xtr_security_two_factor.bundle import TwoFactorAuthenticatorConfig, TwoFactorThrottlingConfig
from xtr_security_two_factor.event_listener.two_factor_throttling_listener import (
    TwoFactorThrottlingListener,
)
from xtr_security_two_factor.exception import InvalidConfigurationError
from xtr_security_two_factor.factory._throttling_wiring import register_throttling

if TYPE_CHECKING:
    from xtr_rate_limiter.storage.storage_interface import StorageInterface

pytestmark = pytest.mark.anyio

#: What the counting keys of these tests are derived with: 32 bytes and more.
_SECRET = "a-throttling-secret-of-32-bytes-at-least"

#: The dispatcher of the firewall of these tests, and the key its listener is registered under.
_DISPATCHER = "security.event_dispatcher.main"

_NOW = 1_700_000_000


def _registered(
    settings: TwoFactorAuthenticatorConfig | None = None,
    *,
    firewall_name: str = "main",
    context_key: str = "main",
    lock_active: bool = False,
    clock_active: bool = False,
) -> RecordingConfigurator:
    configurator = RecordingConfigurator()
    register_throttling(
        configurator.as_configurator(),
        firewall_name,
        settings
        if settings is not None
        else TwoFactorAuthenticatorConfig(throttling=TwoFactorThrottlingConfig(secret=_SECRET)),
        context_key=context_key,
        lock_active=lock_active,
        clock_active=clock_active,
    )
    return configurator


def _built(
    settings: TwoFactorAuthenticatorConfig,
    *,
    firewall_name: str = "main",
    context_key: str = "main",
    storage: StorageInterface | None = None,
) -> TwoFactorThrottlingListener:
    build = (
        _registered(settings, firewall_name=firewall_name, context_key=context_key)
        .registered(TwoFactorThrottlingListener, f"security.event_dispatcher.{firewall_name}")
        .provider
    )
    clock = MockClock(datetime.fromtimestamp(_NOW, tz=UTC))
    return cast(
        "TwoFactorThrottlingListener",
        build(
            storage=storage if storage is not None else InMemoryStorage(clock),
            clock=clock,
            firewall_dispatcher=EventDispatcher(),
        ),
    )


def _code() -> CheckPassportEvent:
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp"], _NOW)
    passport = a_passport(pending.get_user(), methods=())
    _ = passport.add_badge(TwoFactorCodeCredentials(pending, "123456"))
    return CheckPassportEvent(FirstFactorAuthenticator(), passport)


def test_the_listener_subscribes_on_the_firewalls_own_dispatcher() -> None:
    definition = _registered().registered(TwoFactorThrottlingListener, _DISPATCHER)

    assert definition.tags == [(SUBSCRIBER_TAG, {"dispatcher": _DISPATCHER})]


def test_the_listener_is_kept_by_its_dispatcher_once_built() -> None:
    definition = _registered().registered(TwoFactorThrottlingListener, _DISPATCHER)

    assert definition.lifetime == "singleton"


def test_no_code_is_counted_when_the_throttling_is_off() -> None:
    configurator = _registered(TwoFactorAuthenticatorConfig(throttling=None))

    assert configurator.definitions == []


async def test_the_codes_count_under_the_configured_limit() -> None:
    throttling = TwoFactorThrottlingConfig(secret=_SECRET, limit=1)
    listener = _built(TwoFactorAuthenticatorConfig(throttling=throttling))
    await listener.check_passport(_code())

    with pytest.raises(TooManyLoginAttemptsAuthenticationError):
        await listener.check_passport(_code())


async def test_firewalls_sharing_a_security_context_count_under_one_limit() -> None:
    settings = TwoFactorAuthenticatorConfig(
        throttling=TwoFactorThrottlingConfig(secret=_SECRET, limit=1),
    )
    storage = InMemoryStorage(MockClock(datetime.fromtimestamp(_NOW, tz=UTC)))
    main = _built(settings, firewall_name="main", context_key="shared", storage=storage)
    admin = _built(settings, firewall_name="admin", context_key="shared", storage=storage)
    await main.check_passport(_code())

    with pytest.raises(TooManyLoginAttemptsAuthenticationError):
        await admin.check_passport(_code())


async def test_firewalls_of_their_own_security_contexts_count_apart() -> None:
    settings = TwoFactorAuthenticatorConfig(
        throttling=TwoFactorThrottlingConfig(secret=_SECRET, limit=1),
    )
    storage = InMemoryStorage(MockClock(datetime.fromtimestamp(_NOW, tz=UTC)))
    main = _built(settings, firewall_name="main", context_key="main", storage=storage)
    admin = _built(settings, firewall_name="admin", context_key="admin", storage=storage)
    await main.check_passport(_code())

    await admin.check_passport(_code())


def test_a_missing_secret_is_refused_when_the_listener_is_first_asked_for() -> None:
    with pytest.raises(InvalidConfigurationError, match=r"throttling\.secret"):
        _ = _built(TwoFactorAuthenticatorConfig())


@pytest.mark.parametrize("lock_active", [True, False], ids=["lock-active", "no-lock"])
def test_the_limit_locks_through_the_lock_bundle_when_it_is_active(lock_active: bool) -> None:
    build = (
        _registered(lock_active=lock_active)
        .registered(TwoFactorThrottlingListener, _DISPATCHER)
        .provider
    )

    assert (build.__annotations__.get("lock_factory") is LockFactory) is lock_active


@pytest.mark.parametrize("clock_active", [True, False], ids=["clock-active", "no-clock"])
def test_the_codes_are_counted_on_the_applications_clock_when_it_has_one(
    clock_active: bool,
) -> None:
    build = (
        _registered(clock_active=clock_active)
        .registered(TwoFactorThrottlingListener, _DISPATCHER)
        .provider
    )

    assert (build.__annotations__.get("clock") is ClockInterface) is clock_active
