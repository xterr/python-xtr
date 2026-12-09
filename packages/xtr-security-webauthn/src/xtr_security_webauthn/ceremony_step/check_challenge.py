"""The client data carries the challenge the options issued."""

from __future__ import annotations

import hmac
from typing import TYPE_CHECKING, final

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)

if TYPE_CHECKING:
    from .ceremony_context import CeremonyContext

__all__ = ["CheckChallenge"]


@final
class CheckChallenge:
    """Refuses client data carrying another challenge than the options issued.

    WebAuthn's step, compared in constant time. It carries no weight of its own
    here: the options a ceremony is checked against are found by this very
    challenge, so it always matches; what binds a response to one ceremony is
    that the options are taken once, and that a credential refuses the
    challenge it accepted last.
    """

    __slots__ = ()

    def process(self, context: CeremonyContext) -> None:
        """Refuse a challenge that is not the options'.

        Raises:
            AuthenticatorResponseVerificationError: When it is another.
        """
        if not hmac.compare_digest(context.client_data.challenge, context.options.challenge):
            raise AuthenticatorResponseVerificationError("The challenge is not the one issued.")
