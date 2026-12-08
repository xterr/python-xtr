"""Registering the answers of one firewall's second step."""

from __future__ import annotations

from typing import Annotated, cast

import pytest
from xtr_dependency_injection import Target
from xtr_http_message.factory import HttpFactory
from xtr_security_http.http_utils import HttpUtils
from xtr_translation_contracts import TranslatorInterface

from tests.support.sign_in import a_first_factor_token
from tests.support.submissions import a_submission
from tests.support.wiring import RecordingConfigurator
from xtr_security_two_factor.authentication.default_authentication_failure_handler import (
    DefaultAuthenticationFailureHandler,
)
from xtr_security_two_factor.authentication.default_authentication_required_handler import (
    DefaultAuthenticationRequiredHandler,
)
from xtr_security_two_factor.authentication.default_authentication_success_handler import (
    DefaultAuthenticationSuccessHandler,
)
from xtr_security_two_factor.authentication.json_authentication_failure_handler import (
    JsonAuthenticationFailureHandler,
)
from xtr_security_two_factor.authentication.json_authentication_required_handler import (
    JsonAuthenticationRequiredHandler,
)
from xtr_security_two_factor.authentication.json_authentication_success_handler import (
    JsonAuthenticationSuccessHandler,
)
from xtr_security_two_factor.bundle.two_factor_authenticator_config import (
    TwoFactorAuthenticatorConfig,
)
from xtr_security_two_factor.exception import InvalidTwoFactorCodeError
from xtr_security_two_factor.factory._handler_wiring import handler_annotations, register_handlers

pytestmark = pytest.mark.anyio


class _OwnSuccessHandler:
    """The application's own answer to a finished sign-in."""


def _registered(
    settings: TwoFactorAuthenticatorConfig,
    *,
    translated: bool = False,
) -> tuple[RecordingConfigurator, dict[str, object]]:
    configurator = RecordingConfigurator()
    annotations = register_handlers(
        configurator.as_configurator(),
        "main",
        settings,
        translated=translated,
    )
    return configurator, annotations


@pytest.mark.parametrize(
    ("role", "handler_class"),
    [
        ("success_handler", DefaultAuthenticationSuccessHandler),
        ("failure_handler", DefaultAuthenticationFailureHandler),
        ("authentication_required_handler", DefaultAuthenticationRequiredHandler),
    ],
)
def test_the_default_answers_redirect_and_are_the_firewalls_own(
    role: str,
    handler_class: type,
) -> None:
    configurator, annotations = _registered(TwoFactorAuthenticatorConfig())

    qualifier = f"main#two_factor_{role}"
    assert configurator.registered(handler_class, qualifier).lifetime == "singleton"
    assert annotations[role] == Annotated[handler_class, Target(qualifier)]  # ty: ignore[invalid-type-form] -- runtime marker


@pytest.mark.parametrize(
    ("role", "handler_class"),
    [
        ("success_handler", JsonAuthenticationSuccessHandler),
        ("failure_handler", JsonAuthenticationFailureHandler),
        ("authentication_required_handler", JsonAuthenticationRequiredHandler),
    ],
)
def test_the_default_answers_speak_json_when_told_to(role: str, handler_class: type) -> None:
    configurator, annotations = _registered(TwoFactorAuthenticatorConfig(json=True))

    qualifier = f"main#two_factor_{role}"
    assert configurator.registered(handler_class, qualifier).key == (handler_class, qualifier)
    assert annotations[role] == Annotated[handler_class, Target(qualifier)]  # ty: ignore[invalid-type-form] -- runtime marker


def test_an_answer_the_application_names_is_asked_for_by_its_type() -> None:
    configurator, annotations = _registered(
        TwoFactorAuthenticatorConfig(success_handler=_OwnSuccessHandler),
    )

    assert annotations["success_handler"] is _OwnSuccessHandler
    with pytest.raises(LookupError):
        _ = configurator.registered(
            DefaultAuthenticationSuccessHandler,
            "main#two_factor_success_handler",
        )


