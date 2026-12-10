"""The event announcing that a user enrolled a second factor."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_event_dispatcher_contracts import Event

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["TwoFactorEnrolledEvent"]


@final
@dataclass(frozen=True, slots=True)
class TwoFactorEnrolledEvent(Event):
    """Announces that a user enrolled a second factor, replaced one, or was issued backup codes.

    Dispatched once the change is stored, whichever route or service made it,
    so an application tells the user, audits the change, or retires what the
    change makes stale. A factor may change outside any firewall — an
    administrator's page — so the event names the realm the user's second
    factors are kept under rather than a firewall. The step announces the
    same change on the family's ``FactorChangedEvent`` right after it: the
    notice to the user's confirmed address follows that one, so whoever
    dispatches this event by hand dispatches that one too to keep the notice.

    Attributes:
        user: The user whose factors changed.
        realm: The realm the user's second factors are kept under.
        provider: The factor that changed: ``totp``, ``email`` or
            ``backup_codes``.
        replaced_recipient: The address an email factor confirmed now
            replaced, or ``None``: the one told of the change, since the
            address replacing it may be someone else's.
    """

    user: UserInterface
    realm: str
    provider: str
    replaced_recipient: str | None = None

    def get_user(self) -> UserInterface:
        """Return the user whose factors changed."""
        return self.user

    def get_realm(self) -> str:
        """Return the realm the user's second factors are kept under."""
        return self.realm

    def get_provider(self) -> str:
        """Return the factor that changed."""
        return self.provider

    def get_replaced_recipient(self) -> str | None:
        """Return the address the change replaced, or ``None``."""
        return self.replaced_recipient
