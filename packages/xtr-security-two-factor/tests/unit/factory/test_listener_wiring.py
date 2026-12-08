"""Registering the listeners one firewall's second step adds to its login."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import cast

import pytest
from xtr_clock import MockClock
from xtr_event_dispatcher import EventDispatcher
from xtr_event_dispatcher.bundle import SUBSCRIBER_TAG
from xtr_security_http.event.authentication_token_created_event import (
    AuthenticationTokenCreatedEvent,
)

from tests.support.providers import FakeProvider
from tests.support.sign_in import a_first_factor_token, a_passport, a_request
from tests.support.wiring import RecordingConfigurator
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authentication.token.two_factor_token_factory import (
    TwoFactorTokenFactory,
)
from xtr_security_two_factor.authentication_context_factory import AuthenticationContextFactory
from xtr_security_two_factor.condition.two_factor_condition_registry import (
    TwoFactorConditionRegistry,
)
from xtr_security_two_factor.event_listener.authentication_success_event_suppressor import (
    AuthenticationSuccessEventSuppressor,
)
from xtr_security_two_factor.event_listener.authentication_token_listener import (
    AuthenticationTokenListener,
)
from xtr_security_two_factor.event_listener.check_two_factor_code_listener import (
    CheckTwoFactorCodeListener,
)
from xtr_security_two_factor.event_listener.suppress_remember_me_listener import (
    SuppressRememberMeListener,
)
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

#: The listeners the step adds to a firewall's login.
_LISTENERS = (
    AuthenticationTokenListener,
    AuthenticationSuccessEventSuppressor,
    SuppressRememberMeListener,
    CheckTwoFactorCodeListener,
)


def _registered(*firewall_names: str) -> RecordingConfigurator:
    configurator = RecordingConfigurator()
    for firewall_name in firewall_names:
        register_listeners(configurator.as_configurator(), firewall_name)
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
    configurator = _registered("admin")
    build = configurator.registered(
        AuthenticationTokenListener,
        "security.event_dispatcher.admin",
    ).provider
    listener = cast(
        "AuthenticationTokenListener",
        build(
            two_factor_condition_registry=TwoFactorConditionRegistry([], EventDispatcher()),
            two_factor_provider_initiator=TwoFactorProviderInitiator(
                TwoFactorProviderRegistry({"totp": FakeProvider()}),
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
