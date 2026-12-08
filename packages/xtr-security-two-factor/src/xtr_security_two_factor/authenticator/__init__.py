"""The authenticator of the second step, and the passport it builds.

:class:`TwoFactorAuthenticator` checks a code submitted for a pending sign-in;
its passport carries the code as :class:`TwoFactorCodeCredentials`, and the
user's wish to trust the browser as a :class:`TrustedDeviceBadge`.
"""

from __future__ import annotations

from .passport import TrustedDeviceBadge, TwoFactorCodeCredentials
from .two_factor_authenticator import TwoFactorAuthenticator

__all__ = ["TrustedDeviceBadge", "TwoFactorAuthenticator", "TwoFactorCodeCredentials"]
