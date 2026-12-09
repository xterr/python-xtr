"""A credential named to the browser, to use or to leave out."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Self, final

from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn._json_reading import (
    PUBLIC_KEY,
    json_array,
    json_object,
    member_of,
    required_bytes,
)
from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport
from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError

__all__ = ["PublicKeyCredentialDescriptor"]

_WHERE: Final = "a credential descriptor"


@final
@dataclass(frozen=True, slots=True)
class PublicKeyCredentialDescriptor:
    """A credential the options name: one a sign-in may use, or one a registration must not repeat.

    Attributes:
        id: The credential id.
        transports: How the browser reached the authenticator holding it, so
            it is offered the same way; empty when nothing is known.

    Raises:
        InvalidDataError: When the id is empty.
    """

    id: bytes
    transports: tuple[AuthenticatorTransport, ...] = ()

    def __post_init__(self) -> None:
        """Refuse a descriptor naming no credential."""
        if not self.id:
            raise InvalidDataError("A credential descriptor names a credential id.")

    def to_json(self) -> dict[str, object]:
        """Return the descriptor as WebAuthn's JSON writes it, its transports only when known."""
        document: dict[str, object] = {"type": PUBLIC_KEY, "id": base64url(self.id)}
        if self.transports:
            document["transports"] = [transport.value for transport in self.transports]
        return document

    @classmethod
    def from_json(cls, document: object) -> Self:
        """Read a descriptor :meth:`to_json` wrote.

        Raises:
            InvalidDataError: When a member is missing, of the wrong type, or
                names a credential type or a transport WebAuthn does not have.
        """
        members = json_object(document, _WHERE)
        if members.get("type") != PUBLIC_KEY:
            raise InvalidDataError(f"{_WHERE} is of type {PUBLIC_KEY!r} alone.")
        return cls(
            id=required_bytes(members, "id", _WHERE),
            transports=tuple(
                member_of(AuthenticatorTransport, transport, _WHERE)
                for transport in json_array(members, "transports", _WHERE)
            ),
        )
