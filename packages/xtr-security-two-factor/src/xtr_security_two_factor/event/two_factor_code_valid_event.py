"""The event announcing that a provider accepted a code."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from .two_factor_code_event import TwoFactorCodeEvent

__all__ = ["TwoFactorCodeValidEvent"]


@final
@dataclass(frozen=True, slots=True)
class TwoFactorCodeValidEvent(TwoFactorCodeEvent):
    """Announces that the current provider accepted the submitted code.

    Dispatched right after the check, when the code proved the provider.
    """
