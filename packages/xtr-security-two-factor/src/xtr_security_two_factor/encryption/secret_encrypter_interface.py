"""What encrypts a second factor's secret for storage, and reads it back."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

__all__ = ["SecretEncrypterInterface"]


@runtime_checkable
class SecretEncrypterInterface(Protocol):
    """Turns a secret into text a store keeps, and that text back into the secret.

    The text is what a stored model holds — a plain string any store keeps as
    it stands — and it says nothing of the secret to whoever reads it without
    the key. Reading back text that was altered, cut short or written under a
    key no longer held is refused, never answered with something else.
    """

    def encrypt(self, plaintext: bytes) -> str:
        """Return ``plaintext`` encrypted, as text a store keeps."""
        ...

    def decrypt(self, token: str) -> bytes:
        """Return the secret ``token`` was encrypted from.

        Raises:
            SecretDecryptionError: When ``token`` is not text this encrypter
                wrote, was altered, or was written under a key no longer held.
        """
        ...
