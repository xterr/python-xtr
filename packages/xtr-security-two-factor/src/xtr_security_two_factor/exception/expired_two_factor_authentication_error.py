"""A second step left pending for longer than it may be."""

from __future__ import annotations

from typing import ClassVar, final

from xtr_security_core.exception import AuthenticationError

from .two_factor_error import TwoFactorError

__all__ = ["ExpiredTwoFactorAuthenticationError"]


@final
class ExpiredTwoFactorAuthenticationError(  # pyright: ignore[reportUnsafeMultipleInheritance]  -- both bases are exceptions, and the family's __init__ walks the chain to this package's base
    AuthenticationError,
    TwoFactorError,
):
    """The second step was not finished in the time a pending sign-in is kept.

    A first factor proven long ago says little about who holds the browser
    now, so a pending sign-in lives only so long: past that, the pending token
    is dropped and the firewall's entry point starts the sign-in again, with
    this error as the reason. An authentication error, because an entry point
    starts from one.
    """

    MESSAGE_KEY: ClassVar[str] = "The two-factor authentication has expired, please sign in again."
