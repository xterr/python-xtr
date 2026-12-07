"""The event announcing that a code was submitted a second time."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from .two_factor_code_event import TwoFactorCodeEvent

__all__ = ["TwoFactorCodeReusedEvent"]


@final
@dataclass(frozen=True, slots=True)
class TwoFactorCodeReusedEvent(TwoFactorCodeEvent):
    """Announces that a code that was accepted before was submitted again.

    Dispatched when the code is one the provider already accepted — of the
    time step an earlier sign-in claimed — before the step fails with
    :class:`~xtr_security_two_factor.exception.reused_two_factor_code_error.ReusedTwoFactorCodeError`.
    Someone else submitting it is the likely reason: a listener may warn the
    user.
    """
