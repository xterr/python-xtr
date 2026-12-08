"""Registering the answers of one firewall's second step."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, cast

from xtr_dependency_injection import Target, named_factory
from xtr_http_message_contracts.factory import ResponseFactoryInterface
from xtr_security_http.http_utils import HttpUtils
from xtr_translation_contracts import TranslatorInterface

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

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_dependency_injection import ServiceConfigurator

    from xtr_security_two_factor.bundle.two_factor_authenticator_config import (
        TwoFactorAuthenticatorConfig,
    )

__all__ = ["register_handlers"]


def register_handlers(
    services: ServiceConfigurator,
    firewall_name: str,
    settings: TwoFactorAuthenticatorConfig,
    *,
    translated: bool,
) -> dict[str, object]:
    """Register the firewall's default answers, and return how the authenticator asks for each.

    An answer the application names is its own service, asked for by its
    type; any other is the default, registered here under a qualifier
    carrying the firewall's name — redirects to the code form, or JSON bodies
    when the step answers a client speaking JSON. A failure answered in JSON
    is translated when the translation bundle is active.

    Returns:
        The annotation of each of the authenticator's answer parameters, by
        the parameter's name.
    """
    answers: dict[str, tuple[type | None, Callable[..., object]]] = {
        "success_handler": (
            settings.success_handler,
            _success_handler(firewall_name, settings),
        ),
        "failure_handler": (
            settings.failure_handler,
            _failure_handler(settings, translated=translated),
        ),
        "authentication_required_handler": (
            settings.authentication_required_handler,
            _required_handler(firewall_name, settings),
        ),
    }
    return {
        role: own if own is not None else _registered(services, firewall_name, role, default)
        for role, (own, default) in answers.items()
    }


def _registered(
    services: ServiceConfigurator,
    firewall_name: str,
    role: str,
    factory: Callable[..., object],
) -> object:
    """Register ``factory`` as the firewall's ``role`` answer, and return how it is asked for."""
    key = services.set(
        named_factory(factory, f"two_factor_{role}_{firewall_name}"),
        qualifier=f"{firewall_name}#two_factor_{role}",
    ).key
    return Annotated[key[0], Target(key[1])]  # ty: ignore[invalid-type-form] -- runtime marker


def _success_handler(
    firewall_name: str,
    settings: TwoFactorAuthenticatorConfig,
) -> Callable[..., object]:
    """Return the factory of the default answer to a finished sign-in."""
    if settings.json:

        def json_success_handler(
            response_factory: ResponseFactoryInterface,
        ) -> JsonAuthenticationSuccessHandler:
            return JsonAuthenticationSuccessHandler(response_factory)

        json_success_handler.__annotations__ = {
            "response_factory": ResponseFactoryInterface,
            "return": JsonAuthenticationSuccessHandler,
        }
        return json_success_handler

    def success_handler(http_utils: HttpUtils) -> DefaultAuthenticationSuccessHandler:
        return DefaultAuthenticationSuccessHandler(
            http_utils,
            firewall_name,
            default_target_path=settings.default_target_path,
            always_use_default_target_path=settings.always_use_default_target_path,
        )

    success_handler.__annotations__ = {
        "http_utils": HttpUtils,
        "return": DefaultAuthenticationSuccessHandler,
    }
    return success_handler


def _failure_handler(
    settings: TwoFactorAuthenticatorConfig,
    *,
    translated: bool,
) -> Callable[..., object]:
    """Return the factory of the default answer to a code that failed."""
    if settings.json:

        def json_failure_handler(
            response_factory: ResponseFactoryInterface,
            *,
            translator: object | None = None,
        ) -> JsonAuthenticationFailureHandler:
            return JsonAuthenticationFailureHandler(
                response_factory,
                translator=cast("TranslatorInterface | None", translator),
            )

        annotations: dict[str, object] = {
            "response_factory": ResponseFactoryInterface,
            "return": JsonAuthenticationFailureHandler,
        }
        if translated:
            annotations["translator"] = TranslatorInterface
        json_failure_handler.__annotations__ = annotations
        return json_failure_handler

    def failure_handler(http_utils: HttpUtils) -> DefaultAuthenticationFailureHandler:
        return DefaultAuthenticationFailureHandler(
            http_utils,
            auth_form_path=settings.auth_form_path,
        )

    failure_handler.__annotations__ = {
        "http_utils": HttpUtils,
        "return": DefaultAuthenticationFailureHandler,
    }
    return failure_handler


def _required_handler(
    firewall_name: str,
    settings: TwoFactorAuthenticatorConfig,
) -> Callable[..., object]:
    """Return the factory of the default answer to a sign-in still owing a code."""
    if settings.json:

        def json_required_handler(
            response_factory: ResponseFactoryInterface,
        ) -> JsonAuthenticationRequiredHandler:
            return JsonAuthenticationRequiredHandler(response_factory)

        json_required_handler.__annotations__ = {
            "response_factory": ResponseFactoryInterface,
            "return": JsonAuthenticationRequiredHandler,
        }
        return json_required_handler

    def required_handler(http_utils: HttpUtils) -> DefaultAuthenticationRequiredHandler:
        return DefaultAuthenticationRequiredHandler(
            http_utils,
            firewall_name,
            auth_form_path=settings.auth_form_path,
            check_path=settings.check_path,
        )

    required_handler.__annotations__ = {
        "http_utils": HttpUtils,
        "return": DefaultAuthenticationRequiredHandler,
    }
    return required_handler
