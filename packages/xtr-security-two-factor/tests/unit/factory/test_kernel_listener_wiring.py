"""Registering the listeners one firewall's second step adds to the application's lifecycle."""

from __future__ import annotations

from typing import cast

import pytest
from xtr_event_dispatcher.bundle import SUBSCRIBER_TAG
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.answers import Answers
from tests.support.sign_in import a_first_factor_token, a_request
from tests.support.wiring import RecordingConfigurator
from xtr_security_two_factor.authentication.authentication_required_handler_interface import (
    AuthenticationRequiredHandlerInterface,
)
from xtr_security_two_factor.authentication.default_authentication_required_handler import (
    DefaultAuthenticationRequiredHandler,
)
from xtr_security_two_factor.authentication.json_authentication_required_handler import (
    JsonAuthenticationRequiredHandler,
)
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.bundle.two_factor_authenticator_config import (
    TwoFactorAuthenticatorConfig,
)
from xtr_security_two_factor.event import TwoFactorAuthenticationRequiredEvent
from xtr_security_two_factor.factory._kernel_listener_wiring import (
    PREPARATION_LISTENERS,
    REQUIRED_ANSWERS,
    register_kernel_listeners,
)
from xtr_security_two_factor.provider._preparation_asks import take_asked_preparation
from xtr_security_two_factor.provider.two_factor_provider_preparation_listener import (
    TwoFactorProviderPreparationListener,
)

pytestmark = pytest.mark.anyio

#: The preparation listener, under the qualifier it is registered with.
_PREPARATION = (
    TwoFactorProviderPreparationListener,
    "main#two_factor_provider_preparation_listener",
)


def _registered(settings: TwoFactorAuthenticatorConfig | None = None) -> RecordingConfigurator:
    configurator = RecordingConfigurator()
    register_kernel_listeners(
        configurator.as_configurator(),
        "main",
        settings if settings is not None else TwoFactorAuthenticatorConfig(),
    )
    return configurator


def test_the_preparation_listener_subscribes_on_the_main_dispatcher() -> None:
    definition = _registered().registered(*_PREPARATION)

    assert definition.tags == [(SUBSCRIBER_TAG, {})]
    assert definition.lifetime == "singleton"


def test_the_listeners_filled_per_call_are_scanned_in() -> None:
    assert _registered().loaded == [PREPARATION_LISTENERS, REQUIRED_ANSWERS]


@pytest.mark.parametrize(
    ("json", "default"),
    [(False, DefaultAuthenticationRequiredHandler), (True, JsonAuthenticationRequiredHandler)],
)
def test_the_answer_to_a_denial_reaches_the_firewall_s_default_required_handler(
    json: bool,
    default: type,
) -> None:
    aliases = _registered(TwoFactorAuthenticatorConfig(json=json)).aliases

    assert aliases[(AuthenticationRequiredHandlerInterface, "main#two_factor_required_answer")] == (
        default,
        "main#two_factor_authentication_required_handler",
    )


def test_the_answer_to_a_denial_reaches_the_application_s_own_required_handler() -> None:
    aliases = _registered(
        TwoFactorAuthenticatorConfig(authentication_required_handler=Answers)
    ).aliases

    assert aliases[(AuthenticationRequiredHandlerInterface, "main#two_factor_required_answer")] == (
        Answers,
        None,
    )


@pytest.mark.parametrize("prepare_on_access_denied", [True, False])
def test_the_moments_asking_for_a_preparation_are_the_firewalls_own(
    prepare_on_access_denied: bool,
) -> None:
    settings = TwoFactorAuthenticatorConfig(prepare_on_access_denied=prepare_on_access_denied)
    build = _registered(settings).registered(*_PREPARATION).provider
    listener = cast("TwoFactorProviderPreparationListener", build())
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000)
    bag: dict[str, object] = {}
    request = a_request().with_attribute(SecurityRequestAttributes.STATE_BAG, bag)

    listener.on_access_denied(TwoFactorAuthenticationRequiredEvent(request, pending, "main"))

    asked = take_asked_preparation(bag)
    assert (asked is not None and asked.token is pending) is prepare_on_access_denied


def test_the_preparations_asked_carry_the_firewalls_realm() -> None:
    settings = TwoFactorAuthenticatorConfig(prepare_on_access_denied=True, realm="staff")
    build = _registered(settings).registered(*_PREPARATION).provider
    listener = cast("TwoFactorProviderPreparationListener", build())
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000)
    bag: dict[str, object] = {}
    request = a_request().with_attribute(SecurityRequestAttributes.STATE_BAG, bag)

    listener.on_access_denied(TwoFactorAuthenticationRequiredEvent(request, pending, "main"))

    asked = take_asked_preparation(bag)
    assert asked is not None
    assert asked.realm == "staff"
