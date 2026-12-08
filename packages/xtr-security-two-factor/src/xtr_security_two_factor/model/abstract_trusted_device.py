"""The stored trusted browser every class of one starts from."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self, override

if TYPE_CHECKING:
    from datetime import datetime

__all__ = ["AbstractTrustedDevice"]


# Deliberately not a subclass of TrustedDeviceInterface, although it satisfies
# it: an application maps its own class on this base together with a
# declarative base of its own, and a contract built by the typing machinery
# cannot share a class with a mapped base built by a different one — the two
# metaclasses collide. Every reader here takes the contract, so nothing is lost.
class AbstractTrustedDevice:
    """Holds what a trusted browser is trusted under, and nothing about storage.

    The base an application extends when its trusted browsers need columns of
    their own; :class:`~xtr_security_two_factor.model.trusted_device.TrustedDevice`
    is the one shipped, and a deployment that needs no more uses it.

    The trust ends at a fixed instant: honouring the browser changes its
    validator, never how long it is trusted for. :meth:`rotate` keeps the hash
    it replaces, so the request that raced the change is told apart from a
    copied cookie.

    Not slotted: a mapped class keeps its state where the mapping looks for it.
    """

    def __init__(  # noqa: PLR0913 -- one parameter per value a trust starts with
        self,
        identifier: str,
        realm: str,
        user_identifier: str,
        *,
        firewall: str,
        token_hash: str,
        factor_generation: str,
        created_at: datetime,
        expires_at: datetime,
        label: str | None = None,
    ) -> None:
        """Trust the browser ``identifier`` for ``user_identifier`` in ``realm``, for a while.

        Args:
            identifier: What the browser is stored under: the cookie's first
                half.
            realm: The realm the user's second factors are kept under.
            user_identifier: The user who trusted the browser.
            firewall: The firewall the browser was trusted on.
            token_hash: The keyed hash of the validator the browser holds.
            factor_generation: The generation of the user's second factors the
                browser is trusted under.
            created_at: When the browser was trusted.
            expires_at: When the trust ends.
            label: What the user is shown for the browser, if anything.
        """
        self._identifier: str = identifier
        self._realm: str = realm
        self._user_identifier: str = user_identifier
        self._firewall: str = firewall
        self._token_hash: str = token_hash
        self._previous_token_hash: str | None = None
        self._factor_generation: str = factor_generation
        self._label: str | None = label
        self._created_at: datetime = created_at
        self._expires_at: datetime = expires_at
        self._last_used_at: datetime | None = None

    def get_identifier(self) -> str:
        """Return the identifier this browser is stored under: the cookie's first half."""
        return self._identifier

    def get_realm(self) -> str:
        """Return the realm the browser was trusted in."""
        return self._realm

    def get_user_identifier(self) -> str:
        """Return the identifier of the user who trusted the browser."""
        return self._user_identifier

    def get_firewall(self) -> str:
        """Return the firewall the browser was trusted on."""
        return self._firewall

    def get_token_hash(self) -> str:
        """Return the keyed hash of the validator the browser holds now."""
        return self._token_hash

    def get_previous_token_hash(self) -> str | None:
        """Return the keyed hash of the validator the last change replaced, or ``None``."""
        return self._previous_token_hash

    def get_factor_generation(self) -> str:
        """Return the generation of the user's second factors the browser was trusted under."""
        return self._factor_generation

    def get_label(self) -> str | None:
        """Return what the user is shown for the browser, or ``None``."""
        return self._label

    def get_created_at(self) -> datetime:
        """Return when the browser was trusted."""
        return self._created_at

    def get_expires_at(self) -> datetime:
        """Return when the trust ends."""
        return self._expires_at

    def get_last_used_at(self) -> datetime | None:
        """Return when the validator last changed, or ``None`` until it first did."""
        return self._last_used_at

    def is_expired(self, now: datetime) -> bool:
        """Tell whether the trust has ended by ``now``.

        A trust ending at this very instant still holds: it is the instant it
        was trusted until, not past it.
        """
        return self._expires_at < now

    def rotate(self, token_hash: str, rotated_at: datetime) -> Self:
        """Replace the validator's hash with ``token_hash``, keeping the one replaced.

        Answers the browser, so a caller can chain.
        """
        self._previous_token_hash = self._token_hash
        self._token_hash = token_hash
        self._last_used_at = rotated_at

        return self

    @override
    def __repr__(self) -> str:
        """Name the type, where the browser is trusted and until when — never a hash or the user."""
        return (
            f"{type(self).__name__}(realm={self._realm!r}, firewall={self._firewall!r}, "
            f"expires_at={self._expires_at.isoformat()!r})"
        )
