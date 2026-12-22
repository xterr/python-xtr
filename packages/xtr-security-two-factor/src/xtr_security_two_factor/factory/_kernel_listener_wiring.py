"""Registering the listeners one firewall's second step adds to the application's lifecycle.

A request's failure and its response are announced on the main dispatcher,
the application's, so the step's listeners of them live there, every one
hearing its own firewall's pending sign-ins alone.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from xtr_dependency_injection import named_factory
from xtr_event_dispatcher.bundle import SUBSCRIBER_TAG

from xtr_security_two_factor.authentication.authentication_required_handler_interface import (
    AuthenticationRequiredHandlerInterface,
)
from xtr_security_two_factor.firewall.answer_denied_pending_sign_in import (
    required_answer_name,
)
from xtr_security_two_factor.provider.two_factor_provider_preparation_listener import (
    TwoFactorProviderPreparationListener,
)

from ._handler_wiring import required_handler_key

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceConfigurator

    from xtr_security_two_factor.bundle.two_factor_authenticator_config import (
        TwoFactorAuthenticatorConfig,
    )

__all__ = ["PREPARATION_LISTENERS", "REQUIRED_ANSWERS", "register_kernel_listeners"]

#: The module whose listener prepares, as a response is decided, the provider
#: a request asked to prepare: a function the container fills per call, found
#: by scanning the module.
PREPARATION_LISTENERS: Final = "xtr_security_two_factor.provider.prepare_two_factor_provider"

#: The module whose listener answers a denial of a pending sign-in through its
#: firewall's required handler: a function the container fills per call, found
#: by scanning the module.
REQUIRED_ANSWERS: Final = "xtr_security_two_factor.firewall.answer_denied_pending_sign_in"


def register_kernel_listeners(
    services: ServiceConfigurator,
    firewall_name: str,
    settings: TwoFactorAuthenticatorConfig,
) -> None:
    """Register the firewall's listeners of the lifecycle on the main dispatcher.

    The answer to a denied pending sign-in and the listener preparing a
    provider are functions scanned in, once for every firewall, and filled
    per call from the request's own unit of work: the answer reaches the
    firewall's required handler through the alias registered here, so a
    handler of any lifetime — one of the request included — answers. The
    moments that ask for a provider to be prepared, as the firewall chose,
    are a listener of the firewall's own.
    """
    services.load(PREPARATION_LISTENERS, REQUIRED_ANSWERS)
    handler_type, handler_qualifier = required_handler_key(firewall_name, settings)
    services.alias(
        AuthenticationRequiredHandlerInterface,
        handler_type,
        alias_qualifier=required_answer_name(firewall_name),
        target_qualifier=handler_qualifier,
    )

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
    name = "two_factor_provider_preparation_listener"
    _ = services.set(
        named_factory(two_factor_provider_preparation_listener, f"{name}_{firewall_name}"),
        qualifier=f"{firewall_name}#{name}",
    ).add_tag(SUBSCRIBER_TAG)
