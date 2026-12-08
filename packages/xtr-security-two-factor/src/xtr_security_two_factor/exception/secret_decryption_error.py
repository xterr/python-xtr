"""A stored secret that cannot be read back."""

from __future__ import annotations

from typing import final

from .two_factor_error import TwoFactorError

__all__ = ["SecretDecryptionError"]


@final
class SecretDecryptionError(TwoFactorError):
    """A second factor's stored secret did not decrypt.

    The text was altered, cut short, or written under a key the application
    no longer configures — never something a user typed, so no authentication
    error: a secret that cannot be read is a fault of the store or of the
    keys, and surfaces as the server error it is. The message says which of
    the three it was, and never quotes the text.
    """
