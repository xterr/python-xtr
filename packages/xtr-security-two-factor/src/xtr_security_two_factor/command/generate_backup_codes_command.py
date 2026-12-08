"""``two-factor:backup-codes:generate``: issue a user a new set of backup codes."""

from __future__ import annotations

from typing import Annotated, final

from xtr_console import Argument, ConsoleStyle, ExitCode, Option, as_command, escape
from xtr_security_core.user.in_memory_user import InMemoryUser

from xtr_security_two_factor.backup_code.backup_code_manager_interface import (  # noqa: TC001 — container hydrates this constructor at runtime
    BackupCodeManagerInterface,
)

from ._registry import TWO_FACTOR_COMMANDS

__all__ = ["GenerateBackupCodesCommand"]


@as_command("two-factor:backup-codes:generate", registry=TWO_FACTOR_COMMANDS)
@final
class GenerateBackupCodesCommand:
    """Issues a user a new set of backup codes, replacing every code they had, and prints it.

    The codes are printed this once — only their hashes are kept — so the
    operator hands them to the user and keeps no copy. Issuing a set ends
    every browser the user trusted, as issuing one from the application does.
    """

    __slots__ = ("_backup_code_manager",)

    def __init__(self, backup_code_manager: BackupCodeManagerInterface) -> None:
        """Issue the codes through ``backup_code_manager``."""
        self._backup_code_manager = backup_code_manager

    async def __call__(
        self,
        io: ConsoleStyle,
        user: Annotated[str, Argument(help="The identifier of the user to issue the codes to.")],
        *,
        realm: Annotated[
            str,
            Option(help="The realm the user's second factors are kept under."),
        ] = "default",
    ) -> int:
        """Issue a user a new set of backup codes, and print it once."""
        # The codes are issued to an identifier: nothing of the user is read
        # but that, so none is loaded.
        codes = await self._backup_code_manager.generate(InMemoryUser(user), realm=realm)
        io.success(
            f'{len(codes)} backup codes issued to "{escape(user)}" in the realm "{escape(realm)}"; '
            "they are shown this once.",
        )
        io.listing(codes)

        return ExitCode.SUCCESS
