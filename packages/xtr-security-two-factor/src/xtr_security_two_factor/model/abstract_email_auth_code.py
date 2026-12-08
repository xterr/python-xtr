"""The stored emailed code every class of one starts from."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self, override

if TYPE_CHECKING:
    from datetime import datetime

__all__ = ["AbstractEmailAuthCode"]


# Deliberately not a subclass of EmailAuthCodeInterface, although it satisfies
# it: an application maps its own class on this base together with a
# declarative base of its own, and a contract built by the typing machinery
# cannot share a class with a mapped base built by a different one — the two
# metaclasses collide. Every reader here takes the contract, so nothing is lost.
class AbstractEmailAuthCode:
    """Holds one emailed code's keyed hash, its lifetime and its tries; nothing about storage.

    The base an application extends when its codes need columns of their own;
    :class:`~xtr_security_two_factor.model.email_auth_code.EmailAuthCode` is the
    one shipped, and a deployment that needs no more uses it.

    A code is good once and for a few wrong tries: :meth:`use` records when it
    was accepted, and :meth:`record_failure` spends it on the last wrong try
    allowed, so guessing at it ends before the guesses could add up. A spent
    code is kept rather than forgotten until it ends, so when the last one was
    sent can still be read.

    Not slotted: a mapped class keeps its state where the mapping looks for it.
    """

    def __init__(  # noqa: PLR0913 -- one parameter per value a code is sent with
        self,
        identifier: str,
        realm: str,
        user_identifier: str,
        *,
        credential_identifier: str,
        purpose: str,
        code_hash: str,
        sent_at: datetime,
        expires_at: datetime,
    ) -> None:
        """Record the code ``identifier`` sent to ``user_identifier`` in ``realm``, unspent.

        Args:
            identifier: What the code is stored under.
            realm: The realm the user's second factors are kept under.
            user_identifier: The user the code was sent to.
            credential_identifier: The stored address the code was sent to.
            purpose: What the code was sent for: ``sign_in`` or ``enrollment``.
            code_hash: The keyed hash of the code.
            sent_at: When the code was sent.
            expires_at: When the code ends.
        """
        self._identifier: str = identifier
        self._realm: str = realm
        self._user_identifier: str = user_identifier
        self._credential_identifier: str = credential_identifier
        self._purpose: str = purpose
        self._code_hash: str = code_hash
        self._sent_at: datetime = sent_at
        self._expires_at: datetime = expires_at
        self._attempts: int = 0
        self._used_at: datetime | None = None

    def get_identifier(self) -> str:
        """Return the identifier this code is stored under."""
        return self._identifier

    def get_realm(self) -> str:
        """Return the realm the code belongs to."""
        return self._realm

    def get_user_identifier(self) -> str:
        """Return the identifier of the user the code was sent to."""
        return self._user_identifier

    def get_credential_identifier(self) -> str:
        """Return the identifier of the stored address the code was sent to."""
        return self._credential_identifier

    def get_purpose(self) -> str:
        """Return what the code was sent for: ``sign_in`` or ``enrollment``."""
        return self._purpose

    def get_code_hash(self) -> str:
        """Return the keyed hash of the code: the code itself is never kept."""
        return self._code_hash

    def get_sent_at(self) -> datetime:
        """Return when the code was sent."""
        return self._sent_at

    def get_expires_at(self) -> datetime:
        """Return when the code ends."""
        return self._expires_at

    def is_expired(self, now: datetime) -> bool:
        """Tell whether the code has ended by ``now``; one ending at that very instant holds."""
        return self._expires_at < now

    def get_attempts(self) -> int:
        """Return how many wrong codes were tried against it."""
        return self._attempts

    def get_used_at(self) -> datetime | None:
        """Return when the code was spent, or ``None`` while it still can be."""
        return self._used_at

    def is_used(self) -> bool:
        """Tell whether the code was spent: accepted once, or tried wrong too often."""
        return self._used_at is not None

    def use(self, used_at: datetime) -> Self:
        """Record that the code was spent at ``used_at``, and answer the code."""
        self._used_at = used_at

        return self

    def record_failure(self, max_attempts: int, failed_at: datetime) -> Self:
        """Count one wrong try, spending the code at ``failed_at`` on the ``max_attempts``-th."""
        self._attempts += 1
        if self._attempts >= max_attempts:
            self._used_at = failed_at

        return self

    @override
    def __repr__(self) -> str:
        """Name the type, the realm, the purpose and whether it was spent — never hash or user."""
        return (
            f"{type(self).__name__}(realm={self._realm!r}, purpose={self._purpose!r}, "
            f"used={self.is_used()})"
        )
