"""Registering the listeners one firewall's second step adds to the application's lifecycle."""

from __future__ import annotations

from typing import Annotated, cast

import pytest
from xtr_dependency_injection import Target
from xtr_event_dispatcher import EventDispatcher
from xtr_event_dispatcher.bundle import SUBSCRIBER_TAG
from xtr_http_kernel import ExceptionEvent
from xtr_http_kernel.bridge import StarletteHttpFactory
from xtr_security_core.exception import AccessDeniedError
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.answers import OWED, Answers
from tests.support.sign_in import a_first_factor_token, a_request
from tests.support.wiring import RecordingConfigurator
from xtr_security_two_factor._parked_sign_in import ParkedSignIn, park_sign_in
from xtr_security_two_factor.authentication.default_authentication_required_handler import (
    DefaultAuthenticationRequiredHandler,
)
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.bundle.two_factor_authenticator_config import (
    TwoFactorAuthenticatorConfig,
)
from xtr_security_two_factor.decorator.two_factor_form_context import TwoFactorFormContext
from xtr_security_two_factor.event import TwoFactorAuthenticationRequiredEvent
from xtr_security_two_factor.factory._kernel_listener_wiring import (
    PREPARATION_LISTENERS,
    register_kernel_listeners,
)
from xtr_security_two_factor.firewall.two_factor_exception_listener import (
    TwoFactorExceptionListener,
)
from xtr_security_two_factor.provider._preparation_asks import take_asked_preparation
from xtr_security_two_factor.provider.two_factor_provider_preparation_listener import (
    TwoFactorProviderPreparationListener,
)

pytestmark = pytest.mark.anyio

#: How the required handler of these tests is asked for.
_REQUIRED = Annotated[
    DefaultAuthenticationRequiredHandler,
    Target("main#two_factor_authentication_required_handler"),
]

#: Each listener registered, under the qualifier it is registered with.
_LISTENERS = (
    (TwoFactorExceptionListener, "main#two_factor_exception_listener"),
    (TwoFactorProviderPreparationListener, "main#two_factor_provider_preparation_listener"),
)


def _registered(settings: TwoFactorAuthenticatorConfig | None = None) -> RecordingConfigurator:
    configurator = RecordingConfigurator()
    register_kernel_listeners(
        configurator.as_configurator(),
        "main",
        settings if settings is not None else TwoFactorAuthenticatorConfig(),
        authentication_required_handler=_REQUIRED,
    )
    return configurator


@pytest.mark.parametrize(("listener_class", "qualifier"), _LISTENERS)
def test_each_listener_subscribes_on_the_main_dispatcher(
    listener_class: type,
    qualifier: str,
) -> None:
    definition = _registered().registered(listener_class, qualifier)

    assert definition.tags == [(SUBSCRIBER_TAG, {})]


@pytest.mark.parametrize(("listener_class", "qualifier"), _LISTENERS)
def test_each_listener_is_kept_by_the_dispatcher_once_built(
    listener_class: type,
    qualifier: str,
) -> None:
    assert _registered().registered(listener_class, qualifier).lifetime == "singleton"


def test_the_preparing_listener_is_scanned_in() -> None:
    assert _registered().loaded == [PREPARATION_LISTENERS]


def test_the_answer_to_a_denial_is_the_firewalls_required_handler() -> None:
    build = _registered().registered(*_LISTENERS[0]).provider

    assert build.__annotations__["required_handler"] == _REQUIRED


async def test_the_answer_to_a_denial_is_the_firewalls_own() -> None:
    build = _registered().registered(*_LISTENERS[0]).provider
    listener = cast(
        "TwoFactorExceptionListener",
        build(
            required_handler=Answers(),
            event_dispatcher=EventDispatcher(),
            bridge=StarletteHttpFactory(),
        ),
    )
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000)
    bag: dict[str, object] = {}
    park_sign_in(
        bag,
        ParkedSignIn(
            pending,
            TwoFactorFormContext(
                firewall_name="main",
                provider_name="totp",
                other_provider_names=(),
                auth_code_parameter_name="_auth_code",
                trusted_parameter_name="_trusted",
                csrf_parameter_name="_csrf_token",
                csrf_token_id=None,
                check_path="/2fa_check",
                logout_path=None,
            ),
            realm="default",
            auth_form_path="/2fa",
        ),
    )
    event = ExceptionEvent(a_request("/admin"), bag, AccessDeniedError())

    await listener.on_kernel_exception(event)

    assert event.response is not None
    assert event.response.status_code == OWED


@pytest.mark.parametrize("prepare_on_access_denied", [True, False])
def test_the_moments_asking_for_a_preparation_are_the_firewalls_own(
    prepare_on_access_denied: bool,
) -> None:
    settings = TwoFactorAuthenticatorConfig(prepare_on_access_denied=prepare_on_access_denied)
    build = _registered(settings).registered(*_LISTENERS[1]).provider
    listener = cast("TwoFactorProviderPreparationListener", build())
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000)
    bag: dict[str, object] = {}
    request = a_request().with_attribute(SecurityRequestAttributes.STATE_BAG, bag)

    listener.on_access_denied(TwoFactorAuthenticationRequiredEvent(request, pending, "main"))

    asked = take_asked_preparation(bag)
    assert (asked is not None and asked.token is pending) is prepare_on_access_denied


def test_the_preparations_asked_carry_the_firewalls_realm() -> None:
    settings = TwoFactorAuthenticatorConfig(prepare_on_access_denied=True, realm="staff")
    build = _registered(settings).registered(*_LISTENERS[1]).provider
    listener = cast("TwoFactorProviderPreparationListener", build())
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000)
    bag: dict[str, object] = {}
    request = a_request().with_attribute(SecurityRequestAttributes.STATE_BAG, bag)

    listener.on_access_denied(TwoFactorAuthenticationRequiredEvent(request, pending, "main"))

    asked = take_asked_preparation(bag)
    assert asked is not None
    assert asked.realm == "staff"
