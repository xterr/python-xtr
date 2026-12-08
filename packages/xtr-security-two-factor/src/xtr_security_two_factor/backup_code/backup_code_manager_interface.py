"""What issues a user's backup codes, and checks and spends one."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["BackupCodeManagerInterface"]


@runtime_checkable
class BackupCodeManagerInterface(Protocol):
    """Issues a user's backup codes, tells one apart, and spends it once.

    Every method takes the realm the user's second factors are kept under —
    the firewall's, ``default`` unless one names another.
    """

    async def generate(self, user: UserInterface, *, realm: str = "default") -> tuple[str, ...]:
        """Issue a new set of codes to ``user``, replacing every code they had; return them.

        The codes are returned this once: only their hashes are kept.
        """
        ...

    async def is_backup_code(
        self,
        user: UserInterface,
        code: str,
        *,
        realm: str = "default",
    ) -> bool:
        """Tell whether ``code`` is one of ``user``'s codes not spent yet, spending nothing."""
        ...

    async def invalidate_backup_code(
        self,
        user: UserInterface,
        code: str,
        *,
        realm: str = "default",
    ) -> bool:
        """Spend ``code`` when it is one of ``user``'s, and say whether this call spent it.

        One step a code is spent in at most once: of two calls handed the same
        code at once, one is told it spent it, the other that it did not.
        """
        ...

    async def remaining(self, user: UserInterface, *, realm: str = "default") -> int:
        """Return how many of ``user``'s codes are not spent yet."""
        ...
