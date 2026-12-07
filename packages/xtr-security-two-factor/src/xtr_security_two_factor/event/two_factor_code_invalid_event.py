"""The event announcing that a provider refused a code."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from .two_factor_code_event import TwoFactorCodeEvent

__all__ = ["TwoFactorCodeInvalidEvent"]


@final
@dataclass(frozen=True, slots=True)
class TwoFactorCodeInvalidEvent(TwoFactorCodeEvent):
    """Announces that the current provider refused the submitted code.

    Dispatched right after the check, when the code was wrong — before the
    step fails with
    :class:`~xtr_security_two_factor.exception.invalid_two_factor_code_error.InvalidTwoFactorCodeError`.
    """
