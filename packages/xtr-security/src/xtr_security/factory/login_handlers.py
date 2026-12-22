"""Registering the handlers a firewall's login answers with, and the options they read.

A login answers its success and its failure through a pair of handlers: the
family's default pair, configured by the login's target settings, or the
application's own, named by service type and wrapped so they are handed the
same settings — the success one the firewall's name too. The form login, the
login link and the OIDC login register their pair here, under qualifiers named
after the kind; the JSON and access-token logins, and logins of other
packages, only the application's own handlers.

A wrapper is tagged with the handler it wraps, and takes that handler's
lifetime once the application's services are known: a singleton handler is
wrapped once, a scoped or transient one per request.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, Protocol, cast

from xtr_dependency_injection import named_factory
from xtr_security_http import (
    CustomAuthenticationFailureHandler,
    CustomAuthenticationSuccessHandler,
    DefaultAuthenticationFailureHandler,
    DefaultAuthenticationSuccessHandler,
    HttpUtils,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from xtr_dependency_injection import ServiceConfigurator, ServiceKey
    from xtr_security_http.authentication.authentication_failure_handler_interface import (
        AuthenticationFailureHandlerInterface,
    )
    from xtr_security_http.authentication.authentication_success_handler_interface import (
        AuthenticationSuccessHandlerInterface,
    )

__all__ = [
    "LOGIN_HANDLER_TAG",
    "failure_handler_options",
    "register_failure_handler",
    "register_success_handler",
    "success_handler_options",
]

#: Carried by the wrapper of an application's own handler, naming the handler's
#: service type under ``service``: the wrapper is given that service's lifetime.
LOGIN_HANDLER_TAG: Final = "security.login_handler"


class _TargetSettings(Protocol):
    """A login configuration carrying every target setting of the default pair."""

    @property
    def login_path(self) -> str: ...
    @property
    def default_target_path(self) -> str: ...
    @property
    def always_use_default_target_path(self) -> bool: ...
    @property
    def target_path_parameter(self) -> str: ...
    @property
    def use_referer(self) -> bool: ...
    @property
    def failure_path(self) -> str | None: ...
    @property
    def failure_path_parameter(self) -> str: ...


def success_handler_options(settings: _TargetSettings) -> dict[str, object]:
    """Return the options a login's success handler is configured with."""
    return {
        "always_use_default_target_path": settings.always_use_default_target_path,
        "default_target_path": settings.default_target_path,
        "login_path": settings.login_path,
        "target_path_parameter": settings.target_path_parameter,
        "use_referer": settings.use_referer,
    }


def failure_handler_options(settings: _TargetSettings) -> dict[str, object]:
    """Return the options a login's failure handler is configured with.

    The referer and the always-default switch reach the failure side too: a
    failed login keeps the referer as the return trip's target unless the
    success side would never follow it.
    """
    return {
        "always_use_default_target_path": settings.always_use_default_target_path,
        "failure_path": settings.failure_path,
        "failure_path_parameter": settings.failure_path_parameter,
        "login_path": settings.login_path,
        "use_referer": settings.use_referer,
    }


def register_success_handler(
    services: ServiceConfigurator,
    firewall_name: str,
    kind: str,
    *,
    options: Mapping[str, object],
    handler: type | None,
) -> ServiceKey:
    """Register the handler a successful ``kind`` login on the firewall is answered by.

    The default handler when ``handler`` is ``None``; otherwise the
    application's own service of that type, wrapped so it is handed
    ``options`` and the firewall's name.
    """
    if handler is None:

        def default_success_handler(http_utils: HttpUtils) -> DefaultAuthenticationSuccessHandler:
            built = DefaultAuthenticationSuccessHandler(http_utils, options)
            built.set_firewall_name(firewall_name)
            return built

        default_success_handler.__annotations__ = {
            "http_utils": HttpUtils,
            "return": DefaultAuthenticationSuccessHandler,
        }
        factory: Callable[..., object] = default_success_handler
    else:

        def wrapped_success_handler(handler: object) -> CustomAuthenticationSuccessHandler:
            return CustomAuthenticationSuccessHandler(
                cast("AuthenticationSuccessHandlerInterface", handler), options, firewall_name
            )

        wrapped_success_handler.__annotations__ = {
            "handler": handler,
            "return": CustomAuthenticationSuccessHandler,
        }
        factory = wrapped_success_handler
    return _registered(services, factory, firewall_name, f"{kind}_success_handler", wraps=handler)


def register_failure_handler(
    services: ServiceConfigurator,
    firewall_name: str,
    kind: str,
    *,
    options: Mapping[str, object],
    handler: type | None,
) -> ServiceKey:
    """Register the handler a failed ``kind`` login on the firewall is answered by.

    The default handler when ``handler`` is ``None``; otherwise the
    application's own service of that type, wrapped so it is handed
    ``options``.
    """
    if handler is None:

        def default_failure_handler(http_utils: HttpUtils) -> DefaultAuthenticationFailureHandler:
            return DefaultAuthenticationFailureHandler(
                http_utils, options, firewall_name=firewall_name
            )

        default_failure_handler.__annotations__ = {
            "http_utils": HttpUtils,
            "return": DefaultAuthenticationFailureHandler,
        }
        factory: Callable[..., object] = default_failure_handler
    else:

        def wrapped_failure_handler(handler: object) -> CustomAuthenticationFailureHandler:
            return CustomAuthenticationFailureHandler(
                cast("AuthenticationFailureHandlerInterface", handler), options
            )

        wrapped_failure_handler.__annotations__ = {
            "handler": handler,
            "return": CustomAuthenticationFailureHandler,
        }
        factory = wrapped_failure_handler
    return _registered(services, factory, firewall_name, f"{kind}_failure_handler", wraps=handler)


def _registered(
    services: ServiceConfigurator,
    factory: Callable[..., object],
    firewall_name: str,
    role: str,
    *,
    wraps: type | None,
) -> ServiceKey:
    """Register ``factory`` under the firewall's ``role`` qualifier; return its key.

    A wrapper of the application's handler is tagged with it, so the
    lifetime pass can hand it the handler's own lifetime: registered as a
    singleton, a wrapper could not take a scoped handler.
    """
    named = named_factory(factory, f"{role}_{firewall_name}")
    definition = services.set(named, qualifier=f"{firewall_name}#{role}")
    if wraps is not None:
        _ = definition.add_tag(LOGIN_HANDLER_TAG, service=wraps)
    return definition.key
