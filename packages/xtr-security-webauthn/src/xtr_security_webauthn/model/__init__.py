"""What the package keeps about a registered passkey.

A :class:`CredentialRecordInterface` is a credential a user registered: its
key, the user it signs in, what its attestation proved and how it was last used.
:class:`AbstractCredentialRecord` is the base an application's own class extends,
and :class:`CredentialRecord` the one shipped.
"""

from __future__ import annotations

from .abstract_credential_record import AbstractCredentialRecord
from .credential_record import CredentialRecord
from .credential_record_interface import CredentialRecordInterface

__all__ = ["AbstractCredentialRecord", "CredentialRecord", "CredentialRecordInterface"]
