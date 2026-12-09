"""Registering what one firewall's passkey sign-in adds around its authenticator."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

import pytest
from xtr_clock import ClockInterface, MockClock
from xtr_event_dispatcher.bundle import SUBSCRIBER_TAG
from xtr_http_message import ServerRequest
from xtr_lock import LockFactory
from xtr_rate_limiter import InMemoryStorage
from xtr_security.bundle import firewall_dispatcher_name
from xtr_security_http.firewall.firewall_listener_interface import FirewallListenerInterface

from tests.support.locators import OneServiceLocator
from tests.support.wiring import RecordingBuilder, RecordingConfigurator
from xtr_security_webauthn._options_limiter import OptionsLimiter
from xtr_security_webauthn.bundle import OptionsThrottlingConfig, WebauthnAuthenticatorConfig
from xtr_security_webauthn.event_listener.drop_pending_registration_listener import (
    DropPendingRegistrationListener,
)
from xtr_security_webauthn.factory._listener_wiring import (
    register_drop_listener,
    register_options_limiter,
    register_options_listener,
)
from xtr_security_webauthn.firewall.assertion_options_listener import AssertionOptionsListener

if TYPE_CHECKING:
    from tests.support.wiring import RecordedDefinition

_SECRET = "a-throttling-secret-long-enough-0123456789"
_QUALIFIER = "main#webauthn_options_listener"


@final
class _Lowercase:
    """The identifier rule of a user provider folding case."""

    def normalize(self, identifier: str) -> str:
        return identifier.lower()


def _limiter(
    *,
    limit: int = 60,
    lock_active: bool = False,
    clock_active: bool = False,
    decoy_secrets: str | tuple[str, ...] | None = None,
) -> tuple[str | None, RecordedDefinition]:
    configurator = RecordingConfigurator()
    settings = WebauthnAuthenticatorConfig(
        options_throttling=OptionsThrottlingConfig(secret=_SECRET, limit=limit)
    )
    qualifier = register_options_limiter(
        configurator.as_configurator(),
        "main",
        settings,
        decoy_secrets=decoy_secrets,
        lock_active=lock_active,
        clock_active=clock_active,
    )
    return qualifier, configurator.registered(OptionsLimiter, "main")


def _listener(
    settings: WebauthnAuthenticatorConfig, builder: RecordingBuilder | None = None
) -> RecordingConfigurator:
    configurator = RecordingConfigurator()
    qualifier = register_options_listener(
        configurator.as_configurator(),
        (builder or RecordingBuilder()).as_builder(),
        "main",
        settings,
        "main",
        clock_active=False,
    )
    assert qualifier == _QUALIFIER
    return configurator


def test_options_counted_by_no_one_register_no_count() -> None:
    configurator = RecordingConfigurator()
    settings = WebauthnAuthenticatorConfig(options_throttling=None)

    qualifier = register_options_limiter(
        configurator.as_configurator(),
        "main",
        settings,
        decoy_secrets=None,
        lock_active=True,
        clock_active=True,
    )

    assert qualifier is None
    assert configurator.definitions == []


def test_the_count_is_the_firewall_s_its_secret_handed_over_as_written() -> None:
    decoy_secrets = ("a-decoy-secret-of-its-own-long-enough-0123456",)
    qualifier, definition = _limiter(decoy_secrets=decoy_secrets)

    assert qualifier == "main"
    assert definition.arguments == {"secret": _SECRET, "decoy_secrets": decoy_secrets}
    assert set(definition.parameters) == {"storage", "secret", "decoy_secrets"}


def test_the_lock_and_the_clock_are_asked_for_only_with_their_bundles_active() -> None:
    _, definition = _limiter(lock_active=True, clock_active=True)

    assert definition.parameters["lock_factory"] is LockFactory
    assert definition.parameters["clock"] is ClockInterface


@pytest.mark.anyio
async def test_the_count_built_lets_a_client_ask_up_to_the_limit() -> None:
    _, definition = _limiter(limit=1)
    clock = MockClock()
    limiter = definition.provider(InMemoryStorage(clock), _SECRET, None, clock=clock)
    request = ServerRequest("POST", "https://testserver/", server_params={"client": ("::1", 1)})

    assert isinstance(limiter, OptionsLimiter)
    assert await limiter.consume(request) == 0
    assert await limiter.consume(request) > 0


def test_the_options_listener_joins_the_firewall_s_chain_built_per_request() -> None:
    configurator = _listener(WebauthnAuthenticatorConfig())

    definition = configurator.registered(AssertionOptionsListener, _QUALIFIER)
    assert definition.lifetime == "scoped"
    assert configurator.aliases[(FirewallListenerInterface, _QUALIFIER)] == (
        AssertionOptionsListener,
        _QUALIFIER,
    )
    assert "identifier_normalizer" not in definition.parameters
    assert "clock" not in definition.parameters


def test_an_identifier_rule_named_is_registered_and_asked_for_by_its_class() -> None:
    configurator = _listener(WebauthnAuthenticatorConfig(identifier_normalizer=_Lowercase))

    definition = configurator.registered(AssertionOptionsListener, _QUALIFIER)
    assert configurator.types() == [_Lowercase, AssertionOptionsListener]
    assert definition.parameters["identifier_normalizer"] is _Lowercase


def test_an_identifier_rule_the_application_registered_is_left_as_it_is() -> None:
    settings = WebauthnAuthenticatorConfig(identifier_normalizer=_Lowercase)

    configurator = _listener(settings, RecordingBuilder(registered=(_Lowercase,)))

    assert configurator.types() == [AssertionOptionsListener]


def test_the_options_listener_built_answers_the_firewall_s_options_path() -> None:
    settings = WebauthnAuthenticatorConfig(options_path="/passkey/options", realm="staff")
    configurator = _listener(settings)
    nothing = OneServiceLocator(object()).as_locator()

    built = configurator.registered(AssertionOptionsListener, _QUALIFIER).provider(
        object(), object(), object(), nothing, nothing, nothing, nothing, nothing, nothing
    )

    assert isinstance(built, AssertionOptionsListener)
    assert (built._options_path, built._realm, built._options_limiter) == (
        "/passkey/options",
        "staff",
        "main",
    )


def test_the_drop_of_pending_registrations_subscribes_on_the_firewall_s_own_dispatcher() -> None:
    configurator = RecordingConfigurator()
    dispatcher = firewall_dispatcher_name("main")

    register_drop_listener(configurator.as_configurator(), "main")

    definition = configurator.registered(DropPendingRegistrationListener, dispatcher)
    assert definition.tags == [(SUBSCRIBER_TAG, {"dispatcher": dispatcher})]
