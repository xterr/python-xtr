"""The client data names the ceremony it was collected for."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)

if TYPE_CHECKING:
    from .ceremony_context import CeremonyContext

__all__ = ["CheckClientDataCollectorType"]


@final
class CheckClientDataCollectorType:
    """Refuses client data collected for the other ceremony.

    WebAuthn's first check of the client data: a registration's says
    ``webauthn.create``, a sign-in's ``webauthn.get``, so a response made for
    one ceremony cannot finish the other.
    """

    __slots__ = ()

    def process(self, context: CeremonyContext) -> None:
        """Refuse client data whose type is not the ceremony's.

        Raises:
            AuthenticatorResponseVerificationError: When it is another.
        """
        expected = "webauthn.create" if context.is_registration else "webauthn.get"
        if context.client_data.type != expected:
            raise AuthenticatorResponseVerificationError(
                f"The client data was collected for {context.client_data.type!r}, not {expected!r}."
            )
