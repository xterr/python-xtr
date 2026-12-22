"""Registering one firewall's passkey authenticator, and the listener checking its ceremony."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, cast, final

import pytest
from xtr_clock import ClockInterface, MockClock
from xtr_dependency_injection import Target
from xtr_event_dispatcher.bundle import SUBSCRIBER_TAG
from xtr_security.bundle import firewall_dispatcher_name
from xtr_security_http import (
    CustomAuthenticationFailureHandler,
    CustomAuthenticationSuccessHandler,
)

from tests.support.locators import OneServiceLocator
from tests.support.wiring import RecordingConfigurator
from xtr_security_webauthn.authenticator.fallback_webauthn_authenticator import (
    FallbackWebauthnAuthenticator,
)
from xtr_security_webauthn.authenticator.webauthn_authenticator import WebauthnAuthenticator
from xtr_security_webauthn.bundle import WebauthnAuthenticatorConfig
from xtr_security_webauthn.ceremony_step._assertion_signature_verifier import (
    AssertionSignatureVerifier,
)
from xtr_security_webauthn.event_listener.check_webauthn_credentials_listener import (
    CheckWebauthnCredentialsListener,
)
from xtr_security_webauthn.factory._authenticator_wiring import (
    register_authenticator,
    register_check_listener,
)

if TYPE_CHECKING:
    from collections.abc import Mapping


@final
class _Answer:
    """An answer of the application's own, named by its class."""


def _registered(
    settings: WebauthnAuthenticatorConfig, *, signal_unknown_credentials: bool = True
) -> tuple[RecordingConfigurator, tuple[type, object]]:
    configurator = RecordingConfigurator()
    key = register_authenticator(
        configurator.as_configurator(),
        "main",
        settings,
        signal_unknown_credentials=signal_unknown_credentials,
    )
    return configurator, cast("tuple[type, object]", key)


def _built(configurator: RecordingConfigurator, kind: type) -> WebauthnAuthenticator:
    definition = configurator.registered(kind, "main")
    nothing = OneServiceLocator(object()).as_locator()
    built = cast(
        "WebauthnAuthenticator",
        definition.provider(object(), object(), nothing, nothing, nothing, nothing),
    )
    assert isinstance(built, kind)
    return built


@pytest.mark.parametrize(
    ("login_path", "kind"),
    [("/login", WebauthnAuthenticator), (None, FallbackWebauthnAuthenticator)],
)
def test_a_login_page_chooses_the_authenticator_registered_per_request(
    login_path: str | None, kind: type
) -> None:
    configurator, key = _registered(WebauthnAuthenticatorConfig(login_path=login_path))

    assert key == (kind, "main")
    assert configurator.registered(kind, "main").lifetime == "scoped"


def test_the_authenticator_built_reads_the_firewall_s_settings() -> None:
    settings = WebauthnAuthenticatorConfig(
        check_path="/passkey/check", login_path="/login", realm="staff", remember_me=True
    )
    configurator, _ = _registered(settings, signal_unknown_credentials=False)

    built = _built(configurator, WebauthnAuthenticator)

    assert (built._firewall_name, built._check_path, built._login_path, built._realm) == (
        "main",
        "/passkey/check",
        "/login",
        "staff",
    )
    assert built._remember_me
    assert not built._signal_unknown_credentials


def test_the_authenticator_built_reads_the_firewall_s_default_target() -> None:
    settings = WebauthnAuthenticatorConfig(
        default_target_path="https://app.example.com", always_use_default_target_path=True
    )
    configurator, _ = _registered(settings)

    built = _built(configurator, FallbackWebauthnAuthenticator)

    assert built._default_target_path == "https://app.example.com"
    assert built._always_use_default_target_path


def test_the_signature_check_is_built_inline_never_asked_of_the_container() -> None:
    configurator, _ = _registered(WebauthnAuthenticatorConfig())

    definition = configurator.registered(FallbackWebauthnAuthenticator, "main")
    built = _built(configurator, FallbackWebauthnAuthenticator)

    assert AssertionSignatureVerifier not in definition.parameters.values()
    assert isinstance(built._assertion_lookup._signature_verifier, AssertionSignatureVerifier)


