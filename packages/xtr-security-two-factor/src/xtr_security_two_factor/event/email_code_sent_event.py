"""The event announcing that a code was sent by email."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_event_dispatcher_contracts import Event

if TYPE_CHECKING:
    from datetime import datetime

    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["EmailCodeSentEvent"]


@final
@dataclass(frozen=True, slots=True)
class EmailCodeSentEvent(Event):
    """Announces that a code was sent to a user's email address — never the code itself.

    Dispatched once the code is kept and the email handed to the mailer, for
    a sign-in, a code sent again, or an address being enrolled. A code may be
    sent outside any firewall — an enrolment page — so the event names the
    realm the user's second factors are kept under rather than a firewall.

    Attributes:
        user: The user the code was sent for.
        realm: The realm the user's second factors are kept under.
        purpose: What the code was sent for: ``sign_in`` or ``enrollment``.
        recipient: The address the code was sent to.
        expires_at: When the code ends.
    """

    user: UserInterface
    realm: str
    purpose: str
    recipient: str
    expires_at: datetime

    def get_user(self) -> UserInterface:
        """Return the user the code was sent for."""
        return self.user

    def get_realm(self) -> str:
        """Return the realm the user's second factors are kept under."""
        return self.realm

    def get_purpose(self) -> str:
        """Return what the code was sent for: ``sign_in`` or ``enrollment``."""
        return self.purpose

    def get_recipient(self) -> str:
        """Return the address the code was sent to."""
        return self.recipient

    def get_expires_at(self) -> datetime:
        """Return when the code ends."""
        return self.expires_at
