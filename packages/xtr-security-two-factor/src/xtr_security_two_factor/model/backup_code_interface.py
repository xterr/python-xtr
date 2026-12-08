"""What a stored backup code answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, Self, runtime_checkable

if TYPE_CHECKING:
    from datetime import datetime

__all__ = ["BackupCodeInterface"]


@runtime_checkable
class BackupCodeInterface(Protocol):
    """One of a user's backup codes, as the second step keeps it.

    One record per code, so spending one is a change to one record that only
    one sign-in can make. The code itself is never kept: only its hash, made
    by a password hasher, so a copy of the store hands nobody a code.

    Every value is a plain one — text, an instant — so a store of any kind
    keeps it as it stands.
    """

    def get_identifier(self) -> str:
        """Return the identifier this code is stored under."""
        ...

    def get_realm(self) -> str:
        """Return the realm the code belongs to."""
        ...

    def get_user_identifier(self) -> str:
        """Return the identifier of the user the code was issued to."""
        ...

    def get_code_hash(self) -> str:
        """Return the hash of the code: the code itself is never kept."""
        ...

    def get_created_at(self) -> datetime:
        """Return when the code was issued."""
        ...

    def get_used_at(self) -> datetime | None:
        """Return when the code was spent, or ``None`` while it still can be."""
        ...

    def is_used(self) -> bool:
        """Tell whether the code was spent."""
        ...

    def use(self, used_at: datetime) -> Self:
        """Record that the code was spent at ``used_at``, and answer the code."""
        ...
