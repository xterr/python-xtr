"""The user a passkey is registered for, as the browser is told of them."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Self, final

from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn._json_reading import json_object, required_bytes, required_text
from xtr_security_webauthn._placeholders import PLACEHOLDER_USER_HANDLE
from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError

__all__ = ["MAX_USER_HANDLE_LENGTH", "PublicKeyCredentialUserEntity"]

MAX_USER_HANDLE_LENGTH: Final = 64
"""The most bytes a user handle may have, as WebAuthn caps it."""

_WHERE: Final = "a user entity"


@final
@dataclass(frozen=True, slots=True)
class PublicKeyCredentialUserEntity:
    """The user a registration makes a passkey for, and a usernameless sign-in finds again.

    The authenticator stores the handle with the credential and returns it on
    every sign-in, so it is the one name of the user the server can trust a
    usernameless sign-in to carry. It must hold no personal data — an
    authenticator may show it, and a browser may sync it — so it is opaque
    random bytes, never an email or a username.

    Attributes:
        id: The user handle: 1 to 64 opaque bytes, never the placeholder the
            lookups of an unknown credential ask for.
        name: The name the browser shows to tell the user's passkeys apart:
            the identifier the user signs in with.
        display_name: A friendlier name the browser may show beside it.

    Raises:
        InvalidDataError: When the handle is empty, longer than 64 bytes, or
            the placeholder handle.
    """

    id: bytes
    name: str
    display_name: str

    def __post_init__(self) -> None:
        """Refuse a handle WebAuthn does not allow, or one a lookup of nobody would find."""
        if not 1 <= len(self.id) <= MAX_USER_HANDLE_LENGTH:
            raise InvalidDataError(
                f"A user handle has 1 to {MAX_USER_HANDLE_LENGTH} bytes; this one has "
                f"{len(self.id)}."
            )
        if self.id == PLACEHOLDER_USER_HANDLE:
            raise InvalidDataError("A user entity never carries the placeholder user handle.")

    def to_json(self) -> dict[str, object]:
        """Return the entity as WebAuthn's JSON writes it, the handle base64url."""
        return {"id": base64url(self.id), "name": self.name, "displayName": self.display_name}

    @classmethod
    def from_json(cls, document: object) -> Self:
        """Read an entity :meth:`to_json` wrote.

        Raises:
            InvalidDataError: When a member is missing or of the wrong type, or
                the handle is refused.
        """
        members = json_object(document, _WHERE)
        return cls(
            id=required_bytes(members, "id", _WHERE),
            name=required_text(members, "name", _WHERE),
            display_name=required_text(members, "displayName", _WHERE),
        )
