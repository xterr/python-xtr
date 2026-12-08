"""The event announcing that a code did not prove the current provider."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from .two_factor_authentication_event import TwoFactorAuthenticationEvent

__all__ = ["TwoFactorAuthenticationFailureEvent"]


@final
@dataclass(frozen=True, slots=True)
class TwoFactorAuthenticationFailureEvent(TwoFactorAuthenticationEvent):
    """Announces that the submitted code did not prove the current provider.

    Dispatched when the second step's authentication fails — a wrong code, a
    reused one, a check the throttling refused — after the failure handler
    has answered, so a listener reads the outcome without changing it.
    """
