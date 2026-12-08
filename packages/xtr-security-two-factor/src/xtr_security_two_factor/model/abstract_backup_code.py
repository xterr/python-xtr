"""The stored backup code every class of one starts from."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self, override

if TYPE_CHECKING:
    from datetime import datetime

__all__ = ["AbstractBackupCode"]


# Deliberately not a subclass of BackupCodeInterface, although it satisfies it:
# an application maps its own class on this base together with a declarative
# base of its own, and a contract built by the typing machinery cannot share a
# class with a mapped base built by a different one — the two metaclasses
# collide. Every reader here takes the contract, so nothing is lost.
class AbstractBackupCode:
    """Holds one backup code's hash and whether it was spent, and nothing about storage.

    The base an application extends when its codes need columns of their own;
    :class:`~xtr_security_two_factor.model.backup_code.BackupCode` is the one
    shipped, and a deployment that needs no more uses it.

    A code is good once: :meth:`use` records when it was spent, and a spent
    code is kept rather than forgotten, so how many are left is a count and
    the moment each went is on record.

    Not slotted: a mapped class keeps its state where the mapping looks for it.
    """

    def __init__(
        self,
        identifier: str,
        realm: str,
        user_identifier: str,
        *,
        code_hash: str,
        created_at: datetime,
    ) -> None:
        """Issue the code ``identifier`` to ``user_identifier`` in ``realm``, unspent.

        Args:
            identifier: What the code is stored under.
            realm: The realm the user's second factors are kept under.
            user_identifier: The user the code is issued to.
            code_hash: The hash of the code, made by a password hasher.
            created_at: When the code was issued.
        """
        self._identifier: str = identifier
        self._realm: str = realm
        self._user_identifier: str = user_identifier
        self._code_hash: str = code_hash
        self._created_at: datetime = created_at
        self._used_at: datetime | None = None

    def get_identifier(self) -> str:
        """Return the identifier this code is stored under."""
        return self._identifier

    def get_realm(self) -> str:
        """Return the realm the code belongs to."""
        return self._realm

    def get_user_identifier(self) -> str:
        """Return the identifier of the user the code was issued to."""
        return self._user_identifier

    def get_code_hash(self) -> str:
        """Return the hash of the code: the code itself is never kept."""
        return self._code_hash

    def get_created_at(self) -> datetime:
        """Return when the code was issued."""
        return self._created_at

    def get_used_at(self) -> datetime | None:
        """Return when the code was spent, or ``None`` while it still can be."""
        return self._used_at

    def is_used(self) -> bool:
        """Tell whether the code was spent."""
        return self._used_at is not None

    def use(self, used_at: datetime) -> Self:
        """Record that the code was spent at ``used_at``, and answer the code."""
        self._used_at = used_at

        return self

    @override
    def __repr__(self) -> str:
        """Name the type, the realm and whether the code was spent — never its hash or user."""
        return f"{type(self).__name__}(realm={self._realm!r}, used={self.is_used()})"
