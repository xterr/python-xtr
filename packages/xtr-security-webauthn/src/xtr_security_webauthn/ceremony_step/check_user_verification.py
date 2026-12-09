"""A ceremony asking for a verified user gets one."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)
from xtr_security_webauthn.public_key_credential_creation_options import (
    PublicKeyCredentialCreationOptions,
)
from xtr_security_webauthn.user_verification_requirement import UserVerificationRequirement

if TYPE_CHECKING:
    from .ceremony_context import CeremonyContext

__all__ = ["CheckUserVerification"]


@final
class CheckUserVerification:
    """Refuses an unverified user where the options required verification.

    Where verification is only preferred the response is taken either way;
    whether the user was verified travels on, and decides the proof recorded.
    """

    __slots__ = ()

    def process(self, context: CeremonyContext) -> None:
        """Refuse authenticator data without the user-verified flag where it is required.

        Raises:
            AuthenticatorResponseVerificationError: When verification was
                required and the flag is unset.
        """
        options = context.options
        if isinstance(options, PublicKeyCredentialCreationOptions):
            selection = options.authenticator_selection
            requirement = (
                UserVerificationRequirement.PREFERRED
                if selection is None
                else selection.user_verification
            )
        else:
            requirement = options.user_verification
        if (
            requirement is UserVerificationRequirement.REQUIRED
            and not context.authenticator_data.user_verified
        ):
            raise AuthenticatorResponseVerificationError("The user was not verified.")
