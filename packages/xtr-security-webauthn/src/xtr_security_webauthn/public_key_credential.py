"""A credential the browser answered a ceremony with, as the server reads it."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final, Self, final

from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn._json_reading import (
    PUBLIC_KEY,
    json_object,
    optional_object,
    optional_text,
    required_bytes,
)
from xtr_security_webauthn.authentication_extensions import AuthenticationExtensions
from xtr_security_webauthn.authenticator_assertion_response import AuthenticatorAssertionResponse
from xtr_security_webauthn.authenticator_attachment import AuthenticatorAttachment
from xtr_security_webauthn.authenticator_attestation_response import (
    AuthenticatorAttestationResponse,
)
from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError

__all__ = ["PublicKeyCredential"]

_WHERE: Final = "a credential"


@final
@dataclass(frozen=True, slots=True)
class PublicKeyCredential:
    """The credential ``navigator.credentials.create()`` or ``.get()`` answered with.

    Attributes:
        raw_id: The credential id.
        response: What the authenticator answered: an attestation for a
            registration, an assertion for a sign-in.
        authenticator_attachment: How the authenticator was attached, or
            ``None`` when the browser did not say or named a kind it does not
            know.
        client_extension_results: The results of the extensions asked for.

    Raises:
        InvalidDataError: When the credential id is empty.
    """

    raw_id: bytes
    response: AuthenticatorAttestationResponse | AuthenticatorAssertionResponse
    authenticator_attachment: AuthenticatorAttachment | None = None
    client_extension_results: AuthenticationExtensions = field(
        default_factory=AuthenticationExtensions
    )

    def __post_init__(self) -> None:
        """Refuse a credential with no id."""
        if not self.raw_id:
            raise InvalidDataError(f"{_WHERE} has an id.")

    @property
    def id(self) -> str:
        """The credential id as WebAuthn's JSON writes it: base64url."""
        return base64url(self.raw_id)

    @classmethod
    def from_json(cls, document: object) -> Self:
        """Read a credential from the JSON a browser's ``credential.toJSON()`` writes.

        A response carrying a signature is an assertion, one carrying an
        attestation object alone an attestation. The ``id`` must be the
        ``rawId`` it repeats: one credential, named once.

        Raises:
            InvalidDataError: When a member is missing or of the wrong type,
                the type is not ``public-key``, the id is not the raw id, or
                the response is of neither kind.
        """
        members = json_object(document, _WHERE)
        if members.get("type") != PUBLIC_KEY:
            raise InvalidDataError(f"{_WHERE} is of type {PUBLIC_KEY!r} alone.")
        raw_id = required_bytes(members, "rawId", _WHERE)
        if required_bytes(members, "id", _WHERE) != raw_id:
            raise InvalidDataError(f"{_WHERE}'s id is not its rawId.")
        extension_results = optional_object(members, "clientExtensionResults", _WHERE)
        return cls(
            raw_id=raw_id,
            response=_response(members.get("response")),
            authenticator_attachment=_attachment(
                optional_text(members, "authenticatorAttachment", _WHERE)
            ),
            client_extension_results=(
                AuthenticationExtensions()
                if extension_results is None
                else AuthenticationExtensions(extension_results)
            ),
        )


def _response(
    document: object,
) -> AuthenticatorAttestationResponse | AuthenticatorAssertionResponse:
    """Read the response a credential carries, of whichever kind its members say."""
    members = json_object(document, f"{_WHERE}'s response")
    if "signature" in members:
        return AuthenticatorAssertionResponse.from_json(members)
    if "attestationObject" in members:
        return AuthenticatorAttestationResponse.from_json(members)
    raise InvalidDataError(f"{_WHERE}'s response is neither an attestation nor an assertion.")


def _attachment(value: str | None) -> AuthenticatorAttachment | None:
    """Return the attachment ``value`` names; a kind WebAuthn added later reads as none."""
    if value is None:
        return None
    try:
        return AuthenticatorAttachment(value)
    except ValueError:
        return None
