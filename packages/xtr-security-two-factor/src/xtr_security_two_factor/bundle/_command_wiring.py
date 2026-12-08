"""Registering the console commands, each only while the factor it is about is offered.

A command is registered by the console bundle, not by this one: scanning a
command's module has the console read the marker
:func:`~xtr_console.as_command` left on its class and turn the class into a
service. So the modules are scanned one by one — the status and the disabling
of a user's factors always, the issuing of backup codes while they are offered,
the listing, forgetting and sweeping of trusted browsers while users may trust
one — and only with the console bundle active: the commands need the console
package, which that bundle brings, so nothing here imports them otherwise.

The status command reads every factor the deployment keeps; the stores it
reads are handed over in one object the bundle builds over exactly those, the
way it builds the revoker.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from xtr_dependency_injection import named_factory

from xtr_security_two_factor.repository.backup_code_repository_interface import (
    BackupCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.totp_credential_repository_interface import (
    TotpCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.trusted_device_repository_interface import (
    TrustedDeviceRepositoryInterface,
)

from ._kept_factors import KeptFactors

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_dependency_injection import ServiceConfigurator

    from xtr_security_two_factor.command._factor_stores import FactorStores

    from .two_factor_config import TwoFactorConfig

__all__ = ["register_commands"]

#: The package every command of this one is declared in.
_COMMANDS: Final = "xtr_security_two_factor.command"


def register_commands(services: ServiceConfigurator, config: TwoFactorConfig) -> None:
    """Scan the commands of the factors ``config`` offers, and build what the status reads."""
    kept = KeptFactors.of(config)
    _ = services.set(_factor_stores(kept))
    modules = ["two_factor_status_command", "two_factor_disable_command"]
    if kept.backup_codes:
        modules.append("generate_backup_codes_command")
    if kept.trusted_devices:
        modules.extend(
            (
                "list_trusted_devices_command",
                "forget_trusted_devices_command",
                "clear_expired_command",
            ),
        )
    services.load(*(f"{_COMMANDS}.{module}" for module in modules))


def _factor_stores(kept: KeptFactors) -> Callable[..., FactorStores]:
    """Return the factory of the stores the status command reads, over the factors kept.

    A store the deployment does not keep is never asked for: its parameter is
    left unnamed, and the container leaves it at its default.
    """
    from xtr_security_two_factor.command._factor_stores import (  # noqa: PLC0415 -- the command package needs the console, imported only with its bundle active
        FactorStores,
    )

    def two_factor_factor_stores(
        totp_credential_repository: TotpCredentialRepositoryInterface | None = None,
        backup_code_repository: BackupCodeRepositoryInterface | None = None,
        trusted_device_repository: TrustedDeviceRepositoryInterface | None = None,
    ) -> FactorStores:
        return FactorStores(
            totp_credential_repository=totp_credential_repository,
            backup_code_repository=backup_code_repository,
            trusted_device_repository=trusted_device_repository,
        )

    annotations: dict[str, object] = {"return": FactorStores}
    # Named only when kept, and never as an optional: the container leaves a
    # parameter annotated ``T | None`` to its default.
    if kept.totp_credentials:
        annotations["totp_credential_repository"] = TotpCredentialRepositoryInterface
    if kept.backup_codes:
        annotations["backup_code_repository"] = BackupCodeRepositoryInterface
    if kept.trusted_devices:
        annotations["trusted_device_repository"] = TrustedDeviceRepositoryInterface
    two_factor_factor_stores.__annotations__ = annotations
    return named_factory(two_factor_factor_stores, "two_factor_factor_stores")
