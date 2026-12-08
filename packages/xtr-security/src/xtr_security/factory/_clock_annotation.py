"""The annotation handing an authenticator's services the application's clock."""

from __future__ import annotations

from xtr_clock import ClockInterface

__all__ = ["clock_annotation"]


def clock_annotation(*, clock_active: bool) -> dict[str, object]:
    """Return the annotation naming the application's clock, while the clock bundle is active.

    A service reading the time takes ``clock: ClockInterface | None = None``,
    and the container leaves a parameter annotated ``T | None`` at its
    default: so the clock is named plainly, and only while its bundle is
    active to provide it. Without the bundle the parameter stays unnamed, and
    the service falls back on the system clock.
    """
    return {"clock": ClockInterface} if clock_active else {}
