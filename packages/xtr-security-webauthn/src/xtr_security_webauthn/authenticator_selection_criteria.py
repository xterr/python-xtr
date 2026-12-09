"""Which authenticators a registration asks the browser for."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Self, final

from xtr_security_webauthn._json_reading import json_object, member_of
from xtr_security_webauthn.authenticator_attachment import AuthenticatorAttachment
from xtr_security_webauthn.resident_key_requirement import ResidentKeyRequirement
from xtr_security_webauthn.user_verification_requirement import UserVerificationRequirement

__all__ = ["AuthenticatorSelectionCriteria"]

_WHERE: Final = "authenticator selection criteria"


@final
@dataclass(frozen=True, slots=True)
class AuthenticatorSelectionCriteria:
    """What a registration asks of the authenticator that makes the passkey.

    Attributes:
        authenticator_attachment: Built into the device or carried apart;
            ``None`` leaves the choice to the user.
        resident_key: Whether the credential must be discoverable; ``None``
            leaves it to the authenticator.
        user_verification: Whether the authenticator must verify its user.
    """

    authenticator_attachment: AuthenticatorAttachment | None = None
    resident_key: ResidentKeyRequirement | None = None
    user_verification: UserVerificationRequirement = UserVerificationRequirement.PREFERRED

    def to_json(self) -> dict[str, object]:
        """Return the criteria as WebAuthn's JSON writes them.

        A required resident key is also written the way the first version of
        WebAuthn asked for one, ``requireResidentKey``, which older browsers
        read instead.
        """
        document: dict[str, object] = {}
        if self.authenticator_attachment is not None:
            document["authenticatorAttachment"] = self.authenticator_attachment.value
        if self.resident_key is not None:
            document["residentKey"] = self.resident_key.value
        document["requireResidentKey"] = self.resident_key is ResidentKeyRequirement.REQUIRED
        document["userVerification"] = self.user_verification.value
        return document

    @classmethod
    def from_json(cls, document: object) -> Self:
        """Read criteria :meth:`to_json` wrote; a member left out takes its default.

        Raises:
            InvalidDataError: When a member names a value WebAuthn does not have.
        """
        members = json_object(document, _WHERE)
        attachment = members.get("authenticatorAttachment")
        resident_key = members.get("residentKey")
        return cls(
            authenticator_attachment=(
                None
                if attachment is None
                else member_of(AuthenticatorAttachment, attachment, _WHERE)
            ),
            resident_key=(
                None
                if resident_key is None
                else member_of(ResidentKeyRequirement, resident_key, _WHERE)
            ),
            user_verification=member_of(
                UserVerificationRequirement,
                members.get("userVerification", UserVerificationRequirement.PREFERRED.value),
                _WHERE,
            ),
        )
