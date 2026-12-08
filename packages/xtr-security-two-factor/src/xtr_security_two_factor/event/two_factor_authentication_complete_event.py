"""The event announcing that a second step finished: the user is fully signed in."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from .two_factor_authentication_event import TwoFactorAuthenticationEvent

__all__ = ["TwoFactorAuthenticationCompleteEvent"]


@final
@dataclass(frozen=True, slots=True)
class TwoFactorAuthenticationCompleteEvent(TwoFactorAuthenticationEvent):
    """Announces that the user proved the second factor and is now fully signed in.

    Dispatched once the step asks for no other provider — one proven, or each
    the user enrolled when every one is asked for — and the first factor's
    token has taken the pending token's place. This, not the login events the
    first factor already raised, is the moment the user is really signed in:
    an application that greets a user, or records the sign-in, listens here.
    The token is the first factor's, no longer pending.
    """
