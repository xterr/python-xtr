"""The stored email address every class of one starts from."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self, override

if TYPE_CHECKING:
    from datetime import datetime

__all__ = ["AbstractEmailCredential"]


# Deliberately not a subclass of EmailCredentialInterface, although it
# satisfies it: an application maps its own class on this base together with a
# declarative base of its own, and a contract built by the typing machinery
# cannot share a class with a mapped base built by a different one — the two
# metaclasses collide. Every reader here takes the contract, so nothing is lost.
class AbstractEmailCredential:
    """Holds a user's email address and whether it was proven, and nothing about storage.

    The base an application extends when its addresses need columns of their
    own; :class:`~xtr_security_two_factor.model.email_credential.EmailCredential`
    is the one shipped, and a deployment that needs no more uses it.

    An address starts unconfirmed: nothing yet says the user reads it. A code
    sent to it and typed back proves it, which :meth:`confirm` records; until
    then a sign-in never sends a code there.

    Not slotted: a mapped class keeps its state where the mapping looks for it.
    """

    def __init__(
        self,
        identifier: str,
        realm: str,
        user_identifier: str,
        *,
        recipient: str,
        created_at: datetime,
    ) -> None:
        """Begin the enrolment ``identifier`` of ``recipient`` for ``user_identifier``.

        Args:
            identifier: What the address is stored under.
            realm: The realm the user's second factors are kept under.
            user_identifier: The user who enrolled the address.
            recipient: The address, normalised.
            created_at: When the enrolment began.
        """
        self._identifier: str = identifier
        self._realm: str = realm
        self._user_identifier: str = user_identifier
        self._recipient: str = recipient
        self._created_at: datetime = created_at
        self._confirmed: bool = False
        self._confirmed_at: datetime | None = None
        self._last_used_at: datetime | None = None

    def get_identifier(self) -> str:
        """Return the identifier this address is stored under."""
        return self._identifier

    def get_realm(self) -> str:
        """Return the realm the address belongs to."""
        return self._realm

    def get_user_identifier(self) -> str:
        """Return the identifier of the user who enrolled the address."""
        return self._user_identifier

    def get_recipient(self) -> str:
        """Return the address the codes are sent to, normalised."""
        return self._recipient

    def get_created_at(self) -> datetime:
        """Return when the enrolment of the address began."""
        return self._created_at

    def get_confirmed_at(self) -> datetime | None:
        """Return when a code sent to the address came back, or ``None`` until then."""
        return self._confirmed_at

    def is_confirmed(self) -> bool:
        """Tell whether the address was proven, which a sign-in needs."""
        return self._confirmed

    def confirm(self, confirmed_at: datetime) -> Self:
        """Record that the address was proven at ``confirmed_at``, and answer it."""
        self._confirmed = True
        self._confirmed_at = confirmed_at

        return self

    def get_last_used_at(self) -> datetime | None:
        """Return when a code sent to the address last signed its user in, or ``None``."""
        return self._last_used_at

    def use(self, used_at: datetime) -> Self:
        """Record that a code sent to the address signed its user in at ``used_at``."""
        self._last_used_at = used_at

        return self

    @override
    def __repr__(self) -> str:
        """Name the type, the realm and whether it was proven: never the address or the user."""
        return f"{type(self).__name__}(realm={self._realm!r}, confirmed={self.is_confirmed()})"
