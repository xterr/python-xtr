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

    Dispatched by the enrolment routes once the change is stored, so an
    application audits a change its users made there, or retires what it
    makes stale. A factor may change outside any firewall — an
    administrator's page — so the event names the realm the user's second
    factors are kept under rather than a firewall. The service that stored
    the change has already announced it on the family's
    ``FactorChangedEvent`` by then, whoever called it — a route, a console
    command, the application — and the notice to the user's address follows
    that one: listen there to hear of every change, this event only of the
    routes'.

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
