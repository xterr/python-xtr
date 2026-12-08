"""Building the repositories that keep the users' second factors in a database.

A factory rather than a plain registration for every one of them, because each
has to read and write through *the connection this deployment named*, into
*the class it configured*, and those are configuration rather than services.

Each repository is a singleton, as every other store of this package is, and is
handed the kernel's scope factory and the connection registry rather than a
session: every read and write runs in a unit of work of its own, so claiming a
time step commits nothing the application has pending in the request's session.

Imported only where a deployment keeps its factors in a database with the orm
bundle active: everything here needs the ORM.
"""

from __future__ import annotations

from collections.abc import (
    Callable,  # noqa: TC003 -- the container evaluates these annotations at runtime
)
from typing import TYPE_CHECKING

# Every name below annotates a factory parameter, and the container evaluates
# those annotations at runtime to decide what to inject, so none can hide under
# TYPE_CHECKING.
from xtr_clock import (
    ClockInterface,  # noqa: TC002 -- the container evaluates these annotations at runtime
)
from xtr_dependency_injection import (
    ScopeFactoryInterface,
    named_factory,
)
from xtr_orm import (
    ConnectionRegistry,  # noqa: TC002 -- the container evaluates these annotations at runtime
)

from xtr_security_two_factor.repository.orm.backup_code_repository import BackupCodeRepository
from xtr_security_two_factor.repository.orm.email_auth_code_repository import (
    EmailAuthCodeRepository,
)
from xtr_security_two_factor.repository.orm.email_credential_repository import (
    EmailCredentialRepository,
)
from xtr_security_two_factor.repository.orm.totp_credential_repository import (
    TotpCredentialRepository,
)
from xtr_security_two_factor.repository.orm.trusted_device_repository import (
    TrustedDeviceRepository,
)

if TYPE_CHECKING:
    from xtr_security_two_factor.model.abstract_backup_code import AbstractBackupCode
    from xtr_security_two_factor.model.abstract_email_auth_code import AbstractEmailAuthCode
    from xtr_security_two_factor.model.abstract_email_credential import AbstractEmailCredential
    from xtr_security_two_factor.model.abstract_totp_credential import AbstractTotpCredential
    from xtr_security_two_factor.model.abstract_trusted_device import AbstractTrustedDevice

__all__ = [
    "backup_code_repository_factory",
    "email_auth_code_repository_factory",
    "email_credential_repository_factory",
    "totp_credential_repository_factory",
    "trusted_device_repository_factory",
]


def totp_credential_repository_factory(
    connection: str,
    credential_class: type[AbstractTotpCredential],
) -> Callable[..., TotpCredentialRepository]:
    """Return a factory building the enrolments' repository on ``connection``."""

    def two_factor_orm_totp_credential_repository(
        scope_factory: ScopeFactoryInterface,
        connection_registry: ConnectionRegistry,
    ) -> TotpCredentialRepository:
        return TotpCredentialRepository(
            scope_factory,
            connection_registry,
            connection,
            credential_class,
        )

    return named_factory(
        two_factor_orm_totp_credential_repository,
        "two_factor_orm_totp_credential_repository",
    )


def backup_code_repository_factory(
    connection: str,
    code_class: type[AbstractBackupCode],
) -> Callable[..., BackupCodeRepository]:
    """Return a factory building the backup codes' repository on ``connection``."""

    def two_factor_orm_backup_code_repository(
        scope_factory: ScopeFactoryInterface,
        connection_registry: ConnectionRegistry,
    ) -> BackupCodeRepository:
        return BackupCodeRepository(scope_factory, connection_registry, connection, code_class)

    return named_factory(
        two_factor_orm_backup_code_repository,
        "two_factor_orm_backup_code_repository",
    )


def trusted_device_repository_factory(
    connection: str,
    device_class: type[AbstractTrustedDevice],
) -> Callable[..., TrustedDeviceRepository]:
    """Return a factory building the trusted browsers' repository on ``connection``.

    It reads the end of a trust off the application's clock — the clock bundle
    is one this bundle brings along.
    """

    def two_factor_orm_trusted_device_repository(
        scope_factory: ScopeFactoryInterface,
        connection_registry: ConnectionRegistry,
        clock: ClockInterface,
    ) -> TrustedDeviceRepository:
        return TrustedDeviceRepository(
            scope_factory,
            connection_registry,
            connection,
            device_class,
            clock,
        )

    return named_factory(
        two_factor_orm_trusted_device_repository,
        "two_factor_orm_trusted_device_repository",
    )


def email_credential_repository_factory(
    connection: str,
    credential_class: type[AbstractEmailCredential],
) -> Callable[..., EmailCredentialRepository]:
    """Return a factory building the email addresses' repository on ``connection``."""

    def two_factor_orm_email_credential_repository(
        scope_factory: ScopeFactoryInterface,
        connection_registry: ConnectionRegistry,
    ) -> EmailCredentialRepository:
        return EmailCredentialRepository(
            scope_factory,
            connection_registry,
            connection,
            credential_class,
        )

    return named_factory(
        two_factor_orm_email_credential_repository,
        "two_factor_orm_email_credential_repository",
    )


def email_auth_code_repository_factory(
    connection: str,
    code_class: type[AbstractEmailAuthCode],
) -> Callable[..., EmailAuthCodeRepository]:
    """Return a factory building the emailed codes' repository on ``connection``.

    It is handed no clock: every read and sweep is told the instant it reads
    against, by the caller that read it off the application's clock.
    """

    def two_factor_orm_email_auth_code_repository(
        scope_factory: ScopeFactoryInterface,
        connection_registry: ConnectionRegistry,
    ) -> EmailAuthCodeRepository:
        return EmailAuthCodeRepository(scope_factory, connection_registry, connection, code_class)

    return named_factory(
        two_factor_orm_email_auth_code_repository,
        "two_factor_orm_email_auth_code_repository",
    )
