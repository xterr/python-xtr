"""The factory that builds a firewall's second step from configuration."""

from __future__ import annotations

from typing import Annotated, cast

import pytest
from xtr_clock import ClockInterface, MockClock
from xtr_dependency_injection import Target
from xtr_event_dispatcher import EventDispatcher
from xtr_http_message.factory import HttpFactory
from xtr_rate_limiter import InMemoryStorage
from xtr_security.bundle import (
    AuthenticatorFactoryInterface,
    FirewallConfig,
    FirewallListenerFactoryInterface,
    SecurityConfig,
)
from xtr_security_core.authentication.token.storage.token_storage import TokenStorage
from xtr_security_core.exception import TooManyLoginAttemptsAuthenticationError
from xtr_security_http.event.check_passport_event import CheckPassportEvent
from xtr_security_http.http_utils import HttpUtils

from tests.support.logins import FirstFactorAuthenticator
from tests.support.sign_in import a_first_factor_token, a_passport
from tests.support.submissions import a_submission
from tests.support.wiring import RecordingConfigurator, with_security
from xtr_security_two_factor._two_factor_firewall import TwoFactorFirewall
from xtr_security_two_factor.authentication.authentication_required_handler_interface import (
    AuthenticationRequiredHandlerInterface,
)
from xtr_security_two_factor.authentication.default_authentication_failure_handler import (
    DefaultAuthenticationFailureHandler,
)
from xtr_security_two_factor.authentication.default_authentication_required_handler import (
    DefaultAuthenticationRequiredHandler,
)
from xtr_security_two_factor.authentication.default_authentication_success_handler import (
    DefaultAuthenticationSuccessHandler,
)
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authenticator.passport.credentials.two_factor_code_credentials import (
    TwoFactorCodeCredentials,
)
from xtr_security_two_factor.authenticator.two_factor_authenticator import TwoFactorAuthenticator
from xtr_security_two_factor.bundle.two_factor_authenticator_config import (
    TwoFactorAuthenticatorConfig,
)
from xtr_security_two_factor.bundle.two_factor_throttling_config import (
    TwoFactorThrottlingConfig,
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
from xtr_security_two_factor.provider.two_factor_provider_preparation_listener import (
    TwoFactorProviderPreparationListener,
)

#: What the code counts of these tests are keyed with: 32 bytes and more.
_SECRET = "a-throttling-secret-of-32-bytes-at-least"


def _security_of(settings: TwoFactorAuthenticatorConfig) -> SecurityConfig:
    """Return a configuration whose one firewall, ``main``, runs the step as ``settings`` say."""
    return SecurityConfig(firewalls={"main": FirewallConfig(authenticators=(settings,))})


def _created(
    settings: TwoFactorAuthenticatorConfig | None = None,
) -> tuple[RecordingConfigurator, tuple[object, ...]]:
    configurator = RecordingConfigurator()
    settings = settings if settings is not None else TwoFactorAuthenticatorConfig()
    keys = TwoFactorFactory().create_authenticator(
        configurator.as_configurator(),
        with_security(_security_of(settings)),
        "main",
        settings,
        None,
    )
    return configurator, tuple(keys)


def _counting_listeners(
    main_context_key: str | None,
    admin_context_key: str | None,
) -> tuple[TwoFactorThrottlingListener, TwoFactorThrottlingListener]:
    """Build the code counts of ``main`` and ``admin``, each in the context named, over one store.

    Each firewall lets one code through.
    """
    settings = TwoFactorAuthenticatorConfig(
        throttling=TwoFactorThrottlingConfig(secret=_SECRET, limit=1),
    )
    security = SecurityConfig(
        firewalls={
            name: FirewallConfig(authenticators=(settings,), context_key=context_key)
            for name, context_key in (("main", main_context_key), ("admin", admin_context_key))
        },
    )
    configurator = RecordingConfigurator()
    for name in ("main", "admin"):
        _ = TwoFactorFactory().create_authenticator(
            configurator.as_configurator(),
            with_security(security),
            name,
            settings,
            None,
        )
    clock = MockClock()
    storage = InMemoryStorage(clock)
    main, admin = (
        cast(
            "TwoFactorThrottlingListener",
            configurator.registered(
                TwoFactorThrottlingListener,
                f"security.event_dispatcher.{name}",
            ).provider(storage=storage, clock=clock, firewall_dispatcher=EventDispatcher()),
        )
        for name in ("main", "admin")
    )
    return main, admin


def _code() -> CheckPassportEvent:
    """Return the check of a code submitted for a pending sign-in of ``main``."""
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000)
    passport = a_passport(pending.get_user(), methods=())
    _ = passport.add_badge(TwoFactorCodeCredentials(pending, "123456"))
    return CheckPassportEvent(FirstFactorAuthenticator(), passport)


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


@pytest.mark.parametrize(
    ("throttling", "counted_by"),
    [
        (TwoFactorThrottlingConfig(secret="s" * 32), "security.event_dispatcher.main"),
        (None, None),
    ],
    ids=["counted", "uncounted"],
)
def test_the_firewall_is_contributed_to_the_steps_routes_with_its_realm(
    throttling: TwoFactorThrottlingConfig | None,
    counted_by: str | None,
) -> None:
    configurator = RecordingConfigurator()
    settings = TwoFactorAuthenticatorConfig(realm="staff", throttling=throttling)
    security = SecurityConfig(firewalls={"main": FirewallConfig(authenticators=(settings,))})

    _ = TwoFactorFactory().create_listeners(
        configurator.as_configurator(),
        with_security(security),
        "main",
        settings,
    )

    assert configurator.instances[(TwoFactorFirewall, "main")] == TwoFactorFirewall(
        "main",
        "staff",
        throttling=counted_by,
    )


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
    settings = TwoFactorAuthenticatorConfig()
    security = _security_of(settings)
    _ = TwoFactorFactory().create_authenticator(
        configurator.as_configurator(),
        with_security(security, "clock") if clock_active else with_security(security),
        "main",
        settings,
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


@pytest.mark.anyio
async def test_firewalls_sharing_a_security_context_share_their_code_count() -> None:
    main, admin = _counting_listeners("shared", "shared")
    await main.check_passport(_code())

    with pytest.raises(TooManyLoginAttemptsAuthenticationError):
        await admin.check_passport(_code())


@pytest.mark.anyio
async def test_a_firewall_naming_no_context_counts_under_its_own() -> None:
    main, admin = _counting_listeners(None, None)
    await main.check_passport(_code())

    await admin.check_passport(_code())


@pytest.mark.anyio
async def test_a_firewall_naming_another_firewalls_context_counts_with_it() -> None:
    # The context a firewall naming none keeps is named after it.
    main, admin = _counting_listeners(None, "main")
    await main.check_passport(_code())

    with pytest.raises(TooManyLoginAttemptsAuthenticationError):
        await admin.check_passport(_code())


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
    assert configurator.aliases[
        (AuthenticationRequiredHandlerInterface, "main#two_factor_required_answer")
    ] == (DefaultAuthenticationRequiredHandler, "main#two_factor_authentication_required_handler")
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
