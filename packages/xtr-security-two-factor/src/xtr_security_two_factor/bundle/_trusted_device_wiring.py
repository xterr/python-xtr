"""Registering trusted browsers, when the deployment lets users trust one.

Nothing here is registered unless ``trusted_device.enabled``: the manager
trusting a browser and telling a trusted one, and the listener writing its
cookie onto the response — one for the application, on the main dispatcher,
since a staged cookie names no firewall. The condition skipping a trusted
browser's second step joins the built-in ones; the listener trusting a browser
is each firewall's own. The browsers' repository is the persistence's.

The manager needs the secret the validators are hashed with, and refuses to be
built without it, naming ``trusted_device.secret``. So nothing built for every
request or every sign-in asks for it directly: the condition weighing a
browser, the listener trusting one and the firewall's chain step reach it
through a locator, on first use — the first sign-in weighing a browser is what
meets a secret left unset, and the login page is served meanwhile. The secret
travels as the deployment wrote it, placeholders and all: the container reads
the environment it stands for when it calls the factory.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_clock import ClockInterface
from xtr_dependency_injection import ServiceLocator, named_factory
from xtr_event_dispatcher.bundle import SUBSCRIBER_TAG
from xtr_event_dispatcher_contracts import EventDispatcherInterface

from xtr_security_two_factor.repository.backup_code_repository_interface import (
    BackupCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.totp_credential_repository_interface import (
    TotpCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.trusted_device_repository_interface import (
    TrustedDeviceRepositoryInterface,
)
from xtr_security_two_factor.trusted_device.factor_generation import FactorGeneration
from xtr_security_two_factor.trusted_device.trusted_device_cookie import TrustedDeviceCookie
from xtr_security_two_factor.trusted_device.trusted_device_cookie_listener import (
    TrustedDeviceCookieListener,
)
from xtr_security_two_factor.trusted_device.trusted_device_manager import TrustedDeviceManager
from xtr_security_two_factor.trusted_device.trusted_device_manager_interface import (
    TrustedDeviceManagerInterface,
)

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from xtr_dependency_injection import ServiceConfigurator

    from .two_factor_config import TwoFactorConfig

__all__ = ["register_trusted_devices", "trusted_device_manager_on_first_use"]


def register_trusted_devices(services: ServiceConfigurator, config: TwoFactorConfig) -> None:
    """Register the trusted browsers, when ``config`` switches them on."""
    if not config.trusted_device.enabled:
        return
    _ = services.set(_trusted_device_manager(config))
    services.alias(TrustedDeviceManagerInterface, TrustedDeviceManager)
    _ = services.set(TrustedDeviceCookieListener).add_tag(SUBSCRIBER_TAG)


def trusted_device_manager_on_first_use(
    trusted_device_managers: ServiceLocator[TrustedDeviceManagerInterface],
) -> Callable[[], Awaitable[TrustedDeviceManagerInterface]]:
    """Return an async function building the manager the first time it is called.

    The manager is registered under no qualifier, which is the key the
    locator holds it under.
    """

    async def trusted_device_manager() -> TrustedDeviceManagerInterface:
        return await trusted_device_managers.get(None)

    return trusted_device_manager


def _trusted_device_manager(config: TwoFactorConfig) -> Callable[..., TrustedDeviceManager]:
    """Return the factory of the manager, over the repositories of the factors kept.

    The generation a browser is bound to weighs each factor the deployment
    offers, read through its repository; a factor switched off has no
    repository, so it is never asked for.
    """
    trusted_device = config.trusted_device
    cookie = TrustedDeviceCookie(
        trusted_device.cookie_name,
        path=trusted_device.cookie_path,
        domain=trusted_device.cookie_domain,
        secure=trusted_device.cookie_secure,
        samesite=trusted_device.cookie_same_site,
    )

    def two_factor_trusted_device_manager(
        trusted_device_repository: TrustedDeviceRepositoryInterface,
        event_dispatcher: EventDispatcherInterface,
        clock: ClockInterface,
        totp_credential_repository: TotpCredentialRepositoryInterface | None = None,
        backup_code_repository: BackupCodeRepositoryInterface | None = None,
    ) -> TrustedDeviceManager:
        return TrustedDeviceManager(
            trusted_device_repository,
            FactorGeneration(
                totp_credential_repository=totp_credential_repository,
                backup_code_repository=backup_code_repository,
                signature_properties=trusted_device.signature_properties,
            ),
            event_dispatcher,
            secret=trusted_device.secret,
            cookie=cookie,
            lifetime=trusted_device.lifetime,
            device_class=trusted_device.classname,
            clock=clock,
        )

    annotations: dict[str, object] = {
        "trusted_device_repository": TrustedDeviceRepositoryInterface,
        "event_dispatcher": EventDispatcherInterface,
        "clock": ClockInterface,
        "return": TrustedDeviceManager,
    }
    # Named only when kept, and never as an optional: the container leaves a
    # parameter annotated ``T | None`` to its default.
    if config.totp.enabled:
        annotations["totp_credential_repository"] = TotpCredentialRepositoryInterface
    if config.backup_codes.enabled:
        annotations["backup_code_repository"] = BackupCodeRepositoryInterface
    two_factor_trusted_device_manager.__annotations__ = annotations
    return named_factory(two_factor_trusted_device_manager, "two_factor_trusted_device_manager")
