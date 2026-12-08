"""How long a pending sign-in lasts, measured from when its second step started."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from xtr_clock import ClockInterface

    from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
        TwoFactorTokenInterface,
    )

__all__ = ["has_expired"]


def has_expired(
    token: TwoFactorTokenInterface,
    pending_lifetime: int,
    clock: ClockInterface,
) -> bool:
    """Tell whether the pending sign-in ``token`` stands for lasted its ``pending_lifetime``.

    A first factor proven long ago says little about who holds the browser
    now, so a pending sign-in lasts ``pending_lifetime`` seconds from the
    moment its second step started, read from ``clock``.
    """
    return int(clock.now().timestamp()) - token.get_started_at() >= pending_lifetime
