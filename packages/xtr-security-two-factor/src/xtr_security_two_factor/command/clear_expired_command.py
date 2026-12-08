"""``two-factor:clear-expired``: sweep what the second step keeps and has outlived."""

from __future__ import annotations

from typing import final

from xtr_console import ConsoleStyle, ExitCode, as_command

from xtr_security_two_factor.repository.trusted_device_repository_interface import (  # noqa: TC001 — container hydrates this constructor at runtime
    TrustedDeviceRepositoryInterface,
)

from ._registry import TWO_FACTOR_COMMANDS

__all__ = ["ClearExpiredCommand"]


@as_command("two-factor:clear-expired", registry=TWO_FACTOR_COMMANDS)
@final
class ClearExpiredCommand:
    """Forgets every trusted browser whose trust has ended.

    Nothing is decided by this: a trust that ended is refused wherever it is
    presented, and forgotten when it is. Sweeping is housekeeping — it keeps
    the store from growing with browsers never seen again — which is why this
    is the command a deployment runs on a schedule.
    """

    __slots__ = ("_trusted_device_repository",)

    def __init__(self, trusted_device_repository: TrustedDeviceRepositoryInterface) -> None:
        """Sweep through ``trusted_device_repository``."""
        self._trusted_device_repository = trusted_device_repository

    async def __call__(self, io: ConsoleStyle) -> int:
        """Forget every trusted browser whose trust has ended."""
        gone = await self._trusted_device_repository.clear_expired()
        io.success(f"Cleared {gone} expired trusted browser{'' if gone == 1 else 's'}.")

        return ExitCode.SUCCESS
