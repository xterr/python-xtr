"""What the passkey package is configured with.

:class:`WebauthnConfig` configures passkeys for the application: the relying
party, the profiles options are made of, where pending options wait —
:class:`SessionOptionsStorageConfig` or :class:`CacheOptionsStorageConfig` —
and the persistence a deployment keeps its passkeys in —
:class:`OrmPersistenceConfig`, :class:`InMemoryPersistenceConfig` or
:class:`CustomPersistenceConfig` — with the classes its records and entities
are: :class:`CredentialRecordConfig` and :class:`UserEntityConfig`.

A firewall signs users in with a passkey by listing a
:class:`WebauthnAuthenticatorConfig`, its options requests counted under an
:class:`OptionsThrottlingConfig`.
"""

from __future__ import annotations

from .credential_record_config import CredentialRecordConfig
from .options_storage_configs import CacheOptionsStorageConfig, SessionOptionsStorageConfig
from .options_throttling_config import OptionsThrottlingConfig
from .persistence_configs import (
    CustomPersistenceConfig,
    InMemoryPersistenceConfig,
    OrmPersistenceConfig,
)
from .user_entity_config import UserEntityConfig
from .webauthn_authenticator_config import WebauthnAuthenticatorConfig
from .webauthn_bundle import WebauthnBundle
from .webauthn_config import WebauthnConfig

__all__ = [
    "CacheOptionsStorageConfig",
    "CredentialRecordConfig",
    "CustomPersistenceConfig",
    "InMemoryPersistenceConfig",
    "OptionsThrottlingConfig",
    "OrmPersistenceConfig",
    "SessionOptionsStorageConfig",
    "UserEntityConfig",
    "WebauthnAuthenticatorConfig",
    "WebauthnBundle",
    "WebauthnConfig",
]
