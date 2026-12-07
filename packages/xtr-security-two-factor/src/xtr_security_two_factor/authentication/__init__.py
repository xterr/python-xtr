"""Authentication for the second step: the pending token, what creates it, and how it is trusted.

The pending token and its factory live in :mod:`.token`;
:class:`TwoFactorAuthenticationTrustResolver` tells every reader of the trust
resolver that a pending sign-in is not a finished one.
"""

from __future__ import annotations

from .token import (
    TwoFactorToken,
    TwoFactorTokenFactory,
    TwoFactorTokenFactoryInterface,
    TwoFactorTokenInterface,
)
from .two_factor_authentication_trust_resolver import TwoFactorAuthenticationTrustResolver

__all__ = [
    "TwoFactorAuthenticationTrustResolver",
    "TwoFactorToken",
    "TwoFactorTokenFactory",
    "TwoFactorTokenFactoryInterface",
    "TwoFactorTokenInterface",
]
