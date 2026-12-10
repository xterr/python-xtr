"""The event announcing a change of what protects a user's account."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, final

from xtr_event_dispatcher_contracts import Event

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["FactorChangedEvent"]


@final
@dataclass(frozen=True, slots=True)
class FactorChangedEvent(Event):
    """Announces that a factor was added to, replaced on or removed from a user's account.

    Every package that changes what protects an account — a second factor, a
    passkey — dispatches this one event on the main dispatcher once the change
    is stored, beside any event of its own. So one listener tells the user of
    every change, whichever package made it: a user whose account gained a
    factor they did not add learns it at once. It is also where an
    application changes a security stamp, to end what the change should end.

    Attributes:
        user: The user whose factors changed.
        realm: The realm the change was made in.
        kind: What kind of factor changed — ``totp``, ``email``,
            ``backup_codes``, ``passkey``, …
        change: ``"enrolled"`` for a factor added, replaced or regenerated;
            ``"removed"`` for one taken away.
        notice_recipient: Where a notice of the change goes instead of the
            user's confirmed address — the address an email factor replaced
            or removed — or ``None``.
    """

    user: UserInterface
    realm: str
    kind: str
    change: Literal["enrolled", "removed"]
    notice_recipient: str | None = None

    def get_user(self) -> UserInterface:
        """Return the user whose factors changed."""
        return self.user

    def get_realm(self) -> str:
        """Return the realm the change was made in."""
        return self.realm

    def get_kind(self) -> str:
        """Return what kind of factor changed."""
        return self.kind

    def get_change(self) -> Literal["enrolled", "removed"]:
        """Return whether the factor was enrolled or removed."""
        return self.change

    def get_notice_recipient(self) -> str | None:
        """Return where a notice goes instead of the user's confirmed address, if anywhere."""
        return self.notice_recipient
