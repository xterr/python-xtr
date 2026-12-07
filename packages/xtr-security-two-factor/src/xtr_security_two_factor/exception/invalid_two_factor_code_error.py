"""A code that does not prove the provider it was submitted for."""

from __future__ import annotations

from typing import ClassVar, final

from xtr_security_core.exception import AuthenticationError

from .two_factor_error import TwoFactorError

__all__ = ["InvalidTwoFactorCodeError"]


@final
class InvalidTwoFactorCodeError(  # pyright: ignore[reportUnsafeMultipleInheritance]  -- both bases are exceptions, and the family's __init__ walks the chain to this package's base
    AuthenticationError,
    TwoFactorError,
):
    """The code submitted for the current provider was wrong.

    Raised while the passport of a second step is checked, so it has to be an
    authentication error: the firewall turns it into the failure handler's
    answer — the code form again, with this error to show — where any other
    error would leave the login as a server error. The public text says only
    that the code was not valid, never which part of it was wrong.
    """

    MESSAGE_KEY: ClassVar[str] = "The verification code is not valid."
