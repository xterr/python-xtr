"""Registering the step's own routes, and the controllers answering them.

The routes are contributed whatever the configuration — the route loaders are
read before it is — and each controller answers ``404`` while its feature is
off, as a server that never had the route would. So every controller is
registered every time, and reaches what only an enabled feature registers
through a locator, built only when a request needs it. The sign-in's own route
— the resend of an emailed code — is registered here; the enrolment routes'
controllers by :mod:`._enrollment_wiring`.

Each controller is built per request: it reads the request's session, token and
firewall, which belong to one request.

Every factory here states its annotations as objects: the container reads them
to fill each parameter.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from xtr_dependency_injection import ServiceLocator, bundle_active, named_factory
from xtr_security_csrf import CsrfTokenManagerInterface
from xtr_translation_contracts import TranslatorInterface

from xtr_security_two_factor.controller.email_code_resend_controller import (
    EmailCodeResendController,
)
from xtr_security_two_factor.email.email_code_resender import EmailCodeResender

from ._enrollment_wiring import register_enrollment

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

    from .two_factor_config import TwoFactorConfig

__all__ = ["register_routes"]


def register_routes(
    services: ServiceConfigurator,
    config: TwoFactorConfig,
    builder: ContainerBuilder,
) -> None:
    """Register every controller of the step's routes, and load the routes themselves.

    With the translation bundle active, the message of a refusal is
    translated in the step's domain.
    """
    translated = bundle_active(builder, "translation")
    _ = services.set(
        _email_code_resend_controller(config, translated=translated),
        lifetime="scoped",
    )
    register_enrollment(services, config, translated=translated)
    # The route resources: scanned so the http kernel carries them to setup(),
    # which hands them to the application's routes files.
    services.load("xtr_security_two_factor.routing")


def _email_code_resend_controller(
    config: TwoFactorConfig,
    *,
    translated: bool,
) -> Callable[..., EmailCodeResendController]:
    """Return the factory of the controller sending a pending sign-in's code again."""
    enabled = config.email.enabled
    csrf_header = config.enrollment.csrf_header

    def two_factor_email_code_resend_controller(
        email_code_resenders: ServiceLocator[EmailCodeResender],
        csrf_token_managers: ServiceLocator[CsrfTokenManagerInterface],
        translator: object | None = None,
    ) -> EmailCodeResendController:
        return EmailCodeResendController(
            email_code_resenders,
            csrf_token_managers,
            enabled=enabled,
            csrf_header=csrf_header,
            translator=cast("TranslatorInterface | None", translator),
        )

    annotations: dict[str, object] = {
        "email_code_resenders": ServiceLocator[EmailCodeResender],
        "csrf_token_managers": ServiceLocator[CsrfTokenManagerInterface],
        "return": EmailCodeResendController,
    }
    # Named only when the translation bundle is active, and never as an
    # optional: the container leaves a parameter annotated ``T | None`` to its
    # default.
    if translated:
        annotations["translator"] = TranslatorInterface
    two_factor_email_code_resend_controller.__annotations__ = annotations
    return named_factory(
        two_factor_email_code_resend_controller,
        "two_factor_email_code_resend_controller",
    )
