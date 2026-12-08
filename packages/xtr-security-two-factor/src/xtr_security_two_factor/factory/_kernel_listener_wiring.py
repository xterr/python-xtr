"""Registering the listeners one firewall's second step adds to the application's lifecycle.

A request's failure and its response are announced on the main dispatcher,
the application's, so the step's listeners of them live there: one of each
per firewall, every one hearing its own firewall's pending sign-ins alone.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast

from xtr_dependency_injection import named_factory
from xtr_event_dispatcher.bundle import SUBSCRIBER_TAG
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_http_kernel.bridge import StarletteHttpFactoryInterface

from xtr_security_two_factor.firewall.two_factor_exception_listener import (
    TwoFactorExceptionListener,
)
from xtr_security_two_factor.provider.two_factor_provider_preparation_listener import (
    TwoFactorProviderPreparationListener,
)

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceConfigurator

    from xtr_security_two_factor.authentication.authentication_required_handler_interface import (
        AuthenticationRequiredHandlerInterface,
    )
    from xtr_security_two_factor.bundle.two_factor_authenticator_config import (
        TwoFactorAuthenticatorConfig,
    )

__all__ = ["PREPARATION_LISTENERS", "register_kernel_listeners"]

#: The module whose listener prepares, as a response is decided, the provider
#: a request asked to prepare: a function the container fills per call, found
#: by scanning the module.
PREPARATION_LISTENERS: Final = "xtr_security_two_factor.provider.prepare_two_factor_provider"


def register_kernel_listeners(
    services: ServiceConfigurator,
    firewall_name: str,
    settings: TwoFactorAuthenticatorConfig,
    *,
    authentication_required_handler: object,
) -> None:
    """Register the firewall's listeners of the lifecycle on the main dispatcher.

    The answer to a denied pending sign-in, over the firewall's required
    handler — ``authentication_required_handler`` is how that service is
    asked for — and the moments that ask for a provider to be prepared, as
    the firewall chose. The listener preparing it is scanned in, once for
    every firewall: a function filled per call, reading the request's own
    storage.
    """
    services.load(PREPARATION_LISTENERS)

    def two_factor_exception_listener(
        required_handler: object,
        event_dispatcher: EventDispatcherInterface,
        bridge: StarletteHttpFactoryInterface,
    ) -> TwoFactorExceptionListener:
        return TwoFactorExceptionListener(
            firewall_name,
            cast("AuthenticationRequiredHandlerInterface", required_handler),
            event_dispatcher,
            bridge,
        )

    two_factor_exception_listener.__annotations__ = {
        "required_handler": authentication_required_handler,
        "event_dispatcher": EventDispatcherInterface,
        "bridge": StarletteHttpFactoryInterface,
        "return": TwoFactorExceptionListener,
    }

    def two_factor_provider_preparation_listener() -> TwoFactorProviderPreparationListener:
        return TwoFactorProviderPreparationListener(
            firewall_name,
            realm=settings.realm,
            prepare_on_login=settings.prepare_on_login,
            prepare_on_access_denied=settings.prepare_on_access_denied,
        )

    two_factor_provider_preparation_listener.__annotations__ = {
        "return": TwoFactorProviderPreparationListener,
    }
    for name, listener in (
        ("two_factor_exception_listener", two_factor_exception_listener),
        ("two_factor_provider_preparation_listener", two_factor_provider_preparation_listener),
    ):
        _ = services.set(
            named_factory(listener, f"{name}_{firewall_name}"),
            qualifier=f"{firewall_name}#{name}",
        ).add_tag(SUBSCRIBER_TAG)
