"""Credential records and user entities kept in this process, forgotten when it ends.

For tests and single-process demonstrations: each store decides a race under
one lock of its own, which no other process shares.
"""

from __future__ import annotations

from .credential_record_repository import CredentialRecordRepository
from .public_key_credential_user_entity_repository import (
    PublicKeyCredentialUserEntityRepository,
)

__all__ = ["CredentialRecordRepository", "PublicKeyCredentialUserEntityRepository"]
