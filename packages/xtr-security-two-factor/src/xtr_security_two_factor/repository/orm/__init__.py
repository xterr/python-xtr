"""Repositories that keep everything in a database, through the ORM.

What a deployment of more than one worker needs: the enrolments, codes and
trusted browsers live where every worker can read them, so a code accepted by
one is refused by another, and a browser forgotten on one is forgotten on all.

Each reads and writes the stored models — the shipped ones, mapped by
:class:`~xtr_security_two_factor.persistence.mapping.driver.Driver`, or the
application's own — through the session of a unit of work of its own, never
the one of the request being served, and commits its own writes: a time step
claimed or a code spent is stored before the sign-in it lets in goes on, and
storing one commits nothing the application has pending.

Importing this package imports the ORM, which the ``orm`` extra installs.
"""

from __future__ import annotations

from .backup_code_repository import BackupCodeRepository
from .email_auth_code_repository import EmailAuthCodeRepository
from .email_credential_repository import EmailCredentialRepository
from .totp_credential_repository import TotpCredentialRepository
from .trusted_device_repository import TrustedDeviceRepository

__all__ = [
    "BackupCodeRepository",
    "EmailAuthCodeRepository",
    "EmailCredentialRepository",
    "TotpCredentialRepository",
    "TrustedDeviceRepository",
]
