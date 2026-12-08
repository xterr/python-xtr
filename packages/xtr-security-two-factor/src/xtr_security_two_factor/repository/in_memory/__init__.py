"""Repositories that keep everything in this process.

For tests and single-process demonstrations. Nothing here survives the
process, and a second process shares none of it — so a deployment that runs
more than one worker gets a second step whose enrolments, codes and trusted
browsers exist on whichever worker wrote them.

Every one of them behaves like the stored repositories in every way that
matters: a user has one enrolment per realm, a time step is claimed, a code
spent, a validator changed and an address confirmed by exactly one caller
within the process, and expiry is read off a clock rather than off the
machine.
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
