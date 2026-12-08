"""Registering the listeners one firewall's second step adds to its login."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_dependency_injection import ServiceLocator, named_factory
from xtr_event_dispatcher.bundle import SUBSCRIBER_TAG
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_security.bundle import firewall_dispatcher_name

from xtr_security_two_factor.authentication_context_factory_interface import (
    AuthenticationContextFactoryInterface,
)
from xtr_security_two_factor.backup_code.backup_code_manager_interface import (
    BackupCodeManagerInterface,
)
from xtr_security_two_factor.condition.two_factor_condition_registry import (
    TwoFactorConditionRegistry,
)
from xtr_security_two_factor.event_listener.authentication_success_event_suppressor import (
    AuthenticationSuccessEventSuppressor,
)
from xtr_security_two_factor.event_listener.authentication_token_listener import (
    AuthenticationTokenListener,
)
from xtr_security_two_factor.event_listener.check_backup_code_listener import (
    CheckBackupCodeListener,
)
from xtr_security_two_factor.event_listener.check_two_factor_code_listener import (
    CheckTwoFactorCodeListener,
)
from xtr_security_two_factor.event_listener.re_authentication_listener import (
    ReAuthenticationListener,
)
from xtr_security_two_factor.event_listener.suppress_remember_me_listener import (
    SuppressRememberMeListener,
)
from xtr_security_two_factor.event_listener.trusted_device_listener import TrustedDeviceListener
from xtr_security_two_factor.provider.two_factor_provider_initiator import (
    TwoFactorProviderInitiator,
)
from xtr_security_two_factor.provider.two_factor_provider_registry import (
    TwoFactorProviderRegistry,
)
from xtr_security_two_factor.trusted_device._lazy_trusted_device_manager import (
    trusted_device_manager_on_first_use,
)
from xtr_security_two_factor.trusted_device.trusted_device_manager_interface import (
    TrustedDeviceManagerInterface,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_dependency_injection import ServiceConfigurator

__all__ = ["register_listeners"]


def register_listeners(
    services: ServiceConfigurator,
    firewall_name: str,
    realm: str,
    *,
    backup_codes: bool = False,
    trusted_devices: bool = False,
) -> None:
    """Register the step's listeners on the firewall's own dispatcher.

    Each is a subscriber registered once per firewall, under the firewall's
    dispatcher's name and tagged for that dispatcher alone: the main
    dispatcher's security listeners reach every firewall, and a firewall
    without the second step must never meet these. The shared services they
    are built over — the conditions, the initiator, the context factory, the
    providers — are the bundle's; the realm the firewall keeps its users'
    second factors under is the firewall's own, handed to every provider.
    With ``backup_codes``, the listener accepting a backup code joins them.
    With ``trusted_devices``, so does the one trusting the browser a finished
    second step asked to trust.
    """
    dispatcher = firewall_dispatcher_name(firewall_name)
    subscribers: list[Callable[..., object]] = [
        _authentication_token_listener(firewall_name, realm),
        AuthenticationSuccessEventSuppressor,
        SuppressRememberMeListener,
        ReAuthenticationListener,
        _check_two_factor_code_listener(firewall_name, realm),
    ]
    if backup_codes:
        subscribers.append(_check_backup_code_listener(firewall_name, realm))
    if trusted_devices:
        subscribers.append(_trusted_device_listener(firewall_name, realm))
    for subscriber in subscribers:
        _ = services.set(subscriber, qualifier=dispatcher).add_tag(
            SUBSCRIBER_TAG,
            dispatcher=dispatcher,
        )


def _authentication_token_listener(
    firewall_name: str,
    realm: str,
) -> Callable[..., AuthenticationTokenListener]:
    """Return the factory of the listener starting the step on the firewall's logins."""

    def authentication_token_listener(
        two_factor_condition_registry: TwoFactorConditionRegistry,
        two_factor_provider_initiator: TwoFactorProviderInitiator,
        authentication_context_factory: AuthenticationContextFactoryInterface,
    ) -> AuthenticationTokenListener:
        return AuthenticationTokenListener(
            firewall_name,
            two_factor_condition_registry,
            two_factor_provider_initiator,
            authentication_context_factory,
            realm=realm,
        )

    authentication_token_listener.__annotations__ = {
        "two_factor_condition_registry": TwoFactorConditionRegistry,
        "two_factor_provider_initiator": TwoFactorProviderInitiator,
        "authentication_context_factory": AuthenticationContextFactoryInterface,
        "return": AuthenticationTokenListener,
    }
    return named_factory(
        authentication_token_listener,
        f"two_factor_authentication_token_listener_{firewall_name}",
    )


def _check_two_factor_code_listener(
    firewall_name: str,
    realm: str,
) -> Callable[..., CheckTwoFactorCodeListener]:
    """Return the factory of the listener checking the firewall's submitted codes.

    The code's events go to the main dispatcher, the application's: each names
    the firewall it happened on.
    """

    def check_two_factor_code_listener(
        provider_registry: TwoFactorProviderRegistry,
        event_dispatcher: EventDispatcherInterface,
    ) -> CheckTwoFactorCodeListener:
        return CheckTwoFactorCodeListener(provider_registry, event_dispatcher, realm=realm)

    check_two_factor_code_listener.__annotations__ = {
        "provider_registry": TwoFactorProviderRegistry,
        "event_dispatcher": EventDispatcherInterface,
        "return": CheckTwoFactorCodeListener,
    }
    return named_factory(
        check_two_factor_code_listener,
        f"two_factor_check_code_listener_{firewall_name}",
    )


def _check_backup_code_listener(
    firewall_name: str,
    realm: str,
) -> Callable[..., CheckBackupCodeListener]:
    """Return the factory of the listener accepting the firewall's backup codes.

    A spent code is announced on the main dispatcher, the application's,
    naming the firewall it was spent on.
    """

    def check_backup_code_listener(
        backup_code_manager: BackupCodeManagerInterface,
        event_dispatcher: EventDispatcherInterface,
    ) -> CheckBackupCodeListener:
        return CheckBackupCodeListener(backup_code_manager, event_dispatcher, realm=realm)

    check_backup_code_listener.__annotations__ = {
        "backup_code_manager": BackupCodeManagerInterface,
        "event_dispatcher": EventDispatcherInterface,
        "return": CheckBackupCodeListener,
    }
    return named_factory(
        check_backup_code_listener,
        f"two_factor_check_backup_code_listener_{firewall_name}",
    )


def _trusted_device_listener(
    firewall_name: str,
    realm: str,
) -> Callable[..., TrustedDeviceListener]:
    """Return the factory of the listener trusting the firewall's browsers when asked.

    The manager is reached through a locator, built for the first login asking
    to trust its browser: every other login of the firewall goes through
    without it.
    """

    def trusted_device_listener(
        trusted_device_managers: ServiceLocator[TrustedDeviceManagerInterface],
    ) -> TrustedDeviceListener:
        return TrustedDeviceListener(
            trusted_device_manager_on_first_use(trusted_device_managers),
            realm=realm,
        )

    trusted_device_listener.__annotations__ = {
        "trusted_device_managers": ServiceLocator[TrustedDeviceManagerInterface],
        "return": TrustedDeviceListener,
    }
    return named_factory(
        trusted_device_listener,
        f"two_factor_trusted_device_listener_{firewall_name}",
    )
