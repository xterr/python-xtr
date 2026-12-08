"""Backup codes kept in this process, each spent by exactly one caller."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_two_factor.repository._backup_code_owner import refuse_codes_of_another_user
from xtr_security_two_factor.repository.backup_code_repository_interface import (
    BackupCodeRepositoryInterface,
)

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime

    from xtr_security_two_factor.model.backup_code_interface import BackupCodeInterface

__all__ = ["BackupCodeRepository"]


@final
class BackupCodeRepository(BackupCodeRepositoryInterface):
    """Holds each user's set of backup codes in a mapping, for one process.

    For tests and single-process demonstrations. :meth:`spend` decides and
    writes without awaiting anything in between, so within this process
    exactly one of two sign-ins submitting the same code is told it spent it.
    Across processes it gives nothing, because there is nothing shared to
    race over.
    """

    __slots__ = ("_codes",)

    def __init__(self) -> None:
        """Hold no code yet."""
        self._codes: dict[tuple[str, str], tuple[BackupCodeInterface, ...]] = {}

    @override
    def __repr__(self) -> str:
        """Name the type and how many users' codes are held, never whose."""
        return f"{type(self).__name__}(held={len(self._codes)})"

    @override
    async def find_unused(self, realm: str, user_identifier: str) -> Sequence[BackupCodeInterface]:
        """Return the codes of ``user_identifier`` in ``realm`` not spent yet."""
        held = self._codes.get((realm, user_identifier), ())

        return tuple(code for code in held if not code.is_used())

    @override
    async def replace_all(
        self,
        realm: str,
        user_identifier: str,
        codes: Sequence[BackupCodeInterface],
    ) -> None:
        """Replace every code of ``user_identifier`` in ``realm`` with ``codes``.

        Raises:
            InvalidArgumentError: When a code belongs to another user or realm.
        """
        refuse_codes_of_another_user(realm, user_identifier, codes)
        self._codes[realm, user_identifier] = tuple(codes)

    @override
    async def spend(self, code: BackupCodeInterface, used_at: datetime) -> bool:
        """Record that ``code`` was spent, and say whether this call did."""
        held = self._codes.get((code.get_realm(), code.get_user_identifier()), ())
        stored = next(
            (one for one in held if one.get_identifier() == code.get_identifier()),
            None,
        )
        if stored is None or stored.is_used():
            return False
        _ = stored.use(used_at)
        if code is not stored:
            _ = code.use(used_at)

        return True

    @override
    async def remove_all(self, realm: str, user_identifier: str) -> None:
        """Forget every code of ``user_identifier`` in ``realm``, spent or not."""
        _ = self._codes.pop((realm, user_identifier), None)
