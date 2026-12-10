"""A setting the passkey package needs, missing or unusable."""

from __future__ import annotations

from typing import final

from .webauthn_error import WebauthnError

__all__ = ["InvalidConfigurationError"]


@final
class InvalidConfigurationError(WebauthnError, ValueError):
    """The passkey package cannot be built out of what a deployment configured.

    Some of what the package needs only the application can supply — the
    relying party's id, the secret decoy credentials are derived from — and
    there is no safe stand-in for any of them. The package builds and boots all
    the same, so a fresh application still runs its console; this is what the
    first service needing one of those settings raises, naming the setting.
    Also a :class:`ValueError`, because a configuration this package cannot read
    is a bad argument.
    """
