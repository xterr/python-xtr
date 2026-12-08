"""Where the stored models live, one contract per kind of thing kept.

The storage half of the second step. Providers and listeners never reach a
store directly: they reach one of these contracts, and a deployment chooses
where its users' second factors actually live by choosing the repositories —
in the bundle's ``persistence`` setting, or by naming stores of its own.

One contract per stored model, each with no more than the second step needs,
and each with the writes two sign-ins can race over made a compare-and-set: a
time step claimed (:class:`TotpCredentialRepositoryInterface`), a backup code
spent (:class:`BackupCodeRepositoryInterface`), a trusted browser's validator
changed (:class:`TrustedDeviceRepositoryInterface`), a begun email address
confirmed (:class:`EmailCredentialRepositoryInterface`), an emailed code spent
or counted wrong (:class:`EmailAuthCodeRepositoryInterface`).

:mod:`xtr_security_two_factor.repository.in_memory` holds everything in the
process, for tests and demonstrations;
``xtr_security_two_factor.repository.orm`` keeps it in a database, which is
what a deployment of more than one worker needs.
"""

from __future__ import annotations

from .backup_code_repository_interface import BackupCodeRepositoryInterface
from .email_auth_code_repository_interface import EmailAuthCodeRepositoryInterface
from .email_credential_repository_interface import EmailCredentialRepositoryInterface
from .totp_credential_repository_interface import TotpCredentialRepositoryInterface
from .trusted_device_repository_interface import TrustedDeviceRepositoryInterface

__all__ = [
    "BackupCodeRepositoryInterface",
    "EmailAuthCodeRepositoryInterface",
    "EmailCredentialRepositoryInterface",
    "TotpCredentialRepositoryInterface",
    "TrustedDeviceRepositoryInterface",
]
