"""What a stored email address a second factor is sent to answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, Self, runtime_checkable

if TYPE_CHECKING:
    from datetime import datetime

__all__ = ["EmailCredentialInterface"]


@runtime_checkable
class EmailCredentialInterface(Protocol):
    """A user's email address, as the second step keeps it to send codes to.

    One confirmed and one begun per user and realm: an address counts only once
    a code sent to it came back, so a new one waits beside the working one
    until it is confirmed, and an address abandoned halfway never switches the
    factor off. The address is kept normalised, as the enrolment wrote it.

    Every value is a plain one — text, a flag, an instant — so a store of any
    kind keeps it as it stands.
    """

    def get_identifier(self) -> str:
        """Return the identifier this address is stored under."""
        ...

    def get_realm(self) -> str:
        """Return the realm the address belongs to."""
        ...

    def get_user_identifier(self) -> str:
        """Return the identifier of the user who enrolled the address."""
        ...

    def get_recipient(self) -> str:
        """Return the address the codes are sent to, normalised."""
        ...

    def get_created_at(self) -> datetime:
        """Return when the enrolment of the address began."""
        ...

    def get_confirmed_at(self) -> datetime | None:
        """Return when a code sent to the address came back, or ``None`` until then."""
        ...

    def is_confirmed(self) -> bool:
        """Tell whether the address was proven, which a sign-in needs."""
        ...

    def confirm(self, confirmed_at: datetime) -> Self:
        """Record that the address was proven at ``confirmed_at``, and answer it."""
        ...

    def get_last_used_at(self) -> datetime | None:
        """Return when a code sent to the address last signed its user in, or ``None``."""
        ...

    def use(self, used_at: datetime) -> Self:
        """Record that a code sent to the address signed its user in at ``used_at``."""
        ...
