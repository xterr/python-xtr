"""The event announcing that a code is about to be checked."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from .two_factor_code_event import TwoFactorCodeEvent

__all__ = ["TwoFactorCodeCheckEvent"]


@final
@dataclass(frozen=True, slots=True)
class TwoFactorCodeCheckEvent(TwoFactorCodeEvent):
    """Announces that a code is about to be handed to the provider that checks it.

    Dispatched right before the current provider checks the code, whatever
    comes of it — the one moment every code passes through.
    """
