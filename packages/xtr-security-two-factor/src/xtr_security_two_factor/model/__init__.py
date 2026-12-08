"""What the second step keeps about a user's factors, and what a user class implements.

The stored side of the second step. Each is a plain record with accessors and
the little behaviour that keeps it honest — an authenticator-app enrolment
(:class:`TotpCredentialInterface`), a backup code (:class:`BackupCodeInterface`),
a trusted browser (:class:`TrustedDeviceInterface`) — and each is reachable
only through its repository, so an application chooses where they live without
the second step knowing.

Each comes as a contract, an abstract base holding the behaviour, and the class
shipped for a deployment that needs nothing more. The abstract base is the one
meant to be extended: a deployment needing columns of its own derives from it
and names the result in the bundle's ``classname`` setting of that model.

:class:`PreferredProviderInterface` is the one an application's user class
implements: the second factor its user would rather be asked for first.
"""

from __future__ import annotations

from .abstract_backup_code import AbstractBackupCode
from .abstract_totp_credential import AbstractTotpCredential
from .abstract_trusted_device import AbstractTrustedDevice
from .backup_code import BackupCode
from .backup_code_interface import BackupCodeInterface
from .preferred_provider_interface import PreferredProviderInterface
from .totp_credential import TotpCredential
from .totp_credential_interface import TotpCredentialInterface
from .trusted_device import TrustedDevice
from .trusted_device_interface import TrustedDeviceInterface

__all__ = [
    "AbstractBackupCode",
    "AbstractTotpCredential",
    "AbstractTrustedDevice",
    "BackupCode",
    "BackupCodeInterface",
    "PreferredProviderInterface",
    "TotpCredential",
    "TotpCredentialInterface",
    "TrustedDevice",
    "TrustedDeviceInterface",
]
