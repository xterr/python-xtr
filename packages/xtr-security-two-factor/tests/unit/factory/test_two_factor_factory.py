"""The factory that builds a firewall's second step from configuration."""

from __future__ import annotations

from typing import Annotated, cast

import pytest
from xtr_clock import ClockInterface
from xtr_dependency_injection import Target
from xtr_event_dispatcher import EventDispatcher
from xtr_http_message.factory import HttpFactory
from xtr_security.bundle import (
    AuthenticatorFactoryInterface,
    FirewallConfig,
    FirewallListenerFactoryInterface,
    SecurityConfig,
)
from xtr_security_core.authentication.token.storage.token_storage import TokenStorage
from xtr_security_http.http_utils import HttpUtils

from tests.support.submissions import a_submission
from tests.support.wiring import NO_PEERS, RecordingConfigurator, with_peers, with_security
from xtr_security_two_factor.authentication.default_authentication_failure_handler import (
    DefaultAuthenticationFailureHandler,
)
from xtr_security_two_factor.authentication.default_authentication_required_handler import (
    DefaultAuthenticationRequiredHandler,
)
from xtr_security_two_factor.authentication.default_authentication_success_handler import (
    DefaultAuthenticationSuccessHandler,
)
from xtr_security_two_factor.authenticator.two_factor_authenticator import TwoFactorAuthenticator
from xtr_security_two_factor.bundle.two_factor_authenticator_config import (
    TwoFactorAuthenticatorConfig,
)
from xtr_security_two_factor.event_listener.authentication_token_listener import (
    AuthenticationTokenListener,
)
from xtr_security_two_factor.event_listener.two_factor_throttling_listener import (
    TwoFactorThrottlingListener,
)
from xtr_security_two_factor.exception import InvalidConfigurationError
from xtr_security_two_factor.factory.two_factor_factory import TwoFactorFactory
from xtr_security_two_factor.firewall.two_factor_access_listener import TwoFactorAccessListener
from xtr_security_two_factor.firewall.two_factor_exception_listener import (
    TwoFactorExceptionListener,
)
from xtr_security_two_factor.provider.two_factor_provider_preparation_listener import (
    TwoFactorProviderPreparationListener,
)


def _created(
    settings: TwoFactorAuthenticatorConfig | None = None,
) -> tuple[RecordingConfigurator, tuple[object, ...]]:
    configurator = RecordingConfigurator()
    keys = TwoFactorFactory().create_authenticator(
        configurator.as_configurator(),
        NO_PEERS,
        "main",
        settings if settings is not None else TwoFactorAuthenticatorConfig(),
        None,
    )
    return configurator, tuple(keys)


def test_it_is_an_authenticator_factory_contributing_firewall_listeners() -> None:
    factory = TwoFactorFactory()

    assert isinstance(factory, AuthenticatorFactoryInterface)
    assert isinstance(factory, FirewallListenerFactoryInterface)


def test_it_builds_the_two_factor_kind_from_its_configuration() -> None:
    factory = TwoFactorFactory()

    assert factory.key == "two_factor"
    assert factory.config_type is TwoFactorAuthenticatorConfig


def test_its_authenticators_run_after_every_first_factor() -> None:
    assert TwoFactorFactory().priority == -100


def test_its_authenticator_is_no_entry_point() -> None:
    assert TwoFactorFactory().entry_point_kind(TwoFactorAuthenticatorConfig()) == "none"


def test_it_adds_the_step_holding_a_pending_sign_in_to_the_firewalls_chain() -> None:
    configurator = RecordingConfigurator()
    security = SecurityConfig(
        firewalls={"main": FirewallConfig(authenticators=(TwoFactorAuthenticatorConfig(),))},
    )

    listeners = TwoFactorFactory().create_listeners(
        configurator.as_configurator(),
        with_security(security),
        "main",
        TwoFactorAuthenticatorConfig(),
    )

    assert listeners == ("main#two_factor_access_listener",)
    assert configurator.registered(TwoFactorAccessListener, listeners[0]).lifetime == "scoped"


