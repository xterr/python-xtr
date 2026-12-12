"""Registering the bundle's revoker over the stores a deployment keeps.

The revoker forgets every second factor a user holds, through the repository of
each factor. It is built over those a deployment keeps and no other: a factor
switched off, or a store the application did not name, is never asked for, so
the revoker builds wherever the stores it names do. The persistence wiring
calls in here once it knows which those are.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_event_dispatcher_contracts import EventDispatcherInterface

from xtr_security_two_factor.repository.backup_code_repository_interface import (
    BackupCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.email_auth_code_repository_interface import (
    EmailAuthCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.email_credential_repository_interface import (
    EmailCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.totp_credential_repository_interface import (
    TotpCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.trusted_device_repository_interface import (
    TrustedDeviceRepositoryInterface,
)
from xtr_security_two_factor.service.credentials_revoker import CredentialsRevoker
from xtr_security_two_factor.service.credentials_revoker_interface import (
    CredentialsRevokerInterface,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_dependency_injection import ServiceConfigurator

__all__ = ["credentials_revoker_factory", "register_credentials_revoker"]


def register_credentials_revoker(
    services: ServiceConfigurator,
    *,
    totp_credentials: bool,
    backup_codes: bool,
    trusted_devices: bool,
    email: bool,
) -> None:
    """Register the bundle's own revoker over the repositories the deployment keeps."""
    _ = services.set(
        credentials_revoker_factory(
            totp_credentials=totp_credentials,
            backup_codes=backup_codes,
            trusted_devices=trusted_devices,
            email=email,
        ),
    )
    services.alias(CredentialsRevokerInterface, CredentialsRevoker)


def credentials_revoker_factory(
    *,
    totp_credentials: bool,
    backup_codes: bool,
    trusted_devices: bool,
    email: bool,
) -> Callable[..., CredentialsRevoker]:
    """Return the factory of the revoker over the repositories a deployment keeps.

    A repository the deployment does not keep is never asked for: its
    parameter is left unnamed, and the container leaves it at its default.
    """

    def two_factor_credentials_revoker(  # noqa: PLR0913, PLR0917 -- the container fills each, by name: the announcer, then one repository per factor
        event_dispatcher: EventDispatcherInterface,
        totp_credential_repository: TotpCredentialRepositoryInterface | None = None,
        backup_code_repository: BackupCodeRepositoryInterface | None = None,
        trusted_device_repository: TrustedDeviceRepositoryInterface | None = None,
        email_credential_repository: EmailCredentialRepositoryInterface | None = None,
        email_auth_code_repository: EmailAuthCodeRepositoryInterface | None = None,
    ) -> CredentialsRevoker:
        return CredentialsRevoker(
            event_dispatcher,
            totp_credential_repository=totp_credential_repository,
            backup_code_repository=backup_code_repository,
            trusted_device_repository=trusted_device_repository,
            email_credential_repository=email_credential_repository,
            email_auth_code_repository=email_auth_code_repository,
        )

    annotations: dict[str, object] = {
        "event_dispatcher": EventDispatcherInterface,
        "return": CredentialsRevoker,
    }
    # Named only when kept, and never as an optional: the container leaves a
    # parameter annotated ``T | None`` to its default.
    if totp_credentials:
        annotations["totp_credential_repository"] = TotpCredentialRepositoryInterface
    if backup_codes:
        annotations["backup_code_repository"] = BackupCodeRepositoryInterface
    if trusted_devices:
        annotations["trusted_device_repository"] = TrustedDeviceRepositoryInterface
    if email:
        annotations["email_credential_repository"] = EmailCredentialRepositoryInterface
        annotations["email_auth_code_repository"] = EmailAuthCodeRepositoryInterface
    two_factor_credentials_revoker.__annotations__ = annotations

    return two_factor_credentials_revoker
