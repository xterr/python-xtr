"""What the browser is asked to sign in with a passkey with."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final, Self, final

from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn._challenge import check_challenge
from xtr_security_webauthn._json_reading import (
    json_array,
    json_object,
    member_of,
    optional_integer,
    optional_object,
    optional_text,
    required_bytes,
)
from xtr_security_webauthn.authentication_extensions import AuthenticationExtensions
from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError
from xtr_security_webauthn.public_key_credential_descriptor import PublicKeyCredentialDescriptor
from xtr_security_webauthn.public_key_credential_hint import PublicKeyCredentialHint
from xtr_security_webauthn.user_verification_requirement import UserVerificationRequirement

__all__ = ["PublicKeyCredentialRequestOptions"]

_WHERE: Final = "the request options"


@final
@dataclass(frozen=True, slots=True)
class PublicKeyCredentialRequestOptions:
    """The options a sign-in hands ``navigator.credentials.get()``.

    Written as WebAuthn's JSON — what a browser's
    ``PublicKeyCredential.parseRequestOptionsFromJSON()`` reads — and read back
    from it, so the options a ceremony issued are kept between its two requests
    as plain JSON.

    Attributes:
        challenge: The random bytes the response must sign: 16 at least.
        timeout: How long, in milliseconds, the browser gives the user;
            ``None`` leaves it to the browser.
        rp_id: The relying party the passkey must have been made for;
            ``None`` leaves it to the browser, which takes the page's domain.
        allow_credentials: The credentials the user may sign in with; empty
            for a usernameless sign-in, where the authenticator offers those it
            keeps for the relying party.
        user_verification: Whether the authenticator must verify its user.
        hints: Which kind of authenticator to offer first.
        extensions: The extensions asked for.

    Raises:
        InvalidDataError: When the challenge is under 16 bytes or the timeout
            is not a positive count of milliseconds.
    """

    challenge: bytes
    timeout: int | None = None
    rp_id: str | None = None
    allow_credentials: tuple[PublicKeyCredentialDescriptor, ...] = ()
    user_verification: UserVerificationRequirement = UserVerificationRequirement.PREFERRED
    hints: tuple[PublicKeyCredentialHint, ...] = ()
    extensions: AuthenticationExtensions = field(default_factory=AuthenticationExtensions)

    def __post_init__(self) -> None:
        """Refuse options no ceremony can safely run with."""
        check_challenge(self.challenge, _WHERE)
        if self.timeout is not None and self.timeout < 1:
            raise InvalidDataError(f"{_WHERE} give a positive timeout; not {self.timeout}.")

    def to_json(self) -> dict[str, object]:
        """Return the options as WebAuthn's JSON writes them, the bytes base64url."""
        document: dict[str, object] = {
            "challenge": base64url(self.challenge),
            "allowCredentials": [descriptor.to_json() for descriptor in self.allow_credentials],
            "userVerification": self.user_verification.value,
            "hints": [hint.value for hint in self.hints],
        }
        if self.timeout is not None:
            document["timeout"] = self.timeout
        if self.rp_id is not None:
            document["rpId"] = self.rp_id
        if self.extensions.values:
            document["extensions"] = self.extensions.to_json()
        return document

    @classmethod
    def from_json(cls, document: object) -> Self:
        """Read options :meth:`to_json` wrote.

        Raises:
            InvalidDataError: When a member is missing, of the wrong type, or
                names a value WebAuthn does not have.
        """
        members = json_object(document, _WHERE)
        extensions = optional_object(members, "extensions", _WHERE)
        return cls(
            challenge=required_bytes(members, "challenge", _WHERE),
            timeout=optional_integer(members, "timeout", _WHERE),
            rp_id=optional_text(members, "rpId", _WHERE),
            allow_credentials=tuple(
                PublicKeyCredentialDescriptor.from_json(descriptor)
                for descriptor in json_array(members, "allowCredentials", _WHERE)
            ),
            user_verification=member_of(
                UserVerificationRequirement,
                members.get("userVerification", UserVerificationRequirement.PREFERRED.value),
                _WHERE,
            ),
            hints=tuple(
                member_of(PublicKeyCredentialHint, hint, _WHERE)
                for hint in json_array(members, "hints", _WHERE)
            ),
            extensions=(
                AuthenticationExtensions()
                if extensions is None
                else AuthenticationExtensions(extensions)
            ),
        )
