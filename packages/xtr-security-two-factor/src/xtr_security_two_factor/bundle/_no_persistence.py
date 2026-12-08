"""What stands in for the stores when a deployment has named no persistence.

The bundle has to build without configuration, and a second step with nowhere
to keep its users' factors cannot work — so every store is registered as
something that refuses, naming the setting, the first time one is asked for.
Registering nothing instead would leave the container reporting an unknown
service, which says nothing about the setting that is missing.

Only the stores of the factors the deployment keeps stand in: a factor
switched off has no store at all.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, NoReturn

from xtr_dependency_injection import named_factory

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

if TYPE_CHECKING:
    from collections.abc import Callable

    from ._kept_factors import KeptFactors

__all__ = [
    "CONFIG_FILE",
    "UNCONFIGURED_STORES",
    "refuse_without_persistence",
    "refusing_store_factory",
    "unconfigured_store_factories",
]

CONFIG_FILE: Final = "<app>/config/packages/two_factor.py"
"""Where an application writes this bundle's configuration."""

UNCONFIGURED_STORES: Final[tuple[type, ...]] = (
    TotpCredentialRepositoryInterface,
    BackupCodeRepositoryInterface,
    TrustedDeviceRepositoryInterface,
    EmailCredentialRepositoryInterface,
    EmailAuthCodeRepositoryInterface,
    CredentialsRevokerInterface,
)
"""Every store a persistence supplies, each of which has to answer for itself."""


def unconfigured_store_factories(kept: KeptFactors) -> tuple[Callable[..., object], ...]:
    """Return one refusing factory per store ``kept`` asks for, keyed by the interface it fills."""
    wanted: dict[type, bool] = {
        TotpCredentialRepositoryInterface: kept.totp_credentials,
        BackupCodeRepositoryInterface: kept.backup_codes,
        TrustedDeviceRepositoryInterface: kept.trusted_devices,
        EmailCredentialRepositoryInterface: kept.email,
        EmailAuthCodeRepositoryInterface: kept.email,
    }
    return tuple(
        refusing_store_factory(interface, refuse_without_persistence)
        for interface in UNCONFIGURED_STORES
        if wanted.get(interface, True)
    )


def refusing_store_factory(
    interface: type,
    refusal: Callable[[], NoReturn],
) -> Callable[..., object]:
    """Return a factory of ``interface`` that refuses through ``refusal`` when asked for."""

    def two_factor_unconfigured_store() -> object:
        refusal()

    two_factor_unconfigured_store.__annotations__ = {"return": interface}

    return named_factory(
        two_factor_unconfigured_store,
        f"two_factor_unconfigured_{interface.__name__}",
    )


def refuse_without_persistence() -> NoReturn:
    """Refuse a second step with nowhere for its users' factors to live.

    Raises:
        InvalidConfigurationError: Always. Registered in place of every store
            when ``persistence`` is unset, so the refusal arrives when one is
            first asked for rather than when the container is built.
    """
    raise InvalidConfigurationError(
        'The setting "persistence" is not configured, so there is nowhere for the users\' '
        f"second factors to live. Write it in {CONFIG_FILE}: "
        "persistence=InMemoryPersistenceConfig() for a test or a demonstration, "
        "OrmPersistenceConfig() for a database, CustomPersistenceConfig(...) for stores the "
        "application already has.",
    )
