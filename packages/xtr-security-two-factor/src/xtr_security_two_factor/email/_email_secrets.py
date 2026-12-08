"""The secrets the emailed codes are hashed with, as the setting names them."""

from __future__ import annotations

import hmac
from types import MappingProxyType
from typing import TYPE_CHECKING, Final

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

__all__ = ["NO_OTHER_SECRETS", "email_secrets_of"]

_SECRET_BYTES: Final = 32
"""How many bytes each secret the codes are hashed with must have at least."""

NO_OTHER_SECRETS: Final[Mapping[str, Sequence[str]]] = MappingProxyType({})
"""No other setting's secret to keep the email secret apart from."""


def email_secrets_of(
    secret: str | Sequence[str] | None,
    other_secrets: Mapping[str, Sequence[str]],
) -> tuple[str, ...]:
    """Return the secrets ``secret`` names, the one hashing first.

    A secret shared with another setting would tie two keys together: whoever
    learns one — from a log, a leaked environment — learns the other, and a
    keyed hash made for one purpose could be made to stand for another.

    Args:
        secret: What ``email.secret`` holds.
        other_secrets: The secrets the step's other settings hold, by setting
            name, none of which the email secret may be.

    Raises:
        InvalidConfigurationError: When it names none, an empty one, one
            shorter than 32 bytes — a key of an HMAC's own length at least — or
            one another setting holds too, naming that setting but never the
            secret.
    """
    secrets = (secret,) if isinstance(secret, str) else tuple(secret or ())
    if not secrets or "" in secrets:
        raise InvalidConfigurationError(
            "The codes sent by email are hashed with a secret the application must supply, and "
            'none is set: set "email.secret" in TwoFactorConfig — never generated, the same on '
            "every server.",
        )
    for position, held in enumerate(secrets):
        if len(held.encode()) < _SECRET_BYTES:
            raise InvalidConfigurationError(
                f'The secret at position {position} of "email.secret" holds '
                f"{len(held.encode())} bytes; use a random secret of at least {_SECRET_BYTES} "
                "bytes.",
            )
        for setting, others in other_secrets.items():
            if any(hmac.compare_digest(held.encode(), other.encode()) for other in others if other):
                raise InvalidConfigurationError(
                    f'The secret at position {position} of "email.secret" is one "{setting}" '
                    "holds too; give each setting a secret of its own.",
                )
    return secrets
