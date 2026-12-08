"""Where backup codes are read, replaced, spent and forgotten."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime

    from xtr_security_two_factor.model.backup_code_interface import BackupCodeInterface

__all__ = ["BackupCodeRepositoryInterface"]


@runtime_checkable
class BackupCodeRepositoryInterface(Protocol):
    """Reads and replaces a user's backup codes, and spends one at most once.

    The codes are issued as a set: issuing new ones replaces every code the
    user had, spent or not.

    :meth:`spend` decides and writes in one step: two sign-ins submitting the
    same code at once could both find it unspent, and only one may be let in.
    An implementation must spend conditionally — one statement that marks the
    code spent only where it is not, and reports whether it changed anything —
    rather than reading the code, checking it and saving it back.
    """

    async def find_unused(self, realm: str, user_identifier: str) -> Sequence[BackupCodeInterface]:
        """Return the codes of ``user_identifier`` in ``realm`` not spent yet, in no set order."""
        ...

    async def replace_all(
        self,
        realm: str,
        user_identifier: str,
        codes: Sequence[BackupCodeInterface],
    ) -> None:
        """Replace every code of ``user_identifier`` in ``realm`` with ``codes``.

        Raises:
            InvalidArgumentError: When a code of ``codes`` belongs to another
                user or realm, which would leave it stored where nothing
                replacing these codes would ever reach it.
        """
        ...

    async def spend(self, code: BackupCodeInterface, used_at: datetime) -> bool:
        """Record that ``code`` was spent at ``used_at``, in one step.

        When this call wins, the code handed in records it too.

        Returns:
            Whether this call is what spent it: ``True`` when the code was
            unspent, ``False`` when it was spent already or is not stored.
        """
        ...

    async def remove_all(self, realm: str, user_identifier: str) -> None:
        """Forget every code of ``user_identifier`` in ``realm``, spent or not."""
        ...
