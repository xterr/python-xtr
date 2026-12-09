"""A signature counter that went backwards."""

from __future__ import annotations

from typing import final

from .authenticator_response_verification_error import AuthenticatorResponseVerificationError

__all__ = ["CounterError"]


@final
class CounterError(AuthenticatorResponseVerificationError):
    """The signature counter an assertion carried is not above the one last stored.

    An authenticator that counts its signatures raises the count each time;
    a count that did not rise is the sign WebAuthn gives of a cloned
    authenticator.
    """
