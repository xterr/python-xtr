"""What the browser is asked to make a new passkey with."""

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
    required_bytes,
)
from xtr_security_webauthn.attestation_conveyance_preference import (
    AttestationConveyancePreference,
)
from xtr_security_webauthn.authentication_extensions import AuthenticationExtensions
from xtr_security_webauthn.authenticator_selection_criteria import AuthenticatorSelectionCriteria
from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError
from xtr_security_webauthn.public_key_credential_descriptor import PublicKeyCredentialDescriptor
from xtr_security_webauthn.public_key_credential_hint import PublicKeyCredentialHint
from xtr_security_webauthn.public_key_credential_parameters import PublicKeyCredentialParameters
from xtr_security_webauthn.public_key_credential_rp_entity import PublicKeyCredentialRpEntity
from xtr_security_webauthn.public_key_credential_user_entity import PublicKeyCredentialUserEntity

__all__ = ["PublicKeyCredentialCreationOptions"]

_WHERE: Final = "the creation options"


@final
@dataclass(frozen=True, slots=True)
class PublicKeyCredentialCreationOptions:
    """The options a registration hands ``navigator.credentials.create()``.

    Written as WebAuthn's JSON — what a browser's
    ``PublicKeyCredential.parseCreationOptionsFromJSON()`` reads — and read
    back from it, so the options a ceremony issued are kept between its two
    requests as plain JSON.

    Attributes:
        rp: The relying party the passkey is made for.
        user: The user it is made for.
        challenge: The random bytes the response must sign: 16 at least.
        pub_key_cred_params: The algorithms the key may use, preferred first.
        timeout: How long, in milliseconds, the browser gives the user;
            ``None`` leaves it to the browser.
        exclude_credentials: The user's credentials already registered, so an
            authenticator holding one makes no second.
        authenticator_selection: What the authenticator is asked for.
        hints: Which kind of authenticator to offer first.
        attestation: How much the authenticator is asked to prove.
        extensions: The extensions asked for.

    Raises:
        InvalidDataError: When the challenge is under 16 bytes, no algorithm is
            offered, or the timeout is not a positive count of milliseconds.
    """

    rp: PublicKeyCredentialRpEntity
    user: PublicKeyCredentialUserEntity
    challenge: bytes
    pub_key_cred_params: tuple[PublicKeyCredentialParameters, ...]
    timeout: int | None = None
    exclude_credentials: tuple[PublicKeyCredentialDescriptor, ...] = ()
    authenticator_selection: AuthenticatorSelectionCriteria | None = None
    hints: tuple[PublicKeyCredentialHint, ...] = ()
    attestation: AttestationConveyancePreference = AttestationConveyancePreference.NONE
    extensions: AuthenticationExtensions = field(default_factory=AuthenticationExtensions)

    def __post_init__(self) -> None:
        """Refuse options no ceremony can safely run with."""
        check_challenge(self.challenge, _WHERE)
        if not self.pub_key_cred_params:
            raise InvalidDataError(f"{_WHERE} offer one algorithm at least.")
        if self.timeout is not None and self.timeout < 1:
            raise InvalidDataError(f"{_WHERE} give a positive timeout; not {self.timeout}.")

    def to_json(self) -> dict[str, object]:
        """Return the options as WebAuthn's JSON writes them, the bytes base64url."""
        document: dict[str, object] = {
            "rp": self.rp.to_json(),
            "user": self.user.to_json(),
            "challenge": base64url(self.challenge),
            "pubKeyCredParams": [parameters.to_json() for parameters in self.pub_key_cred_params],
            "excludeCredentials": [descriptor.to_json() for descriptor in self.exclude_credentials],
            "hints": [hint.value for hint in self.hints],
            "attestation": self.attestation.value,
        }
        if self.timeout is not None:
            document["timeout"] = self.timeout
        if self.authenticator_selection is not None:
            document["authenticatorSelection"] = self.authenticator_selection.to_json()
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
        selection = optional_object(members, "authenticatorSelection", _WHERE)
        extensions = optional_object(members, "extensions", _WHERE)
        return cls(
            rp=PublicKeyCredentialRpEntity.from_json(members.get("rp")),
            user=PublicKeyCredentialUserEntity.from_json(members.get("user")),
            challenge=required_bytes(members, "challenge", _WHERE),
            pub_key_cred_params=tuple(
                PublicKeyCredentialParameters.from_json(parameters)
                for parameters in json_array(members, "pubKeyCredParams", _WHERE)
            ),
            timeout=optional_integer(members, "timeout", _WHERE),
            exclude_credentials=tuple(
                PublicKeyCredentialDescriptor.from_json(descriptor)
                for descriptor in json_array(members, "excludeCredentials", _WHERE)
            ),
            authenticator_selection=(
                None if selection is None else AuthenticatorSelectionCriteria.from_json(selection)
            ),
            hints=tuple(
                member_of(PublicKeyCredentialHint, hint, _WHERE)
                for hint in json_array(members, "hints", _WHERE)
            ),
            attestation=member_of(
                AttestationConveyancePreference,
                members.get("attestation", AttestationConveyancePreference.NONE.value),
                _WHERE,
            ),
            extensions=(
                AuthenticationExtensions()
                if extensions is None
                else AuthenticationExtensions(extensions)
            ),
        )
