"""A setting the second step needs, missing or unusable."""

from __future__ import annotations

from typing import final

from .two_factor_error import TwoFactorError

__all__ = ["InvalidConfigurationError"]


@final
class InvalidConfigurationError(TwoFactorError, ValueError):
    """The second step cannot be built out of what a deployment configured.

    Some of what the second step needs only the application can supply — the
    key a secret is encrypted with, the secret a throttling key is derived
    from — and there is no safe stand-in for any of them. The package builds
    and boots all the same, so a fresh application still runs its console;
    this is what the first service needing one of those settings raises,
    naming the setting. Also a :class:`ValueError`, because a configuration
    this package cannot read is a bad argument — the same reason the security
    family's error of this name is one.
    """
