"""What a stored emailed code answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, Self, runtime_checkable

if TYPE_CHECKING:
    from datetime import datetime

__all__ = ["EmailAuthCodeInterface"]


@runtime_checkable
class EmailAuthCodeInterface(Protocol):
    """A code sent to a user's email address, as the second step keeps it.

    The code itself is never kept: only a keyed hash of it, so a copy of the
    store hands nobody a code. Each is bound to the address it was sent to and
    to what it was sent for — a sign-in or an enrolment — and is good once,
    until it ends, and for a few wrong tries.

    Every value is a plain one — text, a whole number, an instant — so a store
    of any kind keeps it as it stands.
    """

    def get_identifier(self) -> str:
        """Return the identifier this code is stored under."""
        ...

    def get_realm(self) -> str:
        """Return the realm the code belongs to."""
        ...

    def get_user_identifier(self) -> str:
        """Return the identifier of the user the code was sent to."""
        ...

    def get_credential_identifier(self) -> str:
        """Return the identifier of the stored address the code was sent to."""
        ...

    def get_purpose(self) -> str:
        """Return what the code was sent for: ``sign_in`` or ``enrollment``."""
        ...

    def get_code_hash(self) -> str:
        """Return the keyed hash of the code: the code itself is never kept."""
        ...

    def get_sent_at(self) -> datetime:
        """Return when the code was sent."""
        ...

    def get_expires_at(self) -> datetime:
        """Return when the code ends."""
        ...

    def is_expired(self, now: datetime) -> bool:
        """Tell whether the code has ended by ``now``; one ending at that very instant holds."""
        ...

    def get_attempts(self) -> int:
        """Return how many wrong codes were tried against it."""
        ...

    def get_used_at(self) -> datetime | None:
        """Return when the code was spent, or ``None`` while it still can be."""
        ...

    def is_used(self) -> bool:
        """Tell whether the code was spent: accepted once, or tried wrong too often."""
        ...

    def use(self, used_at: datetime) -> Self:
        """Record that the code was spent at ``used_at``, and answer the code."""
        ...

    def record_failure(self, max_attempts: int, failed_at: datetime) -> Self:
        """Count one wrong try, spending the code at ``failed_at`` on the ``max_attempts``-th."""
        ...
