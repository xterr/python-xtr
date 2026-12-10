"""The authenticator tested that its user was there."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)

if TYPE_CHECKING:
    from .ceremony_context import CeremonyContext

__all__ = ["CheckUserWasPresent"]


@final
class CheckUserWasPresent:
    """Refuses a response the authenticator made without testing its user was present."""

    __slots__ = ()

    def process(self, context: CeremonyContext) -> None:
        """Refuse authenticator data without the user-present flag.

        Raises:
            AuthenticatorResponseVerificationError: When the flag is unset.
        """
        if not context.authenticator_data.user_present:
            raise AuthenticatorResponseVerificationError("The user was not present.")
