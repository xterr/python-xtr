"""A code that was right once, submitted again."""

from __future__ import annotations

from typing import ClassVar, final

from xtr_security_core.exception import AuthenticationError

from .two_factor_error import TwoFactorError

__all__ = ["ReusedTwoFactorCodeError"]


@final
class ReusedTwoFactorCodeError(  # pyright: ignore[reportUnsafeMultipleInheritance]  -- both bases are exceptions, and the family's __init__ walks the chain to this package's base
    AuthenticationError,
    TwoFactorError,
):
    """A one-time code was accepted before, and is refused the second time.

    A code from an authenticator app stays right for its whole time step, so
    someone who watched it typed could sign in with it until the step ends;
    the step a code was accepted in is claimed, and a code of that step or an
    earlier one is refused with this. Raised while the passport is checked,
    hence an authentication error.

    Its public text is a wrong code's: an answer telling a code right once
    from a code never right would tell whoever guesses which codes the user
    has typed. The class, and the event announcing it, keep the difference
    for the application's own logs.
    """

    MESSAGE_KEY: ClassVar[str] = "The verification code is not valid."
