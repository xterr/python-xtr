"""The event announcing that a code was submitted for the second step."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from .two_factor_authentication_event import TwoFactorAuthenticationEvent

__all__ = ["TwoFactorAuthenticationAttemptEvent"]


@final
@dataclass(frozen=True, slots=True)
class TwoFactorAuthenticationAttemptEvent(TwoFactorAuthenticationEvent):
    """Announces that a code was submitted, before anything checks it.

    Dispatched when the second step's authenticator reads a submitted code
    and before the passport carrying it is checked, so a listener sees every
    attempt — the ones the throttling refuses and the wrong ones included.
    """
