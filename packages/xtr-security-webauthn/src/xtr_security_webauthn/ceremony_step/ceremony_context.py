"""What a ceremony step is handed: the response read, the options, the record, the configuration."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_security_webauthn.authenticator_assertion_response import AuthenticatorAssertionResponse
from xtr_security_webauthn.authenticator_attestation_response import (
    AuthenticatorAttestationResponse,
)
from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)
from xtr_security_webauthn.public_key_credential_creation_options import (
    PublicKeyCredentialCreationOptions,
)

if TYPE_CHECKING:
    from xtr_security_webauthn.attestation_object import AttestationObject
    from xtr_security_webauthn.attestation_type import AttestationType
    from xtr_security_webauthn.authenticator_data import AuthenticatorData
    from xtr_security_webauthn.collected_client_data import CollectedClientData
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.public_key_credential import PublicKeyCredential
    from xtr_security_webauthn.public_key_credential_request_options import (
        PublicKeyCredentialRequestOptions,
    )

__all__ = ["CeremonyContext"]


@final
@dataclass(slots=True)
class CeremonyContext:
    """One ceremony under check: what the browser sent, read once, and what the steps found.

    The response is read before the first step runs, so every step reads the
    same values; the binary members stay as the browser sent them on the
    credential, so a signature or a hash is taken over those very bytes. The
    origins are the configured ones: no step ever reads an origin from the
    request. A registration's steps record what they find — the attestation's
    type, its trust, whether the key is discoverable — for the record built
    from it.

    Attributes:
        credential: The credential the browser posted, its bytes raw.
        options: The options the ceremony was started with.
        client_data: The client data, read.
        authenticator_data: The authenticator data, read: a registration's
            from its attestation object.
        allowed_origins: The origins configured; empty means ``https://``
            followed by the relying party id.
        allow_subdomains: Whether a subdomain of an allowed origin passes.
        record: The stored record a sign-in is checked against; ``None``
            for a registration.
        user_handle: The handle of the user a username-first sign-in was
            started for; ``None`` when the sign-in named no user.
        attestation_object: A registration's attestation object, read.
        attestation_type: What the attestation statement proved, once checked.
        attestation_algorithm: The COSE algorithm the statement was signed
            with, ``None`` when it names none.
        trust_path: The statement's certificates, once checked.
        attestation_trusted: Whether the attestation chains to a configured
            trust anchor.
        discoverable: Whether the client reported the key as discoverable,
            ``None`` when it reported nothing.
    """

    credential: PublicKeyCredential
    options: PublicKeyCredentialCreationOptions | PublicKeyCredentialRequestOptions
    client_data: CollectedClientData
    authenticator_data: AuthenticatorData
    allowed_origins: tuple[str, ...] = ()
    allow_subdomains: bool = False
    record: CredentialRecordInterface | None = None
    user_handle: bytes | None = None
    attestation_object: AttestationObject | None = None
    attestation_type: AttestationType | None = None
    attestation_algorithm: int | None = None
    trust_path: tuple[bytes, ...] = ()
    attestation_trusted: bool = False
    discoverable: bool | None = None

    @property
    def is_registration(self) -> bool:
        """Whether the ceremony registers a credential, rather than signs in with one."""
        return isinstance(self.options, PublicKeyCredentialCreationOptions)

    @property
    def rp_id(self) -> str | None:
        """The relying party id the options name, or ``None`` when a sign-in's name none."""
        if isinstance(self.options, PublicKeyCredentialCreationOptions):
            return self.options.rp.id
        return self.options.rp_id

    def attestation_response(self) -> AuthenticatorAttestationResponse:
        """Return the registration's response.

        Raises:
            AuthenticatorResponseVerificationError: When the response is a
                sign-in's.
        """
        response = self.credential.response
        if not isinstance(response, AuthenticatorAttestationResponse):
            raise AuthenticatorResponseVerificationError("The response is no attestation.")
        return response

    def assertion_response(self) -> AuthenticatorAssertionResponse:
        """Return the sign-in's response.

        Raises:
            AuthenticatorResponseVerificationError: When the response is a
                registration's.
        """
        response = self.credential.response
        if not isinstance(response, AuthenticatorAssertionResponse):
            raise AuthenticatorResponseVerificationError("The response is no assertion.")
        return response

    def stored_record(self) -> CredentialRecordInterface:
        """Return the record a sign-in is checked against.

        Raises:
            AuthenticatorResponseVerificationError: When the ceremony has none.
        """
        if self.record is None:
            raise AuthenticatorResponseVerificationError("The ceremony has no credential record.")
        return self.record

    def client_data_hash(self) -> bytes:
        """Return the SHA-256 of the client data, taken over the bytes the browser sent."""
        return hashlib.sha256(self.credential.response.client_data_json).digest()
