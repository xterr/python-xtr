"""The base of the events announced around a code submitted for the second step."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from xtr_event_dispatcher_contracts import Event

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["TwoFactorCodeEvent"]


@dataclass(frozen=True, slots=True)
class TwoFactorCodeEvent(Event):
    """Carries a code submitted for the second step, and the user it was submitted for.

    The shared base of the events announced as a code is checked: about to be
    checked, accepted, refused, or refused for having been used before. Each
    is a class of its own, so a listener subscribes to the one it cares about.

    Attributes:
        user: The user the code was submitted for.
        code: The code as it was submitted. A one-time code is a secret until
            it is spent, so it is kept out of the event's text form, and a
            listener writing a log line leaves it out too.
        firewall_name: The firewall the code was checked on.
    """

    user: UserInterface
    code: str = field(repr=False)
    firewall_name: str

    def get_user(self) -> UserInterface:
        """Return the user the code was submitted for."""
        return self.user

    def get_code(self) -> str:
        """Return the code as it was submitted."""
        return self.code

    def get_firewall_name(self) -> str:
        """Return the firewall the code was checked on."""
        return self.firewall_name
