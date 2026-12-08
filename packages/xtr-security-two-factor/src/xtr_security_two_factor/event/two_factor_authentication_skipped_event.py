"""The event announcing that a condition kept a second step from starting."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from .two_factor_authentication_event import TwoFactorAuthenticationEvent

if TYPE_CHECKING:
    from xtr_security_two_factor.condition.two_factor_condition_interface import (
        TwoFactorConditionInterface,
    )

__all__ = ["TwoFactorAuthenticationSkippedEvent"]


@final
@dataclass(frozen=True, slots=True)
class TwoFactorAuthenticationSkippedEvent(TwoFactorAuthenticationEvent):
    """Announces that a condition kept a sign-in's second step from starting.

    Dispatched the moment a condition says no, before any provider is asked
    whether the user has a second factor — so the user may hold none: a
    remembered sign-in, one from an address on the allow list, a first factor
    that already proved several, a browser the user trusted. The condition
    that said no comes with it, so an audit line says why the step was
    skipped, not only that it was, and a listener caring for one reason — a
    trusted browser, an allowed address — tells it from the others by its
    class. The token is the first factor's, which the sign-in keeps.

    Attributes:
        condition: The condition that kept the step from starting.
    """

    condition: TwoFactorConditionInterface

    def get_condition(self) -> TwoFactorConditionInterface:
        """Return the condition that kept the step from starting."""
        return self.condition
