"""The event announcing that a backup code was spent."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_event_dispatcher_contracts import Event

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["BackupCodeConsumedEvent"]


@final
@dataclass(frozen=True, slots=True)
class BackupCodeConsumedEvent(Event):
    """Announces that a backup code finished a second step, and is now spent.

    A backup code works once, so a user who keeps signing in with them runs
    out; the event carries how many are left, for an application to warn the
    user when they run low or to issue a new set.

    Attributes:
        user: The user who spent the code.
        remaining_codes: How many unused backup codes the user has left.
        firewall_name: The firewall the code was spent on.
    """

    user: UserInterface
    remaining_codes: int
    firewall_name: str

    def get_user(self) -> UserInterface:
        """Return the user who spent the code."""
        return self.user

    def get_remaining_codes(self) -> int:
        """Return how many unused backup codes the user has left."""
        return self.remaining_codes

    def get_firewall_name(self) -> str:
        """Return the firewall the code was spent on."""
        return self.firewall_name
