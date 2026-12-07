"""A provider used out of the order the second step runs in."""

from __future__ import annotations

from typing import final

from .two_factor_error import TwoFactorError

__all__ = ["TwoFactorProviderLogicError"]


@final
class TwoFactorProviderLogicError(TwoFactorError):
    """A provider was asked to do something its step has not reached.

    A provider is completed only after it was prepared — a code sent, a
    challenge issued — so completing one that was never prepared means the
    flow skipped a step. That is a mistake in the code driving the step, not
    a failed sign-in, so this is no authentication error: it surfaces as the
    server error it is.
    """
