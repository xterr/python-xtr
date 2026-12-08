"""``two-factor:clear-expired``: sweep what the second step keeps and has outlived."""

from __future__ import annotations

from typing import final

from xtr_clock import ClockInterface  # noqa: TC002 — container hydrates this constructor at runtime
from xtr_console import ConsoleStyle, ExitCode, as_command

from ._factor_stores import (  # noqa: TC001 — container hydrates this constructor at runtime
    FactorStores,
)
from ._registry import TWO_FACTOR_COMMANDS

__all__ = ["ClearExpiredCommand"]


@as_command("two-factor:clear-expired", registry=TWO_FACTOR_COMMANDS)
@final
class ClearExpiredCommand:
    """Forgets every trusted browser whose trust has ended, and every emailed code that ended.

    Nothing is decided by this: a trust or a code that ended is refused
    wherever it is presented. Sweeping is housekeeping — it keeps the stores
    from growing with browsers never seen again and codes nobody typed — which
    is why this is the command a deployment runs on a schedule. Only the
    stores the deployment keeps are swept.
    """

    __slots__ = ("_clock", "_factor_stores")

    def __init__(self, factor_stores: FactorStores, clock: ClockInterface) -> None:
        """Sweep the stores the deployment keeps, measuring an emailed code's end on ``clock``."""
        self._factor_stores = factor_stores
        self._clock = clock

    async def __call__(self, io: ConsoleStyle) -> int:
        """Forget every trusted browser and every emailed code that ended."""
        stores = self._factor_stores
        if stores.trusted_device_repository is not None:
            gone = await stores.trusted_device_repository.clear_expired()
            io.success(f"Cleared {gone} expired trusted browser{_plural(gone)}.")
        if stores.email_auth_code_repository is not None:
            gone = await stores.email_auth_code_repository.clear_expired(self._clock.now())
            io.success(f"Cleared {gone} expired email code{_plural(gone)}.")

        return ExitCode.SUCCESS


def _plural(count: int) -> str:
    """Return the ending of a noun counted ``count`` times."""
    return "" if count == 1 else "s"
