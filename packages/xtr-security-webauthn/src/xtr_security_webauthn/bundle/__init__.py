"""What the passkey package is configured with.

The persistence a deployment keeps its passkeys in —
:class:`OrmPersistenceConfig`, :class:`InMemoryPersistenceConfig` or
:class:`CustomPersistenceConfig` — and the classes its records and entities
are: :class:`CredentialRecordConfig` and :class:`UserEntityConfig`.
"""

from __future__ import annotations

from .credential_record_config import CredentialRecordConfig
from .persistence_configs import (
    CustomPersistenceConfig,
    InMemoryPersistenceConfig,
    OrmPersistenceConfig,
)
from .user_entity_config import UserEntityConfig

__all__ = [
    "CredentialRecordConfig",
    "CustomPersistenceConfig",
    "InMemoryPersistenceConfig",
    "OrmPersistenceConfig",
    "UserEntityConfig",
]
