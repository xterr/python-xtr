"""The event announcing that a second step did not start."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from .two_factor_authentication_event import TwoFactorAuthenticationEvent

__all__ = ["TwoFactorAuthenticationSkippedEvent"]


@final
@dataclass(frozen=True, slots=True)
class TwoFactorAuthenticationSkippedEvent(TwoFactorAuthenticationEvent):
    """Announces that a sign-in went through without its second step.

    Dispatched when the first factor succeeded for a user who could be asked
    for a second one, and a condition said no: a device the user trusted, an
    address on the allow list, a first factor that already proved two. The
    token is the first factor's, which the sign-in keeps.
    """
