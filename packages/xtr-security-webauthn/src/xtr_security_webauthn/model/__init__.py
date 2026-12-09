"""What the package keeps about a registered passkey and the user it signs in.

A :class:`CredentialRecordInterface` is a credential a user registered: its
key, the user it signs in, what its attestation proved and how it was last used.
:class:`AbstractCredentialRecord` is the base an application's own class extends,
and :class:`CredentialRecord` the one shipped.

A :class:`UserEntityInterface` is the user those credentials sign in: the opaque
handle their passkeys carry, and the identifier the firewall loads them by.
:class:`AbstractUserEntity` is the base an application's own class extends, and
:class:`UserEntity` the one shipped.
"""

from __future__ import annotations

from .abstract_credential_record import AbstractCredentialRecord
from .abstract_user_entity import AbstractUserEntity
from .credential_record import CredentialRecord
from .credential_record_interface import CredentialRecordInterface
from .user_entity import UserEntity
from .user_entity_interface import UserEntityInterface

__all__ = [
    "AbstractCredentialRecord",
    "AbstractUserEntity",
    "CredentialRecord",
    "CredentialRecordInterface",
    "UserEntity",
    "UserEntityInterface",
]
