"""The event announcing that a code proved one provider of the second step."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from .two_factor_authentication_event import TwoFactorAuthenticationEvent

__all__ = ["TwoFactorAuthenticationSuccessEvent"]


@final
@dataclass(frozen=True, slots=True)
class TwoFactorAuthenticationSuccessEvent(TwoFactorAuthenticationEvent):
    """Announces that the submitted code proved the current provider.

    Dispatched once per provider the user proves. A user who enrolled more
    than one, and must prove them all, sees one of these for each; the step
    is finished only when
    :class:`~xtr_security_two_factor.event.two_factor_authentication_complete_event.TwoFactorAuthenticationCompleteEvent`
    follows.
    """
