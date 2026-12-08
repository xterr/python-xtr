"""The stores of the factors a deployment keeps, as the commands read them."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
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

__all__ = ["FactorStores"]


@final
@dataclass(frozen=True, slots=True)
class FactorStores:
    """The repository of each factor a deployment keeps, ``None`` for one it does not.

    Built by the bundle over the repositories of the factors switched on, the
    way it builds the revoker: a factor switched off has no repository, the
    status command says nothing of it, and the sweep leaves it alone.

    Attributes:
        totp_credential_repository: Where the authenticator-app enrolments are
            kept, or ``None``.
        backup_code_repository: Where the backup codes are kept, or ``None``.
        trusted_device_repository: Where the trusted browsers are kept, or
            ``None``.
        email_credential_repository: Where the email addresses codes are sent
            to are kept, or ``None``.
        email_auth_code_repository: Where the codes sent by email are kept, or
            ``None``.
    """

    totp_credential_repository: TotpCredentialRepositoryInterface | None = None
    backup_code_repository: BackupCodeRepositoryInterface | None = None
    trusted_device_repository: TrustedDeviceRepositoryInterface | None = None
    email_credential_repository: EmailCredentialRepositoryInterface | None = None
    email_auth_code_repository: EmailAuthCodeRepositoryInterface | None = None
