"""The stores an application answers for itself, named under ``persistence``.

The bundle registers no store of its own then: it points each repository
interface at the service the application named, and has every store it left
unnamed refuse, naming the setting, when it is asked for. Which setting names
which interface is written once, here, because four readers need it — the
aliasing, the refusal of a store nothing registered, the refusal of a factor
switched on with no store, and the revoker the bundle builds over the stores
named.

A factor the deployment does not keep has no store at all: a store named for
it is left alone, and nothing refuses in its place.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from typing import TYPE_CHECKING, NoReturn, final

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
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
from xtr_security_two_factor.service.credentials_revoker_interface import (
    CredentialsRevokerInterface,
)

from ._no_persistence import CONFIG_FILE, refusing_store_factory

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

    from ._kept_factors import KeptFactors
    from .persistence_configs import CustomPersistenceConfig

__all__ = [
    "NamedStore",
    "refuse_unnamed_stores",
    "refuse_unregistered_stores",
    "register_custom",
    "stores_of",
]


@final
@dataclass(frozen=True, slots=True)
class NamedStore:
    """One store a custom persistence names or leaves out.

    Attributes:
        setting: The setting naming it, as an error names it.
        interface: The interface the store fills.
        store: The class the application named, or ``None``.
        kept: Whether the deployment keeps the factor the store holds.
        switched_on_by: The setting switching the factor on, when one does: a
            factor switched on with no store is refused as the application is
            built.
    """

    setting: str
    interface: type
    store: type | None
    kept: bool
    switched_on_by: str | None = None


def register_custom(
    persistence: CustomPersistenceConfig,
    services: ServiceConfigurator,
    kept: KeptFactors,
) -> None:
    """Point every kept factor's interface at the store named, and have the others refuse.

    The revoker is left to the caller when none is named: the bundle builds
    its own over the stores that were.
    """
    for named in stores_of(persistence, kept):
        if not named.kept:
            continue
        if named.store is not None:
            services.alias(named.interface, named.store)
        elif named.interface is not CredentialsRevokerInterface:
            _ = services.set(
                refusing_store_factory(
                    named.interface,
                    partial(_refuse_an_unnamed_store, named.setting),
                ),
            )


def stores_of(persistence: CustomPersistenceConfig, kept: KeptFactors) -> tuple[NamedStore, ...]:
    """Return every store a custom persistence names or leaves out, and whether it is kept."""
    return (
        NamedStore(
            "persistence.totp_credential_repository",
            TotpCredentialRepositoryInterface,
            persistence.totp_credential_repository,
            kept=kept.totp_credentials,
            switched_on_by="totp.enabled",
        ),
        NamedStore(
            "persistence.backup_code_repository",
            BackupCodeRepositoryInterface,
            persistence.backup_code_repository,
            kept=kept.backup_codes,
            switched_on_by="backup_codes.enabled",
        ),
        NamedStore(
            "persistence.trusted_device_repository",
            TrustedDeviceRepositoryInterface,
            persistence.trusted_device_repository,
            kept=kept.trusted_devices,
            switched_on_by="trusted_device.enabled",
        ),
        NamedStore(
            "persistence.email_credential_repository",
            EmailCredentialRepositoryInterface,
            persistence.email_credential_repository,
            kept=kept.email,
            switched_on_by="email.enabled",
        ),
        NamedStore(
            "persistence.email_auth_code_repository",
            EmailAuthCodeRepositoryInterface,
            persistence.email_auth_code_repository,
            kept=kept.email,
            switched_on_by="email.enabled",
        ),
        NamedStore(
            "persistence.credentials_revoker",
            CredentialsRevokerInterface,
            persistence.credentials_revoker,
            kept=True,
        ),
    )


def refuse_unregistered_stores(
    persistence: CustomPersistenceConfig,
    builder: ContainerBuilder,
    kept: KeptFactors,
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
        f"{named.setting} = {named.store.__qualname__}"
        for named in stores_of(persistence, kept)
        if named.store is not None
        and not (builder.has_definition(named.store) or builder.has_alias(named.store))
    ]
    if not missing:
        return
    listed = "\n".join(f"  - {entry}" for entry in missing)
    raise InvalidConfigurationError(
        "This deployment keeps its users' second factors in stores of its own, and "
        f"persistence names {len(missing)} that this container does not hold:\n{listed}\n"
        "Register each of them as a service — an application's own bundle's load_extension, "
        "or a scanned @service class — or choose another persistence.",
    )


def refuse_unnamed_stores(persistence: CustomPersistenceConfig, kept: KeptFactors) -> None:
    """Refuse a factor switched on whose store the application's own persistence leaves out.

    Raises:
        InvalidConfigurationError: When a factor a setting switches on has no
            store named, naming both settings.
    """
    missing = [
        f"{named.setting} (needed by {named.switched_on_by})"
        for named in stores_of(persistence, kept)
        if named.kept and named.store is None and named.switched_on_by is not None
    ]
    if not missing:
        return
    listed = "\n".join(f"  - {entry}" for entry in missing)
    raise InvalidConfigurationError(
        "This deployment keeps its users' second factors in stores of its own, and names none "
        f"for {len(missing)} it switches on:\n{listed}\n"
        f"Name each store in CustomPersistenceConfig in {CONFIG_FILE}, registered as a service, "
        "or switch the factor off.",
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
