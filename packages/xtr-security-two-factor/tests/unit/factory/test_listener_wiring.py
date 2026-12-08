"""Registering the listeners one firewall's second step adds to its login."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import cast

import pytest
from xtr_clock import MockClock
from xtr_dependency_injection import ServiceLocator
from xtr_event_dispatcher import EventDispatcher
from xtr_event_dispatcher.bundle import SUBSCRIBER_TAG
from xtr_password_hasher import PlaintextPasswordHasher
from xtr_security_http.event.authentication_token_created_event import (
    AuthenticationTokenCreatedEvent,
)
from xtr_security_http.event.check_passport_event import CheckPassportEvent

from tests.support.logins import FirstFactorAuthenticator
from tests.support.providers import FakeProvider
from tests.support.sign_in import a_first_factor_token, a_passport, a_request, a_user
from tests.support.trusted_devices import TrustedDevices
from tests.support.wiring import OneServiceLocator, RecordingConfigurator
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authentication.token.two_factor_token_factory import (
    TwoFactorTokenFactory,
)
from xtr_security_two_factor.authentication_context_factory import AuthenticationContextFactory
from xtr_security_two_factor.authenticator.passport.credentials.two_factor_code_credentials import (
    TwoFactorCodeCredentials,
)
from xtr_security_two_factor.backup_code.backup_code_manager import BackupCodeManager
from xtr_security_two_factor.condition.two_factor_condition_registry import (
    TwoFactorConditionRegistry,
)
from xtr_security_two_factor.event_listener.authentication_success_event_suppressor import (
    AuthenticationSuccessEventSuppressor,
)
from xtr_security_two_factor.event_listener.authentication_token_listener import (
    AuthenticationTokenListener,
)
from xtr_security_two_factor.event_listener.check_backup_code_listener import (
    CheckBackupCodeListener,
)
from xtr_security_two_factor.event_listener.check_two_factor_code_listener import (
    CheckTwoFactorCodeListener,
)
from xtr_security_two_factor.event_listener.re_authentication_listener import (
    ReAuthenticationListener,
)
from xtr_security_two_factor.event_listener.suppress_remember_me_listener import (
    SuppressRememberMeListener,
)
from xtr_security_two_factor.event_listener.trusted_device_listener import TrustedDeviceListener
from xtr_security_two_factor.factory._listener_wiring import register_listeners
from xtr_security_two_factor.provider.two_factor_provider_decider import (
    TwoFactorProviderDecider,
)
from xtr_security_two_factor.provider.two_factor_provider_initiator import (
    TwoFactorProviderInitiator,
)
from xtr_security_two_factor.provider.two_factor_provider_registry import (
    TwoFactorProviderRegistry,
)
from xtr_security_two_factor.repository.in_memory.backup_code_repository import (
    BackupCodeRepository,
)
from xtr_security_two_factor.trusted_device.trusted_device_manager_interface import (
    TrustedDeviceManagerInterface,
)

#: The listeners the step adds to a firewall's login.
_LISTENERS = (
    AuthenticationTokenListener,
    AuthenticationSuccessEventSuppressor,
    SuppressRememberMeListener,
    ReAuthenticationListener,
    CheckTwoFactorCodeListener,
)


def _registered(
    *firewall_names: str,
    realm: str = "default",
    backup_codes: bool = False,
    trusted_devices: bool = False,
) -> RecordingConfigurator:
    configurator = RecordingConfigurator()
    for firewall_name in firewall_names:
        register_listeners(
            configurator.as_configurator(),
            firewall_name,
            realm,
            backup_codes=backup_codes,
            trusted_devices=trusted_devices,
        )
    return configurator


@pytest.mark.parametrize("listener_class", _LISTENERS)
def test_each_listener_subscribes_on_the_firewalls_own_dispatcher(listener_class: type) -> None:
    definition = _registered("main").registered(listener_class, "security.event_dispatcher.main")

    assert definition.tags == [(SUBSCRIBER_TAG, {"dispatcher": "security.event_dispatcher.main"})]


@pytest.mark.parametrize("listener_class", _LISTENERS)
def test_each_listener_is_kept_by_its_dispatcher_once_built(listener_class: type) -> None:
    definition = _registered("main").registered(listener_class, "security.event_dispatcher.main")

    assert definition.lifetime == "singleton"


def test_each_firewall_gets_listeners_of_its_own() -> None:
    configurator = _registered("main", "admin")

    assert [definition.key for definition in configurator.definitions] == [
        (listener_class, f"security.event_dispatcher.{firewall_name}")
        for firewall_name in ("main", "admin")
        for listener_class in _LISTENERS
    ]


@pytest.mark.anyio
async def test_the_token_listener_starts_the_step_for_its_own_firewall() -> None:
    configurator = _registered("admin", realm="staff")
    build = configurator.registered(
        AuthenticationTokenListener,
        "security.event_dispatcher.admin",
    ).provider
    provider = FakeProvider()
    listener = cast(
        "AuthenticationTokenListener",
        build(
            two_factor_condition_registry=TwoFactorConditionRegistry([], EventDispatcher()),
            two_factor_provider_initiator=TwoFactorProviderInitiator(
                TwoFactorProviderRegistry({"totp": provider}),
                TwoFactorTokenFactory(MockClock(datetime(2026, 1, 1, tzinfo=UTC))),
                TwoFactorProviderDecider(),
            ),
            authentication_context_factory=AuthenticationContextFactory(),
        ),
    )
    first_factor = a_first_factor_token(firewall_name="admin")
    event = AuthenticationTokenCreatedEvent(
        first_factor,
        a_passport(first_factor.get_user()),
        a_request("/login"),
    )

    await listener.on_authentication_token_created(event)

    pending = event.get_authenticated_token()
    assert isinstance(pending, TwoFactorToken)
    assert pending.get_firewall_name() == "admin"
    assert provider.realms == ["staff"]


def test_the_code_listener_is_built_over_the_providers_and_the_main_dispatcher() -> None:
    configurator = _registered("main")
    build = configurator.registered(
        CheckTwoFactorCodeListener,
        "security.event_dispatcher.main",
    ).provider

    listener = build(
        provider_registry=TwoFactorProviderRegistry({}),
        event_dispatcher=EventDispatcher(),
    )

    assert isinstance(listener, CheckTwoFactorCodeListener)


@pytest.mark.anyio
async def test_the_code_listener_checks_codes_in_the_firewalls_realm() -> None:
    provider = FakeProvider()
    build = (
        _registered("main", realm="staff")
        .registered(CheckTwoFactorCodeListener, "security.event_dispatcher.main")
        .provider
    )
    listener = cast(
        "CheckTwoFactorCodeListener",
        build(
            provider_registry=TwoFactorProviderRegistry({"totp": provider}),
            event_dispatcher=EventDispatcher(),
        ),
    )
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000)
    pending.set_two_factor_provider_prepared("totp")
    passport = a_passport(a_user(), methods=())
    _ = passport.add_badge(TwoFactorCodeCredentials(pending, "123456"))

    await listener.check_passport(CheckPassportEvent(FirstFactorAuthenticator(), passport))

    assert provider.realms == ["staff"]


def test_no_backup_code_is_accepted_unless_the_deployment_offers_them() -> None:
    keys = [definition.key for definition in _registered("main").definitions]

    assert (CheckBackupCodeListener, "security.event_dispatcher.main") not in keys


def test_backup_codes_offered_are_accepted_on_the_firewalls_own_dispatcher() -> None:
    definition = _registered("main", backup_codes=True).registered(
        CheckBackupCodeListener,
        "security.event_dispatcher.main",
    )

    assert definition.tags == [(SUBSCRIBER_TAG, {"dispatcher": "security.event_dispatcher.main"})]


@pytest.mark.anyio
async def test_the_backup_code_listener_reads_the_codes_in_the_firewalls_realm() -> None:
    manager = BackupCodeManager(BackupCodeRepository(), PlaintextPasswordHasher())
    codes = await manager.generate(a_user(), realm="staff")
    build = (
        _registered("main", realm="staff", backup_codes=True)
        .registered(CheckBackupCodeListener, "security.event_dispatcher.main")
        .provider
    )
    listener = cast(
        "CheckBackupCodeListener",
        build(backup_code_manager=manager, event_dispatcher=EventDispatcher()),
    )
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000)
    passport = a_passport(a_user(), methods=())
    credentials = TwoFactorCodeCredentials(pending, codes[0])
    _ = passport.add_badge(credentials)

    await listener.check_passport(CheckPassportEvent(FirstFactorAuthenticator(), passport))

    assert credentials.is_resolved()


def test_no_browser_is_trusted_unless_the_deployment_lets_users_trust_one() -> None:
    keys = [definition.key for definition in _registered("main").definitions]

    assert (TrustedDeviceListener, "security.event_dispatcher.main") not in keys


def test_trusted_browsers_are_trusted_on_the_firewalls_own_dispatcher() -> None:
    definition = _registered("main", trusted_devices=True).registered(
        TrustedDeviceListener,
        "security.event_dispatcher.main",
    )

    assert definition.tags == [(SUBSCRIBER_TAG, {"dispatcher": "security.event_dispatcher.main"})]
    wanted = ServiceLocator[TrustedDeviceManagerInterface]
    assert definition.provider.__annotations__["trusted_device_managers"] == wanted


def test_the_trusting_listener_is_built_without_building_the_manager() -> None:
    build = (
        _registered("main", realm="staff", trusted_devices=True)
        .registered(TrustedDeviceListener, "security.event_dispatcher.main")
        .provider
    )
    managers = OneServiceLocator[TrustedDeviceManagerInterface](TrustedDevices().manager)

    listener = build(trusted_device_managers=managers.as_locator())

    assert isinstance(listener, TrustedDeviceListener)
    assert managers.asked == 0