async def test_the_default_success_answer_goes_to_the_configured_default_target() -> None:
    configurator, _ = _registered(TwoFactorAuthenticatorConfig(default_target_path="/home"))
    build = configurator.registered(
        DefaultAuthenticationSuccessHandler,
        "main#two_factor_success_handler",
    ).provider

    handler = cast(
        "DefaultAuthenticationSuccessHandler",
        build(http_utils=HttpUtils(HttpFactory())),
    )
    response = await handler.on_authentication_success(a_submission(), a_first_factor_token())

    assert response.get_header_line("Location") == "/home"


async def test_the_default_answers_send_back_to_the_configured_form() -> None:
    configurator, _ = _registered(TwoFactorAuthenticatorConfig(auth_form_path="/verify"))
    http_utils = HttpUtils(HttpFactory())
    failure = cast(
        "DefaultAuthenticationFailureHandler",
        configurator.registered(
            DefaultAuthenticationFailureHandler,
            "main#two_factor_failure_handler",
        ).provider(http_utils=http_utils),
    )
    required = cast(
        "DefaultAuthenticationRequiredHandler",
        configurator.registered(
            DefaultAuthenticationRequiredHandler,
            "main#two_factor_authentication_required_handler",
        ).provider(http_utils=http_utils),
    )

    failed = await failure.on_authentication_failure(a_submission(), InvalidTwoFactorCodeError())
    owed = await required.on_authentication_required(a_submission(), a_first_factor_token())

    assert failed.get_header_line("Location") == "/verify"
    assert owed.get_header_line("Location") == "/verify"


def test_a_json_failure_is_translated_when_the_translation_bundle_is_active() -> None:
    configurator, _ = _registered(TwoFactorAuthenticatorConfig(json=True), translated=True)

    build = configurator.registered(
        JsonAuthenticationFailureHandler,
        "main#two_factor_failure_handler",
    ).provider

    assert build.__annotations__["translator"] is TranslatorInterface


def test_a_json_failure_asks_for_no_translator_otherwise() -> None:
    configurator, _ = _registered(TwoFactorAuthenticatorConfig(json=True))

    build = configurator.registered(
        JsonAuthenticationFailureHandler,
        "main#two_factor_failure_handler",
    ).provider

    assert "translator" not in build.__annotations__


@pytest.mark.parametrize(
    ("role", "handler_class"),
    [
        ("success_handler", JsonAuthenticationSuccessHandler),
        ("failure_handler", JsonAuthenticationFailureHandler),
        ("authentication_required_handler", JsonAuthenticationRequiredHandler),
    ],
)
def test_the_json_answers_are_built_over_the_response_factory(
    role: str,
    handler_class: type,
) -> None:
    configurator, _ = _registered(TwoFactorAuthenticatorConfig(json=True))
    build = configurator.registered(handler_class, f"main#two_factor_{role}").provider

    assert isinstance(build(response_factory=HttpFactory()), handler_class)


@pytest.mark.parametrize("json", [False, True], ids=["redirecting", "speaking-json"])
def test_each_answer_is_asked_for_as_the_registration_answers(json: bool) -> None:
    settings = TwoFactorAuthenticatorConfig(json=json)

    _, annotations = _registered(settings)

    assert handler_annotations("main", settings) == annotations


@pytest.mark.parametrize("json", [False, True], ids=["redirecting", "speaking-json"])
def test_each_default_answer_is_asked_for_as_the_service_registered(json: bool) -> None:
    configurator, annotations = _registered(TwoFactorAuthenticatorConfig(json=json))

    registered = {
        Annotated[definition.key[0], Target(definition.key[1])]  # ty: ignore[invalid-type-form] -- runtime marker
        for definition in configurator.definitions
    }

    assert set(annotations.values()) == registered


def test_an_answer_the_application_names_is_asked_for_without_a_registration() -> None:
    settings = TwoFactorAuthenticatorConfig(success_handler=_OwnSuccessHandler)

    assert handler_annotations("main", settings)["success_handler"] is _OwnSuccessHandler
