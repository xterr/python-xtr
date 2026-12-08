"""Backup codes are replaced one user at a time: the check every repository makes."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_security_two_factor.exception.invalid_argument_error import InvalidArgumentError

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_two_factor.model.backup_code_interface import BackupCodeInterface

__all__ = ["refuse_codes_of_another_user"]


def refuse_codes_of_another_user(
    realm: str,
    user_identifier: str,
    codes: Sequence[BackupCodeInterface],
) -> None:
    """Refuse ``codes`` unless every one of them is ``user_identifier``'s in ``realm``.

    Shared by every shipped repository, so they refuse the same codes with the
    same words, wherever the codes would have gone.

    Raises:
        InvalidArgumentError: When one is not: stored, it would sit where
            nothing replacing this user's codes would ever reach it.
    """
    for code in codes:
        if code.get_realm() != realm or code.get_user_identifier() != user_identifier:
            raise InvalidArgumentError(
                "Backup codes are replaced one user at a time; a code handed in to replace the "
                f"codes of a user in the realm {realm!r} belongs to another user or realm.",
            )
