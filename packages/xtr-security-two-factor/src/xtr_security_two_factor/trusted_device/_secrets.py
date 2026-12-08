"""The secrets a trusted browser's validator is hashed with, as the setting names them."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["secrets_of"]

_SECRET_BYTES: Final = 32
"""How many bytes each secret the validators are hashed with must have at least."""


def secrets_of(secret: str | Sequence[str] | None) -> tuple[str, ...]:
    """Return the secrets ``secret`` names, the one hashing first.

    Raises:
        InvalidConfigurationError: When it names none, an empty one, or one
            shorter than 32 bytes — a key of an HMAC's own length at least.
    """
    secrets = (secret,) if isinstance(secret, str) else tuple(secret or ())
    if not secrets or "" in secrets:
        raise InvalidConfigurationError(
            "The trusted browsers' validators are hashed with a secret the application must "
            'supply, and none is set: set "trusted_device.secret" in TwoFactorConfig — never '
            "generated, the same on every server.",
        )
    for position, held in enumerate(secrets):
        if len(held.encode()) < _SECRET_BYTES:
            raise InvalidConfigurationError(
                f'The secret at position {position} of "trusted_device.secret" holds '
                f"{len(held.encode())} bytes; use a random secret of at least {_SECRET_BYTES} "
                "bytes.",
            )
    return secrets
