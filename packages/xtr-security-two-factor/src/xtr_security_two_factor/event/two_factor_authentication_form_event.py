"""The event announcing that the code form of a pending sign-in was asked for."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from .two_factor_authentication_event import TwoFactorAuthenticationEvent

__all__ = ["TwoFactorAuthenticationFormEvent"]


@final
@dataclass(frozen=True, slots=True)
class TwoFactorAuthenticationFormEvent(TwoFactorAuthenticationEvent):
    """Announces that the code form was requested while the second step is pending.

    Dispatched when a request carrying a pending token asks for the path the
    application renders the code form at, before the page is rendered: the
    moment a provider that has to send its code first — by email, say — gets
    ready, and a listener may prepare what the page shows.
    """
