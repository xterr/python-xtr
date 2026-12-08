"""The authenticator of the second step, and the passport it builds.

:class:`TwoFactorAuthenticator` checks a code submitted for a pending sign-in;
its passport carries the code as :class:`TwoFactorCodeCredentials`.
"""

from __future__ import annotations

from .passport import TwoFactorCodeCredentials
from .two_factor_authenticator import TwoFactorAuthenticator

__all__ = ["TwoFactorAuthenticator", "TwoFactorCodeCredentials"]
