"""The pending sign-in a firewall's storage holds, and how long it lasts.

The step holding a pending sign-in to its paths and the authenticator checking
its code both read the pending sign-in off the request's storage, and both drop
one that outlived its lifetime before doing anything with it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
    TwoFactorTokenInterface,
)
from xtr_security_two_factor.exception.expired_two_factor_authentication_error import (
    ExpiredTwoFactorAuthenticationError,
)

if TYPE_CHECKING:
    from xtr_clock import ClockInterface
    from xtr_security_core.authentication.token.storage.token_storage_interface import (
        TokenStorageInterface,
    )

__all__ = ["drop_if_expired", "has_expired", "pending_sign_in"]


def pending_sign_in(token_storage: TokenStorageInterface) -> TwoFactorTokenInterface | None:
    """Return the pending sign-in ``token_storage`` holds, if it holds one.

    The storage holds the token of the firewall's security context: one the
    firewall created, or one a firewall sharing that context did. The bundle
    refuses a context shared with a firewall that does not run the same step,
    so a pending sign-in found here is one this firewall's step must hold
    back and may finish, whichever of those firewalls began it.
    """
    token = token_storage.get_token()
    return token if isinstance(token, TwoFactorTokenInterface) else None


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


def drop_if_expired(
    token_storage: TokenStorageInterface,
    token: TwoFactorTokenInterface,
    *,
    pending_lifetime: int,
    clock: ClockInterface,
    firewall_name: str,
) -> None:
    """Drop ``token`` from ``token_storage`` once it lasted its lifetime, and say so.

    Raises:
        ExpiredTwoFactorAuthenticationError: When the pending sign-in lasted
            its lifetime: the storage holds no token any more, and the sign-in
            starts again from its first factor.
    """
    if not has_expired(token, pending_lifetime, clock):
        return
    token_storage.set_token(None)
    raise ExpiredTwoFactorAuthenticationError(
        f'The pending two-factor sign-in on the firewall "{firewall_name}" '
        f"outlived its {pending_lifetime} seconds.",
    )
