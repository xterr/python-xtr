"""An argument the second step cannot work with."""

from __future__ import annotations

from typing import final

from .two_factor_error import TwoFactorError

__all__ = ["InvalidArgumentError"]


@final
class InvalidArgumentError(TwoFactorError, ValueError):
    """A value handed to the second step's storage that it cannot keep as asked.

    A mistake in the code calling it, never in what a user typed: backup codes
    handed in as one user's that belong to another, an instant with no time
    zone to store. Also a :class:`ValueError`, because it is a bad argument;
    no authentication error, so it surfaces as the server error it is.
    """
