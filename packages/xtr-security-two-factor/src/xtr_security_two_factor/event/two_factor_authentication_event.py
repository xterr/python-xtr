"""The base of the events announced as one firewall's second sign-in step runs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from xtr_event_dispatcher_contracts import Event

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface

__all__ = ["TwoFactorAuthenticationEvent"]


@dataclass(frozen=True, slots=True)
class TwoFactorAuthenticationEvent(Event):
    """Carries the request, the token and the firewall of a moment of the second step.

    The shared base of the events announced as a second step runs: required,
    its form shown, a code attempted, a provider passed or failed, the whole
    step completed, or skipped. Each moment is a class of its own — an event is
    dispatched under its class's name — so a listener subscribes to the one it
    cares about, and every one of them answers the getters here.

    Attributes:
        request: The request the moment happened on, as a message.
        token: The token the moment is about: the pending token while the
            step runs, the first factor's token once it completed or was
            skipped.
        firewall_name: The firewall the step runs on.
    """

    request: ServerRequestInterface
    token: TokenInterface
    firewall_name: str

    def get_request(self) -> ServerRequestInterface:
        """Return the request the moment happened on, as a message."""
        return self.request

    def get_token(self) -> TokenInterface:
        """Return the token the moment is about."""
        return self.token

    def get_firewall_name(self) -> str:
        """Return the firewall the step runs on."""
        return self.firewall_name
