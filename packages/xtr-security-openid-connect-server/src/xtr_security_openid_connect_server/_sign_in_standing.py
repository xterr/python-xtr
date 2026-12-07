"""Where the end-user stands at the authorization endpoint: nobody, signing in, or signed in.

The provider reads it off the login firewall's token through the application's
trust resolver and nothing else. A sign-in that takes more than one step — a
second factor after the password, say — keeps a token of its own until the
last step is taken, and whatever adds that step tells the resolver about it, so
the provider decides on it knowing nothing of how it is made.
"""

from __future__ import annotations

from enum import Enum, auto
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from xtr_security_core.authentication.authentication_trust_resolver_interface import (
        AuthenticationTrustResolverInterface,
    )
    from xtr_security_core.authentication.token.token_interface import TokenInterface

__all__ = ["SignInStanding", "sign_in_standing_of"]


class SignInStanding(Enum):
    """Where the end-user stands with the login firewall."""

    NOBODY = auto()
    """Nobody is signed in."""

    IN_PROGRESS = auto()
    """A sign-in has begun and has a step still to take: authenticated, no more."""

    SIGNED_IN = auto()
    """An end-user is signed in: fully authenticated, or remembered from an earlier sign-in."""


def sign_in_standing_of(
    trust_resolver: AuthenticationTrustResolverInterface,
    token: TokenInterface | None,
) -> SignInStanding:
    """Return where the end-user behind ``token`` stands, as ``trust_resolver`` reads it.

    Signed in is fully authenticated, or remembered: a remembered login is
    somebody, only of an unknown age. Authenticated short of both is a sign-in
    still in progress, which has proven something without signing anyone in
    yet.
    """
    if trust_resolver.is_full_fledged(token) or trust_resolver.is_remember_me(token):
        return SignInStanding.SIGNED_IN
    if trust_resolver.is_authenticated(token):
        return SignInStanding.IN_PROGRESS
    return SignInStanding.NOBODY
