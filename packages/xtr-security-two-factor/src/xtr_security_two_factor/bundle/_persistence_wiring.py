"""Registering where a deployment keeps its users' second factors.

One of three answers: in this process, in stores the application answers for,
or — until a deployment says — in stores that refuse and name the setting.
Kept apart from the bundle because it is the one choice that decides a whole
set of services, and because one answer has something to say once every
bundle has loaded.

Every repository is wired whenever a persistence is chosen. The factors become
features of their own — an authenticator app, backup codes, trusted browsers —
each switched on by its own setting, and a factor switched off then has no
repository, no table, and no part in the revoker.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_clock import ClockInterface

from xtr_security_two_factor.repository.backup_code_repository_interface import (
    BackupCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.in_memory.backup_code_repository import (
    BackupCodeRepository as InMemoryBackupCodeRepository,
)
from xtr_security_two_factor.repository.in_memory.totp_credential_repository import (
    TotpCredentialRepository as InMemoryTotpCredentialRepository,
)
from xtr_security_two_factor.repository.in_memory.trusted_device_repository import (
    TrustedDeviceRepository as InMemoryTrustedDeviceRepository,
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

from ._application_stores import refuse_unregistered_stores, register_custom
from ._no_persistence import unconfigured_store_factories
from .persistence_configs import CustomPersistenceConfig, InMemoryPersistenceConfig

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

    from .two_factor_config import TwoFactorConfig

__all__ = ["PersistenceWiring", "credentials_revoker_factory"]


@final
class PersistenceWiring:
    """Registers the stores of one deployment, and refuses ones nothing can serve.

    It outlives the ``load_extension`` hook because one of its answers is only
    final later: a store an application named is looked for once every bundle
    has loaded and every scan has been read.
    """

    __slots__ = ("_custom",)

    def __init__(self) -> None:
        """Hold nothing yet: the stores arrive in ``load_extension``."""
        self._custom: CustomPersistenceConfig | None = None

    def register(self, config: TwoFactorConfig, services: ServiceConfigurator) -> None:
        """Register where this deployment's second factors live."""
        persistence = config.persistence
        self._custom = None
        if isinstance(persistence, InMemoryPersistenceConfig):
            _register_in_memory(services)
        elif isinstance(persistence, CustomPersistenceConfig):
            self._custom = persistence
            _register_custom(persistence, services)
        else:
            # Nothing was chosen. Every store refuses when it is first asked
            # for, naming the setting — rather than the container reporting an
            # unknown service, which says nothing about what is missing.
            for factory in unconfigured_store_factories():
                _ = services.set(factory)

    def refuse_what_nothing_can_serve(self, builder: ContainerBuilder) -> None:
        """Refuse a persistence this container cannot answer for.

        Raises:
            InvalidConfigurationError: When this deployment named stores of its
                own and one of them is not a registered service.
        """
        if self._custom is not None:
            refuse_unregistered_stores(self._custom, builder)


def credentials_revoker_factory(
    *,
    totp_credentials: bool,
    backup_codes: bool,
    trusted_devices: bool,
) -> Callable[..., CredentialsRevoker]:
    """Return the factory of the revoker over the repositories a deployment keeps.

    A repository the deployment does not keep is never asked for: its
    parameter is left unnamed, and the container leaves it at its default.
    """

    def two_factor_credentials_revoker(
        totp_credential_repository: TotpCredentialRepositoryInterface | None = None,
        backup_code_repository: BackupCodeRepositoryInterface | None = None,
        trusted_device_repository: TrustedDeviceRepositoryInterface | None = None,
    ) -> CredentialsRevoker:
        return CredentialsRevoker(
            totp_credential_repository=totp_credential_repository,
            backup_code_repository=backup_code_repository,
            trusted_device_repository=trusted_device_repository,
        )

    annotations: dict[str, object] = {"return": CredentialsRevoker}
    # Named only when kept, and never as an optional: the container leaves a
    # parameter annotated ``T | None`` to its default.
    if totp_credentials:
        annotations["totp_credential_repository"] = TotpCredentialRepositoryInterface
    if backup_codes:
        annotations["backup_code_repository"] = BackupCodeRepositoryInterface
    if trusted_devices:
        annotations["trusted_device_repository"] = TrustedDeviceRepositoryInterface
    two_factor_credentials_revoker.__annotations__ = annotations

    return two_factor_credentials_revoker


def _register_in_memory(services: ServiceConfigurator) -> None:
    """Keep everything in this process, forgotten when it ends."""
    _ = services.set(InMemoryTotpCredentialRepository)
    services.alias(TotpCredentialRepositoryInterface, InMemoryTotpCredentialRepository)
    _ = services.set(InMemoryBackupCodeRepository)
    services.alias(BackupCodeRepositoryInterface, InMemoryBackupCodeRepository)
    _ = services.set(_in_memory_trusted_device_repository)
    services.alias(TrustedDeviceRepositoryInterface, InMemoryTrustedDeviceRepository)
    _register_revoker(services, totp_credentials=True, backup_codes=True, trusted_devices=True)


def _register_custom(persistence: CustomPersistenceConfig, services: ServiceConfigurator) -> None:
    """Keep everything in the application's own stores, and revoke through them."""
    register_custom(persistence, services)
    if persistence.credentials_revoker is not None:
        return
    _register_revoker(
        services,
        totp_credentials=persistence.totp_credential_repository is not None,
        backup_codes=persistence.backup_code_repository is not None,
        trusted_devices=persistence.trusted_device_repository is not None,
    )


def _register_revoker(
    services: ServiceConfigurator,
    *,
    totp_credentials: bool,
    backup_codes: bool,
    trusted_devices: bool,
) -> None:
    """Register the bundle's own revoker over the repositories the deployment keeps."""
    _ = services.set(
        credentials_revoker_factory(
            totp_credentials=totp_credentials,
            backup_codes=backup_codes,
            trusted_devices=trusted_devices,
        ),
    )
    services.alias(CredentialsRevokerInterface, CredentialsRevoker)


def _in_memory_trusted_device_repository(clock: ClockInterface) -> InMemoryTrustedDeviceRepository:
    """Build the trusted browsers' in-process repository, on the application's clock."""
    return InMemoryTrustedDeviceRepository(clock)


_in_memory_trusted_device_repository.__annotations__ = {
    "clock": ClockInterface,
    "return": InMemoryTrustedDeviceRepository,
}
