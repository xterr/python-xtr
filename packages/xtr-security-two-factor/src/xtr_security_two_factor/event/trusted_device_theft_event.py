"""The event announcing that a replaced trust cookie was presented again."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_event_dispatcher_contracts import Event

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["TrustedDeviceTheftEvent"]


@final
@dataclass(frozen=True, slots=True)
class TrustedDeviceTheftEvent(Event):
    """Announces that a trust cookie came back after it had been replaced.

    A trust cookie is replaced each time it is used, so an old one presented
    after the short grace a second browser tab gets means someone else holds
    a copy of it. Every browser the user trusted is forgotten, and this event
    lets an application tell the user, or lock the account.

    Attributes:
        request: The request the old cookie came back on.
        user: The user the cookie was issued to.
        firewall_name: The firewall the cookie was issued on.
    """

    request: ServerRequestInterface
    user: UserInterface
    firewall_name: str

    def get_request(self) -> ServerRequestInterface:
        """Return the request the old cookie came back on, as a message."""
        return self.request

    def get_user(self) -> UserInterface:
        """Return the user the cookie was issued to."""
        return self.user

    def get_firewall_name(self) -> str:
        """Return the firewall the cookie was issued on."""
        return self.firewall_name
