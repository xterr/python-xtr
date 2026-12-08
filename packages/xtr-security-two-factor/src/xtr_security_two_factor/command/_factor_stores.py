"""The stores of the factors a deployment keeps, as the status command reads them."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
    from xtr_security_two_factor.repository.backup_code_repository_interface import (
        BackupCodeRepositoryInterface,
    )
    from xtr_security_two_factor.repository.totp_credential_repository_interface import (
        TotpCredentialRepositoryInterface,
    )
    from xtr_security_two_factor.repository.trusted_device_repository_interface import (
        TrustedDeviceRepositoryInterface,
    )

__all__ = ["FactorStores"]


@final
@dataclass(frozen=True, slots=True)
class FactorStores:
    """The repository of each factor a deployment keeps, ``None`` for one it does not.

    Built by the bundle over the repositories of the factors switched on, the
    way it builds the revoker: a factor switched off has no repository, and
    the status command says nothing of it.

    Attributes:
        totp_credential_repository: Where the authenticator-app enrolments are
            kept, or ``None``.
        backup_code_repository: Where the backup codes are kept, or ``None``.
        trusted_device_repository: Where the trusted browsers are kept, or
            ``None``.
    """

    totp_credential_repository: TotpCredentialRepositoryInterface | None = None
    backup_code_repository: BackupCodeRepositoryInterface | None = None
    trusted_device_repository: TrustedDeviceRepositoryInterface | None = None
