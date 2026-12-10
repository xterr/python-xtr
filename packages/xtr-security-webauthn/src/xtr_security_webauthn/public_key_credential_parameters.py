"""A signature algorithm the server accepts a new credential's key in."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Self, final

from xtr_security_webauthn._json_reading import PUBLIC_KEY, json_object, required_integer
from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError

__all__ = ["PublicKeyCredentialParameters"]

_WHERE: Final = "credential parameters"


@final
@dataclass(frozen=True, slots=True)
class PublicKeyCredentialParameters:
    """One algorithm a registration accepts, in the order the server prefers them.

    Attributes:
        alg: The COSE identifier of the algorithm: ``-8`` (EdDSA), ``-7``
            (ES256), ``-257`` (RS256).
    """

    alg: int

    def to_json(self) -> dict[str, object]:
        """Return the parameters as WebAuthn's JSON writes them."""
        return {"type": PUBLIC_KEY, "alg": self.alg}

    @classmethod
    def from_json(cls, document: object) -> Self:
        """Read parameters :meth:`to_json` wrote.

        Raises:
            InvalidDataError: When the type is not ``public-key`` or the
                algorithm is no integer.
        """
        members = json_object(document, _WHERE)
        if members.get("type") != PUBLIC_KEY:
            raise InvalidDataError(f"{_WHERE} are of type {PUBLIC_KEY!r} alone.")
        return cls(alg=required_integer(members, "alg", _WHERE))
