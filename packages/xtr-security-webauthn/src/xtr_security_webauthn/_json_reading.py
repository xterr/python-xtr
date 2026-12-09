"""Every member of a JSON document read and checked before it is used.

The documents are the credential a browser posts and the options a session or a
cache kept; each member is checked for the JSON type WebAuthn gives it, so a
value object is never built out of something else. A missing or mistyped member
raises :class:`~xtr_security_webauthn.exception.InvalidDataError` naming it and
the document it was read from.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast

from xtr_security_webauthn._base64url import decoded_base64url
from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError

if TYPE_CHECKING:
    from collections.abc import Mapping
    from enum import StrEnum

__all__ = [
    "PUBLIC_KEY",
    "json_array",
    "json_object",
    "known_members",
    "member_of",
    "optional_bytes",
    "optional_integer",
    "optional_object",
    "optional_text",
    "required_bytes",
    "required_integer",
    "required_text",
]

PUBLIC_KEY: Final = "public-key"
"""The one credential type WebAuthn defines."""


def json_object(value: object, where: str) -> Mapping[str, object]:
    """Return ``value`` as a JSON object, its members named by text."""
    if not isinstance(value, dict):
        raise InvalidDataError(f"{where} is not a JSON object.")
    members = cast("dict[object, object]", value)
    if not all(isinstance(name, str) for name in members):
        raise InvalidDataError(f"{where} names a member by something other than text.")
    return cast("dict[str, object]", members)


def json_array(document: Mapping[str, object], name: str, where: str) -> list[object]:
    """Return the array member ``name``; an absent or null one is empty."""
    value = document.get(name)
    if value is None:
        return []
    if not isinstance(value, list):
        raise InvalidDataError(f"{where}'s {name} is not a JSON array.")
    return cast("list[object]", value)


def optional_object(
    document: Mapping[str, object], name: str, where: str
) -> Mapping[str, object] | None:
    """Return the object member ``name``, or ``None`` when it is absent or null."""
    value = document.get(name)
    return None if value is None else json_object(value, f"{where}'s {name}")


def optional_text(document: Mapping[str, object], name: str, where: str) -> str | None:
    """Return the text member ``name``, or ``None`` when it is absent or null."""
    value = document.get(name)
    if value is None or isinstance(value, str):
        return value
    raise InvalidDataError(f"{where}'s {name} is not text.")


def required_text(document: Mapping[str, object], name: str, where: str) -> str:
    """Return the text member ``name``, which must be there."""
    value = optional_text(document, name, where)
    if value is None:
        raise InvalidDataError(f"{where} has no {name}.")
    return value


def optional_bytes(document: Mapping[str, object], name: str, where: str) -> bytes | None:
    """Return the bytes the base64url member ``name`` holds, or ``None`` when it is absent."""
    text = optional_text(document, name, where)
    if text is None:
        return None
    value = decoded_base64url(text)
    if value is None:
        raise InvalidDataError(f"{where}'s {name} is not base64url.")
    return value


def required_bytes(document: Mapping[str, object], name: str, where: str) -> bytes:
    """Return the bytes the base64url member ``name`` holds, which must be there."""
    value = optional_bytes(document, name, where)
    if value is None:
        raise InvalidDataError(f"{where} has no {name}.")
    return value


def optional_integer(document: Mapping[str, object], name: str, where: str) -> int | None:
    """Return the integer member ``name``, or ``None`` when it is absent; a boolean is none."""
    value = document.get(name)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise InvalidDataError(f"{where}'s {name} is not an integer.")
    return value


def required_integer(document: Mapping[str, object], name: str, where: str) -> int:
    """Return the integer member ``name``, which must be there."""
    value = optional_integer(document, name, where)
    if value is None:
        raise InvalidDataError(f"{where} has no {name}.")
    return value


def member_of[E: StrEnum](enumeration: type[E], value: object, where: str) -> E:
    """Return the member of ``enumeration`` whose value is ``value``; refuse any other."""
    if isinstance(value, str):
        try:
            return enumeration(value)
        except ValueError:
            pass
    raise InvalidDataError(f"{where} names {value!r}, which is none of {enumeration.__name__}.")


def known_members[E: StrEnum](
    enumeration: type[E], values: list[object], where: str
) -> tuple[E, ...]:
    """Return the members of ``enumeration`` ``values`` names, in order, the unknown left out.

    WebAuthn tells a reader to ignore a value it does not know in such a list —
    a transport a newer browser added — so an unknown one is dropped, while
    anything that is not text is refused.
    """
    members: list[E] = []
    for value in values:
        if not isinstance(value, str):
            raise InvalidDataError(f"{where} lists {value!r}, which is not text.")
        try:
            members.append(enumeration(value))
        except ValueError:
            continue
    return tuple(members)
