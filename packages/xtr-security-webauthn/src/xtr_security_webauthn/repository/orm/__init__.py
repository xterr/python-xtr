"""Credential records and user entities in a database, through the ORM integration.

Needs the package's ``orm`` extra. Each store serves the whole application and
holds no session: every read and write runs in a unit of work of its own, so a
write commits nothing the request being served has pending.
"""

from __future__ import annotations

from .credential_record_repository import CredentialRecordRepository
from .public_key_credential_user_entity_repository import (
    PublicKeyCredentialUserEntityRepository,
)

__all__ = ["CredentialRecordRepository", "PublicKeyCredentialUserEntityRepository"]
