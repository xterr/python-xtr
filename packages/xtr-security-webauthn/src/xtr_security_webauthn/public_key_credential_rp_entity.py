"""The site a passkey is made for, as the browser is told of it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Self, final

from xtr_security_webauthn._json_reading import json_object, required_text
from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError

__all__ = ["PublicKeyCredentialRpEntity"]

_WHERE: Final = "a relying party"


@final
@dataclass(frozen=True, slots=True)
class PublicKeyCredentialRpEntity:
    """The relying party a registration makes a passkey for.

    Attributes:
        id: The relying party's id: the domain every passkey is bound to, which
            each origin the application serves sits under.
        name: The name the browser shows the user while the passkey is made.

    Raises:
        InvalidDataError: When the id or the name is empty.
    """

    id: str
    name: str

    def __post_init__(self) -> None:
        """Refuse an entity the browser could not show or bind a passkey to."""
        if not self.id or not self.name:
            raise InvalidDataError("A relying party has an id and a name, neither empty.")

    def to_json(self) -> dict[str, object]:
        """Return the entity as WebAuthn's JSON writes it."""
        return {"id": self.id, "name": self.name}

    @classmethod
    def from_json(cls, document: object) -> Self:
        """Read an entity :meth:`to_json` wrote.

        Raises:
            InvalidDataError: When a member is missing or of the wrong type.
        """
        members = json_object(document, _WHERE)
        return cls(
            id=required_text(members, "id", _WHERE),
            name=required_text(members, "name", _WHERE),
        )
