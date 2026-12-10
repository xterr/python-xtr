"""The extensions a ceremony asks for, or a client answers with."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import TYPE_CHECKING, Self, cast, final

from xtr_security_webauthn._json_reading import json_object
from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["AuthenticationExtensions"]


@final
@dataclass(frozen=True, slots=True)
class AuthenticationExtensions:
    """WebAuthn extensions by name: the inputs a ceremony asks for, or the results a client sent.

    Each value is plain JSON — what the browser reads or wrote — so the
    extensions travel with the options into a session and back unchanged. The
    values are copied in, and copied out again by :meth:`to_json`, so nothing
    the caller holds can change them afterwards.

    Attributes:
        values: Each extension's value, by the name WebAuthn gives it
            (``credProps``, ``prf``).

    Raises:
        InvalidDataError: When a value is not JSON: bytes, a set, a number
            JSON cannot write.
    """

    values: Mapping[str, object] = field(default_factory=dict[str, object])

    def __post_init__(self) -> None:
        """Keep a copy of the values as JSON reads them back, a tuple turned into a list."""
        object.__setattr__(self, "values", MappingProxyType(_json_copy(self.values)))

    def get(self, name: str) -> object | None:
        """Return the value of the extension ``name``, or ``None`` when there is none."""
        return self.values.get(name)

    def to_json(self) -> dict[str, object]:
        """Return the extensions as WebAuthn's JSON writes them, a copy of their own."""
        return _json_copy(self.values)

    @classmethod
    def from_json(cls, document: object) -> Self:
        """Read extensions from a JSON object.

        Raises:
            InvalidDataError: When the document is not a JSON object.
        """
        return cls(json_object(document, "the extensions"))


def _json_copy(values: Mapping[str, object]) -> dict[str, object]:
    """Return a deep copy of ``values`` as JSON reads it back, refusing what JSON cannot write."""
    try:
        copied = cast("object", json.loads(json.dumps(dict(values), allow_nan=False)))
    except (TypeError, ValueError) as error:
        raise InvalidDataError("An extension's value is not plain JSON.") from error
    return cast("dict[str, object]", copied)
