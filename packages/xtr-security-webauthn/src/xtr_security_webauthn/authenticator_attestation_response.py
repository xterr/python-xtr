"""What an authenticator answered a registration with, as the browser sent it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Self, final

from xtr_security_webauthn._json_reading import (
    json_array,
    json_object,
    known_members,
    optional_integer,
    required_bytes,
)
from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport

__all__ = ["AuthenticatorAttestationResponse"]

_WHERE: Final = "an attestation response"


@final
@dataclass(frozen=True, slots=True)
class AuthenticatorAttestationResponse:
    """A registration's response, its binary members kept exactly as the browser sent them.

    The ceremony hashes the client data and checks the attestation over the
    very bytes the authenticator signed, so they are kept raw here and parsed
    only where each step reads them.

    Attributes:
        client_data_json: The client data the browser collected, as sent.
        attestation_object: The attestation object, CBOR, as sent.
        transports: How the browser reached the authenticator, the transports
            it does not know left out.
        public_key_algorithm: The COSE algorithm of the new key, as the browser
            reported it, or ``None`` when it did not.
    """

    client_data_json: bytes
    attestation_object: bytes
    transports: tuple[AuthenticatorTransport, ...] = ()
    public_key_algorithm: int | None = None

    @classmethod
    def from_json(cls, document: object) -> Self:
        """Read the response from the JSON a browser's ``credential.toJSON()`` writes.

        Raises:
            InvalidDataError: When a member is missing or of the wrong type.
        """
        members = json_object(document, _WHERE)
        return cls(
            client_data_json=required_bytes(members, "clientDataJSON", _WHERE),
            attestation_object=required_bytes(members, "attestationObject", _WHERE),
            transports=known_members(
                AuthenticatorTransport,
                json_array(members, "transports", _WHERE),
                _WHERE,
            ),
            public_key_algorithm=optional_integer(members, "publicKeyAlgorithm", _WHERE),
        )
