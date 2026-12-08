"""Keeping a second factor's secret unreadable where it is stored.

An authenticator app's secret is what every code of it is computed from:
whoever reads it off a copy of the store makes codes as the app does. So the
secret is kept encrypted, with a key the application holds apart from the
store.

- :class:`SecretEncrypterInterface` — what encrypts a secret for storage, and
  reads it back.
- :class:`AesGcmSecretEncrypter` — AES-256-GCM, under keys the application
  supplies: the first encrypts, every one decrypts, so a key is replaced
  without re-encrypting what the old one wrote.
"""

from __future__ import annotations

from .aes_gcm_secret_encrypter import AesGcmSecretEncrypter
from .secret_encrypter_interface import SecretEncrypterInterface

__all__ = ["AesGcmSecretEncrypter", "SecretEncrypterInterface"]
