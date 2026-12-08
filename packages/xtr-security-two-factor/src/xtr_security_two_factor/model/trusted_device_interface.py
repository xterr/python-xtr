"""What a stored trusted browser answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, Self, runtime_checkable

if TYPE_CHECKING:
    from datetime import datetime

__all__ = ["TrustedDeviceInterface"]


@runtime_checkable
class TrustedDeviceInterface(Protocol):
    """A browser a user trusted to skip the second step, as the server keeps it.

    The browser holds a cookie of two random halves: the identifier this
    record is stored under, and a validator the server keeps only a keyed hash
    of. Everything that decides whether the browser is still trusted lives
    here, not in the cookie: whose it is, in which realm and on which firewall,
    the generation of the user's factors it was trusted under, and until when.

    The validator changes every time the browser is honoured; the hash it
    replaced is kept beside the current one, so a request that raced the change
    is told apart from a copied cookie coming back.

    Every value is a plain one — text, an instant — so a store of any kind
    keeps it as it stands.
    """

    def get_identifier(self) -> str:
        """Return the identifier this browser is stored under: the cookie's first half."""
        ...

    def get_realm(self) -> str:
        """Return the realm the browser was trusted in."""
        ...

    def get_user_identifier(self) -> str:
        """Return the identifier of the user who trusted the browser."""
        ...

    def get_firewall(self) -> str:
        """Return the firewall the browser was trusted on."""
        ...

    def get_token_hash(self) -> str:
        """Return the keyed hash of the validator the browser holds now."""
        ...

    def get_previous_token_hash(self) -> str | None:
        """Return the keyed hash of the validator the last change replaced, or ``None``."""
        ...

    def get_factor_generation(self) -> str:
        """Return the generation of the user's second factors the browser was trusted under."""
        ...

    def get_label(self) -> str | None:
        """Return what the user is shown for the browser, or ``None``."""
        ...

    def get_created_at(self) -> datetime:
        """Return when the browser was trusted."""
        ...

    def get_expires_at(self) -> datetime:
        """Return when the trust ends."""
        ...

    def get_last_used_at(self) -> datetime | None:
        """Return when the validator last changed, or ``None`` until it first did."""
        ...

    def is_expired(self, now: datetime) -> bool:
        """Tell whether the trust has ended by ``now``."""
        ...

    def rotate(self, token_hash: str, rotated_at: datetime) -> Self:
        """Replace the validator's hash with ``token_hash``, keeping the one replaced.

        Answers the browser, so a caller can chain.
        """
        ...
