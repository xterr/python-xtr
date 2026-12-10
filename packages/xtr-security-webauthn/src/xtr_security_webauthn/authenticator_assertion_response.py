"""What an authenticator answered a sign-in with, as the browser sent it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Self, final

from xtr_security_webauthn._json_reading import json_object, optional_bytes, required_bytes

__all__ = ["AuthenticatorAssertionResponse"]

_WHERE: Final = "an assertion response"


@final
@dataclass(frozen=True, slots=True)
class AuthenticatorAssertionResponse:
    """A sign-in's response, its binary members kept exactly as the browser sent them.

    The signature covers the authenticator data followed by the hash of the
    client data, both as the authenticator produced them, so they are kept raw
    here: the signed bytes are built from these, never from a parsed copy.

    Attributes:
        client_data_json: The client data the browser collected, as sent.
        authenticator_data: The authenticator data, as sent.
        signature: The authenticator's signature.
        user_handle: The handle of the user the credential was registered
            for, or ``None`` when the authenticator returned none.
    """

    client_data_json: bytes
    authenticator_data: bytes
    signature: bytes
    user_handle: bytes | None = None

    @classmethod
    def from_json(cls, document: object) -> Self:
        """Read the response from the JSON a browser's ``credential.toJSON()`` writes.

        An empty user handle reads as none: some clients send an empty string
        where WebAuthn writes null, and no user handle is empty.

        Raises:
            InvalidDataError: When a member is missing or of the wrong type.
        """
        members = json_object(document, _WHERE)
        return cls(
            client_data_json=required_bytes(members, "clientDataJSON", _WHERE),
            authenticator_data=required_bytes(members, "authenticatorData", _WHERE),
            signature=required_bytes(members, "signature", _WHERE),
            user_handle=(
                None
                if members.get("userHandle") == ""
                else optional_bytes(members, "userHandle", _WHERE)
            ),
        )
