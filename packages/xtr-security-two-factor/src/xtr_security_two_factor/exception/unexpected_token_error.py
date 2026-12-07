"""A token of another kind where a pending second step was expected."""

from __future__ import annotations

from typing import final

from .two_factor_error import TwoFactorError

__all__ = ["UnexpectedTokenError"]


@final
class UnexpectedTokenError(TwoFactorError):
    """Code meant for a pending sign-in met a token that is not pending.

    Recording a provider as prepared, reading the providers a sign-in waits
    on: these only make sense on a pending token, and reaching them with any
    other means the caller did not check what the storage held. A mistake in
    the caller, so no authentication error.
    """