def test_an_answer_is_asked_for_through_its_wrapper_only_when_one_is_named() -> None:
    unnamed, _ = _registered(WebauthnAuthenticatorConfig())
    named, _ = _registered(
        WebauthnAuthenticatorConfig(success_answer=_Answer, failure_answer=_Answer)
    )

    plain = unnamed.registered(FallbackWebauthnAuthenticator, "main").parameters
    answered = named.registered(FallbackWebauthnAuthenticator, "main").parameters

    assert "success_answer" not in plain
    assert "failure_answer" not in plain
    assert (
        answered["success_answer"]
        == Annotated[CustomAuthenticationSuccessHandler, Target("main#webauthn_success_handler")]
    )
    assert (
        answered["failure_answer"]
        == Annotated[CustomAuthenticationFailureHandler, Target("main#webauthn_failure_handler")]
    )


@final
class _RecordingAnswer:
    """An answer of the application's own, recording what the wrapper hands it."""

    def __init__(self) -> None:
        self.options: list[Mapping[str, object]] = []
        self.firewalls: list[str] = []

    def set_options(self, options: Mapping[str, object]) -> None:
        self.options.append(options)

    def set_firewall_name(self, firewall_name: str) -> None:
        self.firewalls.append(firewall_name)


def test_the_application_s_answers_are_wrapped_the_success_one_with_targets_and_firewall() -> None:
    configurator, _ = _registered(
        WebauthnAuthenticatorConfig(
            default_target_path="https://app.example.com",
            always_use_default_target_path=True,
            success_answer=_RecordingAnswer,
            failure_answer=_RecordingAnswer,
        )
    )
    success_definition = configurator.registered(
        CustomAuthenticationSuccessHandler, "main#webauthn_success_handler"
    )
    failure_definition = configurator.registered(
        CustomAuthenticationFailureHandler, "main#webauthn_failure_handler"
    )
    success_answer, failure_answer = _RecordingAnswer(), _RecordingAnswer()

    success = success_definition.provider(handler=success_answer)
    failure = failure_definition.provider(handler=failure_answer)

    assert isinstance(success, CustomAuthenticationSuccessHandler)
    assert isinstance(failure, CustomAuthenticationFailureHandler)
    # The wrapper configures a shallow copy, which shares the recording lists.
    assert success_answer.options == [
        {"default_target_path": "https://app.example.com", "always_use_default_target_path": True}
    ]
    assert success_answer.firewalls == ["main"]
    assert failure_answer.options == [{}]
    # Each wrapper names the answer it wraps, for the bundle to give it the
    # answer's own lifetime.
    assert [attributes for _, attributes in success_definition.tags] == [
        {"service": _RecordingAnswer}
    ]
    assert [attributes for _, attributes in failure_definition.tags] == [
        {"service": _RecordingAnswer}
    ]


def test_the_check_listener_subscribes_on_the_firewall_s_own_dispatcher() -> None:
    configurator = RecordingConfigurator()
    dispatcher = firewall_dispatcher_name("main")

    register_check_listener(configurator.as_configurator(), "main", clock_active=False)

    definition = configurator.registered(CheckWebauthnCredentialsListener, dispatcher)
    assert definition.tags == [(SUBSCRIBER_TAG, {"dispatcher": dispatcher})]
    assert "clock" not in definition.parameters


def test_the_check_listener_counts_on_the_application_s_clock_with_its_bundle_active() -> None:
    configurator = RecordingConfigurator()
    dispatcher = firewall_dispatcher_name("main")
    clock = MockClock()

    register_check_listener(configurator.as_configurator(), "main", clock_active=True)

    definition = configurator.registered(CheckWebauthnCredentialsListener, dispatcher)
    nothing = OneServiceLocator(object()).as_locator()
    built = definition.provider(nothing, nothing, clock=clock)
    assert definition.parameters["clock"] is ClockInterface
    assert isinstance(built, CheckWebauthnCredentialsListener)
    assert built._clock is clock
