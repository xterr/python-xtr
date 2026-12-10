"""A user handle that is not the one the credential was registered for."""

from __future__ import annotations

from typing import final

from .authenticator_response_verification_error import AuthenticatorResponseVerificationError

__all__ = ["InvalidUserHandleError"]


@final
class InvalidUserHandleError(AuthenticatorResponseVerificationError):
    """The user handle an assertion carried names another user than the credential's.

    An authenticator returns the handle it stored at registration; one that
    differs from the handle the credential record holds, or from the user the
    ceremony was started for, is a credential answering for someone else.
    """
