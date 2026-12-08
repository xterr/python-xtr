"""The tables a stored deployment keeps its users' second factors in, and the mapping.

One driver, built from the table prefix and the class each model is. The
bundle hands it to the ORM integration's mapping pass, which puts the tables
into the definitions of the connection the application picked — so the
application generates its own revision from them, rather than running one
shipped here.

An application owning a model's class mixes that model's mixin —
:class:`TotpCredentialMappingMixin`, :class:`BackupCodeMappingMixin`,
:class:`TrustedDeviceMappingMixin`, :class:`EmailCredentialMappingMixin`,
:class:`EmailAuthCodeMappingMixin` — into it for the columns, maps it itself,
and the driver leaves the shipped table out.
"""

from __future__ import annotations

from .backup_code_mapping_mixin import BackupCodeMappingMixin
from .driver import Driver
from .email_auth_code_mapping_mixin import EmailAuthCodeMappingMixin
from .email_credential_mapping_mixin import EmailCredentialMappingMixin
from .mapped_table import mapped_table
from .totp_credential_mapping_mixin import TotpCredentialMappingMixin
from .trusted_device_mapping_mixin import TrustedDeviceMappingMixin

__all__ = [
    "BackupCodeMappingMixin",
    "Driver",
    "EmailAuthCodeMappingMixin",
    "EmailCredentialMappingMixin",
    "TotpCredentialMappingMixin",
    "TrustedDeviceMappingMixin",
    "mapped_table",
]