def test_the_authenticator_is_registered_under_the_firewalls_name() -> None:
    _, keys = _created()

    assert keys == ((TwoFactorAuthenticator, "main"),)


def test_the_authenticator_is_built_per_request() -> None:
    configurator, _ = _created()

    assert configurator.registered(TwoFactorAuthenticator, "main").lifetime == "scoped"


@pytest.mark.parametrize("clock_active", [True, False], ids=["clock-active", "no-clock"])
def test_the_authenticator_measures_a_pending_sign_in_on_the_applications_clock(
    clock_active: bool,
) -> None:
    configurator = RecordingConfigurator()
    _ = TwoFactorFactory().create_authenticator(
        configurator.as_configurator(),
        with_peers("clock") if clock_active else NO_PEERS,
        "main",
        TwoFactorAuthenticatorConfig(),
        None,
    )

    build = configurator.registered(TwoFactorAuthenticator, "main").provider

    assert (build.__annotations__.get("clock") is ClockInterface) is clock_active


def test_a_firewall_listing_the_step_twice_is_refused_before_anything_is_registered() -> None:
    configurator = RecordingConfigurator()
    step = TwoFactorAuthenticatorConfig()
    security = SecurityConfig(
        firewalls={"main": FirewallConfig(authenticators=(step, TwoFactorAuthenticatorConfig()))},
    )

    with pytest.raises(InvalidConfigurationError, match='"main" lists 2'):
        _ = TwoFactorFactory().create_authenticator(
            configurator.as_configurator(),
            with_security(security),
            "main",
            step,
            None,
        )

    assert configurator.definitions == []


def test_the_authenticator_is_built_over_the_firewalls_settings() -> None:
    configurator, _ = _created(TwoFactorAuthenticatorConfig(check_path="/verify", post_only=False))
    http_utils = HttpUtils(HttpFactory())
    build = configurator.registered(TwoFactorAuthenticator, "main").provider

    authenticator = cast(
        "TwoFactorAuthenticator",
        build(
            token_storage=TokenStorage(),
            event_dispatcher=EventDispatcher(),
            http_utils=http_utils,
            success_handler=DefaultAuthenticationSuccessHandler(
                http_utils,
                "main",
                default_target_path="/",
                always_use_default_target_path=False,
            ),
            failure_handler=DefaultAuthenticationFailureHandler(http_utils, auth_form_path="/2fa"),
            authentication_required_handler=DefaultAuthenticationRequiredHandler(
                http_utils,
                "main",
                auth_form_path="/2fa",
                check_path="/verify",
            ),
        ),
    )

    assert authenticator.supports(a_submission("/verify", method="GET")) is True


def test_the_answers_and_the_listeners_are_registered_with_the_authenticator() -> None:
    configurator, _ = _created()

    keys = [definition.key for definition in configurator.definitions]
    assert (DefaultAuthenticationSuccessHandler, "main#two_factor_success_handler") in keys
    assert (AuthenticationTokenListener, "security.event_dispatcher.main") in keys
    assert (TwoFactorThrottlingListener, "security.event_dispatcher.main") in keys
    assert (TwoFactorExceptionListener, "main#two_factor_exception_listener") in keys
    assert (
        TwoFactorProviderPreparationListener,
        "main#two_factor_provider_preparation_listener",
    ) in keys


@pytest.mark.parametrize(
    ("parameter", "handler_class"),
    [
        ("success_handler", DefaultAuthenticationSuccessHandler),
        ("failure_handler", DefaultAuthenticationFailureHandler),
        ("authentication_required_handler", DefaultAuthenticationRequiredHandler),
    ],
)
def test_the_authenticator_asks_for_each_answer_the_firewall_registered(
    parameter: str,
    handler_class: type,
) -> None:
    configurator, _ = _created()

    build = configurator.registered(TwoFactorAuthenticator, "main").provider

    expected = Annotated[handler_class, Target(f"main#two_factor_{parameter}")]  # ty: ignore[invalid-type-form] -- runtime marker
    assert build.__annotations__[parameter] == expected
