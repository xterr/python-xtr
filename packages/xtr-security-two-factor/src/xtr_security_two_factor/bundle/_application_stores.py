"""The stores an application answers for itself, named under ``persistence``.

The bundle registers no store of its own then: it points each repository
interface at the service the application named, and has every store it left
unnamed refuse, naming the setting, when it is asked for. Which setting names
which interface is written once, here, because three readers need it — the
aliasing, the refusal of a store nothing registered, and the revoker the bundle
builds over the stores named.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, NoReturn

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_two_factor.repository.backup_code_repository_interface import (
    BackupCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.totp_credential_repository_interface import (
    TotpCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.trusted_device_repository_interface import (
    TrustedDeviceRepositoryInterface,
)
from xtr_security_two_factor.service.credentials_revoker_interface import (
    CredentialsRevokerInterface,
)

from ._no_persistence import CONFIG_FILE, refusing_store_factory

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

    from .persistence_configs import CustomPersistenceConfig

__all__ = ["refuse_unregistered_stores", "register_custom", "stores_of"]


def register_custom(persistence: CustomPersistenceConfig, services: ServiceConfigurator) -> None:
    """Point every repository interface at the store named, and have the others refuse.

    The revoker is left to the caller when none is named: the bundle builds
    its own over the stores that were.
    """
    for setting, interface, store in stores_of(persistence):
        if store is not None:
            services.alias(interface, store)
        elif interface is not CredentialsRevokerInterface:
            _ = services.set(
                refusing_store_factory(interface, partial(_refuse_an_unnamed_store, setting)),
            )


def stores_of(
    persistence: CustomPersistenceConfig,
) -> tuple[tuple[str, type, type | None], ...]:
    """Return every store a custom persistence names or leaves out: setting, interface, class."""
    return (
        (
            "persistence.totp_credential_repository",
            TotpCredentialRepositoryInterface,
            persistence.totp_credential_repository,
        ),
        (
            "persistence.backup_code_repository",
            BackupCodeRepositoryInterface,
            persistence.backup_code_repository,
        ),
        (
            "persistence.trusted_device_repository",
            TrustedDeviceRepositoryInterface,
            persistence.trusted_device_repository,
        ),
        (
            "persistence.credentials_revoker",
            CredentialsRevokerInterface,
            persistence.credentials_revoker,
        ),
    )


def refuse_unregistered_stores(
    persistence: CustomPersistenceConfig,
    builder: ContainerBuilder,
) -> None:
    """Refuse a named store nothing registered, naming every one that is missing.

    Run once every bundle has loaded and every scan has been read, which is
    the earliest moment the answer is final: a store may be registered by the
    application's own scan or by a bundle loaded after this one.

    Raises:
        InvalidConfigurationError: When any store named under ``persistence``
            is not a service of this container.
    """
    missing = [
        f"{setting} = {store.__qualname__}"
        for setting, _interface, store in stores_of(persistence)
        if store is not None and not (builder.has_definition(store) or builder.has_alias(store))
    ]
    if not missing:
        return
    named = "\n".join(f"  - {entry}" for entry in missing)
    raise InvalidConfigurationError(
        "This deployment keeps its users' second factors in stores of its own, and "
        f"persistence names {len(missing)} that this container does not hold:\n{named}\n"
        "Register each of them as a service — an application's own bundle's load_extension, "
        "or a scanned @service class — or choose another persistence.",
    )


def _refuse_an_unnamed_store(setting: str) -> NoReturn:
    """Refuse a store the application's own persistence left unnamed.

    Raises:
        InvalidConfigurationError: Always, naming the setting that would name it.
    """
    raise InvalidConfigurationError(
        f'The setting "{setting}" is not configured: this deployment keeps its users\' second '
        "factors in stores of its own and named none for this one. Name the store in "
        f"CustomPersistenceConfig in {CONFIG_FILE}, registered as a service.",
    )
