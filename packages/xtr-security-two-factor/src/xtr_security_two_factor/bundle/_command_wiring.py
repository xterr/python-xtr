"""Registering the console commands, each only while the factor it is about is offered.

A command is registered by the console bundle, not by this one: scanning a
command's module has the console read the marker
:func:`~xtr_console.as_command` left on its class and turn the class into a
service. So the modules are scanned one by one — the status and the disabling
of a user's factors always, the issuing of backup codes while they are offered,
the listing and forgetting of trusted browsers while users may trust one, the
sweep while there are trusted browsers or emailed codes to sweep — and only
with the console bundle active: the commands need the console package, which
that bundle brings, so nothing here imports them otherwise. The command
printing an authenticator app's current code is scanned in the ``dev``
environment alone, and only while apps are offered: it reads a secret no other
deployment should let a terminal compute codes from.

The status command and the sweep read every factor the deployment keeps; the
stores they read are handed over in one object the bundle builds over exactly
those, the way it builds the revoker.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from xtr_dependency_injection import named_factory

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

from ._kept_factors import KeptFactors

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

    from xtr_security_two_factor.command._factor_stores import FactorStores

    from .two_factor_config import TwoFactorConfig

__all__ = ["register_commands"]

#: The package every command of this one is declared in.
_COMMANDS: Final = "xtr_security_two_factor.command"


#: The one environment the command printing an app's current code is registered in.
_DEV_ENVIRONMENT: Final = "dev"


def register_commands(
    services: ServiceConfigurator,
    config: TwoFactorConfig,
    builder: ContainerBuilder,
) -> None:
    """Scan the commands of the factors ``config`` offers, and build the stores they read."""
    kept = KeptFactors.of(config)
    _ = services.set(_factor_stores(kept))
    modules = ["two_factor_status_command", "two_factor_disable_command"]
    if kept.backup_codes:
        modules.append("generate_backup_codes_command")
    if kept.trusted_devices:
        modules.extend(("list_trusted_devices_command", "forget_trusted_devices_command"))
    if kept.trusted_devices or kept.email:
        modules.append("clear_expired_command")
    if (
        kept.totp_credentials
        and str(builder.get_parameter("kernel.environment")) == _DEV_ENVIRONMENT
    ):
        modules.append("two_factor_dev_code_command")
    services.load(*(f"{_COMMANDS}.{module}" for module in modules))


def _factor_stores(kept: KeptFactors) -> Callable[..., FactorStores]:
    """Return the factory of the stores the commands read, over the factors kept.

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
        email_credential_repository: EmailCredentialRepositoryInterface | None = None,
        email_auth_code_repository: EmailAuthCodeRepositoryInterface | None = None,
    ) -> FactorStores:
        return FactorStores(
            totp_credential_repository=totp_credential_repository,
            backup_code_repository=backup_code_repository,
            trusted_device_repository=trusted_device_repository,
            email_credential_repository=email_credential_repository,
            email_auth_code_repository=email_auth_code_repository,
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
    if kept.email:
        annotations["email_credential_repository"] = EmailCredentialRepositoryInterface
        annotations["email_auth_code_repository"] = EmailAuthCodeRepositoryInterface
    two_factor_factor_stores.__annotations__ = annotations
    return named_factory(two_factor_factor_stores, "two_factor_factor_stores")
