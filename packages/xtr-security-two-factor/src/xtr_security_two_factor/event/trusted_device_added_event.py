"""The event announcing that a browser was trusted to skip the second step."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_event_dispatcher_contracts import Event

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["TrustedDeviceAddedEvent"]


@final
@dataclass(frozen=True, slots=True)
class TrustedDeviceAddedEvent(Event):
    """Announces that the user trusted a browser to skip the second step for a while.

    Dispatched once the trust cookie is set, after a second step the user
    finished and asked to be remembered on. A trusted browser signs in with
    the first factor alone until the trust runs out, so an application tells
    the user a new browser was trusted, the way it would tell of a new
    sign-in.

    Attributes:
        request: The request the browser was trusted on: its address and user
            agent say which browser it was.
        user: The user who trusted the browser.
        firewall_name: The firewall the browser is trusted on.
    """

    request: ServerRequestInterface
    user: UserInterface
    firewall_name: str

    def get_request(self) -> ServerRequestInterface:
        """Return the request the browser was trusted on, as a message."""
        return self.request

    def get_user(self) -> UserInterface:
        """Return the user who trusted the browser."""
        return self.user

    def get_firewall_name(self) -> str:
        """Return the firewall the browser is trusted on."""
        return self.firewall_name
