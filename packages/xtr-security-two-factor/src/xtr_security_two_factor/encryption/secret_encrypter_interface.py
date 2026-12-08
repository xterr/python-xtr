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
    key no longer held is refused, never answered with something else; so is
    text read back for anything but what it was bound to when encrypted.
    """

    def encrypt(self, plaintext: bytes, *, associated_data: bytes = b"") -> str:
        """Return ``plaintext`` encrypted, as text a store keeps.

        Args:
            plaintext: The secret.
            associated_data: What the secret is bound to — authenticated with
                it, never written in the text: reading it back takes the same.
        """
        ...

    def decrypt(self, token: str, *, associated_data: bytes = b"") -> bytes:
        """Return the secret ``token`` was encrypted from.

        Args:
            token: The text a store keeps.
            associated_data: What the secret was bound to when encrypted.

        Raises:
            SecretDecryptionError: When ``token`` is not text this encrypter
                wrote, was altered, was written under a key no longer held, or
                was bound to something other than ``associated_data``.
        """
        ...
