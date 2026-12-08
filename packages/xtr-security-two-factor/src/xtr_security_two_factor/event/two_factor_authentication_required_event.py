"""The event announcing that a pending sign-in must finish its second step."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from .two_factor_authentication_event import TwoFactorAuthenticationEvent

__all__ = ["TwoFactorAuthenticationRequiredEvent"]


@final
@dataclass(frozen=True, slots=True)
class TwoFactorAuthenticationRequiredEvent(TwoFactorAuthenticationEvent):
    """Announces that a request reached a path a pending sign-in may not use yet.

    Dispatched when a request carrying a pending token reaches anything but
    the step's own paths, just before the required handler sends it to the
    code form — or, for an application speaking JSON, answers that a code is
    needed. A listener writes an audit line, or counts how often a sign-in is
    left half done.
    """
